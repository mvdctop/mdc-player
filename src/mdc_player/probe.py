import json
import math
import os
import shutil
import subprocess
import time
from fractions import Fraction
from pathlib import Path
from threading import Event, Lock
from collections import OrderedDict


DEMUXERS = {
    '.mkv': 'matroska', '.webm': 'matroska', '.mp4': 'mov', '.m4v': 'mov',
    '.mov': 'mov', '.avi': 'avi', '.ts': 'mpegts', '.m2ts': 'mpegts',
}
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def _input(path):
    return ['-protocol_whitelist', 'file', '-f', DEMUXERS[path.suffix.lower()], '-i', str(path)]


# 仅锁住缓存操作，避免慢盘阻塞其他影片。
_probe_cache = OrderedDict()
_cache_lock = Lock()
_tool_paths = {}


def playback_tool(name):
    # Windows 上遍历 PATH 可能触发多次网络访问。只复用仍可执行的绝对路径。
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


def _file_key(path):
    stat = path.stat()
    return path.absolute(), stat.st_size, stat.st_mtime_ns, stat.st_ino


def _cached_probe(key, load, cancel):
    if cancel and cancel.is_set():
        return None
    with _cache_lock:
        if key in _probe_cache:
            _probe_cache.move_to_end(key)
            return _probe_cache[key]
    result = load()
    if result is not None and not (cancel and cancel.is_set()):
        with _cache_lock:
            _probe_cache[key] = result
            if len(_probe_cache) > 96:
                _probe_cache.popitem(last=False)
    return result


def _playback_metadata(probe, key, cancel=None):
    entries = ('format=duration,bit_rate,start_time:stream=index,codec_type,codec_name,profile,width,height,channels,'
               'pix_fmt,color_transfer,has_b_frames:stream_tags=language,title:stream_disposition=default,attached_pic:'
               'chapter=start_time:chapter_tags=title')

    def load():
        data = _probe_json(probe, key[0], entries, cancel=cancel)
        return data if isinstance(data.get('streams'), list) and data['streams'] else None

    return _cached_probe(('metadata', probe, key), load, cancel) or {}


def probe_playback_subtitle_streams(path: Path) -> list[dict] | None:
    """读取 FFmpeg 实际能映射的字幕流；探测失败时允许调用者回退。"""
    executable = playback_tool('ffprobe')
    if not executable or path.suffix.lower() not in DEMUXERS:
        return None
    try:
        streams = _playback_metadata(executable, _file_key(path)).get('streams')
        if streams is not None:
            return [s for s in streams if s.get('codec_type') == 'subtitle']
    except (OSError, AttributeError):
        pass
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
        audio.append(dict(index=int(stream['index']), codec=codec, label=label,
                          transcode=codec != 'aac' or stream.get('profile') != 'LC'
                          or stream.get('channels') not in (1, 2),
                          default=bool(stream.get('disposition', {}).get('default'))))
    fmt = data.get('format', {})
    chapters = [dict(start=_number(c.get('start_time')), title=c.get('tags', {}).get('title', '')[:120])
                for c in data.get('chapters', [])[:2000]]
    return dict(video=int(video['index']), codec=video.get('codec_name', '?'),
                width=video.get('width', 0), height=video.get('height', 0),
                transfer=video.get('color_transfer', ''), pixel=video.get('pix_fmt', ''),
                duration=_number(fmt.get('duration')), bitrate=_number(fmt.get('bit_rate')),
                audio=audio, chapters=chapters)


def _run_probe(command, *, timeout: float, cancel: Event | None = None):
    """Run ffprobe in a cancellable process instead of an uninterruptible run()."""
    with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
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


def _probe_json(probe, path, entries, *options, timeout=8, cancel=None):
    command = [probe, '-v', 'error', *options, '-show_entries', entries, '-of', 'json', *_input(path)]
    try:
        data = json.loads(_run_probe(command, timeout=timeout, cancel=cancel) or b'{}')
        return data if isinstance(data, dict) else {}
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


def _needs_dts2pts(probe, key, video, codec, cancel, ffmpeg):
    # 正常 B 帧的包 PTS 也会回退。只看显示顺序，跳过与判断无关的像素处理。
    def check_frames():
        frames = _probe_json(probe, key[0], 'frame=pts,pict_type', '-select_streams', str(video),
                             '-threads', '4', '-skip_loop_filter', 'all', '-skip_idct', 'all',
                             '-read_intervals', '%+#64', timeout=4, cancel=cancel).get('frames')
        if not frames:
            return None
        pts = [int(f['pts']) for f in frames if 'pts' in f]
        return any(f.get('pict_type') == 'B' for f in frames) and sum(
            a > b for a, b in zip(pts, pts[1:])) >= 2

    def supported_codecs():
        output = _run_probe([ffmpeg, '-hide_banner', '-h', 'bsf=dts2pts'], timeout=2, cancel=cancel)
        return output.split() if output else None

    try:
        if _cached_probe(('pts', probe, key, video), check_frames, cancel):
            ffmpeg = playback_tool(ffmpeg)
            if ffmpeg:
                codecs = _cached_probe(('dts2pts', _file_key(Path(ffmpeg))), supported_codecs, cancel)
                return codec.encode() in (codecs or ())
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, AttributeError):
        pass
    return False


