# MDC Player – NiceGUI 向けの高機能な Python 製 Web 動画プレーヤー

> このページの内容は[英語版](../README.md)より古い場合があります。

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · **日本語** · [한국어](README.ko.md) · [Español](README.es.md)

[![MDC Player v0.2.0](https://img.shields.io/badge/MDC%20Player-v0.2.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

MDC Player は NiceGUI 向けの独立した Web ベースの動画プレーヤーです。ブラウザーでの直接再生、FFmpeg による再多重化、音声・字幕トラックの切り替え、チャプター移動、独自の操作バーに対応しています。

MDC Player は [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture) のオープンソースコンポーネントです。

![](screenshot1.jpg)

## クイックスタート

Python 3.12+ を使用します。ブラウザーで再生できる `demo.mp4` をリポジトリのルートに置き、そこで次のコマンドを実行してください。直接再生には FFmpeg は不要です。

```sh
python -m pip install .
python examples/basic.py
```

[デモページ](http://127.0.0.1:18081)を開きます。

NiceGUI の非同期コールバックで、信頼できるローカルファイル、Windows UNC パス、HTTP(S) または RTSP の URL を `play()` に渡します。URL は文字列で指定します。相対パスの基準は作業ディレクトリです。共有フォルダーにはサーバーの実行アカウントの読み取り権限が必要です。`ui.run()` に `storage_secret` を設定してください。同じページのプレーヤーを再利用して返します。ユーザー入力には `MDCPlayer(allow_local=check)` でファイルの範囲を制限し、接続先は別途検証してください。

```python
from mdc_player import play

async def start():
    await play("demo.mp4")
    # await play(r"\\nas\media\movie.mkv")
    # await play("https://media.example/video.mp4", allow_remote=True)
    # await play("rtsp://camera.example/live", allow_remote=True)
```

### デモの表示言語

Web 版とネイティブウィンドウ版の既定言語は英語です。再生前にメニューで選ぶか、`--language` で指定します。リポジトリのルートで次のいずれかを実行してください。ネイティブ版には `python -m pip install ".[native]"` が必要です。ソースから起動すると、どちらもプロジェクト内の `src` を優先します。

```sh
python examples/demo_web.py --language ja
python examples/demo_native_window.py --language ja
```

デモは FFmpeg がなくても起動できます。`examples/test.mkv` の変換が必要な場合は `ffmpeg` と `ffprobe` をインストールしてください。デモは単一ユーザーのローカル利用専用です。検査前に起動ファイルのディレクトリ（利用できない場合は作業ディレクトリ）に入力を制限します。共有サービスとして公開しないでください。リモート URL は起動時に指定します。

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

> 信頼できる配信元のみを許可してください。`allow_remote` が検証するのは最初の URL だけです。リダイレクトや DNS の変更に備え、ネットワーク側でも FFmpeg と ffprobe の接続先を制限してください。認証情報を含む HTTP(S) URL とリモートのプレイリストは非対応です。デモの入力欄では起動時の URL を隠しますが、HTTP(S) の直接再生ではブラウザーに URL が渡ります。

リモート再生は既定で無効です。ホストで明示的に許可してください。直接再生でも、ツールがあればサーバーがメディアを解析します。

`MDCPlayer.open()` は `http://` と `https://` のメディア URL にも対応します。ブラウザーが再生できる MP4、M4V、WebM は直接再生し、それ以外の HTTP メディアは FFmpeg 経由で読み込みます。`rtsp://` は常に FFmpeg で再多重化し、RTSP アドレスをブラウザーへ公開しません。

UTF-8 の参照ファイルを `await player.open("camera.strm")` で開きます。空行とコメントを除く最初の行に URL またはファイルパスを指定します。相対パスの基準は各参照ファイルのディレクトリです。各ファイルは 64 KiB、最大 8 階層で循環参照は禁止です。

```text
https://media.example/video.mp4
```


### ダウンロード中の再生

従来どおり、ディスク上のファイル名を一時拡張子も含めて指定します。ダウンロード中の再生には FFmpeg と ffprobe が必要です。

`.part`、`.crdownload`、`.downloading`、`.!qB`、`.td` を認識します。同名の `.aria2` 制御ファイルがある場合も、メディアファイル本体を開きます。索引が末尾にある MP4 は索引の到着まで再生できない場合があります。

再生可能範囲は推定値で、ダウンロードの進捗率とは異なります。不足しているデータが届くと再生を再開します。

### 音声とチャプターを試す

再多重化ではモノラルまたはステレオの AAC-LC をコピーし、それ以外の音声形式やチャンネル構成はステレオ AAC に変換します。

基本デモを停止し、`ffmpeg` と `ffprobe` に `PATH` が通っていることを確認してください。次のコマンドで音声トラックとチャプターがそれぞれ 2 つあるテスト動画を生成し、応用デモを起動します。手元の `demo.mkv` を使う場合は最初のコマンドを省略してください。

```sh
python tests/remux_smoke.py
python examples/advanced.py
```

## 字幕の対応形式

| 字幕の種類 | 対応内容 |
| --- | --- |
| 外部 SRT・WebVTT | `.srt` と `.vtt` に対応します。SRT は FFmpeg を使わずに WebVTT に変換します。 |
| 外部 ASS・SSA | FFmpeg で WebVTT に変換します。ASS/SSA のスタイルや効果の一部が失われる場合があります。 |
| 内蔵テキスト字幕 | MKV、MP4、M4V から選択したテキストトラックを FFmpeg で抽出します。 |
| 内蔵 PGS | MKV から FFmpeg で抽出し、元の座標にビットマップ字幕を表示します。 |

外部字幕を内蔵字幕より先に試し、それぞれのグループで `default=True` を優先します。テキストと PGS の表示タイミングは −600 秒から +600 秒まで調整でき、正の値は表示を遅らせます。文字サイズは 50% から 200% まで、スタイルなしのテキスト字幕に適用できます。

ホスト側で選択したトラックを `open(..., subtitles=...)` に渡します。内蔵字幕の `path` には動画ファイルを指定します。`stream` には 0 始まりの字幕ストリームの相対インデックスを指定します。コンテナー内の絶対ストリームインデックスを使う場合は `absolute_stream=True` を設定します。PGS には絶対インデックスと `format="pgs"` が必要です。以下はファイルが存在し、内蔵字幕のインデックスが例と一致する場合のサンプルです。

```python
from mdc_player import PlaybackSubtitle


async def play_demo(player):
    await player.open(
        "demo.mkv",
        subtitles=[
            PlaybackSubtitle("demo.srt", "外部 SRT"),
            PlaybackSubtitle("demo.mkv", "内蔵テキスト", stream=0),
            PlaybackSubtitle("demo.mkv", "PGS", stream=4, absolute_stream=True, format="pgs"),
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
| `P` / `N` | ホストからコールバックが提供された場合に前・次のエピソードを開く |
| `Esc` | 全画面を終了するか、プレーヤーを閉じる |

右クリックで映像や再生時刻をコピーできます。クリップボードの利用には HTTPS または localhost が必要です。画像の取得には FFmpeg が必要で、最大解像度は 1920 × 1080 です。

### ストリーム統計

転送速度（MB/s）はサーバーの送信量を表し、リモートの直接再生は含みません。映像ビットレート（Mb/s）はブラウザーの推定値です。

## NiceGUI への組み込み

ページごとにプレーヤーを作成します。既定ではファイルと URL へのアクセスを拒否します。同期関数 `allow_local(path)` は許可する場合のみ `True` を返します。参照ファイルや字幕も含め、解決前の絶対パスと解決後のパスを検証します。ワーカースレッドとイベントループで呼び出されるため、処理は短くしてください。URL には `allow_remote` を使います。

`await player.track_counts(media)` は `(音声トラック数, 字幕トラック数)` を返します。リモートメディアや解析できない場合は `None` です。両方の解析と `open()` に同じ `ResolvedMedia` を渡します。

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

### ホスト側の設定

- **メディアとセッションの範囲。** 非公開の `storage_secret` を使ってブラウザーセッションに署名し、`allow_local` 内にある閲覧許可済みのローカルファイルだけを渡してください。同じブラウザーセッションのタブは有効なメディア URL を共有できます。ファイルの切り替えやプレーヤーの終了で、それまでのメディアと PGS の URL は失効します。`PlayerAwareGZipMiddleware` を使うとメディアストリームが GZip 圧縮の対象から外れます。
- **エピソード移動。** 引数のない `previous` と `following` を `open()` に渡します。同期・非同期のどちらのコールバックも使えます。指定したコールバックに対応するボタンが表示されます。
- **表示文言、設定、全画面。** `language="en"`、`"zh-Hans"`、`"zh-Hant"`、`"ja"`、`"ko"`、`"es"` を指定すると、英語、簡体字中国語、繁体字中国語、日本語、韓国語、スペイン語の組み込み文言を使用できます。`translate(key)` は引き続き個別の文言を上書きでき、選択した言語をフォールバックにします。`subtitle_font_scale` は初回の文字サイズ、`on_subtitle_font_scale(percent)` は変更の保存に使えます。既定ではブラウザーの全画面機能を使います。ネイティブウィンドウを持つホストは `on_fullscreen(enabled)` で全画面状態を管理できます。 `player.set_language("ja")` を呼ぶと、次の `open()` から日本語に切り替わります。独自の翻訳は維持されます。

ローカル権限の変更後に `player.refresh_permissions()` を呼び出すと、解決済みのオブジェクトが無効になり、許可されない動画と字幕を停止します。リモート再生は `await player.close()` で停止します。

`MDCPlayer(allow_remote=check)` は参照先を含む最初の HTTP(S) または RTSP URL を同期または非同期関数に渡します。`True` の場合のみ許可します。省略時はリモート再生が無効になります。リダイレクトや入れ子のリソースには別途通信制限が必要です。HTTP(S) の解析結果は 60 秒間保持し、RTSP ではセッション間で共有しません。

`from mdc_player import set_remux_limit` でインポートし、`set_remux_limit(4)` でプロセス全体の同時リマックス数を 4 に制限します。超過時は HTTP 503 を返し、既存の配信は継続します。`set_remux_limit(None)` で既定の無制限に戻ります。解析、画面キャプチャ、字幕抽出は対象外です。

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

ブラウザー再生は Windows 10、Chrome、Python 3.12、NiceGUI 3.10.0、FFmpeg 9.1 で検証しました。直接再生、2 つの音声トラック、チャプター、テキスト・PGS 字幕、MPEG-TS のシークを確認しています。FFmpeg のテストでは MP4、MKV、TS、M2TS の H.264・HEVC のタイムスタンプ修復も確認しています。インストール後に次のオフラインテストを実行できます。

```sh
python -m unittest discover -s tests
```

Chrome、FFmpeg、ffprobe をインストールし、リポジトリのルートで以下を実行します。字幕付きの映像コピー、統計パネルの移動、サイズが増加するファイルと領域を事前確保したファイルの検出、シーク、自動再開を検証します。

```sh
python -m pip install ".[browser-tests]"
python tests/subtitle_browser_smoke.py
python tests/download_smoke.py
```

[basic.py](../examples/basic.py) · [advanced.py](../examples/advanced.py) · [MIT](../LICENSE)

## スポンサー

このプロジェクトへの寄付は不要です。[MDC のサブスクリプションに登録する](https://www.mvdc.top)ことが、プロジェクトを支援する一番の方法です。
