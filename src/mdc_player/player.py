import asyncio
import json
import ntpath
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from importlib.resources import files
from inspect import isawaitable
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit
from uuid import uuid4

from nicegui import app, ui

from . import __version__
from .availability import TEMP, Availability, initial_state, media_suffix
from .labels import get_labels
from .media_routes import SUBTITLE_EXTENSIONS, MediaRoutes
from .probe import DEMUXERS
from .streams import PlayerStreams
from .subtitles import PlaybackSubtitle, playback_subtitle_order
from .tools import checked_stat, find_ffmpeg_tools, find_tool, identity, open_verified

_ASSETS = files("mdc_player")
_CONTROLS = _ASSETS.joinpath("controls.js").read_text(encoding="utf8")
_CSS = _ASSETS.joinpath("controls.css").read_text(encoding="utf8")
_MEDIA_TYPES = set(DEMUXERS) | {ext + tmp for ext in DEMUXERS for tmp in TEMP}
_MIN_SCALE, _MAX_SCALE = 50, 200


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _resolve(root: Path, source: str | Path, suffixes=DEMUXERS) -> Path:
    return _resolve_from_roots((root,), source, suffixes)


@dataclass(frozen=True)
class _PlaybackSource:
    input: str | Path
    local: Path | None
    suffix: str
    direct: bool
    pointers: tuple[Path, ...] = ()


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


def _normalise_roots(root: Path | Sequence[str | Path]) -> tuple[Path, ...]:
    values = (root,) if isinstance(root, (str, Path)) else tuple(root)
    if not values:
        raise ValueError("At least one media root is required")
    resolved = []
    for value in values:
        path = Path(value).resolve(strict=True)
        if not path.is_dir():
            raise ValueError("Each media root must be a directory")
        if path not in resolved:
            resolved.append(path)
    return tuple(resolved)


def _check_windows_anchor(source: PureWindowsPath, roots: Sequence[PureWindowsPath]) -> None:
    """Check drive or UNC share without accessing the filesystem."""
    if not source.drive:
        return
    if not source.is_absolute() or not any(source.drive.casefold() == root.drive.casefold() for root in roots):
        raise ValueError("Media drive or network share is not authorized")


def _resolve_from_roots(roots: tuple[Path, ...], source: str | Path, suffixes) -> Path:
    source_path = Path(source)
    if isinstance(source_path, PureWindowsPath):
        # Check before joining: a drive-relative path can discard the root.
        _check_windows_anchor(source_path, roots)
    if source_path.is_absolute():
        candidates = (source_path,)
    else:
        candidates = tuple(root / source_path for root in roots)
    for candidate in candidates:
        if isinstance(candidate, PureWindowsPath) and candidate.drive.startswith("\\\\"):
            # Do not even probe a sibling directory on an authorized share.
            logical = PureWindowsPath(ntpath.normpath(candidate))
            if not any(logical.is_relative_to(root) for root in roots):
                continue
        try:
            path = candidate.resolve(strict=True)
        except (OSError, RuntimeError, ValueError):
            continue
        for root in roots:
            if _is_within(path, root) and (suffixes is None or path.suffix.lower() in suffixes
                                             or "".join(path.suffixes[-2:]).lower() in suffixes) and path.is_file():
                return path
    raise ValueError("Expected a supported local file inside the media directories")


def _resolve_file(roots, source, suffixes):
    if roots:
        return _resolve_from_roots(roots, source, suffixes)
    try:
        path = Path(source).resolve(strict=True)
        if path.is_file() and (path.suffix.lower() in suffixes or "".join(path.suffixes[-2:]).lower() in suffixes):
            return path
    except (OSError, RuntimeError, ValueError) as error:
        raise ValueError("Unable to resolve local file") from error
    raise ValueError("Expected a supported local file")


def _resolve_source(root, source):
    return _resolve_media(_normalise_roots(root), source)


