# MDC Player

[English](README.md) · **简体中文** · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

MDC Player 是独立的 NiceGUI 本地视频播放器，支持浏览器直放、FFmpeg 重封装、多音轨、文字与 PGS 字幕、章节跳转和自定义控制栏。

## 快速开始

使用 Python 3.12。将浏览器支持的 `demo.mp4` 放到仓库根目录，在该目录执行以下命令。直放无需安装 FFmpeg。

```sh
python -m pip install .
python examples/basic.py
```

打开[示例页面](http://127.0.0.1:18081)，点击 **Play** 开始播放。按 **Esc** 或点击 **Close** 关闭播放器。

## 播放格式与兼容性

| 播放方式 | 文件扩展名 | 使用条件 |
| --- | --- | --- |
| 优先浏览器直放 | `.mp4`、`.m4v`、`.webm` | 取决于浏览器对容器和编解码器的支持。兼容的文件可在未安装 FFmpeg 时播放。 |
| 按需重封装为分段 MP4（fMP4） | `.mkv`、`.mp4`、`.m4v`、`.webm`、`.mov`、`.avi`、`.ts`、`.m2ts` | 需要 `ffmpeg` 和 `ffprobe`。FFmpeg 必须能将原视频流封装进 fMP4，浏览器也须支持原视频编码。 |

直放遇到解码或来源错误时，播放器可从最后的播放位置带上所选音轨重封装一次。重封装可用时，选**设置（Settings）→ 音轨（Audio）→ 直放（Direct）**可切回原文件。HEVC 能否播放取决于浏览器、操作系统和设备。

## 音轨、章节与进度

- 在**设置**中切换已探测到的音轨。重封装时保留单声道或双声道的 AAC-LC 音轨，其他音频格式或声道布局转换为双声道 AAC，视频流直接复制。设置中会显示播放方式、当前音轨，以及可读取的视频编码、分辨率、HDR 格式和码率。
- 进度条对应全片时间轴。文件包含章节时，可从菜单直接跳转。重封装播放会优先使用当前音轨中已缓冲且可定位的区间。需要新分段时，从关键帧开始定位，必要时静音预播放到目标位置，再恢复播放或暂停状态、音量、静音和倍速。
- 如果所用 FFmpeg 的 `dts2pts` 滤镜支持对应编码，播放器可在重封装时修复部分 H.264 和 HEVC 视频的异常时间戳。

### 试用音轨切换与章节跳转

先停止基础示例，确保能从 `PATH` 找到 `ffmpeg` 和 `ffprobe`。以下命令会生成一段含两条音轨、两个章节的测试视频，然后启动高级示例。若已有自己的 `demo.mkv`，跳过第一条命令。

```sh
python tests/remux_smoke.py
python examples/advanced.py
```

## 字幕支持

| 字幕来源 | 支持说明 |
| --- | --- |
| 外挂 SRT 和 WebVTT | 支持 `.srt` 和 `.vtt`。SRT 会转换为 WebVTT，此过程无需 FFmpeg。 |
| 外挂 ASS 和 SSA | 通过 FFmpeg 转换为 WebVTT。转换可能丢失部分 ASS/SSA 样式和特效。 |
| 内嵌文字字幕 | 通过 FFmpeg 从 MKV、MP4 或 M4V 提取所选文字轨。 |
| 内嵌 PGS | 通过 FFmpeg 从 MKV 提取 PGS，按原有坐标显示位图字幕。 |

播放器会自动选择可用字幕，先尝试外挂，再尝试内嵌轨。同组内优先尝试标记为 `default=True` 的轨道。可在字幕菜单选择**关闭（Off）**。文字和 PGS 字幕都支持 −600 至 +600 秒的延迟调整，正数表示晚显示。字号可设为 50% 至 200%，仅应用于无样式的文字字幕。

宿主通过 `open(..., subtitles=...)` 传入已选好的字幕轨。内嵌字幕的 `path` 填当前视频，`stream` 可使用从零开始的字幕相对序号。使用容器绝对流索引时需设置 `absolute_stream=True`。PGS 必须使用绝对流索引，并设置 `format="pgs"`。下例假设素材存在且内嵌字幕索引与示例相符。

```python
from mdc_player import PlaybackSubtitle


async def play_demo(player):
    await player.open(
        "demo.mkv",
        subtitles=[
            PlaybackSubtitle("demo.srt", "外挂 SRT"),
            PlaybackSubtitle("demo.mkv", "内嵌文字", stream=0),
            PlaybackSubtitle("demo.mkv", "PGS", stream=4, absolute_stream=True, format="pgs"),
        ],
    )
```

## 控制栏与快捷键

点击画面或播放按钮可播放、暂停。控制栏显示播放时间，并提供音量、倍速（0.5×–3×）、全屏和设置。焦点在播放器上时快捷键生效，滑块、输入框和下拉菜单保留各自的键盘操作。

| 按键 | 操作 |
| --- | --- |
| `Space`（空格） | 播放或暂停 |
| `←` / `→` | 后退或前进 5 秒 |
| `Ctrl+←` / `Ctrl+→` | 后退或前进 30 秒 |
| `↑` / `↓` | 增减 5 个百分点的音量 |
| `F` / `M` | 切换全屏或静音 |
| `A` / `S` | 循环切换音轨或字幕 |
| `[` / `]` | 降低或提高 0.25 倍速 |
| `Z` / `X` | 减少或增加 0.1 秒字幕延迟 |
| `I` | 打开或关闭设置 |
| `P` / `N` | 播放上一集或下一集，需宿主提供对应回调 |
| `Esc` | 退出全屏或关闭播放器 |

## 接入 NiceGUI

每个页面创建一个播放器实例。媒体根目录默认为当前工作目录。可通过 `MDCPlayer(ffmpeg=..., ffprobe=...)` 指定工具路径。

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

### 宿主配置

- **媒体与会话范围。** 使用私密的 `storage_secret` 为浏览器会话签名。只向播放器提供 `root` 下已授权的本地文件，同一浏览器会话内的标签页可共享有效媒体地址。切换文件或关闭播放器后，旧媒体和 PGS 地址失效。用 `PlayerAwareGZipMiddleware` 避免对播放器输出的媒体流执行 GZip 压缩。
- **相邻集。** 在 `open()` 中传入无参数的 `previous` 和 `following` 回调，支持同步或异步函数。播放器仅显示已配置回调的入口。
- **文案、偏好与全屏。** 用 `translate(key)` 提供文案，缺少对应翻译时使用英文。用 `subtitle_font_scale` 恢复初始字号，用 `on_subtitle_font_scale(percent)` 保存调整。默认使用浏览器全屏，原生窗口宿主可以通过 `on_fullscreen(enabled)` 管理窗口全屏。

## 验证

浏览器播放已在 Windows 10、Chrome、Python 3.12、NiceGUI 3.10.0 和 FFmpeg 9.1 环境下验证，覆盖直放、双音轨、章节、文字与 PGS 字幕，以及 MPEG-TS 跳转。FFmpeg 测试还覆盖 MP4、MKV、TS 和 M2TS 中的 H.264、HEVC 异常时间戳修复。安装后可运行以下离线测试。

```sh
python -m unittest discover -s tests
```

[basic.py](examples/basic.py) · [advanced.py](examples/advanced.py) · [MIT](LICENSE)

## 赞助

本项目无需捐助。[订阅 MDC](https://www.mvdc.top) 就是对项目最好的支持。
