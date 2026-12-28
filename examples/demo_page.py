"""Shared language selector and playback controls for both demos."""

import asyncio
import sys
from pathlib import Path

from nicegui import ui

# Running a checkout from examples/ must use its matching player and UI assets.
_src = Path(__file__).resolve().parents[1] / "src"
if not getattr(sys, "frozen", False) and (_src / "mdc_player" / "__init__.py").is_file():
    sys.path.insert(0, str(_src))

from mdc_player import MDCPlayer, PlaybackSubtitle, PlayerAwareGZipMiddleware
from mdc_player.labels import get_labels
from mdc_player.probe import (
    probe_playback_subtitle_streams,
    probe_playback_track_counts,
)
from mdc_player.tools import find_tool

__all__ = ["LANGUAGES", "PlayerAwareGZipMiddleware", "demo_page"]

LANGUAGES = {
    "zh-Hans": "简体中文", "zh-Hant": "繁體中文", "en": "English",
    "ja": "日本語", "ko": "한국어", "es": "Español",
}
TEXT = {
    "zh-Hans": {"language": "界面语言", "path": "媒体路径", "empty": "请输入媒体路径或网址。", "missing": "找不到视频文件。"},
    "zh-Hant": {"language": "介面語言", "path": "媒體路徑", "empty": "請輸入媒體路徑或網址。", "missing": "找不到影片檔案。"},
    "en": {"language": "Language", "path": "Media path", "empty": "Enter a media path or URL.", "missing": "Movie not found."},
    "ja": {"language": "言語", "path": "メディアのパス", "empty": "パスまたはURLを入力してください。", "missing": "動画が見つかりません。"},
    "ko": {"language": "언어", "path": "미디어 경로", "empty": "경로나 URL을 입력하세요.", "missing": "동영상을 찾을 수 없습니다."},
    "es": {"language": "Idioma", "path": "Ruta del archivo", "empty": "Introduce una ruta o URL.", "missing": "Archivo no encontrado."},
}

REMOTE_DENIED = {
    "zh-Hans": "仅允许启动时指定的远程 URL。",
    "zh-Hant": "僅允許啟動時指定的遠端 URL。",
    "en": "Only the remote URL supplied at launch is allowed.",
    "ja": "起動時に指定したリモート URL のみ使用できます。",
    "ko": "시작할 때 지정한 원격 URL만 사용할 수 있습니다.",
    "es": "Solo se permite la URL remota indicada al iniciar.",
}


def _install_reset_handler():
    """Handle Windows socket shutdown races only on the demo's running server loop."""
    if sys.platform != "win32":
        return
    loop = asyncio.get_running_loop()
    previous = loop.get_exception_handler()
    if getattr(previous, "_mdc_reset_handler", False):
        return

    def handle(loop, context):
        error = context.get("exception")
        if (isinstance(error, ConnectionResetError) and getattr(error, "winerror", None) == 10054
                and "_ProactorBasePipeTransport._call_connection_lost" in str(context.get("handle", ""))):
            return
        if previous is None:
            loop.default_exception_handler(context)
        else:
            previous(loop, context)

    handle._mdc_reset_handler = True
    loop.set_exception_handler(handle)


