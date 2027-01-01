import asyncio
import math
import subprocess
from pathlib import Path
from secrets import token_hex
from threading import BoundedSemaphore, Event, Lock, Semaphore, Thread

import anyio
from starlette.datastructures import Headers
from starlette.middleware.gzip import GZipMiddleware
from starlette.responses import (
    FileResponse,
    JSONResponse,
    MalformedRangeHeader,
    RangeNotSatisfiable,
    Response,
    StreamingResponse,
)

from .availability import media_suffix
from .mp4_prefix import seek_window
from .probe import (
    NO_WINDOW,
    capture_png,
    copy_command,
    playback_encoders,
    playback_keyframe,
    playback_tool,
    probe_playback,
    usable_gpu_encoder,
    validate_copy,
)
from .tools import expected_files, open_verified, prepare_media, spawn_media



_remux_lock = Lock()
_remux_limit = None
_remux_count = 0
_transcode_count = 0
_capture_slots = BoundedSemaphore(2)


def set_remux_limit(limit: int | None) -> None:
    """Limit concurrent playback FFmpeg processes; video transcoding also has its own cap."""
    if limit is not None and (type(limit) is not int or limit < 1):
        raise ValueError("Expected a positive integer or None")
    global _remux_limit
    with _remux_lock:
        _remux_limit = limit


def _release_remux(transcode):
    global _remux_count, _transcode_count
    with _remux_lock:
        _remux_count -= 1
        _transcode_count -= transcode


class PlayerAwareGZipMiddleware(GZipMiddleware):
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            prefix = scope.get("root_path", "").rstrip("/")
            if prefix and path.startswith(prefix + "/"):
                path = path[len(prefix):]
            if (
                path.endswith(("/file", "/stream")) and path.rsplit("/", 4)[-4:-2] == ["v1", "media"]
            ):
                return await self.app(scope, receive, send)
        return await super().__call__(scope, receive, send)


async def _await_file(task, *, index):
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        def close_when_opened(done):
            if not done.cancelled() and done.exception() is None:
                file = done.result()[index]
                if file is not None:
                    file.close()

        task.add_done_callback(close_when_opened)
        raise


