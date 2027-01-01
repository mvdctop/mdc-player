from dataclasses import dataclass, replace
from pathlib import Path
from urllib.parse import urlsplit

from .availability import TEMP, initial_state, media_suffix
from .local_media import _resolve_file, _verify
from .media_routes import SUBTITLE_EXTENSIONS
from .probe import DEMUXERS
from .subtitles import PlaybackSubtitle
from .tools import checked_stat, find_ffmpeg_tools, find_tool, identity, open_verified

_MEDIA_TYPES = set(DEMUXERS) | {ext + tmp for ext in DEMUXERS for tmp in TEMP}


@dataclass(frozen=True, eq=False)
class ResolvedMedia:
    """Validated source chain, before registration and stream setup."""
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
    return ResolvedMedia(original, target, suffix, False, tuple(pointers)), identities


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


def _optional_tools():
    try:
        return find_ffmpeg_tools()
    except RuntimeError:
        return find_tool("ffmpeg") or "ffmpeg", find_tool("ffprobe") or "ffprobe"
