# MDC Player

[English](README.md) · [简体中文](README.zh-Hans.md) · **繁體中文** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Español](README.es.md)

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

MDC Player 是獨立的 NiceGUI 本機影片播放器，支援瀏覽器直接播放、FFmpeg 重新封裝、多音軌、文字與 PGS 字幕、章節跳轉及自訂控制列。

## 快速開始

請使用 Python 3.12。將瀏覽器支援的 `demo.mp4` 放在專案根目錄，並在該目錄執行以下指令。直接播放無須安裝 FFmpeg。

```sh
python -m pip install .
python examples/basic.py
```

開啟[範例頁面](http://127.0.0.1:18081)，按一下 **Play** 開始播放。按 **Esc** 或點選 **Close** 關閉播放器。

## 播放格式與相容性

| 播放方式 | 副檔名 | 使用條件 |
| --- | --- | --- |
| 優先由瀏覽器直接播放 | `.mp4`、`.m4v`、`.webm` | 取決於瀏覽器是否支援容器與編解碼器。相容的檔案可在未安裝 FFmpeg 時播放。 |
| 按需重新封裝為分段 MP4（fMP4） | `.mkv`、`.mp4`、`.m4v`、`.webm`、`.mov`、`.avi`、`.ts`、`.m2ts` | 需要 `ffmpeg` 和 `ffprobe`。FFmpeg 必須能將原始視訊串流封裝至 fMP4，瀏覽器也須支援原視訊編碼。 |

直接播放發生解碼或來源錯誤時，播放器可從最後的播放位置以所選音軌重新封裝一次。重新封裝可用時，可選擇**設定（Settings）→ 音軌（Audio）→ 直接播放（Direct）**切回原始檔案。HEVC 播放取決於瀏覽器、作業系統與裝置。

## 音軌、章節與進度

- 在**設定**中切換偵測到的音軌。重新封裝時會保留單聲道或雙聲道 AAC-LC，其他音訊格式或聲道配置會轉為雙聲道 AAC，並直接複製原始視訊串流。設定中會顯示播放方式、目前音軌，以及可讀取的視訊編碼、解析度、HDR 格式和位元率。
- 進度列對應整部影片。有章節標記時，可透過選單直接跳轉。重新封裝播放會優先使用同一音軌已緩衝且可定位的區間。需要新分段時，會從關鍵影格開始，必要時以靜音預播放到指定位置，再恢復播放或暫停狀態、音量、靜音與倍速。
- 如果 FFmpeg 的 `dts2pts` 濾鏡支援相應編碼，重新封裝時可修復部分 H.264 和 HEVC 影片的異常時間戳記。

### 試用音軌切換與章節跳轉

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

播放器會優先嘗試外掛字幕，再嘗試內嵌軌。同組優先嘗試標記為 `default=True` 的軌道。可在字幕選單選擇**關閉（Off）**。文字與 PGS 字幕都能調整 −600 至 +600 秒的延遲，正值表示較晚顯示。字級可設定為 50% 至 200%，僅套用至無樣式的文字字幕。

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

## 控制列與快速鍵

點擊畫面或播放按鈕可播放、暫停。控制列顯示播放時間，並提供音量、倍速（0.5×–3×）、全螢幕及設定。播放器取得焦點時可用快速鍵，滑桿、輸入框與下拉選單保留原有的鍵盤操作。

| 按鍵 | 操作 |
| --- | --- |
| `Space`（空白鍵） | 播放或暫停 |
| `←` / `→` | 後退或前進 5 秒 |
| `Ctrl+←` / `Ctrl+→` | 後退或前進 30 秒 |
| `↑` / `↓` | 增減 5 個百分點的音量 |
| `F` / `M` | 切換全螢幕或靜音 |
| `A` / `S` | 循環切換音軌或字幕 |
| `[` / `]` | 降低或提高 0.25 倍速 |
| `Z` / `X` | 減少或增加 0.1 秒字幕延遲 |
| `I` | 開啟或關閉設定 |
| `P` / `N` | 播放上一集或下一集，須由宿主提供對應回呼 |
| `Esc` | 離開全螢幕或關閉播放器 |

## 整合 NiceGUI

每個頁面各建立一個播放器。媒體根目錄預設為目前的工作目錄。可透過 `MDCPlayer(ffmpeg=..., ffprobe=...)` 指定工具路徑。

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

### 宿主設定

- **媒體與工作階段範圍。** 使用私密的 `storage_secret` 為瀏覽器工作階段簽章。只提供 `root` 下已授權的本機檔案，同一瀏覽器工作階段內的分頁可共用有效的媒體網址。切換檔案或關閉播放器後，舊媒體及 PGS 網址會失效。以 `PlayerAwareGZipMiddleware` 避免對播放器輸出的媒體串流使用 GZip 壓縮。
- **相鄰集數。** 在 `open()` 傳入不帶參數的 `previous` 和 `following` 回呼，支援同步及非同步函式。播放器只顯示已有回呼的操作入口。
- **介面文字、偏好與全螢幕。** 用 `translate(key)` 提供介面文字，缺少翻譯時採用英文。用 `subtitle_font_scale` 還原初始字級，以 `on_subtitle_font_scale(percent)` 儲存變更。預設使用瀏覽器全螢幕，使用原生視窗的宿主可透過 `on_fullscreen(enabled)` 管理視窗全螢幕。

## 測試

瀏覽器播放已在 Windows 10、Chrome、Python 3.12、NiceGUI 3.10.0 和 FFmpeg 9.1 上驗證，涵蓋直接播放、雙音軌、章節、文字與 PGS 字幕，以及 MPEG-TS 跳轉。FFmpeg 測試也涵蓋 MP4、MKV、TS、M2TS 中 H.264 與 HEVC 的異常時間戳記修復。安裝後可執行以下離線測試。

```sh
python -m unittest discover -s tests
```

[basic.py](examples/basic.py) · [advanced.py](examples/advanced.py) · [MIT](LICENSE)

## 贊助

本專案無需捐助。[訂閱 MDC](https://www.mvdc.top) 就是對專案最好的支持。
