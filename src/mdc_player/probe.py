import hashlib
import json
import math
import os
import shutil
import subprocess
import time
from collections import OrderedDict
from fractions import Fraction
from itertools import pairwise
from pathlib import Path
from threading import Event, Lock

from .availability import media_suffix
from .tools import spawn_media

DEMUXERS = {
    '.mkv': 'matroska', '.webm': 'matroska', '.mp4': 'mov', '.m4v': 'mov',
    '.mov': 'mov', '.avi': 'avi', '.ts': 'mpegts', '.m2ts': 'mpegts',
}
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def _input(source, limit=None):
    """Build an FFmpeg input for a local path or a supported remote URL."""
    value = str(source)
    suffix = media_suffix(source)
    if "://" in value:
        # Accept media containers only. Playlist demuxers can open additional
        # URLs that were never authorized by the host.
        if value.lower().startswith("rtsp://"):
            args = ["-protocol_whitelist", "rtsp,tcp", "-rtsp_transport", "tcp", "-f", "rtsp"]
        else:
            protocols = "https,tcp,tls" if value.lower().startswith("https://") else "http,https,tcp,tls"
            args = ["-protocol_whitelist", protocols, "-format_whitelist",
                    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,avi,mpegts"]
        return [*args, '-i', value]
    demuxer = DEMUXERS.get(suffix)
    if limit is not None:
        if not demuxer or limit <= 0:
            raise ValueError("No readable media prefix")
        return ['-protocol_whitelist', 'file,subfile', '-f', demuxer, '-end', str(limit), '-i', 'subfile:' + value]
    return ['-protocol_whitelist', 'file', *(['-f', demuxer] if demuxer else []), '-i', value]


# Lock only cache operations so slow disks do not block probes for other videos.
_probe_cache = OrderedDict()
_cache_lock = Lock()
_tool_paths = {}


def playback_tool(name):
    # On Windows, searching PATH can trigger multiple network requests.
    # Reuse only absolute paths that still point to executable files.
    env = os.getenv('PATH'), os.getenv('PATHEXT'), os.getcwd()
    with _cache_lock:
        previous, executable = _tool_paths.get(name, (None, None))
    if previous == env and os.access(executable, os.X_OK) and os.path.isfile(executable):
        return executable
    executable = shutil.which(name)
    if executable and os.path.isabs(executable):
        with _cache_lock:
            _tool_paths[name] = env, executable
    return executable


GPU_ENCODERS = ('h264_nvenc', 'h264_qsv', 'h264_amf', 'h264_videotoolbox')


def playback_encoders(name, cancel):
    executable = playback_tool(name)
    if not executable:
        return ()

    def load():
        output = _run_probe([executable, '-hide_banner', '-encoders'], timeout=3, cancel=cancel)
        if output is None:
            return None  # Do not cache timeouts or cancellation.
        names = {part for line in output.splitlines() for part in line.split()[1:2]}
        return tuple(encoder for encoder in (*GPU_ENCODERS, 'libx264') if encoder.encode() in names)

    try:
        return _cached_probe(('playback_encoders', _source_key(Path(executable))), load, cancel) or ()
    except (OSError, subprocess.SubprocessError):
        return ()


def _gpu_options(encoder):
    # VideoToolbox may otherwise transparently choose its software encoder.
    extra = ['-allow_sw', '0'] if encoder == 'h264_videotoolbox' else []
    return ['-c:v', encoder, '-pix_fmt', 'nv12', '-bf', '0', '-b:v', '8M', *extra]


def usable_gpu_encoder(name, candidates, cancel):
    """Actually encode a synthetic frame; a compiled-in encoder may lack a device or driver."""
    executable = playback_tool(name)
    if not executable:
        return None
    try:
        key = _source_key(Path(executable))
        for encoder in GPU_ENCODERS:
            if encoder not in candidates or cancel.is_set():
                continue

            def load(encoder=encoder):
                result = _run_probe([executable, '-nostdin', '-v', 'error', '-f', 'lavfi',
                                     '-i', 'color=size=640x360:rate=30,format=nv12', '-frames:v', '1',
                                     *_gpu_options(encoder), '-f', 'h264', 'pipe:1'], timeout=2, cancel=cancel)
                return bool(result)

            if _cached_probe(('gpu_encoder', key, encoder), load, cancel, ttl=60):
                return encoder
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _source_key(source):
    value = str(source)
    if "://" in value:
        return (value,)
    path = Path(source)
    stat = path.stat()
    return (path.absolute(), stat.st_size, stat.st_mtime_ns, stat.st_ino)


def _cached_probe(key, load, cancel, *, ttl=None):
    if cancel and cancel.is_set():
        return None
    with _cache_lock:
        if key in _probe_cache:
            expires, cached = _probe_cache[key]
            if expires is None or time.monotonic() < expires:
                _probe_cache.move_to_end(key)
                return cached
            del _probe_cache[key]
    result = load()
    if result is not None and not (cancel and cancel.is_set()):
        with _cache_lock:
            _probe_cache[key] = (None if ttl is None else time.monotonic() + ttl, result)
            if len(_probe_cache) > 96:
                _probe_cache.popitem(last=False)
    return result


def _cached_media(kind, probe, key, load, cancel, *extra):
    source = str(key[0])
    if source.lower().startswith("rtsp://"):
        return None if cancel and cancel.is_set() else load()
    ttl = None
    if "://" in source:
        key = hashlib.sha256(source.encode()).digest()
        ttl = 60
    return _cached_probe((kind, probe, key, *extra), load, cancel, ttl=ttl)


def _playback_metadata(probe, key, cancel=None, limit=None):
    entries = ('format=duration,bit_rate,start_time:stream=index,codec_type,codec_name,profile,width,height,channels,'
               'sample_rate,avg_frame_rate,color_space,pix_fmt,color_transfer,has_b_frames:'
               'stream_tags=language,title:stream_disposition=default,attached_pic:'
               'chapter=start_time:chapter_tags=title')

    def load():
        data = _probe_json(probe, key[0], entries, cancel=cancel, limit=limit)
        return data if isinstance(data.get('streams'), list) and data['streams'] else None

    if limit is not None:
        return load() or {}
    return _cached_media('metadata', probe, key, load, cancel) or {}


def probe_playback_subtitle_streams(path: Path, *, ffprobe='ffprobe') -> list[dict] | None:
    """Read the subtitle streams FFmpeg can map and let callers fall back if probing fails."""
    executable = playback_tool(ffprobe)
    if not executable or path.suffix.lower() not in DEMUXERS:
        return None
    try:
        streams = _playback_metadata(executable, _source_key(path)).get('streams')
        if streams is not None:
            return [s for s in streams if s.get('codec_type') == 'subtitle']
    except (OSError, AttributeError):
        pass
    return None


def probe_playback_track_counts(path: Path, *, ffprobe='ffprobe') -> tuple[int, int] | None:
    """Return ``(audio_count, subtitle_count)`` for locally probeable containers.

    ``None`` means that the format is not one of the containers for which MDC
    exposes stream selection, or that ffprobe could not describe the file.
    This distinction lets callers hide stream-count UI instead of displaying a
    misleading zero for formats that cannot be inspected reliably.
    """
    path = Path(path)
    if path.suffix.lower() not in DEMUXERS or not path.is_file():
        return None
    executable = playback_tool(ffprobe)
    if not executable:
        return None
    try:
        streams = _playback_metadata(executable, _source_key(path)).get("streams")
        if not isinstance(streams, list) or not any(
            stream.get("codec_type") == "video"
            and not stream.get("disposition", {}).get("attached_pic")
            for stream in streams
        ):
            return None
        return (
            sum(stream.get("codec_type") == "audio" for stream in streams),
            sum(stream.get("codec_type") == "subtitle" for stream in streams),
        )
    except (OSError, AttributeError, KeyError, TypeError, ValueError):
        return None


def _number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) and n > 0 else 0
    except (TypeError, ValueError, OverflowError):
        return 0


