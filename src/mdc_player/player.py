import asyncio
import json
import os
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from importlib.resources import files
from inspect import isawaitable
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit
from uuid import uuid4
from weakref import WeakKeyDictionary

from nicegui import app, ui

from . import __version__
from .availability import TEMP, Availability, initial_state, media_suffix
from .labels import get_labels
from .media_routes import SUBTITLE_EXTENSIONS, MediaRoutes
from .probe import DEMUXERS, probe_playback_track_counts
from .streams import PlayerStreams
from .subtitles import PlaybackSubtitle, embedded_tracks, playback_subtitle_order
from .tools import checked_stat, expected_files, find_ffmpeg_tools, find_tool, identity, open_verified, same_file

_ASSETS = files("mdc_player")
_CONTROLS = _ASSETS.joinpath("controls.js").read_text(encoding="utf8")
_CSS = _ASSETS.joinpath("controls.css").read_text(encoding="utf8")
_MEDIA_TYPES = set(DEMUXERS) | {ext + tmp for ext in DEMUXERS for tmp in TEMP}
_MIN_SCALE, _MAX_SCALE = 50, 200


@dataclass(frozen=True, eq=False)
class ResolvedMedia:
    """Read-only playback handle issued by one player."""
    source: str | Path
    target: str | Path
    suffix: str
    direct: bool
    pointers: tuple[Path, ...]

    @property
    def is_remote(self) -> bool:
        return isinstance(self.target, str)

    @property
    def is_strm(self) -> bool:
        return bool(self.pointers)


_REMOTE_SCHEMES = {"http", "https", "rtsp"}
_REMOTE_DIRECT_SUFFIXES = {".mp4", ".m4v", ".webm"}


def _remote_url(value: str) -> str:
    parsed = urlsplit(value)
    if (parsed.scheme.lower() not in _REMOTE_SCHEMES or not parsed.hostname or value != value.strip() or "\\" in value
            or any(ord(c) < 32 for c in value)):
        raise ValueError("Expected an http(s) or RTSP media URL")
    if parsed.port == 0 or any(c.isspace() for c in parsed.netloc):
        raise ValueError("Invalid media authority")
    if parsed.scheme.lower() != "rtsp" and parsed.username is not None:
        raise ValueError("HTTP media URLs must not contain user credentials")
    return value


def _source_suffix(value: str) -> str:
    return Path(urlsplit(value).path if "://" in value else value).suffix.lower()


def _allowed(policy, path):
    try:
        return policy is not None and policy(path) is True
    except Exception:
        return False


def _resolve_file(policy, source, suffixes):
    path = Path(source)
    if isinstance(path, PureWindowsPath):
        if (path.anchor and not path.is_absolute()) or path.drive.startswith(("\\\\.\\", "\\\\?\\")):
            raise ValueError("Invalid Windows path")
        if ":" in str(path)[len(path.drive):]:
            raise ValueError("Invalid Windows stream")
    logical = Path(os.path.normpath(path.absolute()))
    if not _allowed(policy, logical):
        raise ValueError("Local media denied")
    try:
        path = logical.resolve(strict=True)
        supported = path.suffix.lower() in suffixes or "".join(path.suffixes[-2:]).lower() in suffixes
        if supported and _allowed(policy, path) and path.is_file():
            return path
    except (OSError, RuntimeError, ValueError) as error:
        raise ValueError("Unable to resolve local file") from error
    raise ValueError("Expected an authorized media file")


