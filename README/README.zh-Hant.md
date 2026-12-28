# MDC Player – 適用於 NiceGUI 的進階 Python 網頁影片播放器

> 本頁內容可能落後於[英文版](../README.md)。

[English](../README.md) · [简体中文](README.zh-Hans.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

[![MDC Player v0.2.0](https://img.shields.io/badge/MDC%20Player-v0.2.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

MDC Player 是基於 Web 的獨立 NiceGUI 影片播放器，支援瀏覽器直接播放、FFmpeg 重新封裝、多音軌、文字與 PGS 字幕、章節跳轉及自訂控制列。

MDC Player 是 [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture) 的開源元件。

![](screenshot1.jpg)

## 快速開始

請使用 Python 3.12+。將瀏覽器支援的 `demo.mp4` 放在專案根目錄，並在該目錄執行以下指令。直接播放無須安裝 FFmpeg。

```sh
python -m pip install .
python examples/basic.py
```

開啟[範例頁面](http://127.0.0.1:18081)。

在 NiceGUI 非同步回呼中，向 `play()` 傳入可信的本機檔案路徑、Windows UNC 路徑、HTTP(S) 或 RTSP 位址。URL 請用字串。相對路徑從工作目錄解析，執行服務的帳戶需有共用目錄的讀取權限。`ui.run()` 需設定 `storage_secret`。重複呼叫會重用並傳回目前頁面的播放器。處理使用者輸入時，請用 `MDCPlayer(allow_local=check)` 限制檔案範圍，並另行驗證遠端位址。

```python
from mdc_player import play

async def start():
    await play("demo.mp4")
    # await play(r"\\nas\media\movie.mkv")
    # await play("https://media.example/video.mp4", allow_remote=True)
    # await play("rtsp://camera.example/live", allow_remote=True)
```

### 示範程式的介面語言

網頁版和原生視窗版預設使用英語。播放前可從下拉選單切換語言，也可透過 `--language` 指定。請在專案根目錄選一條指令執行。原生視窗版需先執行 `python -m pip install ".[native]"`。從原始碼啟動時，兩者都優先使用專案內的 `src`。

```sh
python examples/demo_web.py --language zh-Hant
python examples/demo_native_window.py --language zh-Hant
```

兩個範例都可在沒有 FFmpeg 時啟動。`examples/test.mkv` 可能需要轉碼；請安裝 `ffmpeg` 和 `ffprobe`。範例僅供本機單人使用：探測前會將輸入限制在啟動檔案所在目錄（無法使用時改用工作目錄）。請勿作為多人服務部署，遠端網址須在啟動時指定。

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

> 僅允許可信任的來源。`allow_remote` 只檢查初始網址。請在網路層限制 FFmpeg 和 ffprobe 的對外連線，避免重新導向或 DNS 變更導致連線至未授權的目的地。不支援內含帳號密碼的 HTTP(S) 網址及遠端播放清單。範例的輸入欄會隱藏啟動網址，但瀏覽器直接播放 HTTP(S) 媒體時仍可看到實際網址。

遠端來源預設停用，必須由宿主明確允許。即使由瀏覽器直接播放，工具可用時伺服器也會探測媒體。

`MDCPlayer.open()` 也支援 `http://` 與 `https://` 媒體 URL。瀏覽器支援的 MP4、M4V 與 WebM 會直接播放；其他 HTTP 媒體透過 FFmpeg 讀取。`rtsp://` 一律由 FFmpeg 重新封裝，RTSP 位址不會暴露給瀏覽器。

使用 `await player.open("camera.strm")` 開啟 UTF-8 指標檔。第一個非空白、非註解行指定網址或本機檔案。相對路徑以各層指標所在目錄為準。每個檔案上限為 64 KiB，最多 8 層，禁止循環參照。

```text
https://media.example/video.mp4
```


### 邊下載邊播放

沿用原本的單一路徑呼叫，傳入磁碟上實際存在的媒體檔名，保留暫存副檔名。邊下載邊播放需要安裝 FFmpeg 和 ffprobe。

可辨識 `.part`、`.crdownload`、`.downloading`、`.!qB` 和 `.td`。若旁邊有同名的 `.aria2` 控制檔，請開啟媒體檔案本身。索引位於尾端的 MP4 可能要等索引下載完成才能播放。

可播放範圍是估計值，不代表下載進度。遇到缺口時，播放器會等資料補齊後自動繼續播放。

### 試用音軌切換與章節跳轉

重新封裝時會保留單聲道或雙聲道 AAC-LC，其他音訊格式或聲道配置會轉為雙聲道 AAC，並直接複製原始視訊串流。

先停止基本範例，確認系統能透過 `PATH` 找到 `ffmpeg` 和 `ffprobe`。以下指令會產生一段有兩條音軌、兩個章節的測試影片，再啟動進階範例。若要使用自己的 `demo.mkv`，請略過第一行。

```sh
python tests/remux_smoke.py
python examples/advanced.py
```

## 字幕支援

| 字幕來源 | 支援說明 |
| --- | --- |
| 外掛 SRT 與 WebVTT | 支援 `.srt` 和 `.vtt`。SRT 會轉為 WebVTT，此過程不需要 FFmpeg。 |
| 外掛 ASS 與 SSA | 使用 FFmpeg 轉為 WebVTT。轉換時可能遺失部分 ASS/SSA 樣式與特效。 |
| 內嵌文字字幕 | 透過 FFmpeg 從 MKV、MP4 或 M4V 擷取所選文字軌。 |
| 內嵌 PGS | 透過 FFmpeg 從 MKV 擷取 PGS，依原始座標呈現點陣圖字幕。 |

播放器會優先嘗試外掛字幕，再嘗試內嵌軌。同組優先嘗試標記為 `default=True` 的軌道。文字與 PGS 字幕都能調整 −600 至 +600 秒的延遲，正值表示較晚顯示。字級可設定為 50% 至 200%，僅套用至無樣式的文字字幕。

宿主透過 `open(..., subtitles=...)` 傳入選定的字幕軌。內嵌字幕的 `path` 使用目前影片，`stream` 可填寫從零開始的字幕相對索引。若使用容器絕對串流索引，請設定 `absolute_stream=True`。PGS 須使用絕對索引，並設定 `format="pgs"`。下例假設素材存在，且內嵌字幕的索引與範例相符。

```python
from mdc_player import PlaybackSubtitle


async def play_demo(player):
    await player.open(
        "demo.mkv",
        subtitles=[
            PlaybackSubtitle("demo.srt", "外掛 SRT"),
            PlaybackSubtitle("demo.mkv", "內嵌文字", stream=0),
            PlaybackSubtitle("demo.mkv", "PGS", stream=4, absolute_stream=True, format="pgs"),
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
| `P` / `N` | 播放上一集或下一集，須由宿主提供對應回呼 |
| `Esc` | 離開全螢幕或關閉播放器 |

按右鍵可複製畫面或播放時間。剪貼簿需要 HTTPS 或 localhost 環境。擷取畫面需要 FFmpeg，最高解析度為 1920 × 1080。

### 即時串流資訊

傳輸速率（MB/s）只計算伺服器送出的資料，不含直接播放遠端媒體的流量。影片位元率（Mb/s）由瀏覽器估算。

## 整合 NiceGUI

每頁建立一個播放器。預設拒絕本機檔案和遠端網址。同步回呼 `allow_local(path)` 僅在允許存取時回傳 `True`。解析前的絕對路徑與解析後的實際路徑都要通過檢查，包括指標和字幕。回呼可能在工作執行緒和事件迴圈執行，請避免阻塞。遠端網址由 `allow_remote` 授權。

`await player.track_counts(media)` 會傳回 `(音軌數, 字幕軌數)`。遠端媒體或無法偵測時傳回 `None`。軌道統計、字幕偵測及 `open()` 共用同一個 `ResolvedMedia`。

```python
from pathlib import Path
from secrets import token_urlsafe

from nicegui import ui
from mdc_player import MDCPlayer, PlayerAwareGZipMiddleware


@ui.page("/")
def index():
    folder = Path.cwd().resolve()
    player = MDCPlayer(allow_local=lambda path: path.is_relative_to(folder))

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

### 宿主設定

- **媒體與工作階段範圍。** 使用私密的 `storage_secret` 簽署瀏覽器工作階段。只有 `allow_local` 授權的檔案可供播放。同一工作階段中的分頁可共用有效的媒體網址。切換或關閉影片後，舊的媒體與 PGS 網址會失效。使用 `PlayerAwareGZipMiddleware` 避免壓縮媒體串流。
- **相鄰集數。** 在 `open()` 傳入不帶參數的 `previous` 和 `following` 回呼，支援同步及非同步函式。播放器只顯示已有回呼的操作入口。
- **介面文字、偏好與全螢幕。** 傳入 `language="en"`、`"zh-Hans"`、`"zh-Hant"`、`"ja"`、`"ko"` 或 `"es"`，即可使用內建的英語、簡體中文、繁體中文、日語、韓語或西班牙語介面文字。`translate(key)` 仍可用來覆寫單一介面文字，並以所選語言作為後備。用 `subtitle_font_scale` 還原初始字級，以 `on_subtitle_font_scale(percent)` 儲存變更。預設使用瀏覽器全螢幕，使用原生視窗的宿主可透過 `on_fullscreen(enabled)` 管理視窗全螢幕。 呼叫 `player.set_language("zh-Hant")` 後，下次 `open()` 會使用繁體中文，並保留自訂翻譯。

變更本機權限後呼叫 `player.refresh_permissions()`。已解析的物件會失效，播放器會關閉未授權的影片並移除未授權的字幕。停止遠端播放請呼叫 `await player.close()`。

`MDCPlayer(allow_remote=check)` 接受同步或非同步函式，參數為初始 HTTP(S) 或 RTSP 網址，包含指標檔案中的網址。僅回傳 `True` 時允許。省略回呼時預設停用遠端播放。重新導向和巢狀資源仍需另行限制對外連線。HTTP(S) 探測結果快取 60 秒，RTSP 不跨工作階段快取。

使用 `from mdc_player import set_remux_limit` 匯入後，呼叫 `set_remux_limit(4)` 將整個處理程序的並行重封裝數限制為 4。超額請求回傳 HTTP 503，現有串流繼續播放。`set_remux_limit(None)` 恢復預設的無上限模式。探測、擷取畫面及字幕擷取不計入此限制。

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

瀏覽器播放已在 Windows 10、Chrome、Python 3.12、NiceGUI 3.10.0 和 FFmpeg 9.1 上驗證，涵蓋直接播放、雙音軌、章節、文字與 PGS 字幕，以及 MPEG-TS 跳轉。FFmpeg 測試也涵蓋 MP4、MKV、TS、M2TS 中 H.264 與 HEVC 的異常時間戳記修復。安裝後可執行以下離線測試。

```sh
python -m unittest discover -s tests
```

安裝 Chrome、FFmpeg 和 ffprobe 後，在儲存庫根目錄執行以下瀏覽器測試，驗證含字幕截圖、資訊面板拖曳、檔案增長與預先配置空間的偵測、跳轉及自動續播。

```sh
python -m pip install ".[browser-tests]"
python tests/subtitle_browser_smoke.py
python tests/download_smoke.py
```

[basic.py](../examples/basic.py) · [advanced.py](../examples/advanced.py) · [MIT](../LICENSE)

## 贊助

本專案無需捐助。[訂閱 MDC](https://www.mvdc.top) 就是對專案最好的支持。