def _describe(data):
    streams = data.get('streams', [])
    video = next((s for s in streams if s.get('codec_type') == 'video'
                  and not s.get('disposition', {}).get('attached_pic')), None)
    if not video:
        return {}
    audio = []
    for stream in streams:
        if stream.get('codec_type') != 'audio':
            continue
        tags = stream.get('tags', {})
        codec = stream.get('codec_name', '?')
        label = ' · '.join(filter(None, [f'#{len(audio) + 1}', tags.get('language'),
                                         tags.get('title', '')[:100], codec.upper(),
                                         f"{stream.get('channels', '?')} ch"]))
        audio.append({'index': int(stream['index']), 'codec': codec, 'label': label,
                      'channels': _number(stream.get('channels')), 'sampleRate': _number(stream.get('sample_rate')),
                      'transcode': codec != 'aac' or stream.get('profile') != 'LC'
                      or stream.get('channels') not in (1, 2),
                      'default': bool(stream.get('disposition', {}).get('default'))})
    fmt = data.get('format', {})
    chapters = [{'start': _number(c.get('start_time')), 'title': c.get('tags', {}).get('title', '')[:120]}
                for c in data.get('chapters', [])[:2000]]
    try:
        fps = _number(Fraction(str(video.get('avg_frame_rate'))))
    except (ValueError, ZeroDivisionError):
        fps = 0
    return {'video': int(video['index']), 'codec': video.get('codec_name', '?'),
            'fps': fps, 'color': video.get('color_space', ''),
            'width': video.get('width', 0), 'height': video.get('height', 0),
            'transfer': video.get('color_transfer', ''), 'pixel': video.get('pix_fmt', ''),
            'duration': _number(fmt.get('duration')), 'bitrate': _number(fmt.get('bit_rate')),
            'audio': audio, 'chapters': chapters}


