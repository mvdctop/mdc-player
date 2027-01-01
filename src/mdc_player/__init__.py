from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("mdc-player")
except PackageNotFoundError:
    __version__ = "0.3.0"

from .server import MediaHandle, MediaServer
from .streams import PlayerAwareGZipMiddleware, set_remux_limit
from .subtitles import PlaybackSubtitle
from .tools import find_ffmpeg_tools

__all__ = [
    "MediaHandle", "MediaServer", "PlayerAwareGZipMiddleware", "set_remux_limit",
    "PlaybackSubtitle", "find_ffmpeg_tools",
]
