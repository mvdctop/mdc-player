# MDC Player

**English** · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

MDC Player is a standalone local video player for NiceGUI with browser playback, FFmpeg remuxing, selectable audio and subtitles, chapter navigation, and a dedicated playback interface.

## Quick start

Use Python 3.12. Place a browser-compatible `demo.mp4` in the repository root and run these commands there. Direct playback works without FFmpeg.

```sh
python -m pip install .
python examples/basic.py
```

Open [the demo](http://127.0.0.1:18081) and click **Play**. Press **Esc** or click **Close** to stop playback.

## Playback formats

| Playback mode | File extensions | Requirements |
| --- | --- | --- |
| Browser playback first | `.mp4`, `.m4v`, `.webm` | The browser must support the container and its codecs. Compatible files play without FFmpeg. |
| On-demand remuxing to fragmented MP4 (fMP4) | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | Requires `ffmpeg` and `ffprobe`. FFmpeg must be able to copy the video to fMP4, and the browser must decode the original video codec. |

For a direct-play decoding or source error, the player can retry once by remuxing from the last playback position with the selected audio track. With remuxing available, use **Settings → Audio → Direct** to switch back to the original file. HEVC playback depends on the browser, operating system, and device.

## Audio, chapters, and seeking

- Switch among detected audio tracks in **Settings**. When remuxing, mono or stereo AAC-LC audio is copied, while other audio formats or channel layouts are converted to stereo AAC. The video stream is copied. Settings show the playback mode, selected audio track, and available video details such as codec, resolution, HDR format, and bitrate.
- The seek bar spans the full video. Jump to a chapter when the file supplies markers. During remuxed playback, seeking can reuse a buffered, seekable range on the same track. When a new fragment is needed, the player starts at a keyframe and can advance silently to the target before restoring playback or pause, volume, mute, and speed.
- Some H.264 and HEVC streams with invalid timestamps can be repaired during remuxing when the FFmpeg build supports the `dts2pts` filter for that codec.

### Try audio tracks and chapters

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

The first available subtitle is selected automatically, with external files tried before embedded tracks. Within each group, `default=True` entries take priority. Choose **Off** in the subtitle menu to hide subtitles. Adjust the delay from −600 to +600 seconds for text or PGS. Positive values delay the subtitle. The font-size adjustment (50–200%) applies to unstyled text.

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

## Playback controls and shortcuts

Click the picture or the play button to play or pause. The control bar shows elapsed time and offers volume, playback speed (0.5×–3×), fullscreen, and settings. Shortcuts apply when the player has focus. Sliders, input fields, and menus keep their normal keyboard behavior.

| Key | Action |
| --- | --- |
| `Space` | Play or pause |
| `←` / `→` | Seek 5 seconds back or forward |
| `Ctrl+←` / `Ctrl+→` | Seek 30 seconds back or forward |
| `↑` / `↓` | Raise or lower volume by 5 percentage points |
| `F` / `M` | Toggle fullscreen or mute |
| `A` / `S` | Cycle through audio tracks or subtitles |
| `[` / `]` | Decrease or increase speed by 0.25× |
| `Z` / `X` | Decrease or increase subtitle delay by 0.1 seconds |
| `I` | Toggle settings |
| `P` / `N` | Open the previous or next episode when the host supplies the corresponding callback |
| `Esc` | Exit fullscreen or close the player |

## NiceGUI integration

Create one player per page. The media root defaults to the working directory. To specify tool paths, use `MDCPlayer(ffmpeg=..., ffprobe=...)`.

```python
from secrets import token_urlsafe

from nicegui import ui
from mdc_player import MDCPlayer, PlayerAwareGZipMiddleware


@ui.page("/")
def index():
    player = MDCPlayer(root=".")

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

- **Media and session scope.** Use a private `storage_secret` for signed browser sessions. Give the player access only to authorized local files under `root`. Tabs in the same browser session share access to active media URLs. Switching files or closing the player revokes old media and PGS requests. Use `PlayerAwareGZipMiddleware` to keep the playback stream out of GZip compression.
- **Episode navigation.** Set `previous` and `following` on `open()` to zero-argument callbacks. They can be synchronous or asynchronous. The player shows the controls for the supplied callbacks only.
- **Labels, preferences, and fullscreen.** Pass `translate(key)` to supply labels, with English as the fallback. Pass `subtitle_font_scale` to restore the initial text size and `on_subtitle_font_scale(percent)` to save changes. The player uses browser fullscreen by default. A host with a native window can pass `on_fullscreen(enabled)` to manage its fullscreen state.

## Verification

Browser playback was tested on Windows 10 with Chrome, Python 3.12, NiceGUI 3.10.0, and FFmpeg 9.1. The checks cover direct playback, two audio tracks, chapters, text and PGS subtitles, and MPEG-TS seeking. FFmpeg tests also cover H.264 and HEVC timestamp repair for MP4, MKV, TS, and M2TS. Run the offline tests after installation.

```sh
python -m unittest discover -s tests
```

[basic.py](examples/basic.py) · [advanced.py](examples/advanced.py) · [MIT](LICENSE)

## Sponsorship

This project does not need donations. The best way to support it is to [subscribe to MDC](https://www.mvdc.top).