def _resolve_media(policy, source):
    original = source
    identities = {}
    pointers = []
    while isinstance(source, Path) or "://" not in source:
        path = _resolve_file(policy, source, _MEDIA_TYPES | {".strm"})
        suffix = media_suffix(path)
        if suffix != ".strm":
            initial = initial_state(path)
            if initial is None:
                raise ValueError("Media file changed while opening")
            identities[path] = initial[0][:2]
            return ResolvedMedia(original, path, suffix, True, tuple(pointers)), identities
        if path in pointers or len(pointers) >= 8:
            raise ValueError("Cyclic or excessively nested .strm file")
        pointers.append(path)
        try:
            stream, info = open_verified(path)
            with stream:
                data = stream.read(65537)
            identities[path] = identity(info), info.st_size
            if len(data) > 65536:
                raise ValueError(".strm exceeds 64 KiB")
            lines = data.decode("utf-8-sig").splitlines()
        except (OSError, UnicodeError) as error:
            raise ValueError("Unable to read the .strm file") from error
        source = next((line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")), "")
        if not source:
            raise ValueError("Empty .strm file")
        if "://" not in source:
            target_path = Path(source)
            if target_path.anchor and not target_path.is_absolute():
                raise ValueError("Ambiguous pointer target")
            source = path.parent / target_path
    target = _remote_url(source)
    suffix = _source_suffix(target)
    direct = target.lower().startswith(("http://", "https://")) and suffix in _REMOTE_DIRECT_SUFFIXES
    return ResolvedMedia(original, target, suffix, direct, tuple(pointers)), identities


def _verify(policy, identities):
    for path, expected in identities.items():
        if not _allowed(policy, path) or not same_file(checked_stat(path), expected):
            raise ValueError("Media authorization or identity changed")


def _prepare(policy, media, snapshot, subtitles):
    _verify(policy, snapshot)
    identities = snapshot.copy()
    initial = initial_state(media.target)
    if not media.is_remote and (not initial or initial[0][0] != identities[media.target][0]):
        raise ValueError("Media file changed while opening")
    tracks = tuple(_prepare_track(policy, media.target, track) for track in subtitles)
    for track in tracks:
        if track.path not in identities:
            info = checked_stat(track.path)
            identities[track.path] = identity(info), info.st_size
    return tracks, initial, identities


def _prepare_track(policy, media, track):
    if not isinstance(track, PlaybackSubtitle):
        raise TypeError("Expected a PlaybackSubtitle")
    path = _resolve_file(policy, track.path, SUBTITLE_EXTENSIONS)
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
    routes: MediaRoutes | None = None

    def _handle_delete(self):
        try:
            if self.routes is not None:
                self.routes.close()
        finally:
            super()._handle_delete()


def _optional_tools():
    try:
        return find_ffmpeg_tools()
    except RuntimeError:
        return find_tool("ffmpeg") or "ffmpeg", find_tool("ffprobe") or "ffprobe"


class MDCPlayer:
    """Create once per NiceGUI page. Both local and remote access require explicit authorization."""

    def __init__(self, *, allow_local: Callable[[Path], bool] | None = None,
                 ffmpeg=None, ffprobe=None, translate=None, language="en",
                 subtitle_font_scale=100, on_subtitle_font_scale=None, on_fullscreen=None, allow_remote=None):
        self._allow_local = allow_local
        self._resolved = WeakKeyDictionary()
        self._policy_revision = 0
        self._allow_remote = allow_remote
        if ffmpeg is None or ffprobe is None:
            detected_ffmpeg, detected_ffprobe = _optional_tools()
            ffmpeg = detected_ffmpeg if ffmpeg is None else ffmpeg
            ffprobe = detected_ffprobe if ffprobe is None else ffprobe
        self._tools = str(ffmpeg), str(ffprobe)
        self._generation = 0
        self._owner = app.storage.browser["id"]
        self._dialog: _PlaybackDialog | None = None
        self._client = ui.context.client
        self._client.on_disconnect(self.close)
        self._translate = translate
        self.set_language(language)
        self.set_subtitle_scale(subtitle_font_scale)
        self._save_scale = on_subtitle_font_scale
        self._fullscreen = on_fullscreen
        self._fullscreen_lock = asyncio.Lock()
        self._fullscreen_dialog = None
        self._cleanup = None
        ui.add_css(_CSS)

    def set_language(self, language: str) -> None:
        """Choose the interface language for subsequent opens, preserving label overrides."""
        self._labels = {key: (self._translate(key) or value) if self._translate else value
                        for key, value in get_labels(language).items()}

    def set_subtitle_scale(self, scale: int) -> None:
        """Set the initial subtitle percentage for subsequent opens."""
        self._subtitle_scale = scale if type(scale) is int and _MIN_SCALE <= scale <= _MAX_SCALE else 100

    def refresh_permissions(self) -> None:
        """Recheck active local files after the host changes its policy."""
        self._generation += 1
        self._policy_revision += 1
        self._resolved.clear()
        if not (dialog := getattr(self, "_dialog", None)) or dialog.is_deleted or dialog.routes is None:
            return
        if not all(self._contains(path) for path in dialog.routes.files):
            self._close()
            return
        removed = dialog.routes.subtitles.revoke()
        if removed:
            dialog.dispatch("mdcsubtitlerevoke", removed)

    def _contains(self, path):
        return _allowed(self._allow_local, path)

    async def resolve_media(self, source: str | Path) -> ResolvedMedia:
        """Authorize each pointer and the final resource without starting playback."""
        return await self._resolve(source, self._allow_remote)

    async def _resolve(self, source, remote_policy):
        revision = self._policy_revision
        media, snapshot = await asyncio.to_thread(_resolve_media, self._allow_local, source)
        if media.is_remote:
            try:
                result = remote_policy(media.target) if remote_policy else False
                if isawaitable(result):
                    result = await result
            except Exception as error:
                raise ValueError("Remote media denied") from error
            if result is not True:
                raise ValueError("Remote media denied")
        if revision != self._policy_revision:
            raise ValueError("Media policy changed")
        self._resolved[media] = snapshot
        return media

    def _snapshot(self, media):
        if not isinstance(media, ResolvedMedia) or media not in self._resolved:
            raise ValueError("Expected media resolved by this player")
        return self._resolved[media]

    async def _probe_local(self, media: ResolvedMedia, operation, unavailable):
        snapshot = self._snapshot(media)
        if media.is_remote:
            return unavailable

        def probe():
            _verify(self._allow_local, snapshot)
            token = expected_files.set(snapshot)
            try:
                result = operation(media.target, ffprobe=self._tools[1])
                # A cache hit may not open a descriptor. Check again before publishing.
                _verify(self._allow_local, snapshot)
                return result
            finally:
                expected_files.reset(token)

        result = await asyncio.to_thread(probe)
        self._snapshot(media)  # close() or refresh_permissions() may have revoked the handle.
        return result

    async def track_counts(self, media: ResolvedMedia) -> tuple[int, int] | None:
        """Return audio and subtitle counts, or None for remote or unprobeable media."""
        return await self._probe_local(media, probe_playback_track_counts, None)

    async def embedded_subtitles(self, media: ResolvedMedia) -> tuple[PlaybackSubtitle, ...]:
        """Probe only a previously authorized local video."""
        return await self._probe_local(media, embedded_tracks, ())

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
            if dialog.routes is not None:
                await dialog.routes.streams.wait()

    def _close(self):
        self._generation += 1
        dialog, self._dialog = self._dialog, None
        if dialog is not None:
            if not dialog.is_deleted:
                if hasattr(dialog, "player_id") and self._client.has_socket_connection:
                    self._client.run_javascript(
                        f'document.getElementById("{dialog.player_id}")?.dispatchEvent(new Event("mdcplayerclose"));'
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
        self._policy_revision += 1
        self._resolved.clear()
        await self._wait_cleanup(self._close())

    async def open(self, source: str | Path | ResolvedMedia, *, title: str = "", subtitles: Iterable[PlaybackSubtitle] = (),
                   previous=None, following=None) -> None:
        """Play an authorized local file, remote URL, RTSP stream, or .strm target."""
        await self._open(source, self._allow_remote, title=title, subtitles=subtitles,
                         previous=previous, following=following)

    async def _open(self, source, remote_policy, *, title="", subtitles=(), previous=None, following=None):
        # Reserve the request before resolving, so a slower previous open cannot
        # change the generation while this request is waiting for filesystem I/O.
        self._generation += 1
        attempt = self._generation
        try:
            media = source if isinstance(source, ResolvedMedia) else await self._resolve(source, remote_policy)
            if attempt != self._generation:
                return
            tracks, initial, identities = await asyncio.to_thread(
                _prepare, self._allow_local, media, self._snapshot(media), tuple(subtitles))
        except (ValueError, OSError, RuntimeError):
            if attempt != self._generation:
                return
            raise
        if attempt != self._generation:
            return
        cleanup = self._close()
        generation = self._generation
        await self._wait_cleanup(cleanup)
        if generation != self._generation:
            return
        dialog = self._dialog = _PlaybackDialog().props("maximized transition-duration=0")

        async def dismiss():
            if self._dialog is dialog:
                await self.close()

        def dispatch(event, detail):
            self._client.run_javascript(
                f'document.getElementById("{root.html_id}")?.dispatchEvent('
                f'new CustomEvent({json.dumps(event)}, {{detail: {json.dumps(detail)}}}));'
            )

        dialog.dispatch = dispatch

        async def select_subtitle(event):
            await routes.subtitles.select(event.args, lambda detail: dispatch("mdcsubtitleresult", detail))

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
            streams = PlayerStreams(media.target, *self._tools)
            monitor = Availability.acquire(media.target, initial) if initial else None
            streams.monitor = monitor
            streams.identities = identities
            granted = frozenset(identities)

            def contains(path):
                if not self._contains(path):
                    return False
                # Availability follows a completed download only after verifying its identity.
                return path in granted or (monitor is not None and not monitor.invalid and path == monitor.path)

            routes = dialog.routes = MediaRoutes(streams, tracks, pointers=media.pointers, direct=media.direct,
                                                 owner=self._owner, contains=contains)
            routes.register(app.add_route, app.remove_route)
            dialog.on("hide", dismiss)
            with dialog, ui.card().classes(
                "mdc-video-player relative w-full h-full p-0 gap-0 overflow-hidden bg-black rounded-none"
            ) as root:
                with ui.element("div").classes("mdc-video-viewport"):
                    ui.element("video").props("playsinline").classes("w-full h-full")
                with ui.row().classes(
                    "mdc-video-titlebar absolute top-0 left-0 right-0 z-10 items-center flex-nowrap gap-3 px-3 py-2"
                ):
                    ui.button(icon="close", on_click=dismiss).props(
                        f'flat color=white aria-label="{self._labels["close"]}"'
                    ).tooltip(self._labels["close"])
                    ui.label(title).classes("flex-1 min-w-0 truncate text-left text-base font-semibold")
            dialog.player_id = root.html_id
            bind_episode("mdcprevious", previous)
            bind_episode("mdcnext", following)
            if self._fullscreen is not None:
                root.on("mdcfullscreen", fullscreen, js_handler="event => emit(event.detail)")
            if tracks:
                root.on("mdcsubtitlechange", select_subtitle, js_handler="event => emit(event.detail)")
                root.on("mdcsubtitlefontscale", save_scale, js_handler="event => emit(event.detail)")
            direct = media.direct and not (monitor and monitor.partial)

            labels = dict(self._labels, deferPlayback=not direct, localWatch=monitor is not None,
                          preferDirect=media.direct,
                          partial=bool(monitor and monitor.partial), variableDuration=media.suffix in {".ts", ".m2ts"}, nativeWindow=self._fullscreen is not None,
                          version=__version__, remoteDirect=direct and isinstance(media.target, str),
                          previous=previous is not None, following=following is not None,
                          subtitleScale=self._subtitle_scale, subtitleScaleMin=_MIN_SCALE, subtitleScaleMax=_MAX_SCALE,
                          subtitleOrder=playback_subtitle_order(tracks),
                          pgsTracks=[index for index, track in enumerate(tracks) if track.format == "pgs"])
            arguments = json.dumps([root.html_id, routes.media_url, direct, labels, [track.label for track in tracks]])
            dialog.open()
            ui.run_javascript(f"({_CONTROLS})(...{arguments})")
        except Exception:
            await self.close()
            raise


async def play(path: str | Path, *, allow_remote: bool = False) -> MDCPlayer:
    """Play a trusted file, Windows UNC path, HTTP(S) URL or RTSP stream.

    Relative paths use the working directory. Only pass sources authorized by
    the host application. Pass allow_remote=True only for a trusted URL;
    this opts in for this call only. Use MDCPlayer for local pointers.
    """
    storage = app.storage.client
    ticket = storage["mdc_player.pending"] = uuid4().hex
    if isinstance(path, str) and "://" in path:
        if allow_remote is not True:
            raise ValueError("Remote media denied")
        video = _remote_url(path)
    else:
        video = path

    player = storage.get("mdc_player.quick_player")
    if player is None:
        tools = await asyncio.to_thread(_optional_tools)
        player = storage.get("mdc_player.quick_player")
        if player is None:
            player = MDCPlayer(allow_local=lambda path: path.suffix.lower() != ".strm", ffmpeg=tools[0], ffprobe=tools[1])
        storage["mdc_player.quick_player"] = player
    if ticket == storage["mdc_player.pending"]:
        await player._open(video, lambda url: allow_remote is True and url == video)
    return player
