# MDC Player · Web Components + Starlette

[English](../README.md) · **简体中文** · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

[![MDC Player v0.3.0](https://img.shields.io/badge/MDC%20Player-v0.3.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

同一个 Web Component 可直接播放浏览器支持的 URL，也可连接 Starlette 媒体服务，使用 FFmpeg 转封装、转码、切换音轨和加载字幕。

MDC Player 是 [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture) 的开源组件。

![MDC Player 播放界面中的字幕和音轨切换控件](screenshot1.jpg)

## 快速开始

```html
<script type="module" src="/assets/mdc-player.js"></script>
<mdc-player src="/movies/demo.mp4" controls language="zh-Hans"></mdc-player>
```

[mdc-player.js](../src/mdc_player/frontend/mdc-player.js) · [static.html](../examples/static.html)

播放中修改 `language` 会立即更新控件文案，保留播放进度、音轨和字幕选择。`muted` 属性、`player.muted` 和静音按钮同步，移除属性即可取消静音。

在仓库根目录运行示例，打开 http://127.0.0.1:18081。仅供本机使用，请传入可信文件。

```sh
python -m pip install ".[demo]"
python examples/demo_web.py --language zh-Hans "demo.mp4" "next.mkv"
```

```sh
python -m pip install ".[native]"
python examples/demo_native_window.py --language zh-Hans "demo.mp4"
```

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

远程播放需要显式配置 allow_remote 和 FFmpeg。请在网络层限制出站访问及重定向。本地 .strm 指针逐层校验。

### 边下边播

安装 FFmpeg 和 ffprobe 后，直接传入正在下载的媒体文件路径即可。请保留 `.part` 等临时后缀。

支持识别 `.part`、`.crdownload`、`.downloading`、`.!qB` 和 `.td`。如果旁边有同名 `.aria2` 控制文件，请打开媒体文件本身。索引在尾部的 MP4 可能要等索引下载后才能播放。

可播范围是估算值，不代表下载进度。播放遇到缺口时会等待数据补齐后自动继续。

### 切换音轨与跳转章节

重封装时保留单声道或双声道的 AAC-LC 音轨，其他音频格式或声道布局转换为双声道 AAC，视频流直接复制。

先停止基础示例，确保能从 `PATH` 找到 `ffmpeg` 和 `ffprobe`。以下命令会生成一段含两条音轨、两个章节的测试视频，然后启动高级示例。若已有自己的 `demo.mkv`，跳过第一条命令。

```sh
python tests/remux_smoke.py
python examples/demo_web.py demo.mkv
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

宿主通过 `register(..., subtitles=...)` 传入已选好的字幕轨。内嵌字幕的 `path` 填当前视频，`stream` 可使用从零开始的字幕相对序号。使用容器绝对流索引时需设置 `absolute_stream=True`。PGS 必须使用绝对流索引，并设置 `format="pgs"`。下例假设素材存在且内嵌字幕索引与示例相符。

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
| `P` / `N` | 上一集 / 下一集 (`previous` → `mdcprevious`, `next` → `mdcnext`) |
| `Esc` | 退出全屏或关闭播放器 (`closable` → `mdcclose`) |

右键可复制画面或播放时间。剪贴板需要 HTTPS 或 localhost 环境。原生模式使用 Canvas 按原始分辨率截取同源视频，跨域视频可能无法截图。MDC 模式使用 FFmpeg 截图，最大分辨率为 1920 × 1080。

### 实时流信息

传输速率（MB/s）统计媒体服务端发送的数据。视频码率（Mb/s）由浏览器估算。

## HTTP API · ASGI

在宿主应用挂载 MediaServer。校验会话权限后注册文件，为 handle.url 补上公开挂载前缀，关闭时撤销授权。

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

每个新句柄都要先请求 `GET info`，确认 `remux=true` 后再请求 `GET stream`。提前请求流会返回 HTTP 410。组件会自动处理这一顺序。

`await server.revoke(handle)` · [Starlette](../examples/starlette_demo.py)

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

将 `ffmpeg` 和 `ffprobe` 加入 `PATH`。`component_smoke.py` 使用 Playwright Chromium。`subtitle_browser_smoke.py` 和 `download_smoke.py` 需要单独安装 Google Chrome。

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

## 赞助

本项目无需捐助。[订阅 MDC](https://www.mvdc.top) 就是对项目最好的支持。

## 常见问题

### 播放 MKV 文件时能避免重新编码视频吗？

可以，前提是浏览器支持原视频编码。FFmpeg 可以在重封装时直接复制视频流，音频仍可能需要转换。见[播放格式与兼容性](#播放格式与兼容性)。
