# MDC Player · Web Components + Starlette

> 本頁內容可能落後於[英文版](../README.md)。

[English](../README.md) · [简体中文](README.zh-Hans.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

[![MDC Player v0.3.0](https://img.shields.io/badge/MDC%20Player-v0.3.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

同一個 Web Component 可直接播放瀏覽器支援的 URL，也可連接 Starlette 媒體服務，透過 FFmpeg 重新封裝、轉碼、切換音軌與載入字幕。

MDC Player 是 [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture) 的開源元件。

![](screenshot1.jpg)

## 快速開始

```html
<script type="module" src="/assets/mdc-player.js"></script>
<mdc-player src="/movies/demo.mp4" controls language="zh-Hant"></mdc-player>
```

[mdc-player.js](../src/mdc_player/frontend/mdc-player.js) · [static.html](../examples/static.html)

播放時變更 `language` 會立即更新控制項文字，保留播放進度、音軌和字幕選擇。`muted` 屬性、`player.muted` 和靜音按鈕保持同步，移除屬性即可取消靜音。

從專案根目錄執行範例，開啟 http://127.0.0.1:18081。僅供本機使用，請傳入可信任的檔案。

```sh
python -m pip install ".[demo]"
python examples/demo_web.py --language zh-Hant "demo.mp4" "next.mkv"
```

```sh
python -m pip install ".[native]"
python examples/demo_native_window.py --language zh-Hant "demo.mp4"
```

## 播放格式與相容性

本機 FFmpeg 功能需要 `ffmpeg` 和 `ffprobe` 的 `-protocols` 輸出均包含 `fd`。相容檔案不需要這兩個工具即可直接播放。

| 播放方式 | 副檔名 | 使用條件 |
| --- | --- | --- |
| 優先由瀏覽器直接播放 | `.mp4`、`.m4v`、`.webm` | 取決於瀏覽器是否支援容器與編解碼器。相容的檔案可在未安裝 FFmpeg 時播放。 |
| 按需重新封裝為分段 MP4（fMP4） | `.mkv`、`.mp4`、`.m4v`、`.webm`、`.mov`、`.avi`、`.ts`、`.m2ts` | 需要 `ffmpeg` 和 `ffprobe`。FFmpeg 必須能將原始視訊串流封裝至 fMP4，瀏覽器也須支援原視訊編碼。 |

**完整本機檔案的預設播放優先順序:** 瀏覽器直接播放 → FFmpeg 重新封裝（不重新編碼視訊）→ GPU 硬體視訊轉碼 → CPU 軟體視訊轉碼（`libx264`）。

已知直接播放有相容性問題時，可直接重新封裝。重新封裝可視需要轉換音訊，但不會變更視訊編碼。

**即時視訊轉碼（僅完整本機檔案）。** 優先直接播放；解碼失敗或有視訊軌卻無畫面時，先嘗試重新封裝。若仍無法播放，FFmpeg 邊轉邊輸出 H.264 和雙聲道 AAC 的分段 MP4，不儲存轉碼檔案。伺服器按需試編碼，偵測 NVIDIA NVENC、Intel QSV、AMD AMF 和 Apple VideoToolbox；優先使用可用的硬體編碼器，不可用或失敗時改用 `libx264`（若已安裝）。解碼仍由 CPU 執行。跳到緩衝區外會從目標位置重新轉碼。需要 `ffmpeg` 和 `ffprobe`，不適用於未完成的下載或 HTTP(S)/RTSP 來源。每個伺服器程序最多同時執行一路視訊轉碼，亦計入 `set_remux_limit`。編碼速度不足時，4K 播放仍可能緩衝。

HEVC 播放取決於瀏覽器、作業系統與裝置。

### 遠端 URL、RTSP 與 `.strm`

遠端播放需要設定 allow_remote 和 FFmpeg。請限制對外連線與重新導向。本機 .strm 指標會逐層驗證。

### 邊下載邊播放

沿用原本的單一路徑呼叫，傳入磁碟上實際存在的媒體檔名，保留暫存副檔名。邊下載邊播放需要安裝 FFmpeg 和 ffprobe。

可辨識 `.part`、`.crdownload`、`.downloading`、`.!qB` 和 `.td`。若旁邊有同名的 `.aria2` 控制檔，請開啟媒體檔案本身。索引位於尾端的 MP4 可能要等索引下載完成才能播放。

可播放範圍是估計值，不代表下載進度。遇到缺口時，播放器會等資料補齊後自動繼續播放。

### 試用音軌切換與章節跳轉

重新封裝時會保留單聲道或雙聲道 AAC-LC，其他音訊格式或聲道配置會轉為雙聲道 AAC，並直接複製原始視訊串流。

先停止基本範例，確認系統能透過 `PATH` 找到 `ffmpeg` 和 `ffprobe`。以下指令會產生一段有兩條音軌、兩個章節的測試影片，再啟動進階範例。若要使用自己的 `demo.mkv`，請略過第一行。

```sh
python tests/remux_smoke.py
python examples/demo_web.py demo.mkv
```

## 字幕支援

| 字幕來源 | 支援說明 |
| --- | --- |
| 外掛 SRT 與 WebVTT | 支援 `.srt` 和 `.vtt`。SRT 會轉為 WebVTT，此過程不需要 FFmpeg。 |
| 外掛 ASS 與 SSA | 使用 FFmpeg 轉為 WebVTT。轉換時可能遺失部分 ASS/SSA 樣式與特效。 |
| 內嵌文字字幕 | 透過 FFmpeg 從 MKV、MP4 或 M4V 擷取所選文字軌。 |
| 內嵌 PGS | 透過 FFmpeg 從 MKV 擷取 PGS，依原始座標呈現點陣圖字幕。 |

播放器會優先嘗試外掛字幕，再嘗試內嵌軌。同組優先嘗試標記為 `default=True` 的軌道。文字與 PGS 字幕都能調整 −600 至 +600 秒的延遲，正值表示較晚顯示。字級可設定為 50% 至 200%，僅套用至無樣式的文字字幕。

宿主透過 `register(..., subtitles=...)` 傳入選定的字幕軌。內嵌字幕的 `path` 使用目前影片，`stream` 可填寫從零開始的字幕相對索引。若使用容器絕對串流索引，請設定 `absolute_stream=True`。PGS 須使用絕對索引，並設定 `format="pgs"`。下例假設素材存在，且內嵌字幕的索引與範例相符。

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

## 快速鍵

播放器取得焦點時可用快速鍵，滑桿、輸入框與下拉選單保留原有的鍵盤操作。

| 按鍵 | 操作 |
| --- | --- |
| `Space`（空白鍵） / `K` | 播放或暫停 |
| `←` / `→` | 後退或前進 5 秒 |
| `Ctrl+←` / `Ctrl+→` | 後退或前進 30 秒 |
| `↑` / `↓` | 增減 5 個百分點的音量 |
| `F` / `M` | 切換全螢幕或靜音 |
| `A` / `S` | 循環切換音軌或字幕 |
| `[` / `]` | 降低或提高 0.25 倍速 |
| `Z` / `X` | 減少或增加 0.1 秒字幕延遲 |
| `I` | 開啟或關閉設定 |
| `D` | 開啟或關閉即時串流資訊 |
| `P` / `N` | 上一集 / 下一集 (`previous` → `mdcprevious`, `next` → `mdcnext`) |
| `Esc` | 離開全螢幕或關閉播放器 (`closable` → `mdcclose`) |

按右鍵可複製畫面或播放時間。剪貼簿需要 HTTPS 或 localhost 環境。原生模式透過 Canvas 以原始解析度擷取同源影片，跨來源影片可能無法擷取。MDC 模式使用 FFmpeg，最高解析度為 1920 × 1080。

### 即時串流資訊

傳輸速率（MB/s）統計媒體伺服器送出的資料。影片位元率（Mb/s）由瀏覽器估算。

## HTTP API · ASGI

在宿主程式掛載 MediaServer。驗證工作階段權限後註冊檔案，為 handle.url 加上公開掛載路徑，關閉時撤銷授權。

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

每個新控制代碼都要先請求 `GET info`，確認 `remux=true` 後再請求 `GET stream`。提前請求串流會收到 HTTP 410。元件會自動處理此順序。

`await server.revoke(handle)` · [Starlette](../examples/starlette_demo.py)

## 建置與排查封裝檔案

正式匯入邊界只有 `src/mdc_player`。`examples/` 和 `tests/` 是開發檔案，
建置時不要把它們當成資料目錄複製進去。倉庫已提供 PyInstaller 設定：

```sh
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_native_window.spec
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_web.spec
```

Nuitka 應以單一範例作為入口，並阻止它繼續尋找這些目錄：

```sh
python -m nuitka --standalone --onefile --include-package-data=mdc_player \
  --nofollow-import-to=examples --nofollow-import-to=tests \
  examples/demo_native_window.py
```

建置 `demo_web.py` 時還要加入
`--nofollow-import-to=pywebview --nofollow-import-to=webview`。不要使用
`--include-data-dir=examples` 或 `--include-data-dir=tests`。建置後檢查產物，
確認不包含 `examples/`、`tests/` 或 `test.mkv`。Windows PowerShell 可執行：

```powershell
Get-ChildItem -Recurse dist | Where-Object FullName -match '\\(examples|tests)\\|test\.mkv$'
```

沒有輸出才是正常結果。

## 測試

將 `ffmpeg` 和 `ffprobe` 加入 `PATH`。`component_smoke.py` 使用 Playwright Chromium。`subtitle_browser_smoke.py` 和 `download_smoke.py` 需要另外安裝 Google Chrome。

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

## 贊助

本專案無需捐助。[訂閱 MDC](https://www.mvdc.top) 就是對專案最好的支持。
