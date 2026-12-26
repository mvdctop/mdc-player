# MDC Player

[English](README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · **한국어** · [Español](README.es.md)

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

MDC Player는 NiceGUI용 독립형 로컬 동영상 플레이어입니다. 브라우저 직접 재생, FFmpeg 리먹싱, 오디오·자막 트랙 전환, 챕터 이동, 자체 재생 컨트롤을 지원합니다.

## 빠른 시작

Python 3.12를 사용하세요. 브라우저에서 재생할 수 있는 `demo.mp4`를 저장소 루트에 놓고 해당 디렉터리에서 다음 명령을 실행하세요. 직접 재생에는 FFmpeg가 필요하지 않습니다.

```sh
python -m pip install .
python examples/basic.py
```

[데모 페이지](http://127.0.0.1:18081)에서 **Play**를 클릭하세요. **Esc** 키를 누르거나 **Close**를 클릭하면 플레이어가 닫힙니다.

## 재생 형식과 호환성

| 재생 방식 | 파일 확장자 | 요구 사항 |
| --- | --- | --- |
| 브라우저 직접 재생 우선 | `.mp4`, `.m4v`, `.webm` | 브라우저가 컨테이너와 코덱을 지원해야 합니다. 호환 파일은 FFmpeg 없이 재생할 수 있습니다. |
| 필요 시 분할 MP4(fMP4)로 리먹싱 | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | `ffmpeg`와 `ffprobe`가 필요합니다. FFmpeg가 원본 영상 스트림을 fMP4에 담을 수 있어야 하며 브라우저가 해당 영상 코덱을 디코딩할 수 있어야 합니다. |

직접 재생 중 디코딩 또는 소스 오류가 발생하면 선택한 오디오 트랙으로 마지막 재생 위치에서 한 번 리먹싱을 시도합니다. 리먹싱이 가능할 때는 **설정(Settings) → 오디오(Audio) → 직접 재생(Direct)**에서 원본 파일로 돌아갈 수 있습니다. HEVC 재생 여부는 브라우저, 운영체제와 기기에 따라 달라집니다.

## 오디오 트랙, 챕터 및 위치 이동

- **설정**에서 감지된 오디오 트랙을 선택할 수 있습니다. 리먹싱할 때는 모노 또는 스테레오 AAC-LC를 복사하고, 그 외 오디오 형식과 채널 구성은 스테레오 AAC로 변환합니다. 영상 스트림은 그대로 복사합니다. 설정에는 재생 방식과 선택한 오디오 트랙이 표시되며, 확인 가능한 경우 코덱, 해상도, HDR 형식 및 비트 전송률도 표시됩니다.
- 재생 막대는 동영상 전체를 기준으로 동작합니다. 파일에 챕터 표시가 있다면 메뉴에서 해당 위치로 이동할 수 있습니다. 리먹싱 중에는 같은 트랙에서 버퍼링되어 탐색할 수 있는 구간을 우선 재사용합니다. 새 조각이 필요하면 키프레임에서 시작해 필요한 경우 목표 지점까지 음소거 상태로 재생한 뒤 재생·일시 정지 상태, 볼륨, 음소거와 속도를 복원합니다.
- FFmpeg의 `dts2pts` 필터가 해당 코덱을 지원하면 일부 H.264와 HEVC 영상의 잘못된 타임스탬프를 리먹싱 중에 수정할 수 있습니다.

### 오디오 전환과 챕터 이동 체험하기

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

외부 자막을 먼저 시도하고 이어서 내장 자막을 시도합니다. 각 그룹에서는 `default=True` 트랙이 우선합니다. 자막을 숨기려면 메뉴에서 **끄기(Off)**를 선택하세요. 텍스트 자막과 PGS의 지연을 −600초부터 +600초까지 조절할 수 있습니다. 양수는 자막을 늦게 표시합니다. 일반 텍스트 자막의 글자 크기는 50%부터 200%까지 조절할 수 있습니다.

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

## 재생 컨트롤과 단축키

동영상이나 재생 버튼을 클릭하면 재생과 일시 정지를 전환할 수 있습니다. 재생 컨트롤에는 재생 시간, 볼륨, 속도(0.5×–3×), 전체 화면, 설정이 표시됩니다. 플레이어에 포커스가 있을 때 단축키를 쓸 수 있습니다. 슬라이더, 입력 필드, 선택 메뉴에서는 원래의 키 조작이 유지됩니다.

| 키 | 동작 |
| --- | --- |
| `Space` | 재생 또는 일시 정지 |
| `←` / `→` | 5초 뒤로 또는 앞으로 이동 |
| `Ctrl+←` / `Ctrl+→` | 30초 뒤로 또는 앞으로 이동 |
| `↑` / `↓` | 볼륨을 5퍼센트포인트씩 높이거나 낮추기 |
| `F` / `M` | 전체 화면 또는 음소거 전환 |
| `A` / `S` | 오디오 또는 자막 트랙 변경 |
| `[` / `]` | 재생 속도를 0.25배씩 낮추거나 높이기 |
| `Z` / `X` | 자막 지연을 0.1초씩 줄이거나 늘리기 |
| `I` | 설정 열기 또는 닫기 |
| `P` / `N` | 호스트가 콜백을 제공하면 이전 또는 다음 에피소드 열기 |
| `Esc` | 전체 화면 종료 또는 플레이어 닫기 |

## NiceGUI 연동

페이지마다 플레이어를 하나씩 만드세요. 기본 미디어 루트는 현재 작업 디렉터리입니다. `MDCPlayer(ffmpeg=..., ffprobe=...)`로 실행 파일 경로를 지정할 수 있습니다.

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

### 호스트 설정

- **미디어 및 세션 범위.** 비공개 `storage_secret`을 사용해 브라우저 세션에 서명하세요. `root` 아래의 접근 권한이 있는 로컬 파일만 전달합니다. 같은 브라우저 세션의 탭은 활성 미디어 URL을 공유할 수 있습니다. 파일을 바꾸거나 플레이어를 닫으면 기존 미디어와 PGS URL이 만료됩니다. 재생 스트림이 GZip 압축 대상에서 제외되도록 `PlayerAwareGZipMiddleware`를 사용하세요.
- **에피소드 이동.** 인수가 없는 `previous`와 `following` 콜백을 `open()`에 전달합니다. 동기 함수와 비동기 함수 모두 사용할 수 있습니다. 콜백을 제공한 방향의 버튼만 표시됩니다.
- **문구, 환경 설정, 전체 화면.** `translate(key)`로 문구를 제공하며 번역이 없으면 영어를 사용합니다. `subtitle_font_scale`로 초기 자막 크기를 복원하고 `on_subtitle_font_scale(percent)`로 변경 사항을 저장할 수 있습니다. 기본값은 브라우저 전체 화면이며, 네이티브 창을 쓰는 호스트는 `on_fullscreen(enabled)`로 전체 화면 상태를 관리할 수 있습니다.

## 테스트

Windows 10, Chrome, Python 3.12, NiceGUI 3.10.0 및 FFmpeg 9.1에서 브라우저 재생을 확인했습니다. 직접 재생, 두 오디오 트랙, 챕터, 텍스트와 PGS 자막, MPEG-TS 위치 이동이 검증 범위에 포함됩니다. FFmpeg 테스트는 MP4, MKV, TS 및 M2TS의 H.264와 HEVC 타임스탬프 수정도 확인합니다. 설치 후 다음 오프라인 테스트를 실행할 수 있습니다.

```sh
python -m unittest discover -s tests
```

[basic.py](examples/basic.py) · [advanced.py](examples/advanced.py) · [MIT](LICENSE)

## 후원

이 프로젝트에는 기부가 필요하지 않습니다. [MDC 구독](https://www.mvdc.top)이 프로젝트를 지원하는 가장 좋은 방법입니다.