def _resolve_media(roots, source, identities=None):
    pointers = []
    while isinstance(source, Path) or "://" not in source:
        if pointers and not roots:
            raise ValueError("Local .strm targets require explicit media roots")
        path = _resolve_file(roots, source, _MEDIA_TYPES | {".strm"})
        suffix = media_suffix(path)
        if suffix != ".strm":
            # Let the browser try any supported local container before remuxing.
            return _PlaybackSource(path, path, suffix, True, tuple(pointers))
        if path in pointers or len(pointers) >= 8:
            raise ValueError("Cyclic or excessively nested .strm file")
        pointers.append(path)
        try:
            stream, info = open_verified(path)
            with stream:
                data = stream.read(65537)
            if identities is not None:
                identities[path] = identity(info), info.st_size
            if len(data) > 65536:
                raise ValueError(".strm exceeds 64 KiB")
            lines = data.decode("utf-8-sig").splitlines()
        except (OSError, UnicodeError) as error:
            raise ValueError("Unable to read the .strm file") from error
        source = next((line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")), "")
        if not source:
            raise ValueError("Empty .strm file")
    target = _remote_url(source)
    suffix = _source_suffix(target)
    direct = target.lower().startswith(("http://", "https://")) and suffix in _REMOTE_DIRECT_SUFFIXES
    return _PlaybackSource(target, pointers[-1] if pointers else None, suffix, direct, tuple(pointers))


def _prepare(roots, source, subtitles):
    identities = {}
    media = _resolve_media(roots, source, identities)
    initial = initial_state(media.input)
    if isinstance(media.input, Path):
        if initial is None:
            raise ValueError("Media file changed while opening")
        identities[media.input] = initial[0][:2]
    tracks = tuple(_prepare_track(roots, media, track) for track in subtitles)
    for track in tracks:
        if track.path not in identities:
            info = checked_stat(track.path)
            identities[track.path] = identity(info), info.st_size
    return media, tracks, initial, identities


def _subtitle_track(root: Path | Sequence[str | Path], media, track):
    return _prepare_track(_normalise_roots(root), media, track)


def _prepare_track(roots, media, track):
    if not isinstance(track, PlaybackSubtitle):
        raise TypeError("Expected a PlaybackSubtitle")
    path = _resolve_file(roots, track.path, SUBTITLE_EXTENSIONS)
    suffix = path.suffix.lower()
    stream = track.stream
    if suffix in {".ass", ".ssa"} and stream is None:
        stream = 0
    if stream is not None and (type(stream) is not int or not 0 <= stream <= 2**31 - 1):
        raise ValueError("Invalid subtitle stream index")
    track = replace(track, path=path, stream=stream)
    if track.embedded:
        media_local = getattr(media, "local", media)
        if media_local is None or path != media_local:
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
    """Create once per NiceGUI page. Trust explicit files by default; set roots for untrusted paths."""

    def __init__(self, *, roots: Sequence[str | Path] | None = None,
                 ffmpeg=None, ffprobe=None, translate=None, language="en",
                 subtitle_font_scale=100, on_subtitle_font_scale=None, on_fullscreen=None, allow_remote=None):
        self._roots_revision = 0
        self._allow_remote = allow_remote
        self._roots = () if roots is None else _normalise_roots(roots)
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
        self._subtitle_scale = (subtitle_font_scale if type(subtitle_font_scale) is int
                                and _MIN_SCALE <= subtitle_font_scale <= _MAX_SCALE else 100)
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

    @property
    def roots(self) -> tuple[Path, ...]:
        """Return configured directories, or () for trusted single-file access."""
        return self._roots

    @roots.setter
    def roots(self, values: Path | Sequence[str | Path]) -> None:
        """Replace media roots after validating and normalizing them."""
        self._apply_roots(_normalise_roots(values))

    async def set_roots(self, values):
        """Validate network directories off the event loop."""
        self._roots_revision += 1
        revision = self._roots_revision
        roots = await asyncio.to_thread(_normalise_roots, values)
        if revision == self._roots_revision:
            self._apply_roots(roots)

    def _apply_roots(self, roots):
        self._roots_revision = getattr(self, "_roots_revision", 0) + 1
        self._roots = roots
        if not (dialog := getattr(self, "_dialog", None)) or dialog.is_deleted or dialog.routes is None:
            return
        if not all(self._contains(path) for path in dialog.routes.files):
            self._close()
            return
        removed = dialog.routes.subtitles.revoke()
        if removed:
            dialog.dispatch("mdcsubtitlerevoke", removed)

    def _contains(self, path):
        return any(_is_within(path, root) for root in self.roots)

    def find_matching_root(self, path: str | Path) -> Path | None:
        try:
            return self.to_relative_media_path(path)[0]
        except ValueError:
            return None

    def is_path_allowed(self, path: str | Path) -> bool:
        return self.find_matching_root(path) is not None

    def to_relative_media_path(self, path: str | Path) -> tuple[Path, Path]:
        resolved = _resolve_from_roots(self.roots, path, None)
        root = next(root for root in self.roots if _is_within(resolved, root))
        return root, resolved.relative_to(root)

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
        await self._wait_cleanup(self._close())

    async def open(self, source: str | Path, *, title: str = "", subtitles: Iterable[PlaybackSubtitle] = (),
                   previous=None, following=None) -> None:
        """Play an authorized local file, remote URL, RTSP stream, or .strm target."""
        await self._open(source, title=title, subtitles=subtitles, previous=previous, following=following,
                         remote_policy=self._allow_remote)

    async def _open(self, source, *, title="", subtitles=(), previous=None, following=None, remote_policy=None):
        self._generation += 1
        attempt, roots = self._generation, self.roots
        media, tracks, initial, identities = await asyncio.to_thread(_prepare, roots, source, tuple(subtitles))
        if attempt != self._generation or roots is not self.roots:
            return
        if isinstance(media.input, str):
            allowed_url = remote_policy(media.input) if remote_policy is not None else False
            if isawaitable(allowed_url):
                allowed_url = await allowed_url
            if allowed_url is not True:
                raise ValueError("Remote media denied")
        if attempt != self._generation or roots is not self.roots:
            return
        cleanup = self._close()
        generation = self._generation
        await self._wait_cleanup(cleanup)
        if generation != self._generation or roots is not self.roots:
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
            streams = PlayerStreams(media.input, *self._tools)
            monitor = Availability.acquire(media.input, initial) if initial else None
            streams.monitor = monitor
            streams.identities = identities
            granted = frozenset(identities)

            def contains(path):
                if self.roots:
                    return self._contains(path)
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
                          version=__version__, remoteDirect=direct and isinstance(media.input, str),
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
    this opts in for this call only. Media roots restrict files, not URLs.
    """
    storage = app.storage.client
    previous = storage.get("mdc_player.quick_player")
    generation = previous._generation if previous else None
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
            player = MDCPlayer(ffmpeg=tools[0], ffprobe=tools[1])
        storage["mdc_player.quick_player"] = player
    if (ticket != storage["mdc_player.pending"]
            or (previous is not None and generation != previous._generation)):
        return player
    await player._open(video, remote_policy=lambda url: allow_remote is True and url == video)
    return player
