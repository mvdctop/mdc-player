from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("mdc-player")
except PackageNotFoundError:
    __version__ = "0.1.0a2"

from .player import MDCPlayer as MDCPlayer
from .player import play as play
from .streams import PlayerAwareGZipMiddleware as PlayerAwareGZipMiddleware
from .streams import set_remux_limit as set_remux_limit
from .subtitles import PlaybackSubtitle as PlaybackSubtitle
from .tools import find_ffmpeg_tools as find_ffmpeg_tools
