# MDC Player – 适用于 NiceGUI 的高级 Python 网页视频播放器

[English](../README.md) · **简体中文** · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

[![MDC Player v0.2.0](https://img.shields.io/badge/MDC%20Player-v0.2.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

MDC Player 可在 NiceGUI 应用中播放本地视频、切换音轨、显示内嵌字幕（包括 MKV 文件中的 PGS 图形字幕），并通过 FFmpeg 支持重封装和硬件编码。

播放器可独立使用，提供章节跳转和自定义控制栏。浏览器兼容的视频可以直接播放。重封装和转码需要安装 FFmpeg 和 ffprobe。

MDC Player 是 [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture) 的开源组件。

![MDC Player 播放界面中的字幕和音轨切换控件](screenshot1.jpg)

## 快速开始

使用 Python 3.12+。将浏览器支持的 `demo.mp4` 放到仓库根目录，在该目录执行以下命令。直接播放无需安装 FFmpeg。

```sh
python -m pip install .
python examples/basic.py
```

打开[示例页面](http://127.0.0.1:18081)。完整示例见 [basic.py](../examples/basic.py)。

### 在 NiceGUI 中播放本地视频

在 NiceGUI 异步回调中，向 `play()` 传入可信的本地文件路径、Windows UNC 路径、HTTP(S) 或 RTSP 地址。URL 请用字符串。相对路径从工作目录解析，运行服务的账户需有共享目录的读取权限。`ui.run()` 需设置 `storage_secret`。重复调用会复用并返回当前页面的播放器。处理用户输入时，请用 `MDCPlayer(allow_local=check)` 限制文件范围，并单独校验远程地址。

```python
from mdc_player import play

async def start():
    await play("demo.mp4")
    # await play(r"\\nas\media\movie.mkv")
    # await play("https://media.example/video.mp4", allow_remote=True)
    # await play("rtsp://camera.example/live", allow_remote=True)
```

### Demo 界面语言

网页版和原生窗口版默认使用英语。播放前可在下拉框中切换语言，也可通过 `--language` 指定。请在仓库根目录任选一条命令运行。原生窗口版需先执行 `python -m pip install ".[native]"`。从源码启动时，两个 Demo 都优先使用当前项目的 `src`。

```sh
python examples/demo_web.py --language zh-Hans
python examples/demo_native_window.py --language zh-Hans
```

两个示例无需 FFmpeg 即可启动。`examples/test.mkv` 使用 MPEG-4 Part 2 视频，浏览器可能需要转码；回退播放需安装 `ffmpeg` 和 `ffprobe`。示例只供本机单用户使用：服务在探测前将界面输入限制在启动文件所在目录内（该目录不可用时使用工作目录）。不要部署为多人服务。远程地址只能在启动时指定。

[播放格式](#播放格式与兼容性) · [硬件编码](#使用-ffmpeg-进行硬件编码) · [边下边播](#边下边播) · [音轨](#切换音轨与跳转章节) · [字幕](#字幕支持) · [快捷键](#快捷键) · [接入 NiceGUI](#接入-nicegui) · [构建](#构建与排查打包文件) · [验证](#验证) · [常见问题](#常见问题)

## 播放格式与兼容性

本地 FFmpeg 功能要求 `ffmpeg` 和 `ffprobe` 的 `-protocols` 输出中均包含可寻址的 `fd` 协议。没有这些工具时，浏览器仍可直接播放兼容的文件。

| 播放方式 | 文件扩展名 | 使用条件 |
| --- | --- | --- |
| 优先浏览器直接播放（本地文件） | `.mkv`、`.mp4`、`.m4v`、`.webm`、`.mov`、`.avi`、`.ts`、`.m2ts` | 取决于浏览器对容器和编解码器的支持。兼容的文件可在未安装 FFmpeg 时播放。 |
| 按需重封装为分段 MP4（fMP4） | `.mkv`、`.mp4`、`.m4v`、`.webm`、`.mov`、`.avi`、`.ts`、`.m2ts` | 需要 `ffmpeg` 和 `ffprobe`。FFmpeg 必须能将原视频流封装进 fMP4，浏览器也须支持原视频编码。 |

### 在浏览器中播放 MKV 文件

如果浏览器支持视频编码，却打不开 MKV 容器，FFmpeg 通常可以将原视频流重封装为分片 MP4，无需重新编码视频。

**完整本地文件的播放顺序**

| 优先级 | 播放方式 | 视频处理 |
|---|---|---|
| 1 | 浏览器直接播放 | 保留原视频 |
| 2 | FFmpeg 重封装 | 保留原视频 |
| 3 | GPU 硬件转码 | 编码为 H.264 |
| 4 | CPU 软件转码（`libx264`） | 编码为 H.264 |

如果已知浏览器存在兼容性问题，播放器可能跳过直接播放。重封装只在必要时转换音频，不会重新编码视频。

### 使用 FFmpeg 进行硬件编码

只有完整的本地文件支持视频转码，每个服务进程最多同时转码一路视频。如果重封装后仍无法播放，FFmpeg 会实时输出包含 H.264 视频和双声道 AAC 音频的分片 MP4，不保存转码文件。首次请求转码时，服务端才会检测可用的编码器。播放器优先使用 NVIDIA NVENC、Intel QSV、AMD AMF 或 Apple VideoToolbox。硬件编码不可用或失败时，会尝试使用 `libx264`。视频解码仍由 CPU 完成。

实时转码需要安装 `ffmpeg` 和 `ffprobe`，不适用于未完成的下载或远程媒体。转码任务计入 `set_remux_limit`。跳到缓冲区外时，播放器会从目标位置重新转码。编码速度不足时，播放 4K 视频仍可能卡顿。

HEVC 支持情况取决于浏览器、操作系统和设备。

### 远程 URL、RTSP 与 `.strm`

> 只允许可信来源。`allow_remote` 仅校验初始地址。请在网络层限制 FFmpeg 和 ffprobe 的出站连接，防止重定向或 DNS 变化使请求到达未授权目标。不支持带用户名或密码的 HTTP(S) 地址及远程播放列表。示例输入框会隐藏启动地址，但浏览器直接播放 HTTP(S) 媒体时仍能看到实际地址。

远程源默认禁用。对单个可信地址，可使用 `await play(url, allow_remote=True)`，只放行当次调用；集成 `MDCPlayer` 时请配置 `allow_remote`（见「宿主配置」）。即使由浏览器直接播放，工具可用时服务端也会探测媒体。

`MDCPlayer.open()` 也支持 `http://` 和 `https://` 媒体 URL。浏览器支持的 MP4、M4V 和 WebM 会直接播放；其他 HTTP 媒体通过 FFmpeg 读取。`rtsp://` 始终由 FFmpeg 重封装，RTSP 地址不会暴露给浏览器。

用 `await player.open("camera.strm")` 打开 UTF-8 指针文件。首个非空、非注释行指定 URL 或本地文件。相对路径以每层指针所在目录为准。单个指针最大 64 KiB，最多 8 层，禁止循环引用。

```text
https://media.example/video.mp4
```


### 边下边播

安装 FFmpeg 和 ffprobe 后，直接传入正在下载的媒体文件路径即可。请保留 `.part` 等临时后缀。

支持识别 `.part`、`.crdownload`、`.downloading`、`.!qB` 和 `.td`。如果旁边有同名 `.aria2` 控制文件，请打开媒体文件本身。索引在尾部的 MP4 可能要等索引下载后才能播放。

可播范围是估算值，不代表下载进度。播放遇到缺口时会等待数据补齐后自动继续。

### 切换音轨与跳转章节

重封装时保留单声道或双声道的 AAC-LC 音轨，其他音频格式或声道布局转换为双声道 AAC，视频流直接复制。

先停止基础示例，确保能从 `PATH` 找到 `ffmpeg` 和 `ffprobe`。以下命令会生成一段含两条音轨、两个章节的测试视频，然后启动高级示例。若已有自己的 `demo.mkv`，跳过第一条命令。

```sh
python tests/remux_smoke.py
python examples/advanced.py
```

播放生成的样片时，从第一条音轨切换到第二条，音调会从 440 Hz 升到 880 Hz。再从章节菜单跳到第二章。

## 字幕支持

| 字幕来源 | 支持说明 |
| --- | --- |
| 外挂 SRT 和 WebVTT | 支持 `.srt` 和 `.vtt`。SRT 会转换为 WebVTT，此过程无需 FFmpeg。 |
| 外挂 ASS 和 SSA | 通过 FFmpeg 转换为 WebVTT。转换可能丢失部分 ASS/SSA 样式和特效。 |
| 内嵌文字字幕 | 通过 FFmpeg 从 MKV、MP4 或 M4V 提取所选文字轨。 |
| 内嵌 PGS | 通过 FFmpeg 从 MKV 提取 PGS，按原有坐标显示位图字幕。 |

播放器会自动选择可用字幕，先尝试外挂，再尝试内嵌轨。同组内优先尝试标记为 `default=True` 的轨道。文字和 PGS 字幕都支持 −600 至 +600 秒的延迟调整，正数表示晚显示。字号可设为 50% 至 200%，仅应用于无样式的文字字幕。

### 显示 MKV 内嵌 PGS 字幕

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

## 快捷键

焦点在播放器上时快捷键生效，滑块、输入框和下拉菜单保留各自的键盘操作。

| 按键 | 操作 |
| --- | --- |
| `Space`（空格） / `K` | 播放或暂停 |
| `←` / `→` | 后退或前进 5 秒 |
| `Ctrl+←` / `Ctrl+→` | 后退或前进 30 秒 |
| `↑` / `↓` | 增减 5 个百分点的音量 |
| `F` / `M` | 切换全屏或静音 |
| `A` / `S` | 循环切换音轨或字幕 |
| `[` / `]` | 降低或提高 0.25 倍速 |
| `Z` / `X` | 减少或增加 0.1 秒字幕延迟 |
| `I` | 打开或关闭设置 |
| `D` | 打开或关闭实时流信息 |
| `P` / `N` | 播放上一集或下一集，需宿主提供对应回调 |
| `Esc` | 退出全屏或关闭播放器 |

右键可复制画面或播放时间。剪贴板需要 HTTPS 或 localhost 环境。截图需要 FFmpeg，最大分辨率为 1920 × 1080。

### 实时流信息

传输速率（MB/s）只统计服务端发送的数据，不含远程直接播放流量。视频码率（Mb/s）由浏览器估算。

## 接入 NiceGUI

每页创建一个播放器。默认拒绝本地文件和远程地址。同步回调 `allow_local(path)` 仅在允许访问时返回 `True`。解析前的绝对路径和解析后的真实路径都要通过检查，指针和字幕也一样。回调会在工作线程和事件循环中执行，请避免阻塞。远程地址使用 `allow_remote` 授权。

`await player.track_counts(media)` 返回 `(音轨数, 字幕轨数)`。远程媒体或无法探测时返回 `None`。轨道统计、字幕探测和 `open()` 共用同一个 `ResolvedMedia`。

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

### 宿主配置

- **媒体与会话范围。** 使用私密的 `storage_secret` 为浏览器会话签名。处理不可信路径时，仅允许访问`allow_local` 授权的文件，同一浏览器会话内的标签页可共享有效媒体地址。切换文件或关闭播放器后，旧媒体和 PGS 地址失效。用 `PlayerAwareGZipMiddleware` 避免对播放器输出的媒体流执行 GZip 压缩。
- **相邻集。** 在 `open()` 中传入无参数的 `previous` 和 `following` 回调，支持同步或异步函数。播放器仅显示已配置回调的入口。
- **文案、偏好与全屏。** 传入 `language="en"`、`"zh-Hans"`、`"zh-Hant"`、`"ja"`、`"ko"` 或 `"es"`，即可使用内置的英语、简体中文、繁体中文、日语、韩语或西班牙语文案。`translate(key)` 仍可用于覆盖单个文案，并以所选语言作为回退。用 `subtitle_font_scale` 恢复初始字号，用 `on_subtitle_font_scale(percent)` 保存调整。默认使用浏览器全屏，原生窗口宿主可以通过 `on_fullscreen(enabled)` 管理窗口全屏。 调用 `player.set_language("zh-Hans")` 后，下次 `open()` 会使用简体中文，并保留自定义翻译。

修改本地授权范围后调用 `player.refresh_permissions()`。已解析的对象会失效，播放器会关闭失去授权的视频并移除失去授权的字幕。撤销远程播放请调用 `await player.close()`。

`MDCPlayer(allow_remote=check)` 接受同步或异步函数，参数是初始 HTTP(S) 或 RTSP 地址，包括从指针文件解析出的地址。只有返回 `True` 才放行。省略回调时默认拒绝远程播放。重定向和嵌套资源仍需宿主单独限制出站访问。HTTP(S) 探测结果缓存 60 秒，RTSP 不跨会话缓存。

通过 `from mdc_player import set_remux_limit` 导入后，调用 `set_remux_limit(4)` 将整个进程的并发重封装数限制在 4 个。超额请求返回 HTTP 503，已有流继续播放。`set_remux_limit(None)` 恢复默认的不限并发。探测、截图和字幕提取不计入此限制。

## 构建与排查打包文件

正式导入边界只有 `src/mdc_player`。`examples/` 和 `tests/` 是开发文件，
构建时不要把它们作为数据目录复制进去。仓库已提供 PyInstaller 配置：

```sh
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_native_window.spec
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_web.spec
```

Nuitka 要以单个示例作为入口，并阻止它继续查找这些目录：

```sh
python -m nuitka --standalone --onefile --include-package-data=mdc_player \
  --nofollow-import-to=examples --nofollow-import-to=tests \
  examples/demo_native_window.py
```

构建 `demo_web.py` 时还要增加
`--nofollow-import-to=pywebview --nofollow-import-to=webview`。不要使用
`--include-data-dir=examples` 或 `--include-data-dir=tests`。构建后检查产物，
确认不包含 `examples/`、`tests/` 或 `test.mkv`。Windows PowerShell 可运行：

```powershell
Get-ChildItem -Recurse dist | Where-Object FullName -match '\\(examples|tests)\\|test\.mkv$'
```

没有输出才是正常结果。

## 验证

浏览器播放已在 Windows 10、Chrome、Python 3.12、NiceGUI 3.10.0 和 FFmpeg 9.1 环境下验证，覆盖直接播放、双音轨、章节、文字与 PGS 字幕，以及 MPEG-TS 跳转。FFmpeg 测试还覆盖 MP4、MKV、TS 和 M2TS 中的 H.264、HEVC 异常时间戳修复。安装后可运行以下离线测试。

```sh
python -m unittest discover -s tests
```

安装 Chrome、FFmpeg 和 ffprobe 后，在仓库根目录运行以下浏览器测试，验证带字幕截图、信息面板拖动、增长文件和预分配文件的检测、跳转与自动续播。

```sh
python -m pip install ".[browser-tests]"
python tests/subtitle_browser_smoke.py
python tests/download_smoke.py
```

[basic.py](../examples/basic.py) · [advanced.py](../examples/advanced.py) · [MIT](../LICENSE)

## 赞助

本项目无需捐助。[订阅 MDC](https://www.mvdc.top) 就是对项目最好的支持。

## 常见问题

### 怎么在 NiceGUI 应用中播放本地视频？

安装 MDC Player 后，在 NiceGUI 的异步回调中把文件路径传给 `play()`。文件须位于服务端，也可以使用服务端能读取的 Windows UNC 路径。见[快速开始](#快速开始)。

### 播放 MKV 文件时能避免重新编码视频吗？

可以，前提是浏览器支持原视频编码。FFmpeg 可以在重封装时直接复制视频流，音频仍可能需要转换。见[播放格式与兼容性](#播放格式与兼容性)。

### 怎么在 NiceGUI 中显示 PGS 字幕？

对于 MKV 内嵌的 PGS 字幕，将视频路径和字幕轨的绝对流索引传给 `PlaybackSubtitle`，并设置 `absolute_stream=True` 和 `format="pgs"`。FFmpeg 会提取图形字幕。见[字幕支持](#字幕支持)。

### 远程视频流支持 GPU 转码吗？

不支持。只有完整的本地文件可以转码，每个服务进程最多同时转码一路视频。视频解码由 CPU 完成。
