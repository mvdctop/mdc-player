# MDC Player · Web Components + Starlette

> このページの内容は[英語版](../README.md)より古い場合があります。

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · **日本語** · [한국어](README.ko.md) · [Español](README.es.md)

[![MDC Player v0.3.0](https://img.shields.io/badge/MDC%20Player-v0.3.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

Web コンポーネント単体でブラウザー対応の URL を再生できます。Starlette と FFmpeg を組み合わせると、再多重化、変換、音声切り替え、字幕にも対応します。

MDC Player は [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture) のオープンソースコンポーネントです。

![](screenshot1.jpg)

## クイックスタート

```html
<script type="module" src="/assets/mdc-player.js"></script>
<mdc-player src="/movies/demo.mp4" controls language="ja"></mdc-player>
```

[mdc-player.js](../src/mdc_player/frontend/mdc-player.js) · [static.html](../examples/static.html)

再生中に `language` を変更しても、再生位置、音声トラック、字幕の選択を維持したまま操作パネルの表示言語が切り替わります。`muted` 属性、`player.muted`、ミュートボタンは連動します。属性を削除するとミュートが解除されます。

リポジトリのルートで実行し、http://127.0.0.1:18081 を開きます。デモはローカル専用です。信頼できるファイルだけを指定してください。

```sh
python -m pip install ".[demo]"
python examples/demo_web.py --language ja "demo.mp4" "next.mkv"
```

```sh
python -m pip install ".[native]"
python examples/demo_native_window.py --language ja "demo.mp4"
```

## 再生形式と対応条件

ローカルファイルの FFmpeg 機能には、`ffmpeg` と `ffprobe` の `-protocols` に `fd` が必要です。対応ファイルはこれらのツールなしでも直接再生できます。

| 再生方式 | 拡張子 | 条件 |
| --- | --- | --- |
| ブラウザーでの直接再生を優先 | `.mp4`、`.m4v`、`.webm` | ブラウザーがコンテナーとコーデックに対応していれば、FFmpeg なしで再生できます。 |
| 必要に応じてフラグメント化 MP4（fMP4）に再多重化 | `.mkv`、`.mp4`、`.m4v`、`.webm`、`.mov`、`.avi`、`.ts`、`.m2ts` | `ffmpeg` と `ffprobe` が必要です。FFmpeg が映像ストリームを fMP4 に格納でき、ブラウザーが元の映像コーデックをデコードできる必要があります。 |

**ダウンロード済みのローカルファイルの既定の再生優先順位:** ブラウザーで直接再生 → FFmpeg で再多重化（映像は再エンコードしない）→ GPU で映像をハードウェアエンコード → CPU で映像をソフトウェアエンコード（`libx264`）。

直接再生に既知の互換性問題がある場合は、再多重化から開始することがあります。再多重化では必要に応じて音声を変換しますが、映像コーデックは変更しません。

**リアルタイム映像トランスコード（ダウンロード済みのローカルファイルのみ）。** 直接再生を優先し、デコードできない場合や映像が表示されない場合は再多重化を試します。それでも再生できない場合は FFmpeg で H.264 とステレオ AAC に変換しながらフラグメント化 MP4 を配信します。変換ファイルは保存しません。サーバーは必要時に NVIDIA NVENC、Intel QSV、AMD AMF、Apple VideoToolbox を試験し、利用可能なハードウェアエンコーダーを優先します。利用できない場合や失敗時は `libx264`（インストール済みの場合）に切り替えます。デコードは CPU で行います。バッファー外のシークでは変換を再開します。`ffmpeg` と `ffprobe` が必要で、ダウンロード中のファイルや HTTP(S)/RTSP ソースは対象外です。サーバープロセスごとに同時に 1 本までで、`set_remux_limit` の対象です。4K はエンコード速度によりバッファリングが発生します。

HEVC の再生可否はブラウザー、OS、デバイスによって異なります。

### リモート URL、RTSP、`.strm`

リモート再生には allow_remote の設定と FFmpeg が必要です。リダイレクトを含む外向き通信を制限してください。.strm は参照先ごとに検証します。

### ダウンロード中の再生

従来どおり、ディスク上のファイル名を一時拡張子も含めて指定します。ダウンロード中の再生には FFmpeg と ffprobe が必要です。

`.part`、`.crdownload`、`.downloading`、`.!qB`、`.td` を認識します。同名の `.aria2` 制御ファイルがある場合も、メディアファイル本体を開きます。索引が末尾にある MP4 は索引の到着まで再生できない場合があります。

再生可能範囲は推定値で、ダウンロードの進捗率とは異なります。不足しているデータが届くと再生を再開します。

### 音声とチャプターを試す

再多重化ではモノラルまたはステレオの AAC-LC をコピーし、それ以外の音声形式やチャンネル構成はステレオ AAC に変換します。

基本デモを停止し、`ffmpeg` と `ffprobe` に `PATH` が通っていることを確認してください。次のコマンドで音声トラックとチャプターがそれぞれ 2 つあるテスト動画を生成し、応用デモを起動します。手元の `demo.mkv` を使う場合は最初のコマンドを省略してください。

```sh
python tests/remux_smoke.py
python examples/demo_web.py demo.mkv
```

## 字幕の対応形式

| 字幕の種類 | 対応内容 |
| --- | --- |
| 外部 SRT・WebVTT | `.srt` と `.vtt` に対応します。SRT は FFmpeg を使わずに WebVTT に変換します。 |
| 外部 ASS・SSA | FFmpeg で WebVTT に変換します。ASS/SSA のスタイルや効果の一部が失われる場合があります。 |
| 内蔵テキスト字幕 | MKV、MP4、M4V から選択したテキストトラックを FFmpeg で抽出します。 |
| 内蔵 PGS | MKV から FFmpeg で抽出し、元の座標にビットマップ字幕を表示します。 |

外部字幕を内蔵字幕より先に試し、それぞれのグループで `default=True` を優先します。テキストと PGS の表示タイミングは −600 秒から +600 秒まで調整でき、正の値は表示を遅らせます。文字サイズは 50% から 200% まで、スタイルなしのテキスト字幕に適用できます。

ホスト側で選択したトラックを `register(..., subtitles=...)` に渡します。内蔵字幕の `path` には動画ファイルを指定します。`stream` には 0 始まりの字幕ストリームの相対インデックスを指定します。コンテナー内の絶対ストリームインデックスを使う場合は `absolute_stream=True` を設定します。PGS には絶対インデックスと `format="pgs"` が必要です。以下はファイルが存在し、内蔵字幕のインデックスが例と一致する場合のサンプルです。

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

## ショートカット

ショートカットはプレーヤーにフォーカスがあるときに使えます。スライダーや入力欄、選択メニューはそれぞれ通常のキー操作を保持します。

| キー | 操作 |
| --- | --- |
| `Space` / `K` | 再生または一時停止 |
| `←` / `→` | 5 秒戻る・進む |
| `Ctrl+←` / `Ctrl+→` | 30 秒戻る・進む |
| `↑` / `↓` | 音量を 5 パーセントポイント上げる・下げる |
| `F` / `M` | 全画面・ミュートの切り替え |
| `A` / `S` | 音声・字幕トラックの切り替え |
| `[` / `]` | 再生速度を 0.25 倍ずつ下げる・上げる |
| `Z` / `X` | 字幕の遅延を 0.1 秒ずつ減らす・増やす |
| `I` | 設定を開く・閉じる |
| `D` | ストリーム統計を開く・閉じる |
| `P` / `N` | 前・次のエピソード (`previous` → `mdcprevious`, `next` → `mdcnext`) |
| `Esc` | 全画面を終了、またはプレーヤーを閉じる (`closable` → `mdcclose`) |

右クリックで映像や再生時刻をコピーできます。クリップボードの利用には HTTPS または localhost が必要です。ネイティブモードでは Canvas で同一オリジンの動画を元の解像度でキャプチャします。別オリジンの動画では取得できない場合があります。MDC モードでは FFmpeg が必要で、最大解像度は 1920 × 1080 です。

### ストリーム統計

転送速度（MB/s）はメディアサーバーの送信量を表します。映像ビットレート（Mb/s）はブラウザーの推定値です。

## HTTP API · ASGI

アプリに MediaServer をマウントし、セッションの権限を確認してからファイルを登録します。handle.url に公開パスを付け、終了時に登録を解除します。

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

新しいハンドルごとに、まず `GET info` で `remux=true` を確認してから `GET stream` を呼び出してください。先にストリームを要求すると HTTP 410 が返ります。コンポーネントはこの順序で自動的に処理します。

`await server.revoke(handle)` · [Starlette](../examples/starlette_demo.py)

## ビルドとパッケージ内容の確認

正式な import 境界は `src/mdc_player` だけです。`examples/` と `tests/` は
開発用ファイルなので、ビルド時にデータとしてコピーしないでください。
PyInstaller 用の設定ファイルを用意しています。

```sh
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_native_window.spec
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_web.spec
```

Nuitka では 1 つのサンプルだけをエントリーポイントにし、次のディレクトリ
への import 探索を停止します。

```sh
python -m nuitka --standalone --onefile --include-package-data=mdc_player \
  --nofollow-import-to=examples --nofollow-import-to=tests \
  examples/demo_native_window.py
```

`demo_web.py` ではさらに
`--nofollow-import-to=pywebview --nofollow-import-to=webview` を追加します。
`--include-data-dir=examples` や `--include-data-dir=tests` は使用しないで
ください。ビルド後、生成物に `examples/`、`tests/`、`test.mkv` が含まれて
いないことを確認してください。Windows PowerShell では次を実行できます。

```powershell
Get-ChildItem -Recurse dist | Where-Object FullName -match '\\(examples|tests)\\|test\.mkv$'
```

何も表示されなければ正常です。

## 動作確認

`ffmpeg` と `ffprobe` に `PATH` を通してください。`component_smoke.py` は Playwright Chromium を使用します。`subtitle_browser_smoke.py` と `download_smoke.py` には Google Chrome を別途インストールしてください。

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

## スポンサー

このプロジェクトへの寄付は不要です。[MDC のサブスクリプションに登録する](https://www.mvdc.top)ことが、プロジェクトを支援する一番の方法です。