class MediaFileResponse(FileResponse):
    def __init__(self, path, player):
        super().__init__(path, headers={"Cache-Control": "private, no-store"})
        self.player = player
        self.expected = player.identities.get(path)

    async def _send_bytes(self, send, start, end, *, more=False):
        await self.file.seek(start)
        while start < end:
            chunk = await self.file.read(min(self.chunk_size, end - start))
            if not chunk:
                raise OSError("Media file shortened during transfer")
            start += len(chunk)
            await send({"type": "http.response.body", "body": chunk, "more_body": more or start < end})
        if end == 0:
            await send({"type": "http.response.body", "body": b"", "more_body": more})

    async def _send_full(self, send, send_header_only):
        await send({"type": "http.response.start", "status": self.status_code, "headers": self.raw_headers})
        await self._send_bytes(send, 0, 0 if send_header_only else self.stat_result.st_size)

    async def _send_range(self, send, start, end, file_size, send_header_only):
        self.headers["content-range"] = f"bytes {start}-{end - 1}/{file_size}"
        self.headers["content-length"] = str(end - start)
        await send({"type": "http.response.start", "status": 206, "headers": self.raw_headers})
        await self._send_bytes(send, 0 if send_header_only else start, 0 if send_header_only else end)

    async def _send_ranges(self, send, ranges, file_size, send_header_only):
        boundary = token_hex(13)
        media_type = self.headers["content-type"]
        closing = f"--{boundary}--\r\n".encode("ascii")

        def header(start, end):
            return (f"--{boundary}\r\nContent-Type: {media_type}\r\n"
                    f"Content-Range: bytes {start}-{end - 1}/{file_size}\r\n\r\n").encode("latin-1")

        length = len(closing) + sum(len(header(a, b)) + b - a + 2 for a, b in ranges)
        self.headers["content-type"] = f"multipart/byteranges; boundary={boundary}"
        self.headers["content-length"] = str(length)
        await send({"type": "http.response.start", "status": 206, "headers": self.raw_headers})
        if send_header_only:
            await self._send_bytes(send, 0, 0)
            return
        for start, end in ranges:
            await send({"type": "http.response.body", "body": header(start, end), "more_body": True})
            await self._send_bytes(send, start, end, more=True)
            await send({"type": "http.response.body", "body": b"\r\n", "more_body": True})
        await send({"type": "http.response.body", "body": closing})

    async def _transfer(self, scope, receive, send):
        opening = asyncio.create_task(asyncio.to_thread(open_verified, self.path, self.expected))
        try:
            file, self.stat_result = await _await_file(opening, index=0)
        except OSError:
            await Response(status_code=404)(scope, receive, send)
            return
        with file:
            self.file = anyio.wrap_file(file)
            self.set_stat_headers(self.stat_result)
            # FileResponse.__call__ can reopen the pathname or delegate pathsend.
            # Only reuse its Range parser, never hand off our verified descriptor.
            headers = Headers(scope=scope)
            head = scope["method"] == "HEAD"
            size = self.stat_result.st_size
            ranges = []
            if "range" in headers and ("if-range" not in headers or self._should_use_range(headers["if-range"])):
                try:
                    if headers["range"].count(",") >= 16:
                        return await Response(status_code=400)(scope, receive, send)
                    ranges = self._parse_range_header(headers["range"], size)
                except RangeNotSatisfiable:
                    return await Response(status_code=416, headers={"Content-Range": f"bytes */{size}"})(scope, receive, send)
                except (MalformedRangeHeader, ValueError):
                    return await Response(status_code=400)(scope, receive, send)
            if not ranges:
                await self._send_full(send, head)
            elif len(ranges) == 1:
                await self._send_range(send, *ranges[0], size, head)
            else:
                await self._send_ranges(send, ranges, size, head)

    async def __call__(self, scope, receive, send):
        if self.player.cancel.is_set():
            await Response(status_code=410)(scope, receive, send)
            return
        if self.player.monitor and not self.player.monitor.direct_allowed:
            await Response(status_code=409, headers={"Cache-Control": "no-store"})(scope, receive, send)
            return
        # Keep ASGI request tasks separate from the cancellable file transfers.
        transfer = asyncio.create_task(self._transfer(scope, receive, self.player.count_send(send)))
        self.player.transfers.add(transfer)
        try:
            await transfer
        finally:
            self.player.transfers.discard(transfer)