def demo_page(movie: str, language: str) -> None:
    _install_reset_handler()
    ffmpeg = find_tool("ffmpeg") or "ffmpeg"
    ffprobe = find_tool("ffprobe") or "ffprobe"
    launch_url = movie if "://" in movie else None
    launch_path = Path(movie).expanduser().absolute() if movie and not launch_url else None
    root = launch_path.parent if launch_path and launch_path.parent.is_dir() else Path.cwd()
    player = MDCPlayer(roots=[root], ffmpeg=ffmpeg, ffprobe=ffprobe, language=language,
                       allow_remote=lambda url: url == launch_url)
    # Keep the entire URL server-side, including signed paths and query strings.
    launch_label = "▶ RTSP" if movie.lower().startswith("rtsp://") else "▶ HTTP(S)"
    counts = None
    error = None

    generation = 0

    async def close():
        nonlocal generation
        generation += 1
        await player.close()

    def inspect_media(raw):
        try:
            candidate = launch_path if launch_path and raw == movie else Path(raw)
            base, relative = player.to_relative_media_path(candidate)
            path = base / relative
        except (ValueError, OSError, RuntimeError):
            return None
        return (path, probe_playback_track_counts(path, ffprobe=ffprobe),
                probe_playback_subtitle_streams(path, ffprobe=ffprobe) or [])

    # Warm the probe cache for the configured local movie only. Never open URLs
    # or probe arbitrary input while someone is typing in the path field.
    warming = None

    async def warm():
        nonlocal warming
        if generation or "://" in movie or not movie:
            return
        warming = asyncio.create_task(asyncio.to_thread(inspect_media, movie))
        try:
            await warming
        finally:
            warming = None

    ui.timer(0.01, warm, once=True)

    async def open_movie() -> None:
        nonlocal counts, error, generation
        generation += 1
        attempt = generation
        raw = source_input.value.strip()
        if launch_url and raw == launch_label:
            raw = launch_url
        if not raw:
            error = "empty"
            refresh()
            return
        if "://" in raw:
            if raw != launch_url:
                error = "remote_denied"
                refresh()
                return
            source = raw
            subtitles = ()
            counts = None
        else:
            if warming is not None and raw == movie:
                result = await asyncio.shield(warming)
            else:
                result = await asyncio.to_thread(inspect_media, raw)
            if attempt != generation:
                return
            if result is None:
                error = "missing"
                refresh()
                return
            source_path, counts, subtitle_streams = result
            source = source_path
            subtitles = tuple(
                PlaybackSubtitle(
                    source_path,
                    _subtitle_label(stream),
                    stream=int(stream["index"]),
                    absolute_stream=True,
                    format="pgs" if stream.get("codec_name") == "hdmv_pgs_subtitle" else "text",
                    default=bool(stream.get("disposition", {}).get("default")),
                )
                for stream in subtitle_streams
            )
        error = None
        refresh()
        await player.open(source, title="MDC Player", subtitles=subtitles)


    async def play():
        play_button.props("loading")
        try:
            await open_movie()
        finally:
            play_button.props(remove="loading")

    def refresh() -> None:
        code = selector.value
        labels = get_labels(code)
        text = TEXT[code]
        player.set_language(code)
        selector.set_label(text["language"])
        source_input.set_label(text["path"] + " / HTTP(S) / RTSP")
        play_button.set_text(labels["play"])
        close_button.set_text(labels["close"])
        status.set_text(REMOTE_DENIED[code] if error == "remote_denied" else text[error] if error else "")
        audio_count.set_text(f"{labels['audio']} · {counts[0]}" if counts else "")
        subtitle_count.set_text(f"{labels['subtitles']} · {counts[1]}" if counts else "")
        for item in (audio_count, subtitle_count):
            item.set_visibility(counts is not None)


    with ui.row().classes("items-center gap-6"):
        ui.label("MDC Player").classes("text-h5")
        selector = ui.select(LANGUAGES, value=language, on_change=refresh).classes("w-44")
    source_input = ui.input(value=launch_label if launch_url else movie).classes("w-full")
    status = ui.label().classes("text-negative")
    audio_count = ui.label().classes("text-caption")
    subtitle_count = ui.label().classes("text-caption")
    with ui.row():
        play_button = ui.button(on_click=play)
        close_button = ui.button(icon="close", on_click=close).props("flat")
    refresh()


def _subtitle_label(stream: dict) -> str:
    tags = stream.get("tags", {})
    language = tags.get("language", "")
    title = tags.get("title", "")
    codec = stream.get("codec_name", "subtitle").replace("_subtitle", "").upper()
    details = " · ".join(part for part in (language, title, codec) if part)
    return f"#{stream.get('index', '?')} {details or 'Subtitle'}"
