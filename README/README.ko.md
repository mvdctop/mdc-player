# MDC Player · Web Components + Starlette

> 이 페이지는 [영어판](../README.md)보다 업데이트가 늦을 수 있습니다.

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · **한국어** · [Español](README.es.md)

[![MDC Player v0.3.0](https://img.shields.io/badge/MDC%20Player-v0.3.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

웹 컴포넌트만으로 브라우저가 지원하는 URL을 재생할 수 있습니다. Starlette와 FFmpeg를 연결하면 리먹싱, 트랜스코딩, 오디오 전환 및 자막을 사용할 수 있습니다.

MDC Player는 [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture)의 오픈 소스 구성 요소입니다.

![](screenshot1.jpg)

## 빠른 시작

```html
<script type="module" src="/assets/mdc-player.js"></script>
<mdc-player src="/movies/demo.mp4" controls language="ko"></mdc-player>
```

[mdc-player.js](../src/mdc_player/frontend/mdc-player.js) · [static.html](../examples/static.html)

재생 중 `language`를 변경하면 재생 위치와 선택한 오디오 트랙 및 자막을 유지한 채 컨트롤 언어가 바뀝니다. `muted` 속성, `player.muted`, 음소거 버튼은 서로 연동됩니다. 속성을 제거하면 음소거가 해제됩니다.

저장소 루트에서 실행하고 http://127.0.0.1:18081 을 여세요. 로컬 데모에는 신뢰할 수 있는 파일만 사용하세요.

```sh
python -m pip install ".[demo]"
python examples/demo_web.py --language ko "demo.mp4" "next.mkv"
```

```sh
python -m pip install ".[native]"
python examples/demo_native_window.py --language ko "demo.mp4"
```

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

원격 재생에는 allow_remote 설정과 FFmpeg가 필요합니다. 리디렉션을 포함한 외부 연결을 제한하세요. .strm 참조는 단계별로 검사합니다.

### 다운로드 중 재생

기존처럼 실제 미디어 파일 경로를 임시 확장자까지 포함해 전달하세요. 다운로드 중 재생에는 FFmpeg와 ffprobe가 필요합니다.

`.part`, `.crdownload`, `.downloading`, `.!qB`, `.td`를 인식합니다. 같은 이름의 `.aria2` 제어 파일이 있어도 미디어 파일 자체를 여세요. 인덱스가 끝에 있는 MP4는 인덱스를 받을 때까지 기다려야 할 수 있습니다.

재생 가능 구간은 추정치이며 다운로드 진행률과 다릅니다. 부족한 데이터가 채워지면 재생이 자동으로 이어집니다.

### 오디오 전환과 챕터 이동 체험하기

리먹싱할 때는 모노 또는 스테레오 AAC-LC를 복사하고, 그 외 오디오 형식과 채널 구성은 스테레오 AAC로 변환합니다.

기본 데모를 종료하고 `PATH`에서 `ffmpeg`와 `ffprobe`를 찾을 수 있는지 확인하세요. 다음 명령은 오디오 트랙과 챕터가 각각 두 개인 테스트 영상을 생성한 뒤 고급 데모를 실행합니다. 직접 준비한 `demo.mkv`를 사용하려면 첫 번째 명령을 건너뛰세요.

```sh
python tests/remux_smoke.py
python examples/demo_web.py demo.mkv
```

## 자막 지원

| 자막 소스 | 지원 내용 |
| --- | --- |
| 외부 SRT 및 WebVTT | `.srt`와 `.vtt`를 지원합니다. SRT는 FFmpeg 없이 WebVTT로 변환합니다. |
| 외부 ASS 및 SSA | FFmpeg로 WebVTT로 변환합니다. 일부 ASS/SSA 스타일과 효과는 변환 과정에서 사라질 수 있습니다. |
| 내장 텍스트 자막 | FFmpeg로 MKV, MP4 또는 M4V에서 선택한 텍스트 트랙을 추출합니다. |
| 내장 PGS | FFmpeg로 MKV에서 PGS를 추출하고 원래 좌표에 비트맵 자막을 표시합니다. |

외부 자막을 먼저 시도하고 이어서 내장 자막을 시도합니다. 각 그룹에서는 `default=True` 트랙이 우선합니다. 텍스트 자막과 PGS의 지연을 −600초부터 +600초까지 조절할 수 있습니다. 양수는 자막을 늦게 표시합니다. 일반 텍스트 자막의 글자 크기는 50%부터 200%까지 조절할 수 있습니다.

호스트가 선택한 트랙을 `register(..., subtitles=...)`으로 전달하세요. 내장 자막의 `path`는 동영상 파일입니다. `stream`에는 0부터 시작하는 자막 기준 상대 인덱스를 지정합니다. 컨테이너의 절대 스트림 인덱스를 쓸 때는 `absolute_stream=True`로 설정합니다. PGS에는 절대 인덱스와 `format="pgs"`가 필요합니다. 다음 예제는 파일이 존재하고 내장 트랙의 인덱스가 예제와 같다고 가정합니다.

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
| `P` / `N` | 이전 / 다음 에피소드 (`previous` → `mdcprevious`, `next` → `mdcnext`) |
| `Esc` | 전체 화면 종료 또는 플레이어 닫기 (`closable` → `mdcclose`) |

마우스 오른쪽 버튼으로 화면이나 재생 시간을 복사할 수 있습니다. 클립보드는 HTTPS 또는 localhost에서 사용할 수 있습니다. 네이티브 모드에서는 Canvas로 동일 출처 영상을 원본 해상도로 캡처합니다. 다른 출처의 영상은 캡처가 차단될 수 있습니다. MDC 모드에서는 FFmpeg가 필요하며 최대 해상도는 1920 × 1080입니다.

### 실시간 스트림 정보

전송 속도(MB/s)는 미디어 서버가 보낸 데이터만 집계합니다. 동영상 비트 전송률(Mb/s)은 브라우저가 추정합니다.

## HTTP API · ASGI

호스트에 MediaServer를 마운트하고 세션 권한 확인 후 파일을 등록하세요. handle.url 앞에 공개 경로를 붙이고 종료 시 권한을 회수하세요.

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

새 핸들마다 먼저 `GET info`로 `remux=true`를 확인한 후 `GET stream`을 요청하세요. 스트림을 먼저 요청하면 HTTP 410이 반환됩니다. 컴포넌트가 이 순서를 자동으로 처리합니다.

`await server.revoke(handle)` · [Starlette](../examples/starlette_demo.py)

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

`ffmpeg`와 `ffprobe`를 `PATH`에 추가하세요. `component_smoke.py`는 Playwright Chromium을 사용합니다. `subtitle_browser_smoke.py`와 `download_smoke.py`를 실행하려면 Google Chrome을 별도로 설치하세요.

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

## 후원

이 프로젝트에는 기부가 필요하지 않습니다. [MDC 구독](https://www.mvdc.top)이 프로젝트를 지원하는 가장 좋은 방법입니다.
