# MDC Player – NiceGUI용 고급 Python 웹 동영상 플레이어

> 이 페이지는 [영어판](../README.md)보다 업데이트가 늦을 수 있습니다.

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · **한국어** · [Español](README.es.md)

[![MDC Player v0.2.0](https://img.shields.io/badge/MDC%20Player-v0.2.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

MDC Player는 NiceGUI용 독립형 웹 기반 동영상 플레이어입니다. 브라우저 직접 재생, FFmpeg 리먹싱, 오디오·자막 트랙 전환, 챕터 이동, 자체 재생 컨트롤을 지원합니다.

MDC Player는 [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture)의 오픈 소스 구성 요소입니다.

![](screenshot1.jpg)

## 빠른 시작

Python 3.12+를 사용하세요. 브라우저에서 재생할 수 있는 `demo.mp4`를 저장소 루트에 놓고 해당 디렉터리에서 다음 명령을 실행하세요. 직접 재생에는 FFmpeg가 필요하지 않습니다.

```sh
python -m pip install .
python examples/basic.py
```

[데모 페이지](http://127.0.0.1:18081)를 엽니다.

NiceGUI 비동기 콜백에서 신뢰할 수 있는 로컬 파일 경로, Windows UNC 경로, HTTP(S) 또는 RTSP 주소를 `play()`에 전달하세요. URL은 문자열로 지정합니다. 상대 경로는 작업 디렉터리를 기준으로 하며 서버 실행 계정에 공유 폴더 읽기 권한이 필요합니다. `ui.run()`에 `storage_secret`을 설정하세요. 호출할 때마다 해당 페이지의 플레이어를 재사용하고 반환합니다. 사용자 입력은 `MDCPlayer(allow_local=check)`로 파일 범위를 제한하고 원격 주소는 별도로 검증하세요.

```python
from mdc_player import play

async def start():
    await play("demo.mp4")
    # await play(r"\\nas\media\movie.mkv")
    # await play("https://media.example/video.mp4", allow_remote=True)
    # await play("rtsp://camera.example/live", allow_remote=True)
```

### 데모 표시 언어

웹 버전과 네이티브 창 버전의 기본 언어는 영어입니다. 재생 전에 드롭다운에서 언어를 선택하거나 `--language`로 지정하세요. 저장소 루트에서 다음 명령 중 하나를 실행하세요. 네이티브 버전은 먼저 `python -m pip install ".[native]"`를 실행해야 합니다. 소스에서 실행하면 두 버전 모두 프로젝트의 `src`를 우선 사용합니다.

```sh
python examples/demo_web.py --language ko
python examples/demo_native_window.py --language ko
```

두 데모는 FFmpeg 없이도 시작됩니다. `examples/test.mkv`를 변환해야 하면 `ffmpeg`와 `ffprobe`를 설치하세요. 데모는 로컬에서 혼자 사용하세요. 검사 전에 시작 파일의 폴더(없으면 작업 디렉터리)로 입력을 제한합니다. 공동 서비스로 공개하면 안 됩니다. 원격 URL은 시작할 때 지정해야 합니다.

## 재생 형식과 호환성

로컬 FFmpeg 기능을 사용하려면 `ffmpeg`와 `ffprobe`의 `-protocols` 출력에 `fd`가 있어야 합니다. 호환 파일은 두 도구 없이도 직접 재생할 수 있습니다.

| 재생 방식 | 파일 확장자 | 요구 사항 |
| --- | --- | --- |
| 브라우저 직접 재생 우선 | `.mp4`, `.m4v`, `.webm` | 브라우저가 컨테이너와 코덱을 지원해야 합니다. 호환 파일은 FFmpeg 없이 재생할 수 있습니다. |
| 필요 시 분할 MP4(fMP4)로 리먹싱 | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | `ffmpeg`와 `ffprobe`가 필요합니다. FFmpeg가 원본 영상 스트림을 fMP4에 담을 수 있어야 하며 브라우저가 해당 영상 코덱을 디코딩할 수 있어야 합니다. |

**완전한 로컬 파일의 기본 재생 우선순위:** 브라우저 직접 재생 → FFmpeg 리먹싱(영상 재인코딩 없음) → GPU 하드웨어 영상 인코딩 → CPU 소프트웨어 영상 인코딩(`libx264`).

직접 재생에 알려진 호환성 문제가 있으면 바로 리먹싱을 시작할 수 있습니다. 리먹싱 중 필요에 따라 오디오를 변환하지만 영상 코덱은 변경하지 않습니다.

**실시간 영상 트랜스코딩(완전한 로컬 파일만).** 직접 재생을 우선하고 디코딩에 실패하거나 영상이 표시되지 않으면 리먹싱을 시도합니다. 그래도 재생할 수 없으면 FFmpeg가 H.264와 스테레오 AAC를 조각화된 MP4로 전송하며 변환 파일은 저장하지 않습니다. 서버는 필요할 때 NVIDIA NVENC, Intel QSV, AMD AMF, Apple VideoToolbox로 시험 인코딩을 수행합니다. 하드웨어 인코더를 우선하고 사용할 수 없거나 실패하면 설치된 `libx264`로 재시도합니다. 디코딩은 CPU에서 수행합니다. 버퍼 밖으로 이동하면 해당 위치부터 다시 변환합니다. `ffmpeg`와 `ffprobe`가 필요하며 다운로드 중인 파일과 HTTP(S)/RTSP는 제외됩니다. 서버 프로세스당 한 번에 하나만 가능하며 `set_remux_limit`에도 포함됩니다. 인코딩 속도에 따라 4K 재생 중 버퍼링이 발생할 수 있습니다.

HEVC 재생 여부는 브라우저, 운영체제와 기기에 따라 달라집니다.

### 원격 URL, RTSP 및 `.strm`

> 신뢰할 수 있는 소스만 허용하세요. `allow_remote`는 최초 URL만 검사합니다. 리디렉션이나 DNS 변경에 대비해 네트워크에서도 FFmpeg와 ffprobe의 접속 대상을 제한하세요. 인증 정보가 포함된 HTTP(S) URL과 원격 재생 목록은 지원하지 않습니다. 데모 입력란은 시작 URL을 숨기지만 HTTP(S) 직접 재생 시 브라우저에 URL이 전달됩니다.

원격 소스는 기본적으로 비활성화되며 호스트에서 명시적으로 허용해야 합니다. 직접 재생해도 도구가 있으면 서버가 미디어를 분석합니다.

`MDCPlayer.open()`은 `http://` 및 `https://` 미디어 URL도 지원합니다. 브라우저가 재생할 수 있는 MP4, M4V, WebM은 직접 재생하고, 그 외 HTTP 미디어는 FFmpeg으로 읽습니다. `rtsp://`는 항상 FFmpeg으로 리먹싱하며 RTSP 주소를 브라우저에 노출하지 않습니다.

UTF-8 참조 파일을 `await player.open("camera.strm")`으로 엽니다. 빈 줄과 주석을 제외한 첫 줄에 URL 또는 로컬 경로를 지정합니다. 상대 경로의 기준은 각 참조 파일의 폴더입니다. 파일당 최대 64 KiB, 최대 8단계이며 순환 참조는 허용되지 않습니다.

```text
https://media.example/video.mp4
```


### 다운로드 중 재생

기존처럼 실제 미디어 파일 경로를 임시 확장자까지 포함해 전달하세요. 다운로드 중 재생에는 FFmpeg와 ffprobe가 필요합니다.

`.part`, `.crdownload`, `.downloading`, `.!qB`, `.td`를 인식합니다. 같은 이름의 `.aria2` 제어 파일이 있어도 미디어 파일 자체를 여세요. 인덱스가 끝에 있는 MP4는 인덱스를 받을 때까지 기다려야 할 수 있습니다.

재생 가능 구간은 추정치이며 다운로드 진행률과 다릅니다. 부족한 데이터가 채워지면 재생이 자동으로 이어집니다.

### 오디오 전환과 챕터 이동 체험하기

리먹싱할 때는 모노 또는 스테레오 AAC-LC를 복사하고, 그 외 오디오 형식과 채널 구성은 스테레오 AAC로 변환합니다.

기본 데모를 종료하고 `PATH`에서 `ffmpeg`와 `ffprobe`를 찾을 수 있는지 확인하세요. 다음 명령은 오디오 트랙과 챕터가 각각 두 개인 테스트 영상을 생성한 뒤 고급 데모를 실행합니다. 직접 준비한 `demo.mkv`를 사용하려면 첫 번째 명령을 건너뛰세요.

```sh
python tests/remux_smoke.py
python examples/advanced.py
```

## 자막 지원

| 자막 소스 | 지원 내용 |
| --- | --- |
| 외부 SRT 및 WebVTT | `.srt`와 `.vtt`를 지원합니다. SRT는 FFmpeg 없이 WebVTT로 변환합니다. |
| 외부 ASS 및 SSA | FFmpeg로 WebVTT로 변환합니다. 일부 ASS/SSA 스타일과 효과는 변환 과정에서 사라질 수 있습니다. |
| 내장 텍스트 자막 | FFmpeg로 MKV, MP4 또는 M4V에서 선택한 텍스트 트랙을 추출합니다. |
| 내장 PGS | FFmpeg로 MKV에서 PGS를 추출하고 원래 좌표에 비트맵 자막을 표시합니다. |

외부 자막을 먼저 시도하고 이어서 내장 자막을 시도합니다. 각 그룹에서는 `default=True` 트랙이 우선합니다. 텍스트 자막과 PGS의 지연을 −600초부터 +600초까지 조절할 수 있습니다. 양수는 자막을 늦게 표시합니다. 일반 텍스트 자막의 글자 크기는 50%부터 200%까지 조절할 수 있습니다.

호스트가 선택한 트랙을 `open(..., subtitles=...)`으로 전달하세요. 내장 자막의 `path`는 동영상 파일입니다. `stream`에는 0부터 시작하는 자막 기준 상대 인덱스를 지정합니다. 컨테이너의 절대 스트림 인덱스를 쓸 때는 `absolute_stream=True`로 설정합니다. PGS에는 절대 인덱스와 `format="pgs"`가 필요합니다. 다음 예제는 파일이 존재하고 내장 트랙의 인덱스가 예제와 같다고 가정합니다.

```python
from mdc_player import PlaybackSubtitle


async def play_demo(player):
    await player.open(
        "demo.mkv",
        subtitles=[
            PlaybackSubtitle("demo.srt", "외부 SRT"),
            PlaybackSubtitle("demo.mkv", "내장 텍스트", stream=0),
            PlaybackSubtitle("demo.mkv", "PGS", stream=4, absolute_stream=True, format="pgs"),
        ],
    )
```

## 단축키

플레이어에 포커스가 있을 때 단축키를 쓸 수 있습니다. 슬라이더, 입력 필드, 선택 메뉴에서는 원래의 키 조작이 유지됩니다.

| 키 | 동작 |
| --- | --- |
| `Space` / `K` | 재생 또는 일시 정지 |
| `←` / `→` | 5초 뒤로 또는 앞으로 이동 |
| `Ctrl+←` / `Ctrl+→` | 30초 뒤로 또는 앞으로 이동 |
| `↑` / `↓` | 볼륨을 5퍼센트포인트씩 높이거나 낮추기 |
| `F` / `M` | 전체 화면 또는 음소거 전환 |
| `A` / `S` | 오디오 또는 자막 트랙 변경 |
| `[` / `]` | 재생 속도를 0.25배씩 낮추거나 높이기 |
| `Z` / `X` | 자막 지연을 0.1초씩 줄이거나 늘리기 |
| `I` | 설정 열기 또는 닫기 |
| `D` | 실시간 스트림 정보 열기 또는 닫기 |
| `P` / `N` | 호스트가 콜백을 제공하면 이전 또는 다음 에피소드 열기 |
| `Esc` | 전체 화면 종료 또는 플레이어 닫기 |

마우스 오른쪽 버튼으로 화면이나 재생 시간을 복사할 수 있습니다. 클립보드는 HTTPS 또는 localhost에서 사용할 수 있습니다. 화면 캡처에는 FFmpeg가 필요하며 최대 해상도는 1920 × 1080입니다.

### 실시간 스트림 정보

전송 속도(MB/s)는 서버가 보낸 데이터만 집계하며 원격 직접 재생은 제외합니다. 동영상 비트 전송률(Mb/s)은 브라우저가 추정합니다.

## NiceGUI 연동

페이지마다 플레이어를 하나 만드세요. 기본적으로 파일과 URL 접근이 차단됩니다. 동기 함수 `allow_local(path)`는 허용할 때만 `True`를 반환합니다. 참조 파일과 자막을 포함하여 해석 전 절대 경로와 해석 후 실제 경로를 검사합니다. 작업 스레드와 이벤트 루프에서 실행되므로 차단 작업을 피하세요. URL은 `allow_remote`로 승인합니다.

`await player.track_counts(media)`는 `(오디오 트랙 수, 자막 트랙 수)`를 반환합니다. 원격 미디어이거나 분석할 수 없으면 `None`을 반환합니다. 두 분석과 `open()`에 같은 `ResolvedMedia`를 전달하세요.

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

### 호스트 설정

- **미디어 및 세션 범위.** 비공개 `storage_secret`을 사용해 브라우저 세션에 서명하고 `allow_local` 아래의 접근 권한이 있는 로컬 파일만 전달합니다. 같은 브라우저 세션의 탭은 활성 미디어 URL을 공유할 수 있습니다. 파일을 바꾸거나 플레이어를 닫으면 기존 미디어와 PGS URL이 만료됩니다. 재생 스트림이 GZip 압축 대상에서 제외되도록 `PlayerAwareGZipMiddleware`를 사용하세요.
- **에피소드 이동.** 인수가 없는 `previous`와 `following` 콜백을 `open()`에 전달합니다. 동기 함수와 비동기 함수 모두 사용할 수 있습니다. 콜백을 제공한 방향의 버튼만 표시됩니다.
- **문구, 환경 설정, 전체 화면.** `language="en"`, `"zh-Hans"`, `"zh-Hant"`, `"ja"`, `"ko"`, `"es"`를 지정하면 영어, 중국어 간체, 중국어 번체, 일본어, 한국어 및 스페인어 내장 문구를 사용할 수 있습니다. `translate(key)`는 계속해서 개별 문구를 덮어쓰며 선택한 언어를 대체값으로 사용합니다. `subtitle_font_scale`로 초기 자막 크기를 복원하고 `on_subtitle_font_scale(percent)`로 변경 사항을 저장할 수 있습니다. 기본값은 브라우저 전체 화면이며, 네이티브 창을 쓰는 호스트는 `on_fullscreen(enabled)`로 전체 화면 상태를 관리할 수 있습니다. `player.set_language("ko")`를 호출하면 다음 `open()`부터 한국어를 사용하며 사용자 지정 번역도 유지됩니다.

로컬 권한 변경 후 `player.refresh_permissions()`를 호출하면 기존 객체가 무효화되고 권한이 취소된 영상과 자막이 중지됩니다. 원격 재생은 `await player.close()`로 중지하세요.

`MDCPlayer(allow_remote=check)`는 참조 파일의 주소를 포함한 최초 HTTP(S) 또는 RTSP URL을 동기 또는 비동기 함수에 전달합니다. `True`를 반환해야 허용합니다. 생략하면 원격 재생이 비활성화됩니다. 리디렉션과 중첩 리소스는 별도로 외부 연결을 제한하세요. HTTP(S) 분석 결과는 60초 동안 캐시하며 RTSP는 세션 간에 공유하지 않습니다.

`from mdc_player import set_remux_limit`로 가져온 뒤 `set_remux_limit(4)`를 호출하면 프로세스 전체의 동시 리먹싱 수를 4개로 제한합니다. 초과 요청은 HTTP 503을 반환하고 기존 스트림은 유지됩니다. `set_remux_limit(None)`으로 기본값인 무제한으로 복원합니다. 분석, 화면 캡처 및 자막 추출은 제외됩니다.

## 빌드 및 패키징 파일 확인

공식 import 경계는 `src/mdc_player`뿐입니다. `examples/`와 `tests/`는 개발용
파일이므로 빌드할 때 데이터 디렉터리로 복사하지 않아야 합니다. PyInstaller용
설정 파일이 제공됩니다.

```sh
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_native_window.spec
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_web.spec
```

Nuitka에서는 하나의 예제만 진입점으로 사용하고 다음 디렉터리의 import 탐색을
차단합니다.

```sh
python -m nuitka --standalone --onefile --include-package-data=mdc_player \
  --nofollow-import-to=examples --nofollow-import-to=tests \
  examples/demo_native_window.py
```

`demo_web.py`를 빌드할 때는
`--nofollow-import-to=pywebview --nofollow-import-to=webview`도 추가합니다.
`--include-data-dir=examples` 또는 `--include-data-dir=tests`는 사용하지 마세요.
빌드 후 결과물에 `examples/`, `tests/`, `test.mkv`가 없는지 확인하세요.
Windows PowerShell에서는 다음 명령으로 확인할 수 있습니다.

```powershell
Get-ChildItem -Recurse dist | Where-Object FullName -match '\\(examples|tests)\\|test\.mkv$'
```

아무 것도 출력되지 않으면 정상입니다.

## 테스트

Windows 10, Chrome, Python 3.12, NiceGUI 3.10.0 및 FFmpeg 9.1에서 브라우저 재생을 확인했습니다. 직접 재생, 두 오디오 트랙, 챕터, 텍스트와 PGS 자막, MPEG-TS 위치 이동이 검증 범위에 포함됩니다. FFmpeg 테스트는 MP4, MKV, TS 및 M2TS의 H.264와 HEVC 타임스탬프 수정도 확인합니다. 설치 후 다음 오프라인 테스트를 실행할 수 있습니다.

```sh
python -m unittest discover -s tests
```

Chrome, FFmpeg, ffprobe를 설치한 뒤 저장소 루트에서 다음 브라우저 테스트를 실행하세요. 자막 포함 화면 복사, 통계 패널 이동, 크기가 증가하는 파일과 사전 할당 파일 감지, 탐색 및 자동 재개를 확인합니다.

```sh
python -m pip install ".[browser-tests]"
python tests/subtitle_browser_smoke.py
python tests/download_smoke.py
```

[basic.py](../examples/basic.py) · [advanced.py](../examples/advanced.py) · [MIT](../LICENSE)

## 후원

이 프로젝트에는 기부가 필요하지 않습니다. [MDC 구독](https://www.mvdc.top)이 프로젝트를 지원하는 가장 좋은 방법입니다.
