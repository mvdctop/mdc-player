"""Single-event-loop ASGI service for host-authorized playback."""
import asyncio
from dataclasses import dataclass
from inspect import isawaitable
from math import isfinite
from pathlib import Path
from secrets import token_urlsafe

from starlette.applications import Starlette
from starlette.responses import FileResponse, Response
from starlette.routing import Route

from .availability import TEMP, Availability
from .local_media import _allowed
from .media_routes import MediaRoutes
from .player import _optional_tools, _prepare, _resolve_media
from .streams import PlayerStreams
from .subtitles import embedded_tracks
from .tools import expected_files


@dataclass(frozen=True)
class MediaHandle:
    id: str

    @property
    def url(self):
        return f"v1/media/{self.id}"


@dataclass
class _Entry:
    owner: str
    routes: MediaRoutes
    timer: asyncio.TimerHandle


async def _module(request):
    return FileResponse(Path(__file__).with_name("frontend") / "mdc-player.js",
                        media_type="text/javascript")


async def _call(callback, arg):
    result = callback(arg)
    return await result if isawaitable(result) else result


def _prepare_media(policy, media, snapshot, subtitles, discover, ffprobe):
    token = expected_files.set(snapshot)
    try:
        if discover and not media.is_remote and media.target.suffix.lower() not in TEMP:
            subtitles += embedded_tracks(media.target, ffprobe)
        return _prepare(policy, media, snapshot, subtitles)
    finally:
        expected_files.reset(token)


class MediaServer(Starlette):
    def __init__(self, *, resolve_owner, allow_local, allow_remote=None, ttl=3600,
                 capacity=256, ffmpeg=None, ffprobe=None):
        if not isfinite(ttl) or ttl <= 0 or type(capacity) is not int or capacity < 1:
            raise ValueError("Invalid registry limits")
        self.resolve_owner = resolve_owner
        self.allow_local = allow_local
        self.allow_remote = allow_remote
        self.ttl = ttl
        self.capacity = capacity
        self._tools = ffmpeg, ffprobe
        self._entries = {}
        base = "/v1/media/{id}/"

        def endpoint(operation):
            async def serve(request):
                return await self._serve(request, operation)
            return serve

        routes = [Route("/mdc-player.js", _module)]
        for name in ("info", "file", "stream", "stats", "availability", "seek", "screenshot"):
            routes.append(Route(base + name, endpoint(name), name=name))
        track = base + "subtitles/{track:int}"
        routes.extend([Route(track, endpoint("subtitles"), name="subtitles"),
                       Route(track + "/images/{token}", endpoint("images"), name="images")])
        super().__init__(routes=routes)

    async def _remote_allowed(self, media):
        if not media.is_remote:
            return True
        try:
            return self.allow_remote is not None and await _call(self.allow_remote, media.target) is True
        except Exception:  # noqa: BLE001 - deny access on any host policy failure
            return False

    async def register(self, source, *, owner: str, subtitles=(), discover=True) -> MediaHandle:
        if not isinstance(owner, str) or not owner:
            raise ValueError("Expected a session ID")
        if len(self._entries) >= self.capacity:
            raise RuntimeError("Media registry full")
        media, snapshot = await asyncio.to_thread(_resolve_media, self.allow_local, source)
        if not await self._remote_allowed(media):
            raise ValueError("Remote media denied")
        if not all(self._tools):
            defaults = await asyncio.to_thread(_optional_tools)
            self._tools = tuple(tool or default for tool, default in zip(self._tools, defaults))
        tracks, initial, identities = await asyncio.to_thread(
            _prepare_media, self.allow_local, media, snapshot, tuple(subtitles), discover, self._tools[1])
        if len(self._entries) >= self.capacity:
            raise RuntimeError("Media registry full")
        streams = PlayerStreams(media.target, *self._tools)
        streams.monitor = Availability.acquire(media.target, initial) if initial else None
        streams.identities = identities
        routes = MediaRoutes(media, streams, tracks, lambda path: self.allow_local(path))
        handle = MediaHandle(token_urlsafe(24))
        timer = asyncio.get_running_loop().call_later(self.ttl, self._remove, handle.id)
        self._entries[handle.id] = _Entry(owner, routes, timer)
        return handle

    def _remove(self, key):
        entry = self._entries.pop(key, None)
        if entry:
            entry.timer.cancel()
            entry.routes.close()
        return entry

    async def revoke(self, handle: MediaHandle):
        if entry := self._remove(handle.id):
            await entry.routes.streams.wait()

    async def refresh_permissions(self, handle: MediaHandle):
        """Return revoked subtitle indices, or None when the host must close the player."""
        entry = self._entries.get(handle.id)
        if not entry:
            return None
        routes = entry.routes
        if not await self._remote_allowed(routes.media):
            await self.revoke(handle)
            return None
        if self._entries.get(handle.id) is not entry:
            return None
        paths = routes.media.pointers
        if not routes.media.is_remote:
            paths = (*paths, routes.streams.path)
        if not all(_allowed(self.allow_local, path) for path in paths):
            await self.revoke(handle)
            return None
        return routes.subtitles.revoke()

    async def revoke_owned(self, key: str, *, owner: str):
        entry = self._entries.get(key)
        if entry and entry.owner == owner:
            await self.revoke(MediaHandle(key))

    async def _serve(self, request, operation):
        denied = Response(status_code=404, headers={"Cache-Control": "private, no-store"})
        key = request.path_params["id"]
        entry = self._entries.get(key)
        if entry is None or await _call(self.resolve_owner, request) != entry.owner:
            return denied
        if request.method == "HEAD" and operation != "file":
            return Response(status_code=405, headers={"Allow": "GET"})
        routes = entry.routes
        if not await self._remote_allowed(routes.media):
            self._remove(key)
            return denied
        status = await routes.check(operation, request.query_params.get("priority"))
        if status == 404:
            self._remove(key)
            return denied
        if status:
            return Response(status_code=status, headers={"Cache-Control": "no-store"})
        if self._entries.get(key) is not entry:
            return denied
        response = await routes.serve(request, operation)
        if self._entries.get(key) is not entry:
            return denied
        return response