def _run_probe(command, *, timeout: float, cancel: Event | None = None):
    """Run ffprobe in a cancellable process instead of an uninterruptible run()."""
    with spawn_media(command, stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL, creationflags=NO_WINDOW) as process:
        deadline = time.monotonic() + timeout
        try:
            while (remaining := deadline - time.monotonic()) > 0:
                if cancel is not None and cancel.is_set():
                    break
                try:
                    stdout, _ = process.communicate(timeout=min(0.1, remaining))
                    return stdout if process.returncode == 0 else None
                except subprocess.TimeoutExpired:
                    continue
        finally:
            if process.poll() is None:
                process.kill()
                process.communicate()
    return None


def capture_png(source, info, seconds, cancel, ffmpeg):
    executable = playback_tool(ffmpeg)
    if not executable or cancel.is_set():
        return None
    stream = str(info.get('video', 'V:0'))
    command = [executable, '-nostdin', '-v', 'error', '-hwaccel', 'none', '-threads', '2',
               '-max_pixels', '36000000', '-ss', f'{seconds:.6f}', *_input(source, info.get("_limit")),
               '-map', '0:' + stream, '-map_metadata', '-1', '-frames:v', '1',
               '-vf', "scale=w='min(iw,1920)':h='min(ih,1080)':force_original_aspect_ratio=decrease",
               '-filter_threads', '2', '-c:v', 'png', '-pix_fmt', 'rgb24',
               '-compression_level', '2', '-threads', '2', '-f', 'image2pipe', 'pipe:1']
    try:
        png = _run_probe(command, timeout=12, cancel=cancel)
        return png if png and len(png) <= 8 * 1024 * 1024 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _probe_json(probe, path, entries, *options, timeout=8, cancel=None, limit=None):
    command = [probe, '-v', 'error', *options, '-show_entries', entries, '-of', 'json', *_input(path, limit)]
    try:
        data = json.loads(_run_probe(command, timeout=timeout, cancel=cancel) or b'{}')
        return data if isinstance(data, dict) else {}
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


