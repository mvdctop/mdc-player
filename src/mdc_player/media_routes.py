"""Validation and responses for one authorized media resource."""
import asyncio
from pathlib import Path

from starlette.responses import JSONResponse, Response

from .local_media import _allowed, _verify
from .streams import MediaFileResponse
from .subtitles import FFMPEG_INPUTS, PlayerSubtitles, playback_subtitle_order
from .tools import checked_stat, same_file

SUBTITLE_EXTENSIONS = {".srt", ".vtt", *FFMPEG_INPUTS}
_PARAMS = {
    "file": set(), "info": set(), "stats": set(), "availability": {"priority"},
    "stream": {"audio", "start", "mode", "locate"}, "seek": {"time"},
    "screenshot": {"time"}, "subtitles": set(), "images": {"after", "image"},
}
_NO_STORE = {"Cache-Control": "private, no-store"}


def _unchanged(path, expected):
    try:
        return same_file(checked_stat(path), expected)
    except (OSError, RuntimeError, ValueError):
        return False


class MediaRoutes:
    def __init__(self, media, streams, tracks, policy):
        self.media = media
        self.streams = streams
        self.policy = policy
        self._loads = set()
        self.subtitles = PlayerSubtitles(
            tracks, streams, "images/",
            lambda track: not streams.cancel.is_set() and _allowed(policy, track.path),
            validate=lambda path: _unchanged(path, streams.identities[path]),
        )

    def close(self):
        self.streams.stop()
        self.subtitles.close()

    async def check(self, operation, priority):
        streams = self.streams
        monitor = streams.monitor
        if monitor:
            if not _allowed(self.policy, monitor.path):
                return 404
            if operation == "availability" or monitor.needs_initial_check or monitor.temporary:
                await monitor.poll(playback_priority=priority == "playback")
                if not monitor.direct_allowed:
                    streams.stop_direct()
                    streams.stop_transcode()
            if monitor.invalid or not _allowed(self.policy, monitor.path):
                return 404
            streams.path = monitor.path
            streams.identities[monitor.path] = monitor.identity, monitor.size
        paths = list(self.media.pointers)
        if isinstance(streams.path, Path):
            paths.append(streams.path)
        try:
            await asyncio.to_thread(_verify, self.policy, {p: streams.identities[p] for p in paths})
        except (OSError, RuntimeError, ValueError):
            if monitor and monitor.temporary and _allowed(self.policy, monitor.path):
                # The downloader can rename the verified input between sampler ticks.
                return 409
            return 404
        if streams.cancel.is_set():
            return 404
        return None

    async def serve(self, request, operation):
        params = request.query_params
        if (len(params) != len(params.multi_items()) or set(params) - _PARAMS[operation]
                or (operation == "images" and len(params) > 1)
                or params.get("priority") not in (None, "playback")
                or params.get("locate") not in (None, "true", "false")):
            return Response(status_code=400)
        streams = self.streams
        monitor = streams.monitor
        if operation == "info":
            data = await streams.metadata()
            tracks = self.subtitles.tracks
            revoked = self.subtitles.revoked
            data.update(duration=data.get("duration") or None,
                        direct=self.media.direct and (not monitor or monitor.direct_allowed),
                        localWatch=bool(monitor), variableDuration=self.media.suffix in {".ts", ".m2ts"},
                        subtitles=[{"id": i, "label": t.label, "format": t.format}
                                   for i, t in enumerate(tracks) if i not in revoked],
                        subtitleOrder=[i for i in playback_subtitle_order(tracks) if i not in revoked])
            return JSONResponse(data, headers=_NO_STORE)
        if operation == "stats":
            return JSONResponse({"bytes": streams.sent_bytes}, headers=_NO_STORE)
        if operation == "availability":
            return JSONResponse(monitor.snapshot() if monitor else {}, headers=_NO_STORE)
        if operation == "seek":
            return await streams.check_seek(params.get("time", ""))
        if operation == "screenshot":
            return await streams.screenshot(params.get("time", ""))
        if operation == "stream":
            return await streams.open(request)
        if operation == "file":
            if self.media.is_remote or (monitor and not monitor.direct_allowed):
                return Response(status_code=409)
            return MediaFileResponse(streams.path, streams)

        index = request.path_params["track"]
        subs = self.subtitles
        if index >= len(subs.tracks):
            return Response(status_code=404)
        track = subs.tracks[index]
        if index in subs.revoked or not subs.authorized(track) or not await asyncio.to_thread(subs.validate, track.path):
            return Response(status_code=404)
        if operation == "images":
            token = request.path_params["token"]
            images = subs.images.get(token)
            if not images or images.track_index != index:
                return Response(status_code=404)
            return subs.response(token, params)
        # Publish the PGS manifest as soon as extraction starts. Frames arrive incrementally.
        ready = asyncio.get_running_loop().create_future()

        def publish(payload):
            if not ready.done():
                ready.set_result(payload)

        async def load():
            try:
                await subs.select({"index": index, "serial": subs.latest_serial + 1}, publish)
            finally:
                publish(None)

        task = asyncio.create_task(load())
        self._loads.add(task)
        task.add_done_callback(self._loads.discard)
        result = await ready
        if not result or not subs.authorized(track) or index in subs.revoked:
            return Response(status_code=409)
        result.pop("serial")
        if result["pgs"]:
            result["pgs"] = f"subtitles/{index}/" + result["pgs"]
        return JSONResponse(result, headers=_NO_STORE)