def probe_playback(path: Path, cancel: Event | None = None, *, ffprobe='ffprobe', ffmpeg='ffmpeg') -> dict:
    if path.suffix.lower() not in DEMUXERS or not path.is_file():
        return {}
    probe = playback_tool(ffprobe)
    if not probe:
        return {'missing': True}
    try:
        key = _file_key(path)
        data = _playback_metadata(probe, key, cancel)
        info = _describe(data)
        if info:
            info['mkv'] = path.suffix.lower() == '.mkv'
            if (path.suffix.lower() not in ('.avi', '.webm') and info['codec'] in ('h264', 'hevc')
                    and any(s.get('index') == info['video'] and s.get('has_b_frames')
                            for s in data['streams'])
                    and _needs_dts2pts(probe, key, info['video'], info['codec'], cancel, ffmpeg)):
                info['repair_pts'] = True
            try:
                start_time = float(data.get('format', {}).get('start_time', 0))
                info['start_time'] = start_time if math.isfinite(start_time) else 0
            except (ValueError, TypeError):
                info['start_time'] = 0
        return info
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _video_input(path, info, start):
    # 定位和推流必须使用相同的输入跳转方式，保留前一个关键帧到目标之间的音视频。
    seek = ['-ss', f'{start:.6f}', '-noaccurate_seek'] if start else []
    return [*seek, *_input(path), '-map', f"0:{info['video']}"]


def validate_copy(info, audio, start):
    if not math.isfinite(start) or start < 0 or (info['duration'] and start >= info['duration']):
        raise ValueError('Invalid start')
    if audio not in ([a['index'] for a in info['audio']] or [-1]):
        raise ValueError('Invalid audio track')


def copy_command(path, info, audio, start, *, ffmpeg='ffmpeg'):
    """只映射服务端探测到的轨道。播放用分段 MP4。"""
    validate_copy(info, audio, start)
    executable = playback_tool(ffmpeg)
    if not executable:
        raise FileNotFoundError('ffmpeg')
    args = [executable, '-nostdin', '-v', 'error', '-hwaccel', 'none']
    transport = DEMUXERS[path.suffix.lower()] == 'mpegts'
    if transport and info.get('repair_pts'):
        # TS 中错误的 DTS 会导致重排后的相邻帧时间戳重合。
        args.extend(['-fflags', '+igndts'])
    args.extend(_video_input(path, info, start))
    if audio >= 0:
        args.extend(['-map', f'0:{audio}'])
    args.extend(['-map_metadata', '-1', '-map_chapters', '-1', '-c', 'copy'])
    if info.get('repair_pts'):
        args.extend(['-bsf:v', 'dts2pts'])
    # TS 的 AAC 使用 ADTS 帧头，MP4 需要独立的音频配置，直接转换包头即可。
    track = next((a for a in info['audio'] if a['index'] == audio), None)
    if track and track['transcode']:
        args.extend(['-c:a', 'aac', '-ac', '2', '-ar', '48000', '-b:a', '192k'])
    elif transport and track:
        args.extend(['-bsf:a', 'aac_adtstoasc'])
    if info['codec'] == 'hevc':
        args.extend(['-tag:v', 'hvc1'])
    flags = 'frag_keyframe+default_base_moof+' + ('delay_moov' if transport else 'empty_moov')
    if transport:
        args.extend(['-avoid_negative_ts', 'make_zero'])
    if info.get('mkv'):
        # 长 GOP 不必等到下一个关键帧才输出分片，关键帧仍可作为分片起点。
        args.extend(['-frag_duration', '500000'])
    args.extend(['-movflags', flags, '-f', 'mp4'])
    return [*args, 'pipe:1']


def playback_keyframe(path: Path, info: dict, target: float, cancel: Event | None = None, *, ffmpeg='ffmpeg') -> float:
    """用与封装相同的输入定位方式读取第一个视频包，校准原片时间轴。"""
    executable = playback_tool(ffmpeg)
    if not executable or not target:
        return target
    try:
        # FFprobe 的 read_intervals 在 GOP 边界可能比 FFmpeg -ss 多跳一组帧。
        # framecrc 只复制一个包，第三列为原始 PTS，时间单位由 #tb 指定。
        command = [executable, '-nostdin', '-v', 'error', '-hwaccel', 'none', '-copyts',
                   *_video_input(path, info, target), '-c:v', 'copy', '-frames:v', '1', '-f', 'framecrc', 'pipe:1']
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
