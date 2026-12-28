import asyncio
import re
import subprocess
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from threading import Event, Lock, Thread
from time import monotonic
from uuid import uuid4

from starlette.responses import JSONResponse, Response

from .probe import playback_tool, probe_playback_subtitle_streams
from .tools import open_verified, spawn_media

FFMPEG_INPUTS = {'.ass': 'ass', '.ssa': 'ass', '.mkv': 'matroska', '.mp4': 'mov', '.m4v': 'mov'}
EMBEDDED_SUBTITLE_CONTAINERS = {'.mkv', '.mp4', '.m4v'}
PLAYBACK_SUBTITLE_EXTENSIONS = {'.srt', '.vtt'}
MAX_VTT_BYTES = 2 * 1024 * 1024
SRT_TIMING = re.compile(r'^(\d+:\d{2}:\d{2})[,.](\d{3})\s*-->\s*(\d+:\d{2}:\d{2})[,.](\d{3})(?:[ \t]+.*)?$')
_CACHE_CONTROL = {"Cache-Control": "private, no-store"}


@dataclass(frozen=True)
class PlaybackSubtitle:
    path: str | Path
    label: str
    stream: int | None = None
    absolute_stream: bool = False
    format: str = 'text'
    default: bool = False

    @property
    def embedded(self) -> bool:
        return self.stream is not None and Path(self.path).suffix.lower() in EMBEDDED_SUBTITLE_CONTAINERS


def embedded_tracks(path: Path, ffprobe: str) -> tuple[PlaybackSubtitle, ...]:
    if path.suffix.lower() not in EMBEDDED_SUBTITLE_CONTAINERS:
        return ()
    streams = probe_playback_subtitle_streams(path, ffprobe=ffprobe)
    if streams is None:
        # Hosts with MediaInfo can still select text streams when ffprobe is unavailable.
        try:
            from pymediainfo import MediaInfo
            stream, _ = open_verified(path)
            with stream:
                embedded = MediaInfo.parse(stream).text_tracks
        except (ImportError, OSError, RuntimeError, TypeError, ValueError):
            return ()
        tracks = []
        for index, track in enumerate(embedded):
            if (track.format or "").casefold() in {"utf-8", "ass", "ssa", "webvtt", "timed text", "tx3g", "subrip"}:
                label = " · ".join(filter(None, (f"#{index + 1}", track.language, track.title, track.format)))
                default = str(getattr(track, "default", "")).strip().lower() in {"yes", "true", "1"}
                tracks.append(PlaybackSubtitle(path, label, index, default=default))
        return tuple(tracks)
    tracks = []
    for number, stream in enumerate(streams, 1):
        codec = stream.get("codec_name")
        index = stream.get("index")
        pgs = codec == "hdmv_pgs_subtitle" and path.suffix.lower() == ".mkv"
        if type(index) is not int or index < 0 or not (pgs or codec in {
                "ass", "ssa", "subrip", "text", "webvtt", "mov_text"}):
            continue
        tags = stream.get("tags") or {}
        label = " · ".join(filter(None, (f"#{number}", tags.get("language"),
                                         tags.get("title", "")[:100], "PGS" if pgs else codec.upper())))
        tracks.append(PlaybackSubtitle(path, label, index, True, "pgs" if pgs else "text",
                                       (stream.get("disposition") or {}).get("default") == 1))
    return tuple(tracks)


class FFmpegUnavailable(OSError):
    """No usable FFmpeg executable is available."""


def playback_subtitle_order(tracks: tuple[PlaybackSubtitle, ...]) -> list[int]:
    """Try external, default embedded, then other embedded tracks while preserving menu order."""
    return sorted(range(len(tracks)), key=lambda i: (tracks[i].embedded, not tracks[i].default))


