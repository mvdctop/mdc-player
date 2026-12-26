import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from threading import Event, Thread
from time import monotonic

from .probe import playback_tool

FFMPEG_INPUTS = {'.ass': 'ass', '.ssa': 'ass', '.mkv': 'matroska', '.mp4': 'mov', '.m4v': 'mov'}
EMBEDDED_SUBTITLE_CONTAINERS = {'.mkv', '.mp4', '.m4v'}
PLAYBACK_SUBTITLE_EXTENSIONS = {'.srt', '.vtt'}
MAX_VTT_BYTES = 2 * 1024 * 1024
SRT_TIMING = re.compile(r'^(\d+:\d{2}:\d{2})[,.](\d{3})\s*-->\s*(\d+:\d{2}:\d{2})[,.](\d{3})(?:[ \t]+.*)?$')


@dataclass(frozen=True)
class PlaybackSubtitle:
    path: str | Path
    label: str
    stream: int | None = None
    absolute_stream: bool = False
    format: str = 'text'
    default: bool = False

    @property
    def embedded(self) -> bool:
        return self.stream is not None and Path(self.path).suffix.lower() in EMBEDDED_SUBTITLE_CONTAINERS


class FFmpegUnavailable(OSError):
    """No usable FFmpeg executable is available."""


def playback_subtitle_order(tracks: tuple[PlaybackSubtitle, ...]) -> list[int]:
    """Try external, default embedded, then other embedded tracks while preserving menu order."""
    return sorted(range(len(tracks)), key=lambda i: (tracks[i].embedded, not tracks[i].default))


def _extract_subtitle(track: PlaybackSubtitle, cancel: Event | None, *, codec: str, muxer: str,
                      timeout: int, limit: int = 0, output_options: tuple[str, ...] = (), consume=None, ffmpeg="ffmpeg"):
    if cancel is not None and cancel.is_set():
        raise ValueError('Subtitle conversion cancelled')
    executable = playback_tool(ffmpeg)
    if not executable:
        raise FFmpegUnavailable()
    # Restrict input to local files in the specified format and process only the selected subtitle track.
    stream = f'0:{track.stream}' if track.absolute_stream else f'0:s:{track.stream}'
    command = [executable, '-nostdin', '-v', 'error', '-hwaccel', 'none',
               '-discard:v', 'all', '-discard:a', 'all',
               '-protocol_whitelist', 'file', '-f', FFMPEG_INPUTS[track.path.suffix.lower()],
               '-i', str(track.path.absolute()), *output_options, '-map', stream,
               '-vn', '-an', '-dn', '-c:s', codec, '-f', muxer, 'pipe:1']
    try:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except (FileNotFoundError, PermissionError) as exc:
        raise FFmpegUnavailable() from exc
    with process:
        # Interrupt pipe reads when switching tracks or closing the player so a new track can load promptly.
        finished = Event()

        def stop_process():
            if process.poll() is None:
                try:
                    process.kill()
                except ProcessLookupError:
                    pass

        def stop_on_cancel():
            # Signal normal completion separately to leave the caller's cancellation flag untouched.
            deadline = monotonic() + timeout
            while not finished.wait(0.1):
                if (cancel is not None and cancel.is_set()) or monotonic() >= deadline:
                    stop_process()
                    return

        watcher = Thread(target=stop_on_cancel, daemon=True)
        watcher.start()
        try:
            data = consume(process.stdout) if consume is not None else process.stdout.read(limit + 1)
            if (consume is None and len(data) > limit) or process.wait() != 0 or (cancel is not None and cancel.is_set()):
                raise ValueError('Subtitle conversion failed')
            return data
        finally:
            finished.set()
            watcher.join()
            stop_process()


def load_playback_pgs(track: PlaybackSubtitle, *, cancel: Event | None = None, on_frame=None, ffmpeg="ffmpeg"):
    from .pgs import decode_sup_stream

    if track.format != 'pgs' or not track.absolute_stream or not track.embedded or track.path.suffix.lower() != '.mkv':
        raise ValueError('Unsupported PGS track')
    # Use the container start as time zero and disable any additional shift by the SUP muxer.
    return _extract_subtitle(
        track, cancel, codec='copy', muxer='sup', timeout=300,
        output_options=('-copyts', '-start_at_zero', '-avoid_negative_ts', 'disabled', '-flush_packets', '1'),
        consume=lambda stream: decode_sup_stream(stream, cancel=cancel, on_frame=on_frame), ffmpeg=ffmpeg,
    )


def _decode(raw: bytes) -> str:
    if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
        return raw.decode('utf-16')
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        return raw.decode('gb18030')


def _srt_to_vtt(text: str) -> str:
    cues = []
    for block in re.split(r'\n[ \t]*\n', text.strip()):
        lines = block.split('\n')
        if lines[0].strip().isdecimal():
            lines = lines[1:]
        timing = SRT_TIMING.fullmatch(lines[0].strip()) if len(lines) > 1 else None
        if timing:
            start, start_ms, end, end_ms = timing.groups()
            cues.append('\n'.join([f'{start.zfill(8)}.{start_ms} --> {end.zfill(8)}.{end_ms}', *lines[1:]]))
    if not cues:
        raise ValueError('Subtitle has no valid cues')
    return 'WEBVTT\n\n' + '\n\n'.join(cues) + '\n'


def load_playback_subtitle(track: PlaybackSubtitle, *, cancel: Event | None = None, ffmpeg="ffmpeg") -> str:
    """Load the server-selected subtitle as WebVTT while keeping the original video intact."""
    if cancel is not None and cancel.is_set():
        raise ValueError('Subtitle conversion cancelled')
    if track.format != 'text':
        raise ValueError('Unsupported text subtitle format')
    suffix = track.path.suffix.lower()
    if track.stream is not None and suffix in FFMPEG_INPUTS:
        raw = _extract_subtitle(track, cancel, codec='webvtt', muxer='webvtt', limit=MAX_VTT_BYTES, timeout=60, ffmpeg=ffmpeg)
    elif suffix in PLAYBACK_SUBTITLE_EXTENSIONS:
        with track.path.open('rb') as file:
            raw = file.read(MAX_VTT_BYTES + 1)
    else:
        raise ValueError('Unsupported playback subtitle format')
    if len(raw) > MAX_VTT_BYTES:
        raise ValueError('Subtitle exceeds playback size limit')
    text = _decode(raw).replace('\r\n', '\n').replace('\r', '\n')
    if suffix == '.srt':
        text = _srt_to_vtt(text)
    if (not re.match(r'^WEBVTT(?:[ \t][^\n]*)?\n', text)
            or '-->' not in text or len(text.encode('utf-8')) > MAX_VTT_BYTES):
        raise ValueError('Invalid or oversized WebVTT subtitle')
    return text