def _needs_dts2pts(probe, key, video, codec, cancel, ffmpeg, duration=0):
    # Packet PTS can go backward for valid B-frames. Check timestamps in display order
    # and skip pixel processing that does not affect the check.
    def check_frames():
        # Sample the main feature directly to avoid a correctly timed intro.
        start = ''
        if (duration >= 10 and '://' not in str(key[0])
                and DEMUXERS.get(Path(key[0]).suffix.lower()) == 'mov'):
            start = f'{duration / 2:.6f}'
        frames = _probe_json(probe, key[0], 'frame=pts,pict_type', '-select_streams', str(video),
                             '-threads', '4', '-skip_loop_filter', 'all', '-skip_idct', 'all',
                             '-read_intervals', f'{start}%+#64', timeout=4, cancel=cancel).get('frames')
        if not frames:
            return None
        pts = [int(f['pts']) for f in frames if 'pts' in f]
        return any(f.get('pict_type') == 'B' for f in frames) and sum(
            a > b for a, b in pairwise(pts)) >= 2

    def supported_codecs():
        output = _run_probe([ffmpeg, '-hide_banner', '-h', 'bsf=dts2pts'], timeout=2, cancel=cancel)
        return output.split() if output else None

    try:
        if _cached_media('pts', probe, key, check_frames, cancel, video):
            ffmpeg = playback_tool(ffmpeg)
            if ffmpeg:
                codecs = _cached_probe(('dts2pts', _source_key(Path(ffmpeg))), supported_codecs, cancel)
                return codec.encode() in (codecs or ())
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, AttributeError):
        pass
    return False


def probe_playback(source, cancel: Event | None = None, *, ffprobe='ffprobe', ffmpeg='ffmpeg', limit=None) -> dict:
    value = str(source)
    is_url = "://" in value
    if not is_url and (media_suffix(source) not in DEMUXERS or not Path(value).is_file()):
        return {}
    probe = playback_tool(ffprobe)
    if not probe:
        return {'missing': True}
    try:
        key = _source_key(source)
        data = _playback_metadata(probe, key, cancel, limit)
        info = _describe(data)
        if info:
            suffix = media_suffix(source)
            info['mkv'] = suffix == '.mkv'
            if (limit is None and suffix not in ('.avi', '.webm') and info['codec'] in ('h264', 'hevc')
                    and any(s.get('index') == info['video'] and s.get('has_b_frames')
                            for s in data['streams'])
                    and _needs_dts2pts(probe, key, info['video'], info['codec'], cancel, ffmpeg,
                                       info['duration'])):
                info['repair_pts'] = True
            try:
                start_time = float(data.get('format', {}).get('start_time', 0))
                info['start_time'] = start_time if math.isfinite(start_time) else 0
            except (ValueError, TypeError):
                info['start_time'] = 0
        return info
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _video_input(source, info, start):
    # Use the same input seek for probing and streaming to retain audio and video
    # between the preceding keyframe and the target.
    seek = ['-ss', f'{start:.6f}', '-noaccurate_seek'] if start else []
    return [*seek, *_input(source, info.get("_limit")), '-map', f"0:{info['video']}"]


def validate_copy(info, audio, start):
    if not math.isfinite(start) or start < 0 or (info['duration'] and start >= info['duration']):
        raise ValueError('Invalid start')
    if audio not in ([a['index'] for a in info['audio']] or [-1]):
        raise ValueError('Invalid audio track')