def _extract_subtitle(track: PlaybackSubtitle, cancel: Event | None, *, codec: str, muxer: str,
                      timeout: int, limit: int = 0, output_options: tuple[str, ...] = (), consume=None, ffmpeg="ffmpeg"):
    if cancel is not None and cancel.is_set():
        raise ValueError('Subtitle conversion cancelled')
    executable = playback_tool(ffmpeg)
    if not executable:
        raise FFmpegUnavailable()
    # Restrict input to local files in the specified format and process only the selected subtitle track.
    stream = f'0:{track.stream}' if track.absolute_stream else f'0:s:{track.stream}'
    command = [executable, '-nostdin', '-v', 'error', '-hwaccel', 'none',
               '-discard:v', 'all', '-discard:a', 'all',
               '-protocol_whitelist', 'file', '-f', FFMPEG_INPUTS[track.path.suffix.lower()],
               '-i', str(track.path.absolute()), *output_options, '-map', stream,
               '-vn', '-an', '-dn', '-c:s', codec, '-f', muxer, 'pipe:1']
    try:
        process = spawn_media(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (FileNotFoundError, PermissionError) as exc:
        raise FFmpegUnavailable() from exc
    with process:
        # Interrupt pipe reads when switching tracks or closing the player so a new track can load promptly.
        finished = Event()

        def stop_process():
            if process.poll() is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass

        def stop_on_cancel():
            # Signal normal completion separately to leave the caller's cancellation flag untouched.
            deadline = monotonic() + timeout
            while not finished.wait(0.1):
                if (cancel is not None and cancel.is_set()) or monotonic() >= deadline:
                    stop_process()
                    return

        watcher = Thread(target=stop_on_cancel, daemon=True)
        watcher.start()
        try:
            data = consume(process.stdout) if consume is not None else process.stdout.read(limit + 1)
            if (consume is None and len(data) > limit) or process.wait() != 0 or (cancel is not None and cancel.is_set()):
                raise ValueError('Subtitle conversion failed')
            return data
        finally:
            finished.set()
            watcher.join()
            stop_process()


def load_playback_pgs(track: PlaybackSubtitle, *, cancel: Event | None = None, on_frame=None, ffmpeg="ffmpeg"):
    from .pgs import decode_sup_stream

    if track.format != 'pgs' or not track.absolute_stream or not track.embedded or track.path.suffix.lower() != '.mkv':
        raise ValueError('Unsupported PGS track')
    # Use the container start as time zero and disable any additional shift by the SUP muxer.
    return _extract_subtitle(
        track, cancel, codec='copy', muxer='sup', timeout=300,
        output_options=('-copyts', '-start_at_zero', '-avoid_negative_ts', 'disabled', '-flush_packets', '1'),
        consume=lambda stream: decode_sup_stream(stream, cancel=cancel, on_frame=on_frame), ffmpeg=ffmpeg,
    )


def _decode(raw: bytes) -> str:
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        return raw.decode('utf-16')
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('gb18030')


def _srt_to_vtt(text: str) -> str:
    cues = []
    for block in re.split(r'\n[ \t]*\n', text.strip()):
        lines = block.split('\n')
        if lines[0].strip().isdecimal():
            lines = lines[1:]
        timing = SRT_TIMING.fullmatch(lines[0].strip()) if len(lines) > 1 else None
        if timing:
            start, start_ms, end, end_ms = timing.groups()
            cues.append('\n'.join([f'{start.zfill(8)}.{start_ms} --> {end.zfill(8)}.{end_ms}', *lines[1:]]))
    if not cues:
        raise ValueError('Subtitle has no valid cues')
    return 'WEBVTT\n\n' + '\n\n'.join(cues) + '\n'


def load_playback_subtitle(track: PlaybackSubtitle, *, cancel: Event | None = None, ffmpeg="ffmpeg") -> str:
    """Load the server-selected subtitle as WebVTT while keeping the original video intact."""
    if cancel is not None and cancel.is_set():
        raise ValueError('Subtitle conversion cancelled')
    if track.format != 'text':
        raise ValueError('Unsupported text subtitle format')
    suffix = track.path.suffix.lower()
    if track.stream is not None and suffix in FFMPEG_INPUTS:
        raw = _extract_subtitle(track, cancel, codec='webvtt', muxer='webvtt', limit=MAX_VTT_BYTES, timeout=60, ffmpeg=ffmpeg)
    elif suffix in PLAYBACK_SUBTITLE_EXTENSIONS:
        file, _ = open_verified(track.path)
        with file:
            raw = file.read(MAX_VTT_BYTES + 1)
    else:
        raise ValueError('Unsupported playback subtitle format')
    if len(raw) > MAX_VTT_BYTES:
        raise ValueError('Subtitle exceeds playback size limit')
    text = _decode(raw).replace('\r\n', '\n').replace('\r', '\n')
    if suffix == '.srt':
        text = _srt_to_vtt(text)
    if (not re.match(r'^WEBVTT(?:[ \t][^\n]*)?\n', text)
            or '-->' not in text or len(text.encode('utf-8')) > MAX_VTT_BYTES):
        raise ValueError('Invalid or oversized WebVTT subtitle')
    return text


class SubtitleImages:
    def __init__(self, track_index):
        self.track_index = track_index
        self.key = uuid4().hex
        self.frames = []
        self.images = []
        self.size = 0
        self.status = "loading"
        self.lock = Lock()

    def append(self, frame, images):
        with self.lock:
            if self.status != "loading":
                return
            new_images = images[len(self.images):]
            self.size += sum(map(len, new_images)) + 256 + 256 * len(frame[3])
            self.images.extend(new_images)
            self.frames.append(frame)

    def finish(self, ok):
        with self.lock:
            if self.status == "loading":
                self.status = "complete" if ok else "failed"

    def close(self):
        with self.lock:
            self.status = "closed"
            self.frames.clear()
            self.images.clear()

    def response(self, params):
        with self.lock:
            if self.status == "closed":
                return Response(status_code=404)
            if "image" in params:
                index = int(params["image"])
                if not 0 <= index < len(self.images):
                    return Response(status_code=404)
                return Response(self.images[index], media_type="image/png", headers=_CACHE_CONTROL)
            after = int(params.get("after", "0"))
            if not 0 <= after <= len(self.frames):
                return Response(status_code=400)
            end = min(after + 1000, len(self.frames))
            status = "loading" if end < len(self.frames) else self.status
            return JSONResponse({"frames": self.frames[after:end], "next": end, "status": status},
                                headers=_CACHE_CONTROL)


class PlayerSubtitles:
    """Serialize extraction and keep a bounded, session-owned cache of completed tracks."""

    max_tracks = 4
    max_bytes = 96 * 1024 * 1024

    def __init__(self, tracks, streams, prefix, authorized, *, validate=None):
        self.tracks = tracks
        self.streams = streams
        self.prefix = prefix
        self.authorized = authorized
        self.validate = validate
        self.cache = OrderedDict()
        self.images = {}
        self.size = 0
        self.latest_serial = 0
        self.cancel = Event()
        self.active = None
        self.lock = asyncio.Lock()
        self.closed = False
        self.selected = -1
        self.revoked = set()

    def revoke(self):
        removed = []
        for index, track in enumerate(self.tracks):
            if index in self.revoked or self.authorized(track):
                continue
            removed.append(index)
            self.revoked.add(index)
            if self.selected == index:
                self._cancel_load()
                self.selected = -1
            if index in self.cache:
                item, size = self.cache.pop(index)
                self.size -= size
                if isinstance(item, SubtitleImages):
                    self._drop(item)
        return removed

    def _drop(self, images):
        self.images.pop(images.key, None)
        images.close()

    def _cancel_load(self):
        self.cancel.set()
        if self.active is not None:
            self._drop(self.active)
            self.active = None

    def close(self):
        self.closed = True
        self._cancel_load()
        for images in self.images.values():
            images.close()
        self.images.clear()
        self.cache.clear()
        self.size = 0

    def _store(self, index, track):
        size = track.size if isinstance(track, SubtitleImages) else len(track.encode("utf8"))
        self.cache[index] = track, size
        self.size += size
        # A selected track can still stream when it exceeds the completed-cache budget.
        while self.size > self.max_bytes or len(self.cache) > self.max_tracks:
            key, (evicted, length) = self.cache.popitem(last=False)
            self.size -= length
            if key == index and isinstance(evicted, SubtitleImages):
                self.active = evicted
            elif isinstance(evicted, SubtitleImages):
                self._drop(evicted)

    async def select(self, args, send):
        if self.closed or not isinstance(args, dict):
            return
        index, serial = args.get("index"), args.get("serial")
        if (type(index) is not int or type(serial) is not int or serial <= self.latest_serial
                or not -1 <= index < len(self.tracks)):
            return
        self.latest_serial = serial
        self._cancel_load()
        self.selected = index
        if index < 0:
            return
        cancel = self.cancel = Event()
        track = self.tracks[index]

        def result(*, text=None, pgs=None, missing=False):
            send({"serial": serial, "text": text, "pgs": pgs, "embedded": track.embedded, "missing": missing})

        async with self.lock:
            if self.closed or cancel.is_set():
                return
            if index in self.revoked or not self.authorized(track):
                result()
                return
            if self.validate:
                valid = await asyncio.to_thread(self.validate, track.path)
                if self.closed or cancel.is_set():
                    return
                if not valid:
                    result()
                    return
            if index in self.cache:
                cached, _ = self.cache[index]
                self.cache.move_to_end(index)
                if isinstance(cached, SubtitleImages):
                    result(pgs=self.prefix + cached.key)
                else:
                    result(text=cached)
                return
            text = images = None
            ok = missing = False
            try:
                if track.format == "pgs":
                    images = self.active = SubtitleImages(index)
                    self.images[images.key] = images
                    result(pgs=self.prefix + images.key)
                    await self.streams.worker(load_playback_pgs, track, cancel=cancel,
                                              ffmpeg=self.streams.ffmpeg, on_frame=images.append)
                else:
                    text = await self.streams.worker(load_playback_subtitle, track, cancel=cancel,
                                                     ffmpeg=self.streams.ffmpeg)
                ok = True
            except FFmpegUnavailable:
                missing = True
            except (OSError, ValueError):
                pass
            finally:
                if images is not None:
                    images.finish(ok)
            if self.closed or cancel.is_set():
                return
            if images is not None:
                if ok:
                    self.active = None
                    self._store(index, images)
                elif missing:
                    self._drop(images)
                    self.active = None
                    result(missing=True)
            else:
                if text is not None:
                    self._store(index, text)
                result(text=text, missing=missing)

    def response(self, key, params):
        images = self.images.get(key)
        if images is None or not self.authorized(self.tracks[images.track_index]):
            return Response(status_code=404)
        try:
            return images.response(params)
        except ValueError:
            return Response(status_code=400)
