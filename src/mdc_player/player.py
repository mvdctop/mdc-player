import asyncio
import json
from collections.abc import Iterable
from dataclasses import replace
from importlib.resources import files
from inspect import isawaitable
from pathlib import Path
from uuid import uuid4

from nicegui import app, ui
from starlette.requests import Request
from starlette.responses import FileResponse, Response

from .labels import LABELS
from .probe import DEMUXERS
from .streams import MEDIA_PREFIX, PlayerStreams
from .subtitle_session import PlayerSubtitles
from .subtitles import FFMPEG_INPUTS, PlaybackSubtitle, playback_subtitle_order

_ASSETS = files("mdc_player")
_CONTROLS = _ASSETS.joinpath("controls.js").read_text(encoding="utf8")
_CSS = _ASSETS.joinpath("controls.css").read_text(encoding="utf8")
_SUBTITLE_EXTENSIONS = {".srt", ".vtt", *FFMPEG_INPUTS}
_MIN_SCALE, _MAX_SCALE = 50, 200


def _resolve(root: Path, source: str | Path, suffixes=DEMUXERS) -> Path:
    try:
        path = (root / source).resolve(strict=True)
        if path.is_relative_to(root) and path.suffix.lower() in suffixes and path.is_file():
            return path
    except (OSError, RuntimeError, ValueError):
        pass
    raise ValueError("Expected a supported local file inside the media directory")


def _subtitle_track(root, media, track):
    if not isinstance(track, PlaybackSubtitle):
        raise ValueError("Expected a PlaybackSubtitle")
    path = _resolve(root, track.path, _SUBTITLE_EXTENSIONS)
    suffix = path.suffix.lower()
    stream = track.stream
    if suffix in {".ass", ".ssa"} and stream is None:
        stream = 0
    if stream is not None and (type(stream) is not int or not 0 <= stream <= 2**31 - 1):
        raise ValueError("Invalid subtitle stream index")
    track = replace(track, path=path, stream=stream)
    if track.embedded:
        if path != media:
            raise ValueError("An embedded subtitle must belong to the selected video")
    elif suffix not in {".srt", ".vtt", ".ass", ".ssa"} or (stream is not None and suffix in {".srt", ".vtt"}):
        raise ValueError("Expected a supported subtitle sidecar")
    if track.format == "pgs" and track.embedded and track.absolute_stream and suffix == ".mkv":
        return track
    if track.format != "text":
        raise ValueError("Unsupported playback subtitle format")
    return track


async def _call(callback, *args):
    result = callback(*args)
    if isawaitable(result):
        await result


class _PlaybackDialog(ui.dialog):
    def _handle_delete(self):
        self.streams.stop()
        self.subtitles.close()
        app.remove_route(self.media_url)
        if self.subtitles.tracks:
            app.remove_route(self.subtitle_route)
        super()._handle_delete()


