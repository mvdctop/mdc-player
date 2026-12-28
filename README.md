# MDC Player

**English** · [简体中文](README/README.zh-Hans.md) · [繁體中文](README/README.zh-Hant.md) · [日本語](README/README.ja.md) · [한국어](README/README.ko.md) · [Español](README/README.es.md)

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

MDC Player is a standalone local video player for NiceGUI with browser playback, FFmpeg remuxing, selectable audio and subtitles, chapter navigation, and a dedicated playback interface.

![](README/screenshot1.jpg)

## Quick start

Use Python 3.12 or 3.13. Place a browser-compatible `demo.mp4` in the repository root and run these commands there. Direct playback works without FFmpeg.

```sh
python -m pip install .
python examples/basic.py
```

Open [the demo](http://127.0.0.1:18081).

Pass a trusted local file or Windows UNC path to `play()` in an async NiceGUI callback. For a trusted HTTP(S) or RTSP URL, pass a string and opt in for that call with `allow_remote=True`. Relative paths use the working directory. The server account needs read access to UNC shares. Set `storage_secret` in `ui.run()`. Calls reuse and return the player on this page. For user input, use fixed `MDCPlayer(roots=[...])` and leave remote playback disabled unless you have an explicit destination policy.

```python
from mdc_player import play

async def start():
    await play("demo.mp4")
    # await play(r"\\nas\media\movie.mkv")
    # await play("https://media.example/video.mp4", allow_remote=True)
    # await play("rtsp://camera.example/live", allow_remote=True)
```

### Demo language

Both demos default to English. Choose a language before playback or pass `--language`. Run one command at a time from the repository root. The native window requires `python -m pip install ".[native]"`. Both demos prefer the local `src` tree when available.

```sh
python examples/demo_web.py --language ja
python examples/demo_native_window.py --language ja
```

The demos can start without FFmpeg. `examples/test.mkv` uses MPEG-4 Part 2 video and may require transcoding; install both `ffmpeg` and `ffprobe` for fallback. The demos are for local, single-user use only: they check browser paths against the launch file’s directory (or the working directory if unavailable) before probing. Do not expose them as a shared service. Remote URLs must be supplied at launch.

## Playback formats

For local FFmpeg operations, both `ffmpeg` and `ffprobe` must list the seekable `fd` protocol under `-protocols`. Compatible files can still play directly without either tool.

| Playback mode | File extensions | Requirements |
| --- | --- | --- |
| Browser playback first (local files) | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | The browser must support the container and its codecs. Compatible files play without FFmpeg. |
| On-demand remuxing to fragmented MP4 (fMP4) | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | Requires `ffmpeg` and `ffprobe`. FFmpeg must be able to copy the video to fMP4, and the browser must decode the original video codec. |

**Playback order for complete local files**

| Priority | Method | Video |
|---|---|---|
| 1 | Direct browser playback | Original |
| 2 | FFmpeg remuxing | Original |
| 3 | GPU transcoding | H.264 |
| 4 | CPU transcoding with `libx264` | H.264 |

The player can skip direct playback for known compatibility issues. Remuxing may convert the audio while preserving the video.

If remuxing fails, FFmpeg streams fragmented MP4 with H.264 video and stereo AAC audio. No converted file is saved. The server checks encoders on demand and tries NVIDIA NVENC, Intel QSV, AMD AMF or Apple VideoToolbox before falling back to `libx264`. Decoding runs on the CPU.

Transcoding requires both `ffmpeg` and `ffprobe`. It is unavailable for partial downloads and remote streams. Each server process allows one video transcode at a time, which counts toward `set_remux_limit`. Seeking outside the buffer restarts encoding. Playback may stall if the encoder cannot keep up with 4K video.

HEVC playback depends on the browser, operating system, and device.

### Remote URLs, RTSP and `.strm`

> Use trusted sources only. `allow_remote` checks the initial URL. Restrict outbound traffic from FFmpeg and ffprobe to approved destinations, including after redirects or DNS changes. HTTP(S) URLs with embedded credentials and remote playlists are unsupported. Direct HTTP(S) playback reveals the URL to the browser. The demos hide the launch URL in the input field.

Remote sources are disabled unless the host explicitly allows them (see **Host configuration**). Direct playback still triggers a server-side probe when tools are available.

Pass an HTTP(S) or RTSP URL to `await player.open(...)`. Direct HTTP(S) playback redirects the browser to the media URL. RTSP and remuxed HTTP(S) streams require server-side FFmpeg and ffprobe.

To open a playlist pointer with `await player.open("camera.strm")`, put the UTF-8 file under a configured media root. Its first nonblank line that does not start with `#` must contain a supported URL or a local path within the configured roots. For example:

```text
https://media.example/video.mp4
```

### Play While Downloading

Open the partially downloaded file as you would any local video. Keep its temporary suffix. Playback during downloads requires FFmpeg and ffprobe.

The player recognizes `.part`, `.crdownload`, `.downloading`, `.!qB` and `.td`. If a matching `.aria2` control file exists, open the media file beside it. An MP4 with its index at the end may have to wait for that index.

The playable range is an estimate, not a download percentage. Playback resumes when missing data arrives.

### Try audio tracks and chapters

When remuxing, mono or stereo AAC-LC audio is copied, while other audio formats or channel layouts are converted to stereo AAC.

Stop the basic demo. Make sure `ffmpeg` and `ffprobe` are on `PATH`. Run the following commands to generate a short test video with two audio tracks and two chapters, then start the advanced demo. To use your own `demo.mkv`, skip the first command.

```sh
python tests/remux_smoke.py
python examples/advanced.py
```

## Subtitle playback

| Subtitle source | Support |
| --- | --- |
| External SRT and WebVTT | Use `.srt` or `.vtt` files. SRT is converted to WebVTT without FFmpeg. |
| External ASS and SSA | FFmpeg converts these to WebVTT. Some ASS/SSA styling and effects can be lost during conversion. |
| Embedded text | FFmpeg extracts the selected text track from MKV, MP4, or M4V. |
| Embedded PGS | FFmpeg extracts PGS from MKV. The player displays bitmap subtitles at their original positions. |

The first available subtitle is selected automatically, with external files tried before embedded tracks. Within each group, `default=True` entries take priority. Adjust the delay from −600 to +600 seconds for text or PGS. Positive values delay the subtitle. The font-size adjustment (50–200%) applies to unstyled text.

Pass the host-selected tracks in `open(..., subtitles=...)`. For an embedded track, use the video file as `path`. Use the zero-based subtitle-relative `stream` number, or set `absolute_stream=True` for an absolute container stream index. PGS requires the absolute index and `format="pgs"`. The following example assumes that the sample files exist and that the embedded tracks have the illustrated indices.

```python
from mdc_player import PlaybackSubtitle


async def play_demo(player):
    await player.open(
        "demo.mkv",
        subtitles=[
            PlaybackSubtitle("demo.srt", "External SRT"),
            PlaybackSubtitle("demo.mkv", "Embedded text", stream=0),
            PlaybackSubtitle("demo.mkv", "PGS", stream=4, absolute_stream=True, format="pgs"),
        ],
    )
```

## Keyboard shortcuts

Shortcuts apply when the player has focus. Sliders, input fields, and menus keep their normal keyboard behavior.

| Key | Action |
| --- | --- |
| `Space` / `K` | Play or pause |
| `←` / `→` | Seek 5 seconds back or forward |
| `Ctrl+←` / `Ctrl+→` | Seek 30 seconds back or forward |
| `↑` / `↓` | Raise or lower volume by 5 percentage points |
| `F` / `M` | Toggle fullscreen or mute |
| `A` / `S` | Cycle through audio tracks or subtitles |
| `[` / `]` | Decrease or increase speed by 0.25× |
| `Z` / `X` | Decrease or increase subtitle delay by 0.1 seconds |
| `I` | Toggle settings |
| `D` | Toggle live stream stats |
| `P` / `N` | Open the previous or next episode when the host supplies the corresponding callback |
| `Esc` | Exit fullscreen or close the player |

Right-click to copy a frame or timestamp. Clipboard access requires HTTPS or localhost. Frames require FFmpeg and are limited to 1920 × 1080.

### Live stream stats

Transfer rate (MB/s) measures data sent by the server. Direct remote playback bypasses this counter. Video bitrate (Mb/s) is estimated by the browser.

## NiceGUI integration

Create one player per page. Use `roots=["D:/Movies", "E:/TV"]` to authorize multiple directories. By default, `MDCPlayer()` trusts explicit local video and subtitle paths (including Windows UNC), not their parent directories. Relative paths start at the working directory. For browser input, configure fixed roots; `roots=["."]` restores the previous restriction. Local `.strm` targets require explicit roots. Remote URLs still require `allow_remote`. The player resolves and deduplicates roots in order and searches them in that order for relative paths. Videos and external subtitles can use different roots. Links that resolve outside the authorized roots are rejected. To specify tool paths, use `MDCPlayer(ffmpeg=..., ffprobe=...)`, or use `find_ffmpeg_tools()` for PATH/Windows winget discovery.

**Migration: replace** `MDCPlayer(path)` or `MDCPlayer(root=path)` with `MDCPlayer(roots=[path])`.

```python
from secrets import token_urlsafe

from nicegui import ui
from mdc_player import MDCPlayer, PlayerAwareGZipMiddleware, find_ffmpeg_tools


@ui.page("/")
def index():
    ffmpeg, ffprobe = find_ffmpeg_tools()
    player = MDCPlayer(roots=["."], ffmpeg=ffmpeg, ffprobe=ffprobe)

    async def play():
        await player.open("demo.mp4", title="Demo")

    ui.button("Play", on_click=play)
    ui.button("Close", on_click=player.close)


ui.run(
    host="127.0.0.1",
    storage_secret=token_urlsafe(),
    gzip_middleware_factory=PlayerAwareGZipMiddleware,
)
```

### Host configuration

- **Media and session scope.** Use a private `storage_secret` for signed browser sessions. Give the player access only to authorized local files under `roots`. Tabs in the same browser session share access to active media URLs. Switching files or closing the player revokes old media and PGS requests. Use `PlayerAwareGZipMiddleware` to keep the playback stream out of GZip compression.
- **Episode navigation.** Set `previous` and `following` on `open()` to zero-argument callbacks. They can be synchronous or asynchronous. The player shows the controls for the supplied callbacks only.
- **Labels, preferences, and fullscreen.** Choose `language="en"` (default), `"zh-Hans"`, `"zh-Hant"`, `"ja"`, `"ko"` or `"es"`. Override individual labels with `translate(key)`. Missing translations use the selected language. Pass `subtitle_font_scale` to restore the initial text size and `on_subtitle_font_scale(percent)` to save changes. The player uses browser fullscreen by default. A host with a native window can pass `on_fullscreen(enabled)` to manage its fullscreen state. `player.set_language("ja")` changes the language for the next `open()` call and preserves custom translations.

With explicit roots, relative paths use the first matching file in root order. Paths containing `..` are accepted only if the resolved file stays inside an authorized root. Each `.strm` is limited to 64 KiB and chains to eight files. Cycles are rejected. Use `await player.set_roots(paths)` for network shares. Assigning `player.roots` validates synchronously. Losing access to a video or pointer closes playback. Revoked subtitles are removed until the next open.

`MDCPlayer(allow_remote=check)` calls a synchronous or async function with the initial HTTP(S) or RTSP URL, including targets from pointers. Return `True` to allow it. Without a callback, remote playback is disabled. Restrict outbound access separately for redirects and nested resources. HTTP(S) probe results expire after 60 seconds. RTSP results are session-local.

`from mdc_player import set_remux_limit` exposes a process-wide limit. Call `set_remux_limit(4)` to allow four concurrent remuxes. Excess requests get HTTP 503. Existing streams continue. `set_remux_limit(None)` restores the unlimited default. Probes, screenshots and subtitle extraction are separate.

## Building and checking packaged files

The import boundary is `src/mdc_player` only. `examples/` and `tests/` are
development files and must not be copied as data during a build. Use the
provided PyInstaller specs:

```sh
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_native_window.spec
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_web.spec
```

For Nuitka, use one example as the entry point and explicitly stop discovery
from these directories:

```sh
python -m nuitka --standalone --onefile --include-package-data=mdc_player \
  --nofollow-import-to=examples --nofollow-import-to=tests \
  examples/demo_native_window.py
```

The web build should also add `--nofollow-import-to=pywebview
--nofollow-import-to=webview`. Do not use `--include-data-dir=examples` or
`--include-data-dir=tests`. After building, inspect the output and make sure it
contains no `examples/`, `tests/`, or `test.mkv`. On Windows PowerShell:

```powershell
Get-ChildItem -Recurse dist | Where-Object FullName -match '\\(examples|tests)\\|test\.mkv$'
```

An empty result is expected.

## Verification

Browser playback was tested on Windows 10 with Chrome, Python 3.12, NiceGUI 3.10.0, and FFmpeg 9.1. The checks cover direct playback, two audio tracks, chapters, text and PGS subtitles, and MPEG-TS seeking. FFmpeg tests also cover H.264 and HEVC timestamp repair for MP4, MKV, TS, and M2TS. Run the offline tests after installation.

```sh
python -m unittest discover -s tests
```

With Chrome, FFmpeg and ffprobe installed, run the browser checks from the repository root. They cover subtitle screenshots, dragging the stats panel, growing and preallocated files, seeking and automatic resume.

```sh
python -m pip install ".[browser-tests]"
python tests/subtitle_browser_smoke.py
python tests/download_smoke.py
```

[basic.py](examples/basic.py) · [advanced.py](examples/advanced.py) · [MIT](LICENSE)

## Sponsorship

This project does not need donations. The best way to support it is to [subscribe to MDC](https://www.mvdc.top).
