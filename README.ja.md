# MDC Player

[English](README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · **日本語** · [한국어](README.ko.md) · [Español](README.es.md)

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

MDC Player は NiceGUI 向けの独立したローカル動画プレーヤーです。ブラウザーでの直接再生、FFmpeg による再多重化、音声・字幕トラックの切り替え、チャプター移動、独自の操作バーに対応しています。

## クイックスタート

Python 3.12 を使用します。ブラウザーで再生できる `demo.mp4` をリポジトリのルートに置き、そこで次のコマンドを実行してください。直接再生には FFmpeg は不要です。

```sh
python -m pip install .
python examples/basic.py
```

[デモページ](http://127.0.0.1:18081) を開き、**Play** をクリックします。**Esc** キーまたは **Close** でプレーヤーを閉じます。

## 再生形式と対応条件

| 再生方式 | 拡張子 | 条件 |
| --- | --- | --- |
| ブラウザーでの直接再生を優先 | `.mp4`、`.m4v`、`.webm` | ブラウザーがコンテナーとコーデックに対応していれば、FFmpeg なしで再生できます。 |
| 必要に応じてフラグメント化 MP4（fMP4）に再多重化 | `.mkv`、`.mp4`、`.m4v`、`.webm`、`.mov`、`.avi`、`.ts`、`.m2ts` | `ffmpeg` と `ffprobe` が必要です。FFmpeg が映像ストリームを fMP4 に格納でき、ブラウザーが元の映像コーデックをデコードできる必要があります。 |

直接再生でデコードやソースのエラーが発生すると、選択中の音声トラックを使い、最後の再生位置から一度だけ再多重化を試みます。再多重化を利用できる場合は、**設定（Settings）→ 音声（Audio）→ 直接再生（Direct）**で元のファイルに戻せます。HEVC の再生可否はブラウザー、OS、デバイスによって異なります。

## 音声トラック、チャプター、シーク

- **設定**から検出済みの音声トラックを切り替えられます。再多重化ではモノラルまたはステレオの AAC-LC をコピーし、それ以外の音声形式やチャンネル構成はステレオ AAC に変換します。映像ストリームはそのままコピーします。設定には再生方式、選択中の音声、取得できた映像情報（コーデック、解像度、HDR 形式、ビットレートなど）を表示します。
- シークバーは動画全体に対応します。チャプターマーカーがある場合はメニューから移動できます。再多重化中は、同じ音声トラック内でバッファー済みかつシーク可能な範囲を再利用します。新しい断片が必要な場合はキーフレームから開始し、必要に応じて無音で目標位置まで進めて、再生・一時停止、音量、ミュート、再生速度を復元します。
- FFmpeg の `dts2pts` フィルターがコーデックに対応している場合は、一部の H.264・HEVC 動画の不正なタイムスタンプを再多重化時に修復できます。

### 音声とチャプターを試す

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

外部字幕を内蔵字幕より先に試し、それぞれのグループで `default=True` を優先します。字幕を非表示にするにはメニューで**オフ（Off）**を選びます。テキストと PGS の表示タイミングは −600 秒から +600 秒まで調整でき、正の値は表示を遅らせます。文字サイズは 50% から 200% まで、スタイルなしのテキスト字幕に適用できます。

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

## 操作バーとショートカット

映像または再生ボタンをクリックすると再生と一時停止を切り替えられます。操作バーには経過時間、音量、再生速度（0.5×〜3×）、全画面、設定があります。ショートカットはプレーヤーにフォーカスがあるときに使えます。スライダーや入力欄、選択メニューはそれぞれ通常のキー操作を保持します。

| キー | 操作 |
| --- | --- |
| `Space` | 再生または一時停止 |
| `←` / `→` | 5 秒戻る・進む |
| `Ctrl+←` / `Ctrl+→` | 30 秒戻る・進む |
| `↑` / `↓` | 音量を 5 パーセントポイント上げる・下げる |
| `F` / `M` | 全画面・ミュートの切り替え |
| `A` / `S` | 音声・字幕トラックの切り替え |
| `[` / `]` | 再生速度を 0.25 倍ずつ下げる・上げる |
| `Z` / `X` | 字幕の遅延を 0.1 秒ずつ減らす・増やす |
| `I` | 設定を開く・閉じる |
| `P` / `N` | ホストからコールバックが提供された場合に前・次のエピソードを開く |
| `Esc` | 全画面を終了するか、プレーヤーを閉じる |

## NiceGUI への組み込み

ページごとにプレーヤーを 1 つ作成します。メディアのルートは既定で作業ディレクトリです。ツールのパスは `MDCPlayer(ffmpeg=..., ffprobe=...)` で指定できます。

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

### ホスト側の設定

- **メディアとセッションの範囲。** 非公開の `storage_secret` を使ってブラウザーセッションに署名します。`root` 内にある閲覧許可済みのローカルファイルだけを渡してください。同じブラウザーセッションのタブは有効なメディア URL を共有できます。ファイルの切り替えやプレーヤーの終了で、それまでのメディアと PGS の URL は失効します。`PlayerAwareGZipMiddleware` を使うとメディアストリームが GZip 圧縮の対象から外れます。
- **エピソード移動。** 引数のない `previous` と `following` を `open()` に渡します。同期・非同期のどちらのコールバックも使えます。指定したコールバックに対応するボタンが表示されます。
- **表示文言、設定、全画面。** `translate(key)` で表示文言を指定できます。翻訳がない場合は英語で表示します。`subtitle_font_scale` は初回の文字サイズ、`on_subtitle_font_scale(percent)` は変更の保存に使えます。既定ではブラウザーの全画面機能を使います。ネイティブウィンドウを持つホストは `on_fullscreen(enabled)` で全画面状態を管理できます。

## 動作確認

ブラウザー再生は Windows 10、Chrome、Python 3.12、NiceGUI 3.10.0、FFmpeg 9.1 で検証しました。直接再生、2 つの音声トラック、チャプター、テキスト・PGS 字幕、MPEG-TS のシークを確認しています。FFmpeg のテストでは MP4、MKV、TS、M2TS の H.264・HEVC のタイムスタンプ修復も確認しています。インストール後に次のオフラインテストを実行できます。

```sh
python -m unittest discover -s tests
```

[basic.py](examples/basic.py) · [advanced.py](examples/advanced.py) · [MIT](LICENSE)

## スポンサー

このプロジェクトへの寄付は不要です。[MDC のサブスクリプションに登録する](https://www.mvdc.top)ことが、プロジェクトを支援する一番の方法です。