class MDCPlayer:
    """Create once per NiceGUI page. Relative paths use the configured media root."""

    def __init__(self, root: str | Path = ".", *, ffmpeg="ffmpeg", ffprobe="ffprobe", translate=None,
                 subtitle_font_scale=100, on_subtitle_font_scale=None, on_fullscreen=None):
        self._tools = str(ffmpeg), str(ffprobe)
        self._generation = 0
        self._root = Path(root).resolve(strict=True)
        self._owner = app.storage.browser["id"]
        self._dialog: _PlaybackDialog | None = None
        self._client = ui.context.client
        self._client.on_disconnect(self.close)
        self._labels = {key: (translate(key) or value) if translate else value for key, value in LABELS.items()}
        self._subtitle_scale = (subtitle_font_scale if type(subtitle_font_scale) is int
                                and _MIN_SCALE <= subtitle_font_scale <= _MAX_SCALE else 100)
        self._save_scale = on_subtitle_font_scale
        self._fullscreen = on_fullscreen
        self._fullscreen_lock = asyncio.Lock()
        self._fullscreen_dialog = None
        self._cleanup = None
        ui.add_css(_CSS)

    async def _set_fullscreen(self, dialog, enabled):
        async with self._fullscreen_lock:
            if enabled and self._dialog is dialog and not dialog.is_deleted:
                if self._fullscreen_dialog is not dialog:
                    self._fullscreen_dialog = dialog
                    await _call(self._fullscreen, True)
            elif not enabled and self._fullscreen_dialog is dialog:
                self._fullscreen_dialog = None
                await _call(self._fullscreen, False)

    async def _dispose(self, dialog):
        try:
            await self._set_fullscreen(dialog, False)
        finally:
            await dialog.streams.wait()

    def _close(self):
        self._generation += 1
        dialog, self._dialog = self._dialog, None
        if dialog is not None:
            if not dialog.is_deleted:
                if hasattr(dialog, "player_id") and self._client.has_socket_connection:
                    self._client.run_javascript(
                        f'document.getElementById("c{dialog.player_id}")?.dispatchEvent(new Event("mdcplayerclose"));'
                    )
                dialog.delete()
            self._cleanup = asyncio.create_task(self._dispose(dialog))
        return self._cleanup

    async def _wait_cleanup(self, cleanup):
        if cleanup is not None:
            try:
                await asyncio.shield(cleanup)
            finally:
                if cleanup.done() and self._cleanup is cleanup:
                    self._cleanup = None

    async def close(self) -> None:
        await self._wait_cleanup(self._close())

    async def open(self, source: str | Path, *, title: str = "", subtitles: Iterable[PlaybackSubtitle] = (),
                   previous=None, following=None) -> None:
        """Play an authorized local file with optional tracks and episode callbacks."""
        path = _resolve(self._root, source)
        tracks = tuple(_subtitle_track(self._root, path, track) for track in subtitles)
        cleanup = self._close()
        generation = self._generation
        await self._wait_cleanup(cleanup)
        if generation != self._generation:
            return
        dialog = self._dialog = _PlaybackDialog().props("maximized")
        dialog.media_url = MEDIA_PREFIX + uuid4().hex
        dialog.subtitle_route = dialog.media_url + "/pgs/{token}"
        dialog.streams = PlayerStreams(path, *self._tools)

        def resolves_to(file, suffixes):
            try:
                return _resolve(self._root, file, suffixes) == file
            except ValueError:
                return False

        def allowed(request):
            return (request.session.get("id") == self._owner and not dialog.is_deleted
                    and resolves_to(path, DEMUXERS))

        dialog.subtitles = PlayerSubtitles(tracks, dialog.streams, dialog.media_url + "/pgs/",
                                           lambda track: resolves_to(track.path, _SUBTITLE_EXTENSIONS))

        async def serve(request: Request) -> Response:
            if not allowed(request):
                return Response(status_code=404)
            if "probe" in request.query_params:
                return await dialog.streams.probe()
            if "audio" in request.query_params:
                if request.method != "GET":
                    return Response(status_code=405)
                return await dialog.streams.open(request)
            if request.query_params:
                return Response(status_code=400)
            return FileResponse(path, headers={"Cache-Control": "private, no-store"})

        async def serve_subtitle(request: Request) -> Response:
            if not allowed(request):
                return Response(status_code=404)
            return dialog.subtitles.response(request.path_params["token"], request.query_params)

        async def dismiss():
            if self._dialog is dialog:
                await self.close()

        def dispatch(event, detail):
            self._client.run_javascript(
                f'document.getElementById("c{root.id}")?.dispatchEvent('
                f'new CustomEvent({json.dumps(event)}, {{detail: {json.dumps(detail)}}}));'
            )

        async def select_subtitle(event):
            await dialog.subtitles.select(event.args, lambda detail: dispatch("mdcsubtitleresult", detail))

        async def save_scale(event):
            scale = event.args
            if self._dialog is dialog and type(scale) is int and _MIN_SCALE <= scale <= _MAX_SCALE:
                self._subtitle_scale = scale
                if self._save_scale is not None:
                    await _call(self._save_scale, scale)

        async def fullscreen(event):
            if type(event.args) is bool:
                await self._set_fullscreen(dialog, event.args)

        def bind_episode(event, callback):
            async def navigate():
                if self._dialog is dialog:
                    cleanup = self._close()
                    generation = self._generation
                    await self._wait_cleanup(cleanup)
                    if generation == self._generation:
                        await _call(callback)

            if callback is not None:
                root.on(event, navigate)

        try:
            app.add_route(dialog.media_url, serve, methods=["GET", "HEAD"])
            if tracks:
                app.add_route(dialog.subtitle_route, serve_subtitle, methods=["GET"])
            dialog.on("hide", dismiss)
            with dialog, ui.card().classes(
                "mdc-video-player relative w-full h-full p-0 gap-0 overflow-hidden bg-black rounded-none"
            ) as root:
                with ui.element("div").classes("mdc-video-viewport"):
                    ui.element("video").props("playsinline").classes("w-full h-full")
                with ui.row().classes(
                    "mdc-video-titlebar absolute top-0 left-0 right-0 z-10 items-center flex-nowrap gap-3 px-3 py-2"
                ):
                    ui.button(self._labels["close"], on_click=dismiss).props("flat color=white")
                    ui.label(title).classes("flex-1 min-w-0 truncate text-left text-base font-semibold")
            dialog.player_id = root.id
            bind_episode("mdcprevious", previous)
            bind_episode("mdcnext", following)
            if self._fullscreen is not None:
                root.on("mdcfullscreen", fullscreen, js_handler="event => emit(event.detail)")
            if tracks:
                root.on("mdcsubtitlechange", select_subtitle, js_handler="event => emit(event.detail)")
                root.on("mdcsubtitlefontscale", save_scale, js_handler="event => emit(event.detail)")
            direct = path.suffix.lower() in (".mp4", ".webm", ".m4v")
            labels = dict(self._labels, deferPlayback=not direct, nativeWindow=self._fullscreen is not None,
                          previous=previous is not None, following=following is not None,
                          subtitleScale=self._subtitle_scale, subtitleScaleMin=_MIN_SCALE, subtitleScaleMax=_MAX_SCALE,
                          subtitleOrder=playback_subtitle_order(tracks),
                          pgsTracks=[index for index, track in enumerate(tracks) if track.format == "pgs"])
            arguments = json.dumps([f"c{root.id}", dialog.media_url, direct, labels, [track.label for track in tracks]])
            dialog.open()
            ui.run_javascript(f"({_CONTROLS})(...{arguments})")
        except Exception:
            await self.close()
            raise
