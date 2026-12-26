import asyncio
import subprocess
from threading import Event, Semaphore, Thread

from starlette.middleware.gzip import GZipMiddleware
from starlette.responses import JSONResponse, Response, StreamingResponse

from .probe import NO_WINDOW, copy_command, playback_keyframe, playback_tool, probe_playback, validate_copy

MEDIA_PREFIX = "/_mdc/media/"


class PlayerAwareGZipMiddleware(GZipMiddleware):
    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            prefix = scope.get("root_path", "").rstrip("/")
            if prefix and path.startswith(prefix + "/"):
                path = path[len(prefix):]
            if path.startswith(MEDIA_PREFIX):
                return await self.app(scope, receive, send)
        return await super().__call__(scope, receive, send)


class PlayerStreams:
    """One session owns its probe, seeks and a single active FFmpeg pipeline."""

    def __init__(self, path, ffmpeg, ffprobe):
        self.path = path
        self.ffmpeg = ffmpeg
        self.ffprobe = ffprobe
        self.info = {}
        self.cancel = Event()
        self.active = None
        self.sequence = 0
        self.location = None
        self.locate_lock = asyncio.Lock()
        self.lock = asyncio.Lock()
        self.jobs = set()

    def stop(self):
        self.cancel.set()
        if self.location is not None:
            self.location.set()
        if self.active:
            self.active.stop()

    async def wait(self):
        while self.jobs:
            await asyncio.shield(asyncio.gather(*list(self.jobs), return_exceptions=True))

    async def worker(self, func, *args, **kwargs):
        task = asyncio.create_task(asyncio.to_thread(func, *args, **kwargs))
        self.jobs.add(task)
        task.add_done_callback(self.jobs.discard)
        return await asyncio.shield(task)

    async def probe(self):
        async with self.lock:
            if not self.info and not self.cancel.is_set():
                info = await self.worker(probe_playback, self.path, self.cancel,
                                         ffmpeg=self.ffmpeg, ffprobe=self.ffprobe)
                if info.get("codec") and not self.cancel.is_set():
                    info["remux"] = bool(await self.worker(playback_tool, self.ffmpeg))
                    info["missing"] = not info["remux"]
                if not self.cancel.is_set():
                    self.info = info
        return JSONResponse(self.info, headers={"Cache-Control": "no-store"})

    async def open(self, request):
        params = request.query_params
        if not self.info.get("remux") or self.cancel.is_set():
            return Response(status_code=410)
        try:
            audio = int(params["audio"])
            start = float(params.get("start", "0"))
            validate_copy(self.info, audio, start)
        except (KeyError, ValueError):
            return Response(status_code=400)
        if params.get("locate") == "true":
            return await self._locate(request, start)
        if self.location is not None:
            self.location.set()
        self.sequence += 1
        sequence = self.sequence
        try:
            command = await self.worker(copy_command, self.path, self.info, audio, start, ffmpeg=self.ffmpeg)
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
            try:
                self.active = CopyResponse(command, self)
                return self.active
            except OSError:
                return Response(status_code=503)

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
                position = await self.worker(playback_keyframe, self.path, self.info, start, cancel, ffmpeg=self.ffmpeg)
                result = {"position": min(position, start)}
                if position > start and self.path.suffix.lower() in {".ts", ".m2ts"} and not cancel.is_set():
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
    def __init__(self, command, player):
        super().__init__(self.chunks(), media_type="video/mp4", headers={
            "Cache-Control": "no-store", "Accept-Ranges": "none", "X-Accel-Buffering": "no",
        })
        self.player = player
        self.process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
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
        tasks = [asyncio.create_task(self.stream_response(send)),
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
            if self.player.active is self:
                self.player.active = None
            self.player.jobs.discard(self.done)
            self.done.set_result(None)

    def _reap(self):
        self.process.wait()
        if self.reader is not None:
            self.reader.join()
        self.process.stdout.close()