def copy_command(source, info, audio, start, *, ffmpeg='ffmpeg', transcode=False, gpu_encoder=None):
    """Map only server-probed tracks and output fragmented MP4 for playback."""
    validate_copy(info, audio, start)
    executable = playback_tool(ffmpeg)
    if not executable:
        raise FileNotFoundError('ffmpeg')
    args = [executable, '-nostdin', '-v', 'error', '-hwaccel', 'none']
    suffix = media_suffix(source)
    transport = suffix == '.ts' or suffix == '.m2ts'
    if transport and info.get('repair_pts'):
        # Incorrect DTS in TS can give adjacent frames identical timestamps after reordering.
        args.extend(['-fflags', '+igndts'])
    if transcode:
        # Apply accurate input seeking to both tracks and start a new timeline at zero.
        args.extend(['-threads', '4', '-filter_threads', '2'])
        if start:
            args.extend(['-ss', f'{start:.6f}'])
        args.extend([*_input(source, info.get('_limit')), '-map', f"0:{info['video']}"])
    else:
        args.extend(_video_input(source, info, start))
    if audio >= 0:
        args.extend(['-map', f'0:{audio}'])
    args.extend(['-map_metadata', '-1', '-map_chapters', '-1', '-c', 'copy'])
    if transcode:
        if gpu_encoder is not None:
            if gpu_encoder not in GPU_ENCODERS:
                raise ValueError('Unsupported hardware encoder')
            args.extend(_gpu_options(gpu_encoder))
            # Adjust the bitrate for HD and 4K without passing a client-supplied value.
            pixels = (info.get('width') or 0) * (info.get('height') or 0)
            args.extend(['-b:v', '25M' if pixels > 2560 * 1440 else '8M'])
        else:
            args.extend(['-c:v', 'libx264', '-preset', 'veryfast', '-tune', 'zerolatency',
                         '-crf', '20', '-threads:v', '6', '-pix_fmt', 'yuv420p'])
        args.extend(['-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2',
                     '-force_key_frames', 'expr:gte(t,n_forced*1)'])
    elif info.get('repair_pts'):
        args.extend(['-bsf:v', 'dts2pts'])
    # AAC in TS uses ADTS headers. Convert them to the separate audio configuration MP4 requires.
    track = next((a for a in info['audio'] if a['index'] == audio), None)
    if track and (transcode or track['transcode']):
        args.extend(['-c:a', 'aac', '-ac', '2', '-ar', '48000', '-b:a', '192k'])
    elif transport and track:
        args.extend(['-bsf:a', 'aac_adtstoasc'])
    if info['codec'] == 'hevc' and not transcode:
        args.extend(['-tag:v', 'hvc1'])
    flags = 'frag_keyframe+default_base_moof+' + ('delay_moov' if transport else 'empty_moov')
    if transport:
        args.extend(['-avoid_negative_ts', 'make_zero'])
    if info.get('mkv') or transcode:
        # Flush fragments within long GOPs while still starting a new fragment at each keyframe.
        args.extend(['-frag_duration', '500000'])
    args.extend(['-movflags', flags, '-f', 'mp4'])
    return [*args, 'pipe:1']


def playback_keyframe(source, info: dict, target: float, cancel: Event | None = None, *, ffmpeg='ffmpeg') -> float:
    """Read the first video packet using the remuxer seek options to align with the source timeline."""
    executable = playback_tool(ffmpeg)
    if not executable or not target:
        return target
    try:
        # FFprobe's read_intervals can skip an extra GOP at boundaries compared with FFmpeg -ss.
        # Copy one packet with framecrc. The third column holds the original PTS in the #tb time base.
        command = [executable, '-nostdin', '-v', 'error', '-hwaccel', 'none', '-copyts',
                   *_video_input(source, info, target), '-c:v', 'copy', '-frames:v', '1', '-f', 'framecrc', 'pipe:1']
        output = _run_probe(command, timeout=3, cancel=cancel)
        time_base = None
        for line in (output or b'').splitlines():
            if line.startswith(b'#tb 0:'):
                time_base = Fraction(line.partition(b':')[2].strip().decode('ascii'))
            elif line.startswith(b'0,') and time_base and time_base > 0:
                pts = int(line.split(b',', 3)[2])
                position = float(pts * time_base) - info.get('start_time', 0)
                if math.isfinite(position):
                    return max(0, position)
                break
    except (OSError, subprocess.SubprocessError, KeyError, ValueError, TypeError, IndexError, ArithmeticError):
        pass
    return target
