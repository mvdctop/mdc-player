# MDC Player – Advanced Python Web Video Player for NiceGUI

**English** · [简体中文](README/README.zh-Hans.md) · [繁體中文](README/README.zh-Hant.md) · [日本語](README/README.ja.md) · [한국어](README/README.ko.md) · [Español](README/README.es.md)

[![MDC Player v0.2.0](https://img.shields.io/badge/MDC%20Player-v0.2.0-0E8870)](pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

MDC Player plays local videos in a NiceGUI app, switches audio tracks, and
shows embedded subtitles — including PGS subtitles in MKV files — with
FFmpeg-powered remuxing and hardware-assisted encoding.

The standalone player includes chapter navigation and dedicated playback controls. Compatible videos play directly in the browser. Install FFmpeg and ffprobe for remuxing and transcoding.

MDC Player is an open-source component of [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture).

![MDC Player playback interface with subtitle and audio track controls](README/screenshot1.jpg)

## Quick start

Use Python 3.12+. Place a browser-compatible `demo.mp4` in the repository root and run these commands there. Direct playback works without FFmpeg.

```sh
python -m pip install .
python examples/basic.py
```

Open [the demo](http://127.0.0.1:18081). See [basic.py](examples/basic.py) for the complete example.

### Play Local Videos in NiceGUI

Pass a trusted local file or Windows UNC path to `play()` in an async NiceGUI callback. For a trusted HTTP(S) or RTSP URL, pass a string and opt in for that call with `allow_remote=True`. Relative paths use the working directory. The server account needs read access to UNC shares. Set `storage_secret` in `ui.run()`. Calls reuse and return the player on this page. For user input, use `MDCPlayer(allow_local=check)` and leave remote playback disabled unless you have an explicit destination policy.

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

[Formats](#playback-formats) · [Hardware encoding](#hardware-encoding-with-ffmpeg) · [Downloads](#play-videos-while-downloading) · [Audio tracks](#switch-audio-tracks) · [Subtitles](#subtitle-playback) · [Shortcuts](#keyboard-shortcuts) · [Integration](#nicegui-integration) · [Build](#building-and-checking-packaged-files) · [Verification](#verification) · [FAQ](#faq)

## Playback formats

For local FFmpeg operations, both `ffmpeg` and `ffprobe` must list the seekable `fd` protocol under `-protocols`. Compatible files can still play directly without either tool.

| Playback mode | File extensions | Requirements |
| --- | --- | --- |
| Browser playback first (local files) | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | The browser must support the container and its codecs. Compatible files play without FFmpeg. |
| On-demand remuxing to fragmented MP4 (fMP4) | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | Requires `ffmpeg` and `ffprobe`. FFmpeg must be able to copy the video to fMP4, and the browser must decode the original video codec. |

### Play MKV Files in the Browser

If the browser supports the video codec but cannot open the MKV container, FFmpeg can often copy the video into fragmented MP4 without re-encoding it.

**Playback order for complete local files**

| Priority | Method | Video |
|---|---|---|
| 1 | Direct browser playback | Original |
| 2 | FFmpeg remuxing | Original |
| 3 | GPU transcoding | H.264 |
| 4 | CPU transcoding with `libx264` | H.264 |

The player can skip direct playback for known compatibility issues. Remuxing may convert the audio while preserving the video.

### Hardware Encoding with FFmpeg

Only complete local files can be transcoded, one video at a time per server process. If remuxing fails, FFmpeg streams fragmented MP4 with H.264 video and stereo AAC audio. No converted file is saved. The server checks encoders on demand and tries NVIDIA NVENC, Intel QSV, AMD AMF or Apple VideoToolbox before falling back to `libx264`. Decoding runs on the CPU.

Transcoding requires both `ffmpeg` and `ffprobe`. It is unavailable for partial downloads and remote streams. Each transcode counts toward `set_remux_limit`. Seeking outside the buffer restarts encoding. Playback may stall if the encoder cannot keep up with 4K video.

HEVC playback depends on the browser, operating system, and device.

### Remote URLs, RTSP and `.strm`

> Use trusted sources only. `allow_remote` checks the initial URL. Restrict outbound traffic from FFmpeg and ffprobe to approved destinations, including after redirects or DNS changes. HTTP(S) URLs with embedded credentials and remote playlists are unsupported. Direct HTTP(S) playback reveals the URL to the browser. The demos hide the launch URL in the input field.

Remote sources are disabled unless the host explicitly allows them (see **Host configuration**). Direct playback still triggers a server-side probe when tools are available.

Pass an HTTP(S) or RTSP URL to `await player.open(...)`. Direct HTTP(S) playback redirects the browser to the media URL. RTSP and remuxed HTTP(S) streams require server-side FFmpeg and ffprobe.

Use `await player.open("camera.strm")`. The first nonblank, non-comment line in this UTF-8 file specifies a URL or local file. Relative targets start in the directory of each pointer. Each file is limited to 64 KiB, with up to eight pointers and no cycles.

```text
https://media.example/video.mp4
```

### Play Videos While Downloading

Open the partially downloaded file as you would any local video. Keep its temporary suffix. Playback during downloads requires FFmpeg and ffprobe.

The player recognizes `.part`, `.crdownload`, `.downloading`, `.!qB` and `.td`. If a matching `.aria2` control file exists, open the media file beside it. An MP4 with its index at the end may have to wait for that index.

The playable range is an estimate, not a download percentage. Playback resumes when missing data arrives.

### Switch Audio Tracks

When remuxing, mono or stereo AAC-LC audio is copied, while other audio formats or channel layouts are converted to stereo AAC.

Stop the basic demo. Make sure `ffmpeg` and `ffprobe` are on `PATH`. Run the following commands to generate a short test video with two audio tracks and two chapters, then start the advanced demo. To use your own `demo.mkv`, skip the first command.

```sh
python tests/remux_smoke.py
python examples/advanced.py
```

In the generated sample, switch from the first audio track to the second. The tone rises from 440 Hz to 880 Hz. Use the chapter menu to jump to the second chapter.

## Subtitle playback

| Subtitle source | Support |
| --- | --- |
| External SRT and WebVTT | Use `.srt` or `.vtt` files. SRT is converted to WebVTT without FFmpeg. |
| External ASS and SSA | FFmpeg converts these to WebVTT. Some ASS/SSA styling and effects can be lost during conversion. |
| Embedded text | FFmpeg extracts the selected text track from MKV, MP4, or M4V. |
| Embedded PGS | FFmpeg extracts PGS from MKV. The player displays bitmap subtitles at their original positions. |

The first available subtitle is selected automatically, with external files tried before embedded tracks. Within each group, `default=True` entries take priority. Adjust the delay from −600 to +600 seconds for text or PGS. Positive values delay the subtitle. The font-size adjustment (50–200%) applies to unstyled text.

### Display Embedded PGS Subtitles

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

Create one player per page. Local files and URLs are denied by default. Supply a fast synchronous `allow_local(path)` callback that returns `True` for authorized absolute paths. It runs before filesystem resolution and again on the canonical path, including pointers and subtitles. It may run on worker threads or the event loop. Use `allow_remote` for URLs.

`await player.track_counts(media)` returns `(audio_count, subtitle_count)` or `None` for remote or unprobeable media. Pass the same `ResolvedMedia` to both probes and to `open()`.

```python
from pathlib import Path
from secrets import token_urlsafe

from nicegui import ui
from mdc_player import MDCPlayer, PlayerAwareGZipMiddleware, find_ffmpeg_tools


@ui.page("/")
def index():
    ffmpeg, ffprobe = find_ffmpeg_tools()
    folder = Path.cwd().resolve()
    player = MDCPlayer(allow_local=lambda path: path.is_relative_to(folder), ffmpeg=ffmpeg, ffprobe=ffprobe)

    async def play():
        media = await player.resolve_media("demo.mp4")
        tracks = await player.embedded_subtitles(media)
        player.set_subtitle_scale(100)
        await player.open(media, title="Demo", subtitles=tracks)

    ui.button("Play", on_click=play)
    ui.button("Close", on_click=player.close)


ui.run(
    host="127.0.0.1",
    storage_secret=token_urlsafe(),
    gzip_middleware_factory=PlayerAwareGZipMiddleware,
)
```

### Host configuration

- **Media and session scope.** Use a private `storage_secret` for signed browser sessions. Give the player access only to authorized local files approved by `allow_local`. Tabs in the same browser session share access to active media URLs. Switching files or closing the player revokes old media and PGS requests. Use `PlayerAwareGZipMiddleware` to keep the playback stream out of GZip compression.
- **Episode navigation.** Set `previous` and `following` on `open()` to zero-argument callbacks. They can be synchronous or asynchronous. The player shows the controls for the supplied callbacks only.
- **Labels, preferences, and fullscreen.** Choose `language="en"` (default), `"zh-Hans"`, `"zh-Hant"`, `"ja"`, `"ko"` or `"es"`. Override individual labels with `translate(key)`. Missing translations use the selected language. Pass `subtitle_font_scale` to restore the initial text size and `on_subtitle_font_scale(percent)` to save changes. The player uses browser fullscreen by default. A host with a native window can pass `on_fullscreen(enabled)` to manage its fullscreen state. `player.set_language("ja")` changes the language for the next `open()` call and preserves custom translations.

Call `player.refresh_permissions()` after local policy changes. This invalidates resolved handles, closes unauthorized playback and removes revoked subtitles. Use `await player.close()` to stop a remote session.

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

## FAQ

### How do I play a local video in a NiceGUI app?

Install MDC Player and pass the file's path to `play()` inside an async
NiceGUI callback. The file must live on the server (or be a Windows UNC
path). See [Quick start](README.md#quick-start).

### Can I play an MKV file without re-encoding the video?

Yes, if the browser supports the video codec. FFmpeg can remux the file
while copying the video stream. The audio may still need conversion.
See [Playback formats](README.md#playback-formats).

### How do I display PGS subtitles in NiceGUI?

For an embedded PGS track in an MKV file, pass the video's path and the
track's absolute stream index to `PlaybackSubtitle`. Set
`absolute_stream=True` and `format="pgs"`. FFmpeg extracts the bitmap
subtitles. See [Subtitle playback](README.md#subtitle-playback).

### Does GPU transcoding work for remote streams?

No. Video transcoding is available for complete local files only. Each
server process can transcode one video at a time. Decoding runs on the CPU.
