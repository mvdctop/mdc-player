"""HTTP endpoints for one playback session, independent of the NiceGUI view."""

import asyncio
from pathlib import Path
from uuid import uuid4

from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse, Response

from .streams import MEDIA_PREFIX, MediaFileResponse
from .subtitles import FFMPEG_INPUTS, PlayerSubtitles
from .tools import checked_stat, same_file

SUBTITLE_EXTENSIONS = {".srt", ".vtt", *FFMPEG_INPUTS}
_AUDIO_PARAMS = {"audio", "start", "mode", "locate"}
_NO_STORE = {"Cache-Control": "no-store"}


def _unchanged(path, expected=None):
    try:
        info = checked_stat(path)
        return bool(expected is None or same_file(info, expected))
    except (OSError, RuntimeError, ValueError):
        return False


class MediaRoutes:
    """Own route registration, session authorization and stream teardown."""

    def __init__(self, streams, tracks, *, pointers, direct, owner, contains):
        self.streams = streams
        self.media_url = MEDIA_PREFIX + uuid4().hex
        self.subtitle_route = self.media_url + "/pgs/{token}"
        self._source = streams.path
        self._pointers = pointers
        self._direct = direct
        self._owner = owner
        self._contains = contains
        self._closed = False
        self._remove_route = None
        self._registered = []
        self.subtitles = PlayerSubtitles(
            tracks, streams, self.media_url + "/pgs/",
            lambda track: (not self._closed and isinstance(track.path, Path)
                           and self._contains(track.path) and track.path.suffix.lower() in SUBTITLE_EXTENSIONS),
            validate=lambda path: _unchanged(path, streams.identities[path]),
        )

    @property
    def files(self):
        path = self.streams.path
        return (*self._pointers, path) if isinstance(path, Path) else self._pointers

    def register(self, add_route, remove_route):
        self._remove_route = remove_route
        add_route(self.media_url, self.serve, methods=["GET", "HEAD"])
        self._registered.append(self.media_url)
        if self.subtitles.tracks:
            add_route(self.subtitle_route, self.serve_subtitle, methods=["GET"])
            self._registered.append(self.subtitle_route)

    def close(self):
        if self._closed:
            return
        self._closed = True
        try:
            self.streams.stop()
            self.subtitles.close()
        finally:
            for path in self._registered:
                self._remove_route(path)
            self._registered.clear()

    def _allowed(self, request):
        return (not self._closed and request.session.get("id") == self._owner
                and all(map(self._contains, self.files)))

    async def serve(self, request: Request) -> Response:
        if not self._allowed(request):
            return Response(status_code=404)
        params = request.query_params
        keys = set(params)
        if (len(keys) != len(params.multi_items())
                or (len(keys) > 1 and not ("audio" in keys and keys <= _AUDIO_PARAMS))):
            return Response(status_code=400)
        streams = self.streams
        if "stats" in params:
            return JSONResponse({"bytes": streams.sent_bytes}, headers=_NO_STORE)
        monitor = streams.monitor
        if monitor and ("availability" in params or monitor.needs_initial_check):
            await monitor.poll(playback_priority=params.get("availability") == "playback")
            if not monitor.direct_allowed:
                streams.stop_direct()
                streams.stop_transcode()
            if monitor.invalid:
                streams.stop()
                return Response(status_code=410)
            if not self._allowed(request) or not self._contains(monitor.path):
                return Response(status_code=410)
            if "availability" in params:
                return JSONResponse(monitor.snapshot(), headers=_NO_STORE)
        if monitor:
            if monitor.invalid or not self._contains(monitor.path):
                return Response(status_code=410)
            streams.path = monitor.path
            streams.identities[monitor.path] = monitor.identity, monitor.size
        files = self.files
        checks = [(path, streams.identities[path]) for path in files]
        if checks:
            valid = await asyncio.to_thread(lambda: all(_unchanged(*args) for args in checks))
            if not self._allowed(request) or files != self.files:
                return Response(status_code=404)
            if not valid:
                # The downloader can rename its temporary file between polls.
                if monitor and monitor.temporary:
                    return Response(status_code=409, headers=_NO_STORE)
                streams.stop()
                return Response(status_code=404)
        if request.method != "GET" and keys & {"check_seek", "screenshot", "audio"}:
            return Response(status_code=405)
        if "check_seek" in params:
            return await streams.check_seek(params["check_seek"])
        if "screenshot" in params:
            return await streams.screenshot(params["screenshot"])
        if "probe" in params:
            return await streams.probe()
        if "audio" in params:
            return await streams.open(request)
        if params:
            return Response(status_code=400)
        if self._direct and isinstance(self._source, str):
            return RedirectResponse(self._source, status_code=307, headers={"Cache-Control": "private, no-store"})
        if not isinstance(self._source, Path):
            return Response(status_code=400)
        if monitor and not monitor.direct_allowed:
            return Response(status_code=409, headers=_NO_STORE)
        return MediaFileResponse(streams.path, streams)

    async def serve_subtitle(self, request: Request) -> Response:
        if not self._allowed(request):
            return Response(status_code=404)
        return self.subtitles.response(request.path_params["token"], request.query_params)
