import asyncio
from collections import OrderedDict
from threading import Event, Lock
from uuid import uuid4

from starlette.responses import JSONResponse, Response

from .subtitles import FFmpegUnavailable, load_playback_pgs, load_playback_subtitle

_CACHE_CONTROL = {"Cache-Control": "private, no-store"}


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

    def __init__(self, tracks, streams, prefix, authorized):
        self.tracks = tracks
        self.streams = streams
        self.prefix = prefix
        self.authorized = authorized
        self.cache = OrderedDict()
        self.images = {}
        self.size = 0
        self.latest_serial = 0
        self.cancel = Event()
        self.active = None
        self.lock = asyncio.Lock()
        self.closed = False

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
        if index < 0:
            return
        cancel = self.cancel = Event()
        track = self.tracks[index]

        def result(*, text=None, pgs=None, missing=False):
            send({"serial": serial, "text": text, "pgs": pgs, "embedded": track.embedded, "missing": missing})

        async with self.lock:
            if self.closed or cancel.is_set():
                return
            if not self.authorized(track):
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
