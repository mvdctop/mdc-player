# MDC Player · Web Components + Starlette

**English** · [简体中文](README/README.zh-Hans.md) · [繁體中文](README/README.zh-Hant.md) · [日本語](README/README.ja.md) · [한국어](README/README.ko.md) · [Español](README/README.es.md)

[![MDC Player v0.3.0](https://img.shields.io/badge/MDC%20Player-v0.3.0-0E8870)](pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

Use the same web component on a static page or with an ASGI media service. Native mode plays browser-compatible URLs. The optional Starlette backend adds FFmpeg remuxing, transcoding, audio tracks and subtitles.

MDC Player is an open-source component of [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture).

![MDC Player playback interface with subtitle and audio track controls](README/screenshot1.jpg)

## Quick start

```html
<script type="module" src="/assets/mdc-player.js"></script>
<mdc-player src="/movies/demo.mp4" controls language="en"></mdc-player>
```

[mdc-player.js](src/mdc_player/frontend/mdc-player.js) · [static.html](examples/static.html)

Change `language` during playback to update the controls without reloading the video or losing your position, audio track or subtitles. The `muted` attribute, `player.muted` and the mute button stay in sync. Remove the attribute to unmute.

Run the demo from the repository root and open http://127.0.0.1:18081. Supply trusted files only. Keep the demo on loopback.

```sh
python -m pip install ".[demo]"
python examples/demo_web.py --language en "demo.mp4" "next.mkv"
```

```sh
python -m pip install ".[native]"
python examples/demo_native_window.py --language en "demo.mp4"
```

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

Remote media requires an explicit allow_remote policy and FFmpeg. Restrict network egress, including redirects. Local .strm pointers are checked at each step.

### Play Videos While Downloading

Open the partially downloaded file as you would any local video. Keep its temporary suffix. Playback during downloads requires FFmpeg and ffprobe.

The player recognizes `.part`, `.crdownload`, `.downloading`, `.!qB` and `.td`. If a matching `.aria2` control file exists, open the media file beside it. An MP4 with its index at the end may have to wait for that index.

The playable range is an estimate, not a download percentage. Playback resumes when missing data arrives.

### Switch Audio Tracks

When remuxing, mono or stereo AAC-LC audio is copied, while other audio formats or channel layouts are converted to stereo AAC.

Stop the basic demo. Make sure `ffmpeg` and `ffprobe` are on `PATH`. Run the following commands to generate a short test video with two audio tracks and two chapters, then start the advanced demo. To use your own `demo.mkv`, skip the first command.

```sh
python tests/remux_smoke.py
python examples/demo_web.py demo.mkv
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

Pass the host-selected tracks in `register(..., subtitles=...)`. For an embedded track, use the video file as `path`. Use the zero-based subtitle-relative `stream` number, or set `absolute_stream=True` for an absolute container stream index. PGS requires the absolute index and `format="pgs"`. The following example assumes that the sample files exist and that the embedded tracks have the illustrated indices.

```python
from mdc_player import PlaybackSubtitle

handle = await server.register(
    movie, owner=session_id, discover=False,
    subtitles=[
        PlaybackSubtitle(sidecar, "SRT"),
        PlaybackSubtitle(movie, "Text", stream=0),
        PlaybackSubtitle(movie, "PGS", stream=4, absolute_stream=True, format="pgs"),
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
| `P` / `N` | Previous / next episode (`previous` → `mdcprevious`, `next` → `mdcnext`) |
| `Esc` | Exit fullscreen or close (`closable` → `mdcclose`) |

Right-click to copy a frame or timestamp. Clipboard access requires HTTPS or localhost. Native mode copies same-origin video frames with Canvas at the original resolution. Cross-origin video can block capture. In MDC mode, FFmpeg extracts frames up to 1920 × 1080.

### Live stream stats

Transfer rate (MB/s) counts bytes sent by the media server. Video bitrate (Mb/s) is estimated by the browser.

## HTTP API · ASGI

Mount MediaServer in your host app. Register a file after authorizing the session. Prefix handle.url with the public mount path and revoke the handle on close.

```python
from mdc_player import MediaServer

server = MediaServer(resolve_owner=resolve_owner, allow_local=policy)
app.mount("/player", server)

async def open_movie(movie, session_id):
    handle = await server.register(movie, owner=session_id)
    return handle, "/player/" + handle.url
```

```html
<script type="module" src="/player/mdc-player.js"></script>
<mdc-player provider="mdc" src="/player/v1/media/abc123" controls></mdc-player>
```

For each new handle, call `GET info` and wait for `remux=true` before requesting `GET stream`. An early stream request returns HTTP 410. The component handles this automatically.

`await server.revoke(handle)` · [Starlette](examples/starlette_demo.py)

## Building and checking packaged files

Install `.[native]` or `.[demo]` and PyInstaller before building. Pass an explicit video path to either executable: `test.mkv` is not bundled.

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

Put `ffmpeg` and `ffprobe` on `PATH`. `component_smoke.py` uses Playwright Chromium. `subtitle_browser_smoke.py` and `download_smoke.py` require Google Chrome installed separately.

```sh
python -m pip install ".[dev,demo]"
python -m unittest discover -s tests
python tests/http_smoke.py
python -m pip install ".[browser-tests]"
python -m playwright install chromium
python tests/component_smoke.py
python tests/subtitle_browser_smoke.py
python tests/download_smoke.py
```

## Sponsorship

This project does not need donations. The best way to support it is to [subscribe to MDC](https://www.mvdc.top).

## FAQ

### Can I play an MKV file without re-encoding the video?

Yes, if the browser supports the video codec. FFmpeg can remux the file
while copying the video stream. The audio may still need conversion.
See [Playback formats](README.md#playback-formats).