class PlayerStreams:
    """One session owns its probe, seeks and a single active FFmpeg pipeline."""

    def __init__(self, path, ffmpeg, ffprobe):
        self.path = path
        self.ffmpeg = ffmpeg
        self.ffprobe = ffprobe
        self.info = {}
        self.encoders = ()
        self.encoder_lock = asyncio.Lock()
        self.cancel = Event()
        self.active = None
        self.sequence = 0
        self.location = None
        self.locate_lock = asyncio.Lock()
        self.lock = asyncio.Lock()
        self.jobs = set()
        self.transfers = set()
        self.capture_job = None
        self.identities = {}
        self.sent_bytes = 0
        self.monitor = None
        self.probed_revision = -1
        self.window = None
        self.window_start = None
        self.window_job = None

    def count_send(self, send, headers=None):
        async def counted(message):
            await send(message)
            if message["type"] == "http.response.body":
                self.sent_bytes += len(message.get("body", b""))
            elif message["type"] == "http.response.pathsend" and headers is not None:
                self.sent_bytes += int(headers.get("content-length", 0))
        return counted

    def stop_direct(self):
        for transfer in tuple(self.transfers):
            transfer.cancel()

    def can_transcode(self):
        return isinstance(self.path, Path) and not (self.monitor and not self.monitor.direct_allowed)

    def stop_transcode(self):
        if self.active and self.active.transcode:
            self.active.stop()

    def stop(self):
        self.cancel.set()
        self.stop_direct()
        if self.location is not None:
            self.location.set()
        if self.active:
            self.active.stop()

    async def wait(self):
        while self.jobs:
            await asyncio.shield(asyncio.gather(*list(self.jobs), return_exceptions=True))

    def start_worker(self, func, *args, **kwargs):
        token = expected_files.set(self.identities.copy())
        try:
            task = asyncio.create_task(asyncio.to_thread(func, *args, **kwargs))
        finally:
            expected_files.reset(token)
        self.jobs.add(task)
        task.add_done_callback(self.jobs.discard)
        return task

    async def worker(self, func, *args, **kwargs):
        return await asyncio.shield(self.start_worker(func, *args, **kwargs))

    async def check_seek(self, value):
        try:
            target = float(value)
        except ValueError:
            return Response(status_code=400)
        if not math.isfinite(target) or target < 0:
            return Response(status_code=400)
        monitor = self.monitor
        if not monitor or not monitor.mp4 or monitor.complete:
            return Response(status_code=409)
        if self.window_job and not self.window_job.done():
            return Response(status_code=429)
        prefix = monitor.mp4
        previous = (self.window if self.window_start == target
                    and self.window.tracks is prefix.tracks else None)
        self.window_job = asyncio.create_task(self.worker(seek_window, self.path, prefix, target, previous))
        result = await asyncio.shield(self.window_job)
        if result and monitor.mp4 is prefix and not self.cancel.is_set():
            self.window_start, self.window = target, result
            return JSONResponse({"end": result.seconds, "more": result.offset < prefix.size},
                                headers={"Cache-Control": "no-store"})
        return Response(status_code=409)

    def seek_info(self, seconds):
        if (self.window and self.monitor.mp4 and self.monitor.mp4.tracks is self.window.tracks
                and self.window_start <= seconds <= self.window.seconds and "_limit" in self.info):
            return dict(self.info, _limit=max(self.info["_limit"], self.window.offset))
        return self.info

    async def screenshot(self, value):
        if not self.sync_limit():
            return Response(status_code=409)
        try:
            seconds = float(value)
        except ValueError:
            return Response(status_code=400)
        duration = self.info.get("duration")
        if not math.isfinite(seconds) or seconds < 0 or seconds > (duration or 864000):
            return Response(status_code=400)
        if ((self.capture_job and not self.capture_job.done()) or not _capture_slots.acquire(blocking=False)):
            return Response(status_code=429)
        try:
            self.capture_job = self.start_worker(
                capture_png, self.path, self.seek_info(seconds), seconds, self.cancel, self.ffmpeg)
        except BaseException:
            _capture_slots.release()
            raise
        self.capture_job.add_done_callback(lambda _: _capture_slots.release())
        png = await asyncio.shield(self.capture_job)
        if not png or self.cancel.is_set():
            return Response(status_code=422)
        return Response(png, media_type="image/png", headers={"Cache-Control": "private, no-store"})

    def sync_limit(self):
        monitor = self.monitor
        if not monitor:
            return True
        if monitor.partial and not monitor.complete:
            self.info["_limit"] = monitor.read_limit
            if media_suffix(self.path) in {".ts", ".m2ts"} and self.info.get("codec"):
                self.info["duration"] = 0
            return monitor.read_limit > 0
        self.info.pop("_limit", None)
        return True

    async def probe(self):
        return JSONResponse(await self.metadata(), headers={"Cache-Control": "no-store"})

    async def metadata(self):
        async with self.lock:
            monitor = self.monitor
            revision = monitor.revision if monitor else 0
            if (not self.info.get("codec") and not self.cancel.is_set()
                    and self.probed_revision != revision and self.sync_limit()):
                self.probed_revision = revision
                info = await self.worker(probe_playback, self.path, self.cancel,
                                         ffmpeg=self.ffmpeg, ffprobe=self.ffprobe, limit=self.info.get("_limit"))
                if info.get("codec") and not self.cancel.is_set():
                    info["remux"] = bool(await self.worker(playback_tool, self.ffmpeg))
                    info["missing"] = not info["remux"]
                    if info["remux"] and isinstance(self.path, Path):
                        info["transcodeOnDemand"] = True
                if not self.cancel.is_set():
                    self.info = info
            self.sync_limit()
            data = {k: v for k, v in self.info.items() if k != "_limit"}
            if monitor:
                data["availability"] = monitor.snapshot()
        return data

    async def open(self, request):
        params = request.query_params
        if not self.sync_limit() or not self.info.get("remux") or self.cancel.is_set():
            return Response(status_code=410)
        try:
            audio = int(params["audio"])
            start = float(params.get("start", "0"))
            validate_copy(self.info, audio, start)
        except (KeyError, ValueError):
            return Response(status_code=400)
        mode = params.get("mode", "copy")
        if mode not in {"copy", "cpu", "gpu"}:
            return Response(status_code=400)
        transcode = mode != "copy"
        capability = "gpuCandidate" if mode == "gpu" else "cpuTranscode"
        if transcode and (not self.can_transcode() or not (
                self.info.get("transcodeOnDemand") or self.info.get(capability))):
            return Response(status_code=409)
        if params.get("locate") == "true":
            if transcode:
                return Response(status_code=400)
            return await self._locate(request, start)
        if self.location is not None:
            self.location.set()
        self.sequence += 1
        sequence = self.sequence
        options = {}
        if transcode and self.info.get("transcodeOnDemand"):
            async with self.encoder_lock:
                if sequence != self.sequence or self.cancel.is_set():
                    return Response(status_code=410)
                if not self.encoders:
                    self.encoders = await self.worker(playback_encoders, self.ffmpeg, self.cancel)
                if mode == "cpu" and "libx264" not in self.encoders:
                    return Response(status_code=409)
        if mode == "gpu":
            async with self.encoder_lock:
                if sequence != self.sequence or await request.is_disconnected() or self.cancel.is_set():
                    return Response(status_code=410)
                encoder = await self.worker(usable_gpu_encoder, self.ffmpeg, self.encoders, self.cancel)
            if not encoder:
                return Response(status_code=503)
            options["gpu_encoder"] = encoder
        try:
            command = await self.worker(copy_command, self.path, self.seek_info(start), audio, start,
                                        ffmpeg=self.ffmpeg, transcode=transcode, **options)
        except OSError:
            return Response(status_code=503)
        async with self.lock:
            if await request.is_disconnected() or self.cancel.is_set() or sequence != self.sequence:
                return Response(status_code=410)
            if self.active:
                self.active.stop()
                await asyncio.shield(self.active.done)
            if self.cancel.is_set() or sequence != self.sequence:
                return Response(status_code=410)
            if transcode and not self.can_transcode():
                return Response(status_code=409)
            try:
                prepared = await _await_file(self.start_worker(prepare_media, command), index=1)
            except OSError:
                return Response(status_code=503)
            try:
                if self.cancel.is_set() or sequence != self.sequence or await request.is_disconnected():
                    return Response(status_code=410)
                if self.cancel.is_set() or sequence != self.sequence:
                    return Response(status_code=410)
                if transcode and not self.can_transcode():
                    return Response(status_code=409)
                self.active = CopyResponse(command, self, transcode=transcode, prepared=prepared)
                return self.active
            except OSError:
                return Response(status_code=503)
            finally:
                if prepared[1] is not None:
                    prepared[1].close()

    async def _locate(self, request, start):
        if self.location is not None:
            self.location.set()
        cancel = self.location = Event()

        async def watch_disconnect():
            while (await request.receive())["type"] != "http.disconnect":
                pass
            cancel.set()

        watcher = asyncio.create_task(watch_disconnect())
        try:
            async with self.locate_lock:
                if cancel.is_set():
                    return Response(status_code=410)
                position = await self.worker(playback_keyframe, self.path, self.seek_info(start), start, cancel, ffmpeg=self.ffmpeg)
                result = {"position": min(position, start)}
                if position > start and media_suffix(self.path) in {".ts", ".m2ts"} and not cancel.is_set():
                    # MPEG-TS input seeking can land after the target. Start at an earlier keyframe.
                    earlier = max(0, start - 5)
                    origin = await self.worker(playback_keyframe, self.path, self.info, earlier,
                                               cancel, ffmpeg=self.ffmpeg)
                    result = {"position": origin, "start": earlier} if origin <= start else {"position": 0, "start": 0}
            if cancel.is_set():
                return Response(status_code=410)
            return JSONResponse(result, headers={"Cache-Control": "no-store"})
        finally:
            cancel.set()
            watcher.cancel()
            await asyncio.gather(watcher, return_exceptions=True)
            if self.location is cancel:
                self.location = None


class CopyResponse(StreamingResponse):
    def __init__(self, command, player, *, transcode=False, prepared=None):
        super().__init__(self.chunks(), media_type="video/mp4", headers={
            "Cache-Control": "no-store", "Accept-Ranges": "none", "X-Accel-Buffering": "no",
        })
        self.player = player
        self.transcode = transcode
        global _remux_count, _transcode_count
        with _remux_lock:
            if (_remux_limit is not None and _remux_count >= _remux_limit) or (transcode and _transcode_count):
                raise OSError("Playback FFmpeg capacity reached")
            _remux_count += 1
            _transcode_count += transcode
        try:
            token = expected_files.set(player.identities)
            try:
                self.process = spawn_media(command, prepared=prepared, stdout=subprocess.PIPE,
                                           stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
            finally:
                expected_files.reset(token)
        except BaseException:
            _release_remux(self.transcode)
            raise
        self.done = asyncio.get_running_loop().create_future()
        player.jobs.add(self.done)
        self.reader = None
        self.stopped = asyncio.Event()
        self.started = False

    def stop(self):
        self.stopped.set()
        if self.process.poll() is None:
            try:
                self.process.kill()
            except ProcessLookupError:
                pass
        if not self.started:
            # Cancellation can reach the route after it returns a response but before ASGI starts it.
            self.started = True
            asyncio.create_task(self._finish([]))

    async def chunks(self):
        # Use one reader thread per stream and buffer at most two chunks so slow clients can apply backpressure to FFmpeg.
        loop = asyncio.get_running_loop()
        queue = asyncio.Queue()
        slots = Semaphore(2)
        stopped = Event()

        def pump():
            while True:
                slots.acquire()
                if stopped.is_set():
                    return
                try:
                    data = self.process.stdout.read1(128 * 1024)
                except (OSError, ValueError):
                    data = b''
                if stopped.is_set():
                    return
                loop.call_soon_threadsafe(queue.put_nowait, data)
                if not data:
                    return

        self.reader = Thread(target=pump, daemon=True)
        self.reader.start()
        try:
            while data := await queue.get():
                slots.release()
                yield data
        finally:
            stopped.set()
            slots.release()

    async def __call__(self, scope, receive, send):
        if self.stopped.is_set():
            await Response(status_code=410)(scope, receive, send)
            return
        self.started = True
        # Watch disconnect even on ASGI 2.4, where send may not run until the first fragment.
        tasks = [asyncio.create_task(self.stream_response(self.player.count_send(send))),
                 asyncio.create_task(self.listen_for_disconnect(receive)),
                 asyncio.create_task(self.stopped.wait())]
        try:
            finished, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in finished:
                task.result()
        finally:
            self.stop()
            for task in tasks:
                task.cancel()
            cleanup = asyncio.create_task(self._finish(tasks))
            await asyncio.shield(cleanup)

    async def _finish(self, tasks):
        try:
            await asyncio.gather(*tasks, return_exceptions=True)
            await self.body_iterator.aclose()
            await asyncio.to_thread(self._reap)
        finally:
            _release_remux(self.transcode)
            if self.player.active is self:
                self.player.active = None
            self.player.jobs.discard(self.done)
            self.done.set_result(None)

    def _reap(self):
        self.process.wait()
        if self.reader is not None:
            self.reader.join()
        self.process.stdout.close()
