const version = "0.3.0";
const aliases = {"en": "en", "en-us": "en", "en-gb": "en", "zh-hans": "zh-hans", "zh-cn": "zh-hans", "zh-sg": "zh-hans", "zh-hant": "zh-hant", "zh-tw": "zh-hant", "zh-hk": "zh-hant", "ja": "ja", "ko": "ko", "es": "es", "es-es": "es"};
const translations = {
    "en": {
        "downloading": "Downloading",
        "waitDownload": "Waiting for downloaded data…",
        "playable": "Playable to",
        "unavailable": "Not downloaded yet",
        "stalled": "Download stalled",
        "paused": "Paused",
        "ended": "Ended",
        "stats": "Live stream stats",
        "copyFrame": "Copy video frame",
        "copySubFrame": "Copy frame with subtitles",
        "copyTime": "Copy playback time",
        "copyStats": "Copy stats",
        "transfer": "Transfer rate",
        "videoRate": "Video bitrate ≈",
        "display": "Display",
        "fps": "Presented FPS",
        "dropped": "Dropped / total",
        "decode": "Decode time",
        "buffer": "Buffer ahead",
        "status": "Status",
        "playing": "Playing",
        "waiting": "Buffering",
        "copied": "Copied",
        "copyFailed": "Copy failed",
        "sourceFps": "Source FPS",
        "close": "Close",
        "play": "Play",
        "pause": "Pause",
        "seek": "Position",
        "elapsed": "Elapsed",
        "seeking": "Seeking…",
        "reading": "Reading media…",
        "repairPts": "Repaired video timestamps",
        "volume": "Volume",
        "fullscreen": "Fullscreen",
        "pictureInPicture": "Picture-in-Picture",
        "previousEpisode": "Previous episode",
        "nextEpisode": "Next episode",
        "subtitles": "Subtitles",
        "subtitleOff": "Off",
        "subtitleLoading": "Loading subtitles…",
        "subtitleFailed": "Could not load subtitles.",
        "subtitleMissing": "Subtitle extraction requires FFmpeg.",
        "settings": "Settings",
        "speed": "Playback speed",
        "stream": "Stream",
        "video": "Video",
        "direct": "Direct",
        "remux": "Remux",
        "convert": "Audio conversion",
        "cpuTranscode": "CPU transcoding",
        "gpuTranscode": "GPU transcoding",
        "audio": "Audio",
        "chapters": "Chapter",
        "offset": "Subtitle delay (seconds)",
        "unsupported": "The browser may not support these codecs.",
        "missing": "FFmpeg or ffprobe is unavailable. Install or configure FFmpeg to play this file.",
        "failed": "Playback failed. Check browser codec support and file availability.",
        "subtitle_size": "Subtitle size (%)"
    },
    "zh-hans": {
        "downloading": "下载中",
        "waitDownload": "正在等待下载数据…",
        "playable": "可播放至",
        "unavailable": "该位置尚未下载",
        "stalled": "下载暂无进展",
        "paused": "已暂停",
        "ended": "播放结束",
        "stats": "实时流信息",
        "copyFrame": "复制视频截图",
        "copySubFrame": "复制带字幕截图",
        "copyTime": "复制当前播放时间",
        "copyStats": "复制流信息",
        "transfer": "实时传输速率",
        "videoRate": "视频码率 ≈",
        "display": "显示尺寸",
        "fps": "实时帧率",
        "dropped": "丢帧 / 总帧",
        "decode": "解码耗时",
        "buffer": "前向缓冲",
        "status": "播放状态",
        "playing": "播放中",
        "waiting": "缓冲中",
        "copied": "已复制",
        "copyFailed": "复制失败",
        "sourceFps": "源帧率",
        "close": "关闭",
        "play": "播放",
        "pause": "暂停",
        "seek": "位置",
        "elapsed": "已播放",
        "seeking": "定位中…",
        "reading": "正在读取媒体…",
        "repairPts": "已修复视频时间戳",
        "volume": "音量",
        "fullscreen": "全屏",
        "pictureInPicture": "画中画",
        "previousEpisode": "上一集",
        "nextEpisode": "下一集",
        "subtitles": "字幕",
        "subtitleOff": "关闭",
        "subtitleLoading": "正在加载字幕…",
        "subtitleFailed": "字幕加载失败。",
        "subtitleMissing": "字幕提取需要 FFmpeg。",
        "settings": "设置",
        "speed": "播放速度",
        "stream": "流",
        "video": "视频",
        "direct": "直接播放",
        "remux": "封装转换",
        "convert": "音频转换",
        "cpuTranscode": "CPU 实时转码",
        "gpuTranscode": "GPU 硬件转码",
        "audio": "音频",
        "chapters": "章节",
        "offset": "字幕延迟（秒）",
        "unsupported": "浏览器可能不支持这些编码格式。",
        "missing": "未找到 FFmpeg 或 ffprobe。请安装或配置 FFmpeg 后重试。",
        "failed": "播放失败。请检查浏览器编码支持和文件是否可用。",
        "subtitle_size": "字幕大小（%）"
    },
    "zh-hant": {
        "downloading": "下載中",
        "waitDownload": "正在等待下載資料…",
        "playable": "可播放至",
        "unavailable": "該位置尚未下載",
        "stalled": "下載暫無進展",
        "paused": "已暫停",
        "ended": "播放結束",
        "stats": "即時串流資訊",
        "copyFrame": "複製影片截圖",
        "copySubFrame": "複製含字幕的截圖",
        "copyTime": "複製目前播放時間",
        "copyStats": "複製串流資訊",
        "transfer": "即時傳輸速率",
        "videoRate": "影片位元率 ≈",
        "display": "顯示尺寸",
        "fps": "即時幀率",
        "dropped": "掉幀 / 總幀",
        "decode": "解碼耗時",
        "buffer": "前向緩衝",
        "status": "播放狀態",
        "playing": "播放中",
        "waiting": "緩衝中",
        "copied": "已複製",
        "copyFailed": "複製失敗",
        "sourceFps": "來源幀率",
        "close": "關閉",
        "play": "播放",
        "pause": "暫停",
        "seek": "位置",
        "elapsed": "已播放",
        "seeking": "定位中…",
        "reading": "正在讀取媒體…",
        "repairPts": "已修復影片時間戳",
        "volume": "音量",
        "fullscreen": "全螢幕",
        "pictureInPicture": "子母畫面",
        "previousEpisode": "上一集",
        "nextEpisode": "下一集",
        "subtitles": "字幕",
        "subtitleOff": "關閉",
        "subtitleLoading": "正在載入字幕…",
        "subtitleFailed": "字幕載入失敗。",
        "subtitleMissing": "字幕擷取需要 FFmpeg。",
        "settings": "設定",
        "speed": "播放速度",
        "stream": "串流",
        "video": "影片",
        "direct": "直接播放",
        "remux": "封裝轉換",
        "convert": "音訊轉換",
        "cpuTranscode": "CPU 即時轉碼",
        "gpuTranscode": "GPU 硬體轉碼",
        "audio": "音訊",
        "chapters": "章節",
        "offset": "字幕延遲（秒）",
        "unsupported": "瀏覽器可能不支援這些編碼格式。",
        "missing": "找不到 FFmpeg 或 ffprobe。請安裝或設定 FFmpeg 後重試。",
        "failed": "播放失敗。請檢查瀏覽器編碼支援和檔案是否可用。",
        "subtitle_size": "字幕大小（%）"
    },
    "ja": {
        "downloading": "ダウンロード中",
        "waitDownload": "データのダウンロード待ち…",
        "playable": "再生可能な位置",
        "unavailable": "未ダウンロードの位置です",
        "stalled": "ダウンロード停止中",
        "paused": "一時停止中",
        "ended": "再生終了",
        "stats": "ストリーム統計",
        "copyFrame": "映像をコピー",
        "copySubFrame": "字幕付きの映像をコピー",
        "copyTime": "現在の再生時間をコピー",
        "copyStats": "統計をコピー",
        "transfer": "転送速度",
        "videoRate": "映像ビットレート ≈",
        "display": "表示サイズ",
        "fps": "表示 FPS",
        "dropped": "ドロップ / 合計",
        "decode": "デコード時間",
        "buffer": "バッファ",
        "status": "状態",
        "playing": "再生中",
        "waiting": "バッファ中",
        "copied": "コピー済み",
        "copyFailed": "コピー失敗",
        "sourceFps": "元の FPS",
        "close": "閉じる",
        "play": "再生",
        "pause": "一時停止",
        "seek": "位置",
        "elapsed": "経過時間",
        "seeking": "シーク中…",
        "reading": "メディアを読み込み中…",
        "repairPts": "動画タイムスタンプを修復しました",
        "volume": "音量",
        "fullscreen": "全画面",
        "pictureInPicture": "ピクチャー イン ピクチャー",
        "previousEpisode": "前のエピソード",
        "nextEpisode": "次のエピソード",
        "subtitles": "字幕",
        "subtitleOff": "オフ",
        "subtitleLoading": "字幕を読み込み中…",
        "subtitleFailed": "字幕を読み込めませんでした。",
        "subtitleMissing": "字幕の抽出には FFmpeg が必要です。",
        "settings": "設定",
        "speed": "再生速度",
        "stream": "ストリーム",
        "video": "動画",
        "direct": "直接再生",
        "remux": "再多重化",
        "convert": "音声変換",
        "cpuTranscode": "CPU トランスコード",
        "gpuTranscode": "GPU トランスコード",
        "audio": "音声",
        "chapters": "チャプター",
        "offset": "字幕の遅延（秒）",
        "unsupported": "ブラウザがこれらのコーデックに対応していない可能性があります。",
        "missing": "FFmpeg または ffprobe が見つかりません。FFmpeg をインストールまたは設定してから再試行してください。",
        "failed": "再生に失敗しました。ブラウザのコーデック対応とファイルを確認してください。",
        "subtitle_size": "字幕サイズ（%）"
    },
    "ko": {
        "downloading": "다운로드 중",
        "waitDownload": "데이터 다운로드 대기 중…",
        "playable": "재생 가능 위치",
        "unavailable": "아직 다운로드되지 않은 위치입니다",
        "stalled": "다운로드 정체",
        "paused": "일시 정지됨",
        "ended": "재생 종료",
        "stats": "실시간 스트림 정보",
        "copyFrame": "영상 화면 복사",
        "copySubFrame": "자막 포함 화면 복사",
        "copyTime": "현재 재생 시간 복사",
        "copyStats": "정보 복사",
        "transfer": "전송 속도",
        "videoRate": "영상 비트레이트 ≈",
        "display": "표시 크기",
        "fps": "표시 FPS",
        "dropped": "누락 / 전체",
        "decode": "디코딩 시간",
        "buffer": "버퍼",
        "status": "상태",
        "playing": "재생 중",
        "waiting": "버퍼링 중",
        "copied": "복사됨",
        "copyFailed": "복사 실패",
        "sourceFps": "원본 FPS",
        "close": "닫기",
        "play": "재생",
        "pause": "일시정지",
        "seek": "위치",
        "elapsed": "경과 시간",
        "seeking": "탐색 중…",
        "reading": "미디어를 읽는 중…",
        "repairPts": "동영상 타임스탬프를 복구했습니다",
        "volume": "볼륨",
        "fullscreen": "전체 화면",
        "pictureInPicture": "화면 속 화면",
        "previousEpisode": "이전 에피소드",
        "nextEpisode": "다음 에피소드",
        "subtitles": "자막",
        "subtitleOff": "끔",
        "subtitleLoading": "자막을 불러오는 중…",
        "subtitleFailed": "자막을 불러오지 못했습니다.",
        "subtitleMissing": "자막 추출에는 FFmpeg가 필요합니다.",
        "settings": "설정",
        "speed": "재생 속도",
        "stream": "스트림",
        "video": "동영상",
        "direct": "직접 재생",
        "remux": "리먹스",
        "convert": "오디오 변환",
        "cpuTranscode": "CPU 실시간 트랜스코딩",
        "gpuTranscode": "GPU 하드웨어 트랜스코딩",
        "audio": "오디오",
        "chapters": "챕터",
        "offset": "자막 지연(초)",
        "unsupported": "브라우저가 이 코덱을 지원하지 않을 수 있습니다.",
        "missing": "FFmpeg 또는 ffprobe를 찾을 수 없습니다. FFmpeg를 설치하거나 설정한 뒤 다시 시도하세요.",
        "failed": "재생에 실패했습니다. 브라우저 코덱 지원과 파일을 확인하세요.",
        "subtitle_size": "자막 크기(%)"
    },
    "es": {
        "downloading": "Descargando",
        "waitDownload": "Esperando más datos…",
        "playable": "Reproducible hasta",
        "unavailable": "Posición aún no descargada",
        "stalled": "Descarga sin avance",
        "paused": "En pausa",
        "ended": "Finalizado",
        "stats": "Estadísticas en vivo",
        "copyFrame": "Copiar fotograma",
        "copySubFrame": "Copiar fotograma con subtítulos",
        "copyTime": "Copiar tiempo de reproducción",
        "copyStats": "Copiar datos",
        "transfer": "Transferencia",
        "videoRate": "Bitrate de vídeo ≈",
        "display": "Pantalla",
        "fps": "FPS actuales",
        "dropped": "Perdidos / total",
        "decode": "Decodificación",
        "buffer": "Búfer",
        "status": "Estado",
        "playing": "Reproduciendo",
        "waiting": "Cargando",
        "copied": "Copiado",
        "copyFailed": "Error al copiar",
        "sourceFps": "FPS de origen",
        "close": "Cerrar",
        "play": "Reproducir",
        "pause": "Pausar",
        "seek": "Posición",
        "elapsed": "Transcurrido",
        "seeking": "Buscando…",
        "reading": "Leyendo multimedia…",
        "repairPts": "Marcas de tiempo de vídeo reparadas",
        "volume": "Volumen",
        "fullscreen": "Pantalla completa",
        "pictureInPicture": "Imagen en imagen",
        "previousEpisode": "Episodio anterior",
        "nextEpisode": "Episodio siguiente",
        "subtitles": "Subtítulos",
        "subtitleOff": "Desactivados",
        "subtitleLoading": "Cargando subtítulos…",
        "subtitleFailed": "No se pudieron cargar los subtítulos.",
        "subtitleMissing": "La extracción de subtítulos requiere FFmpeg.",
        "settings": "Configuración",
        "speed": "Velocidad de reproducción",
        "stream": "Flujo",
        "video": "Vídeo",
        "direct": "Directo",
        "remux": "Remultiplexar",
        "convert": "Conversión de audio",
        "cpuTranscode": "Transcodificación por CPU",
        "gpuTranscode": "Transcodificación por GPU",
        "audio": "Audio",
        "chapters": "Capítulo",
        "offset": "Retraso de subtítulos (segundos)",
        "unsupported": "Es posible que el navegador no admita estos códecs.",
        "missing": "No se encuentra FFmpeg o ffprobe. Instala o configura FFmpeg y vuelve a intentarlo.",
        "failed": "La reproducción falló. Comprueba la compatibilidad de códecs del navegador y el archivo.",
        "subtitle_size": "Tamaño de subtítulos (%)"
    }
};
const styles = String.raw`
.mdc-video-player video::cue, .mdc-video-text-subtitles {
    font-family: inherit;
    font-size: 1.5rem;
    color: white;
    background-color: transparent;
    text-shadow: -3px 0 0 black, 3px 0 0 black, 0 -3px 0 black, 0 3px 0 black,
                 -2px -2px 0 black, 2px -2px 0 black,
                 -2px 2px 0 black, 2px 2px 0 black, 0 0 3px black;
}
.mdc-video-player video.mdc-plain-subtitles::cue, .mdc-video-text-subtitles {
    text-shadow: -2px 0 black, 2px 0 black, 0 -2px black, 0 2px black,
                 -1.4px -1.4px black, 1.4px -1.4px black,
                 -1.4px 1.4px black, 1.4px 1.4px black;
}
.mdc-video-text-subtitles {
    position: absolute;
    left: 50%;
    transform: translateX(-50%);
    box-sizing: border-box;
    padding-inline: 4%;
    pointer-events: none;
    text-align: center;
    line-height: 1.25;
    white-space: pre-line;
    overflow-wrap: anywhere;
}
.mdc-video-player video::-webkit-media-text-track-display {
    background-color: transparent;
}
.mdc-video-player :is(.mdc-video-titlebar, .mdc-video-controls) {
    opacity: 0;
    pointer-events: none;
    transition: opacity .18s ease;
    color: white;
}
/* Keep the bar filter off the ancestor of the settings and speed popups. */
.mdc-video-player :is(.mdc-video-titlebar, .mdc-video-controls)::before {
    content: "";
    position: absolute;
    inset: 0;
    z-index: -1;
    pointer-events: none;
}
.mdc-video-player .mdc-video-titlebar::before {
    bottom: auto;
    height: max(100%, 96px);
    background: linear-gradient(to bottom, rgba(0, 0, 0, .65), transparent);
}
.mdc-video-player:not(.mdc-compact) .mdc-video-controls::before {
    top: auto;
    height: max(100%, 120px);
    background: linear-gradient(to top, rgba(0, 0, 0, .8), transparent);
}
.mdc-video-player.mdc-controls-visible :is(.mdc-video-titlebar, .mdc-video-controls) {
    opacity: 1;
    pointer-events: auto;
}
.mdc-video-player .mdc-video-viewport {
    position: absolute;
    inset: 0;
    display: grid;
    grid-template: minmax(0, 1fr) / minmax(0, 1fr);
    place-items: center;
    overflow: hidden;
    z-index: 0;
}
.mdc-video-player video {
    display: block;
    object-fit: contain;
}
.mdc-video-seek-loading:not([hidden]) {
    position: absolute;
    inset: 0;
    z-index: 1;
    display: grid;
    place-items: center;
    background: black;
}
.mdc-video-seek-loading canvas {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: contain;
    opacity: 0.85;
}
.mdc-video-seek-loading::before {
    position: relative;
    z-index: 1;
    content: '';
    width: 2.5rem;
    height: 2.5rem;
    border: 3px solid #666;
    border-top-color: white;
    border-radius: 50%;
    animation: mdc-video-spin 0.8s linear infinite;
}
@keyframes mdc-video-spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) {
    .mdc-video-seek-loading::before { animation: none; }
}
.mdc-video-pgs {
    position: absolute;
    inset: 0;
    margin: auto;
    overflow: hidden;
    pointer-events: none;
}
.mdc-video-pgs img {
    position: absolute;
    max-width: none;
}
/* Size the video to the full window so toggling the controls never resizes it. */
.mdc-video-player.mdc-native-player {
    width: 100vw;
    max-width: none;
    height: 100dvh;
    isolation: isolate;
}
.mdc-native-player:not(.mdc-controls-visible) :is(.mdc-video-titlebar, .mdc-video-controls) {
    display: none;
}
.mdc-video-player:not(.mdc-controls-visible) { cursor: none; }
.mdc-video-controls {
    position: absolute; bottom: 0; left: 0; right: 0; z-index: 10;
    display: flex; flex-direction: column; gap: 8px; padding: 12px;
}
.mdc-video-buttons { display: flex; align-items: center; gap: 8px; width: 100%; }
.mdc-video-controls button {
    display: flex; align-items: center; justify-content: center;
    width: 36px; height: 36px; min-width: 36px; min-height: 36px;
    font-size: 14px; padding: 0; flex-shrink: 0;
    background: transparent; color: white; border: 0; cursor: pointer;
}
.mdc-video-controls button svg { width: 1.715em; height: 1.715em; }
.mdc-video-rate {
    position: relative; display: flex; flex: none; align-items: center;
}
.mdc-video-rate-label {
    color: white; font-size: 16px; line-height: 1; font-variant-numeric: tabular-nums;
    text-align: center; white-space: nowrap; pointer-events: none;
}
.mdc-video-rate-popup {
    position: absolute; z-index: 30; right: -64px; bottom: calc(100% + 28px);
    width: min(240px, 80vw); box-sizing: border-box; padding: 10px 14px 9px;
    border-radius: 6px; background: linear-gradient(to top, #000d, #0009);
}
.mdc-video-rate-slider {
    display: block; width: 100%; height: 18px; margin: 0; padding: 0;
    appearance: none; background: transparent; border: 0; cursor: pointer;
}
.mdc-rate-ticks {
    display: flex; justify-content: space-between; margin: 0 6px; height: 23px;
    font: 12px/1 system-ui, sans-serif; font-variant-numeric: tabular-nums;
}
.mdc-rate-ticks span {
    width: 0; display: flex; flex-direction: column; align-items: center;
    gap: 4px; color: #fffd;
}
.mdc-rate-ticks span::before { content: ""; width: 1px; height: 6px; background: currentColor; }
.mdc-rate-ticks span:empty::before { height: 3px; opacity: .6; }
.mdc-rate-ticks .active { color: var(--mdc-blue); font-weight: 600; }
.mdc-video-rate-slider::-webkit-slider-runnable-track {
      height: 4px; border-radius: 2px;
      background: linear-gradient(to right, var(--mdc-blue) var(--rate-progress, 20%),
          #666 var(--rate-progress, 20%));
  }
.mdc-video-rate-slider::-webkit-slider-thumb {
      appearance: none; -webkit-appearance: none;
      width: 12px; height: 12px; margin-top: -4px;
      border: 0; border-radius: 50%; background: var(--mdc-blue);
  }
.mdc-video-rate-slider::-moz-range-track {
      height: 4px; border: 0; border-radius: 2px; background: #666;
  }
.mdc-video-rate-slider::-moz-range-progress {
      height: 4px; border: 0; border-radius: 2px; background: var(--mdc-blue);
  }
.mdc-video-rate-slider::-moz-range-thumb {
      width: 12px; height: 12px; border: 0; border-radius: 50%;
      background: var(--mdc-blue); cursor: pointer;
  }
.mdc-video-rate-slider:focus-visible { outline: 1px solid #5898d4; outline-offset: 3px; }
.mdc-video-controls {
    --mdc-blue: #409EFF;
    --mdc-buffered: rgba(64, 158, 255, 0.40);
    --mdc-unbuffered: rgba(255, 255, 255, 0.15);
    --mdc-divider: rgba(255, 255, 255, 0.30);
}
.mdc-video-seek {
    display: block; width: 100%; min-width: 0;
    /* The played prefix covers availability gaps, regardless of their cause. */
    --track: linear-gradient(to right,
        var(--mdc-blue) 0% var(--seek-progress, 0%),
        transparent var(--seek-progress, 0%)),
        var(--range-track, linear-gradient(to right,
            var(--mdc-buffered) 0% var(--available-end, 0%),
            var(--mdc-unbuffered) var(--available-end, 0%)));
}
.mdc-video-volume {
    --track: linear-gradient(to right, var(--mdc-blue) var(--volume-progress, 100%),
        rgba(255, 255, 255, 0.20) var(--volume-progress, 100%));
}
.mdc-video-controls .mdc-mute { color: #FFFFFF; }
:is(.mdc-video-seek, .mdc-video-volume) {
    margin: 0; appearance: none; -webkit-appearance: none; height: 18px;
    background: transparent; cursor: pointer; accent-color: var(--mdc-blue);
}
:is(.mdc-video-seek, .mdc-video-volume)::-webkit-slider-runnable-track {
    height: 4px; border-radius: 2px; background: var(--track);
}
:is(.mdc-video-seek, .mdc-video-volume)::-webkit-slider-thumb {
    appearance: none; -webkit-appearance: none; width: 12px; height: 12px;
    margin-top: -4px; border: 0; border-radius: 50%; background: var(--mdc-blue);
}
:is(.mdc-video-seek, .mdc-video-volume)::-moz-range-track {
    height: 4px; border-radius: 2px; background: var(--track);
}
:is(.mdc-video-seek, .mdc-video-volume)::-moz-range-progress { background: transparent; }
:is(.mdc-video-seek, .mdc-video-volume)::-moz-range-thumb {
    width: 12px; height: 12px; border: 0; border-radius: 50%; background: var(--mdc-blue);
}
.mdc-video-volume { width: 80px; }
@media (min-width: 601px) {
    .mdc-video-volume + button[data-icon=picture_in_picture] { margin-inline-start: 12px; }
}
.mdc-player-panel.mdc-playback-menu {
    bottom: 100%; right: 12px; box-sizing: border-box;
    width: max-content; max-width: min(44rem, calc(100% - 24px));
    max-height: max(5rem, calc(100dvh - 160px));
    overflow-x: hidden;
}
.mdc-playback-menu > :is(div, label) { padding-block: 3px; }
.mdc-playback-menu > * { min-width: 0; white-space: normal; overflow-wrap: anywhere; }
.mdc-playback-menu [hidden], .mdc-playback-menu div:empty { display: none; }
.mdc-stream-header {
    display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px;
}
.mdc-stream-actions {
    display: inline-flex; align-items: center; gap: 4px;
    margin-inline-start: auto; min-width: 0; max-width: 100%;
}
.mdc-stream-header .mdc-change-mode:not([hidden]) {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    box-sizing: border-box; width: max-content; min-width: 0; max-width: 100%;
    height: auto; min-height: 28px; flex-shrink: 1; padding: 3px 8px;
    color: #9ecbff; background: transparent; border: 0;
    border-radius: 6px; font: inherit; cursor: pointer;
}
.mdc-stream-header button > span:first-child { flex: none; }
.mdc-stream-header button > span:last-child { min-width: 0; }
.mdc-stream-header button svg { display: block; width: 18px; height: 18px; }
.mdc-stream-header button:is(:hover, :focus-visible) { color: #d1e7ff; }
.mdc-playback-menu > label:nth-child(1 of label:not([hidden])) {
    border-top: 1px solid rgba(255, 255, 255, 0.10); padding-top: 7px; margin-top: 5px;
}
.mdc-playback-menu label:not([hidden]) {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
}
.mdc-playback-menu label > span { color: #bdcad9; }
.mdc-playback-menu select, .mdc-playback-menu input {
    color: white; background: #30343b; padding: 6px 8px; border: 0; outline: 0; border-radius: 5px;
    box-sizing: border-box; min-width: 0; max-width: 65%; height: auto; font: inherit;
}
.mdc-playback-menu select { width: auto; flex: 0 1 auto; text-overflow: ellipsis; }
.mdc-playback-menu input { width: 90px; }
.mdc-playback-menu small { color: #c4cad6; }
.mdc-player-warning { color: #ffcf76; }
.mdc-player-about { display: flex; justify-content: flex-end; align-items: center; gap: 8px; }
.mdc-player-about a, .mdc-live-stats footer a {
    color: #9ecbff; text-decoration: none;
}
.mdc-player-about span, .mdc-live-stats footer span {
    color: #9aa3b2; font-size: 12px; white-space: nowrap;
}
:is(.mdc-player-about, .mdc-live-stats footer) a:is(:hover, :focus-visible) {
    color: white; text-decoration: underline;
}
.mdc-video-notices {
    position: absolute; top: 3.75rem; left: 12px; right: 12px; z-index: 1;
    display: grid; justify-items: center; gap: 4px;
    pointer-events: none;
}
.mdc-video-notices > span {
    padding: 4px 8px; background: #262626; color: white; border-radius: 4px;
    text-align: center; overflow-wrap: anywhere; min-width: 0;
}
.mdc-video-time .mdc-time-divider { color: var(--mdc-divider); }
.mdc-video-time {
    color: rgba(255, 255, 255, 0.95);
    font-size: 1rem; line-height: 1.5rem; font-weight: 600;
    white-space: nowrap; font-variant-numeric: tabular-nums;
}
@media (max-width: 600px) {
    .mdc-video-volume { display: none; }
    .mdc-video-player video::cue, .mdc-video-text-subtitles { font-size: 1.125rem; }
}
@media (max-width: 480px) {
    .mdc-video-buttons { gap: 3px; }
    .mdc-video-time { font-size: 12px; }
}
.mdc-player-panel {
    position: absolute;
    z-index: 12;
    color: #f0f5fa;
    background: rgba(14, 20, 29, .95);
    border: 1px solid #ffffff26;
    border-radius: 10px;
    box-shadow: 0 6px 28px #0005;
    font: 13px/1.45 system-ui, sans-serif;
    cursor: default;
    overflow: auto;
}
@supports (backdrop-filter: blur(8px)) or (-webkit-backdrop-filter: blur(8px)) {
    .mdc-video-player:not(.no-blur) > .mdc-player-panel:not([hidden]),
    .mdc-controls-visible:not(.no-blur) .mdc-playback-menu:not([hidden]) {
        background-color: rgba(14, 20, 29, var(--panel-opacity, .85));
        -webkit-backdrop-filter: blur(8px);
        backdrop-filter: blur(8px);
    }
}
:is(.mdc-live-stats, .mdc-playback-menu) { padding: 9px 14px 12px; }
.mdc-live-stats {
    --panel-opacity: .88;
    top: 58px;
    left: 12px;
    box-sizing: border-box; width: max-content; max-width: min(44rem, calc(100% - 24px));
    max-height: calc(100% - 148px);
    font-variant-numeric: tabular-nums; overflow-wrap: anywhere;
}
.mdc-panel-heading, .mdc-live-stats > div {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 3px 0;
}
.mdc-live-stats header {
    cursor: grab;
    touch-action: none;
    user-select: none;
}
.mdc-live-stats header.dragging { cursor: grabbing; }
.mdc-panel-heading strong { margin-inline-end: auto; font-size: 15px; }
.mdc-playback-menu .mdc-close-settings {
    width: auto; min-width: 28px; height: 28px; min-height: 0;
    font: 19px/1 system-ui, sans-serif; border-radius: 6px;
}
.mdc-playback-menu .mdc-close-settings:is(:hover, :focus-visible) { background: #ffffff20; }
.mdc-player-panel > footer {
    border-top: 1px solid rgba(255, 255, 255, 0.10);
    margin-top: 5px;
    padding-top: 7px;
    text-align: right;
    color: #a6b6c9;
    font-size: 12px;
}
/* Size text rows from their contents, not a percentage of the panel itself. */
.mdc-live-stats > div > span { color: #bdcad9; }
.mdc-live-stats > div:not(:has(> canvas)) > span { flex: 0 0 auto; }
.mdc-live-stats > div:not(:has(> canvas)) > b { overflow-wrap: anywhere; }
.mdc-live-stats > .mdc-stalled > span { color: #dfba80; }
.mdc-live-stats > div:has(> canvas) {
    display: grid; grid-template-columns: minmax(0, 1fr) min(20%, 72px) minmax(0, 1fr);
}
.mdc-live-stats > div:has(> canvas) > span { min-width: 0; }
.mdc-live-stats canvas { display: block; width: 100%; min-width: 0; height: 18px; }
.mdc-live-stats b { min-width: 0; color: #fff; margin-left: auto; text-align: right; font-weight: 500; }
.mdc-live-stats div:has(canvas) b { color: #77ebdc; }
.mdc-stat-video-color { display: block; font-size: 11px; font-weight: 400; color: #9aa7b8; }
.mdc-stat-video-color:empty { display: none; }
.mdc-panel-heading, .mdc-live-stats > :is(div:nth-of-type(6), div:nth-of-type(9)) {
    border-bottom: 1px solid rgba(255, 255, 255, 0.10);
    padding-bottom: 7px;
    margin-bottom: 5px;
}
.mdc-stream-menu { z-index: 15; padding: 5px; max-height: 100%; }
.mdc-live-stats button, .mdc-stream-menu button {
    display: block;
    background: transparent;
    padding: 5px 8px;
    border: 0;
    border-radius: 6px;
    color: inherit;
    cursor: pointer;
}
.mdc-stream-menu button {
    display: grid;
    grid-template-columns: 20px 1fr auto;
    align-items: center;
    gap: 10px;
    width: 100%;
    padding: 8px 12px;
    text-align: left;
    white-space: nowrap;
}
.mdc-video-player > .mdc-stream-menu { overflow: visible; }
.mdc-frame-row { position: relative; display: flex; }
.mdc-frame-row > button:first-child { flex: 1; }
.mdc-stream-menu .mdc-frame-arrow {
    display: grid;
    place-items: center;
    grid-template-columns: 1fr;
    width: 32px;
    padding: 0;
    font-size: 22px;
    line-height: 1;
}
.mdc-frame-sub { max-height: none; width: max-content; max-width: calc(100vw - 12px); }
.mdc-stream-menu .mdc-frame-arrow[hidden], .mdc-frame-sub[hidden] { display: none; }
.mdc-frame-row:has(.mdc-frame-sub:not([hidden])) { background: #ffffff12; border-radius: 6px; }
.mdc-stream-menu svg { display: block; width: 20px; height: 20px; }
.mdc-stream-menu kbd { margin-left: 16px; font: inherit; color: #bdcad9; }
.mdc-stream-menu button[aria-pressed="true"] svg { color: #77ebdc; }
.mdc-stream-menu button[aria-pressed="true"] span:nth-child(2)::after { content: ' ✓'; }
.mdc-live-stats .mdc-copy-stats {
    display: inline-flex; align-items: center; gap: 5px; white-space: nowrap;
    color: #9ecbff; font: inherit; transition: background-color .15s, color .15s;
}
.mdc-copy-stats svg { width: 16px; height: 16px; }
.mdc-live-stats .mdc-copy-stats:is(:hover, :focus-visible) {
    color: #d1e7ff; background: rgba(64, 158, 255, 0.18);
}
.mdc-live-stats button:last-child { font-size: 19px; line-height: 1; }
:is(.mdc-live-stats, .mdc-stream-menu) button:is(:hover, :focus-visible) { background: #ffffff20; }

.mdc-live-stats > div[hidden] { display: none; }
.mdc-clock-row {
    container-type: inline-size; flex: 1 1 0;
    display: flex; align-items: center; gap: 10px; min-width: 0; margin-right: auto;
}
.mdc-download-info {
    color: rgba(255, 255, 255, 0.72); font-size: .875rem; font-weight: 400; line-height: 1.5rem;
    font-variant-numeric: tabular-nums;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.mdc-download-info::before {
    content: "·"; color: var(--mdc-divider); margin-inline-end: 10px;
}
@media (max-width: 600px) {
    .mdc-clock-row { gap: 5px; }
    .mdc-download-info { font-size: 11px; }
    .mdc-download-info::before { margin-inline-end: 5px; }
}
@container (max-width: 275px) {
    .mdc-playable-label { display: none; }
}

.mdc-video-player { position: relative; width: 100%; height: 100%; overflow: hidden; }
video { width: 100%; height: 100%; }
/* Keep layout lower in specificity than the shared controls' visibility rules. */
.mdc-video-titlebar {
    position: absolute;
    inset: 0 0 auto;
    z-index: 10;
    display: flex;
    align-items: center;
    gap: .75rem;
    padding: .5rem .75rem;
}
#player-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 600; }
.mdc-demo-close {
    display: inline-grid;
    place-items: center;
    flex: none;
    min-width: 40px;
    min-height: 36px;
    border: 0;
    border-radius: 4px;
    color: inherit;
    background: transparent;
    cursor: pointer;
}
.mdc-demo-close:hover { background: #ffffff20; }

:host { display:inline-block; width:100%; aspect-ratio:16/9; color:#fff; background:#000; font:16px system-ui,sans-serif }
.mdc-video-player.no-controls :is(.mdc-video-controls,.mdc-video-titlebar){display:none}
.mdc-video-player { background:black; color:white }
.mdc-demo-close { font-size:24px }
.mdc-compact .mdc-video-titlebar,
.mdc-compact .mdc-video-buttons > :not(.mdc-pip-control) { display: none; }
.mdc-compact .mdc-video-controls {
    flex-direction: row; align-items: center; gap: 6px; padding: 6px 10px 8px;
}
.mdc-compact .mdc-video-buttons { display: contents; }
.mdc-compact .mdc-video-seek { flex: 1; }
.mdc-compact .mdc-pip-play { order: -1; }
.mdc-compact .mdc-video-controls .mdc-pip-control {
    width: 30px; min-width: 30px; height: 30px; min-height: 30px; margin: 0;
}
.mdc-compact .mdc-pip-control svg { width: 20px; height: 20px; }
.mdc-compact .mdc-video-controls::before {
    top: -28px;
    background: linear-gradient(to top, rgba(0, 0, 0, .78), transparent);
}
.mdc-compact.mdc-native-player video { cursor: move; }
.mdc-compact.mdc-controls-visible .mdc-video-text-subtitles { translate: 0 max(-38px, -24vh); }
`;

// MediaSession is shared by all players in the document.
let pipOwner;

function bindPipTimeline(video, signal, timeline, jump) {
    const session = navigator.mediaSession;
    if (!session?.setPositionState) return;
    let last, handlesSeek = false;
    const release = () => {
        if (pipOwner !== release) return;
        pipOwner = undefined;
        if (handlesSeek) session.setActionHandler('seekto', null);
        handlesSeek = false;
        if (last) session.setPositionState();
        last = undefined;
    };
    const sync = () => {
        if (pipOwner !== release || video.seeking || !video.readyState) return;
        const state = timeline();
        if (!state) return;
        const {duration, position, remux} = state;
        const rate = video.playbackRate;
        if (!(duration > 0 && Number.isFinite(duration) && Number.isFinite(position) && rate > 0)) return;
        if (position < 0 || position > duration + 0.5) return;
        const now = performance.now();
        const running = !video.paused && !video.ended && video.readyState >= 3;
        // Let the browser advance its own clock between discontinuities. Repeated
        // timeupdate samples are quantized and can pull the native thumb backward.
        if (last && last.duration === duration && last.rate === rate && last.running === running &&
                last.remux === remux) {
            const predicted = last.position + (running ? (now - last.time) * rate / 1000 : 0);
            if (Math.abs(predicted - position) < 0.35) return;
        }
        if (handlesSeek !== remux && session.setActionHandler) {
            try {
                session.setActionHandler('seekto', remux ? ({seekTime}) => {
                    if (pipOwner === release && Number.isFinite(seekTime)) jump(seekTime);
                } : null);
                handlesSeek = remux;
            } catch { /* Some browsers expose position state without seek actions. */ }
        }
        const current = Math.min(position, duration);
        session.setPositionState({duration, position: current, playbackRate: rate});
        last = {duration, position: current, time: now, rate, running, remux};
    };
    video.addEventListener('enterpictureinpicture', () => {
        pipOwner?.();
        pipOwner = release;
        sync();
    }, {signal});
    video.addEventListener('leavepictureinpicture', release, {signal});
    signal.addEventListener('abort', release, {once: true});
    for (const event of ['playing', 'pause', 'seeked', 'ratechange', 'timeupdate', 'ended']) {
        video.addEventListener(event, sync, {signal});
    }
}

// Move the inner player, not the custom element: disconnecting the host
// would tear down its stream, subtitle tracks and pending requests.
async function openCaptionWindow(root, video, signal, onWindowChange) {
    const home = root.getRootNode();
    const aspect = video.videoWidth && video.videoHeight ? video.videoWidth / video.videoHeight : 16 / 9;
    const popup = await window.documentPictureInPicture.requestWindow({
        width: 480, height: Math.round(480 / aspect),
    });
    if (signal.aborted || !root.isConnected) {
        popup.close();
        return;
    }
    const doc = popup.document;
    const container = doc.createElement('div');
    container.style.cssText = 'display:block;width:100vw;height:100vh';
    doc.body.style.cssText = 'margin:0;overflow:hidden;background:black';
    doc.body.append(container);
    const shadow = container.attachShadow({mode: 'open'});
    const style = doc.createElement('style');
    style.textContent = styles;
    root.classList.add('mdc-compact');
    shadow.append(style);
    const close = () => popup.close();
    popup.addEventListener('pagehide', () => {
        signal.removeEventListener('abort', close);
        if (signal.aborted || root.ownerDocument !== doc) return;
        root.classList.remove('mdc-compact');
        home.append(root);
        onWindowChange(null);
    }, {once: true});
    signal.addEventListener('abort', close, {once: true});
    shadow.append(root);
    onWindowChange(popup);
}

function initialize(root, original, api, initial, labels, autoplay) {
    const video = root.querySelector('video');
    const direct = initial.direct;
    const subtitleLabels = new Map(initial.subtitles.map(track => [track.id, track.label]));
    let stopped = false;
    const events = new AbortController();
    const listen = (target, event, handler) => target.addEventListener(event, handler, {signal: events.signal});
    const bar = document.createElement('div');
    bar.className = 'mdc-video-controls';
    bar.setAttribute('part', 'controls');
    root.append(bar);
    const buttons = document.createElement('div');
    buttons.className = 'mdc-video-buttons';
    bar.append(buttons);
    const iconPaths = {
        settings: 'M3 5h3V3h3v2h12v2H9v2H6V7H3zm0 6h12V9h3v2h3v2h-3v2h-3v-2H3zm0 6h5v-2h3v2h10v2H11v2H8v-2H3z',
        swap_horiz: 'M6.99 11 3 15l3.99 4v-3H14v-2H6.99v-3zM21 9l-3.99-4v3H10v2h7.01v3L21 9z',
        play_arrow: 'M8 5v14l11-7z',
        pause: 'M6 5h4v14H6zm8 0h4v14h-4z',
        picture_in_picture: 'M2 4h20v16H2zm2 2v12h16V6zm7 5h8v6h-8z',
        camera: 'M2 6h5l2-3h6l2 3h5v15H2zm10 2a5 5 0 1 0 0 10 5 5 0 1 0 0-10zm0 2a3 3 0 1 1 0 6 3 3 0 1 1 0-6z',
        clock: 'M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20zm0 2a8 8 0 1 1 0 16 8 8 0 1 1 0-16zm-1 2h2v6l4 2-1 2-5-3z',
        stats: 'M3 20V10h4v10zm7 0V4h4v16zm7 0v-7h4v7z',
        content_copy: 'M15 2H5a2 2 0 0 0-2 2v12h2V4h10V2zm4 4H9a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2zm0 14H9V8h10v12z',
        volume_up: 'M3 9v6h4l5 5V4L7 9H3zm13.5 3a4.5 4.5 0 0 0-2.5-4v8a4.5 4.5 0 0 0 2.5-4zM14 3.2v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6z',
        volume_off: 'M3 9v6h4l5 5V4L7 9H3zm12.4-.4L18 11.2l2.6-2.6L22 10l-2.6 2.6L22 15.2l-1.4 1.4-2.6-2.6-2.6 2.6-1.4-1.4 2.6-2.6L14 10z',
        skip_previous: 'M6 6h2v12H6zm3 6 9 6V6z',
        skip_next: 'M16 6h2v12h-2zM6 6v12l9-6z',
        fullscreen: 'M7 14H5v5h5v-2H7v-3zm-2-4h2V7h3V5H5v5zm12 7h-3v2h5v-5h-2v3zM14 5v2h3v3h2V5h-5z',
    };
    const setIcon = (element, name) => {
        if (element.dataset.icon === name) return;
        element.dataset.icon = name;
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 24 24');
        svg.setAttribute('width', '24');
        svg.setAttribute('height', '24');
        svg.setAttribute('fill', 'currentColor');
        svg.setAttribute('aria-hidden', 'true');
        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', iconPaths[name]);
        svg.append(path);
        element.replaceChildren(svg);
    };
    // Bind only player-owned text. Track names and media titles come from the host.
    const bindings = [];
    const localize = render => {
        bindings.push(render);
        render();
    };
    const caption = (node, key) => localize(() => { node.textContent = labels[key]; });
    const accessible = (node, key, tooltip = false) => localize(() => {
        node.setAttribute('aria-label', labels[key]);
        if (tooltip) node.title = labels[key];
    });
    const option = (key, value) => {
        const node = new Option('', value);
        caption(node, key);
        return node;
    };
    const button = (icon, key, action) => {
        const element = document.createElement('button');
        element.type = 'button';
        if (icon) setIcon(element, icon);
        accessible(element, key, true);
        element.onclick = action;
        buttons.append(element);
        return element;
    };
    let download = {active: labels.partial, revision: 0};
    let waitingAt = null, resumeDownload = autoplay, availableEnd = 0, loadedRevision = 0;
    let watchTimer, watching = false, observations = 0, probing = false, lastProbe = 0;
    let requested = autoplay;
    const setPlayback = playing => {
        requested = playing;
        if (waitingAt !== null) {
            resumeDownload = playing;
            update();
            if (playing) continueDownload();
        } else if (playAfterSeek !== null) {
            playAfterSeek = playing;
            update();
        } else if (playing) return video.play();
        else video.pause();
    };
    const toggle = () => setPlayback(!wantsPlayback())?.catch(show);
    const episode = name => root.dispatchEvent(new CustomEvent(name));
    if (labels.previous) button('skip_previous', 'previousEpisode', () => episode('mdcprevious'));
    const play = button('play_arrow', 'play', toggle);
    if (labels.following) button('skip_next', 'nextEpisode', () => episode('mdcnext'));
    play.classList.add('mdc-pip-control', 'mdc-pip-play');
    const time = document.createElement('span');
    time.className = 'mdc-video-time';
    accessible(time, 'elapsed');
    const elapsedText = document.createTextNode(''), durationText = document.createTextNode('');
    const divider = document.createElement('span');
    divider.className = 'mdc-time-divider';
    divider.textContent = ' / ';
    time.append(elapsedText, divider, durationText);
    const clockRow = document.createElement('div');
    clockRow.className = 'mdc-clock-row';
    clockRow.append(time);
    buttons.append(clockRow);
    const seek = document.createElement('input');
    seek.type = 'range'; seek.min = 0; seek.max = 1000; seek.value = 0;
    accessible(seek, 'seek');
    // A partial file's thumb can preview a target, but only verified playback
    // advances the fill. Commit on change, even if the range is still :active.
    let previewingSeek = false;
    seek.oninput = () => {
        previewingSeek = true;
        if (download.active) return;
        seek.style.setProperty('--seek-progress', `${seek.value / 10}%`);
        if (!copying && duration()) jump(seek.value / 1000 * duration());
    };
    seek.className = 'mdc-video-seek';
    bar.prepend(seek);
    const host = root.getRootNode().host;
    const toggleMute = () => { host.muted = !isMuted(); };
    const mute = button('volume_up', 'volume', toggleMute);
    mute.classList.add('mdc-mute', 'mdc-pip-control');
    let lastVolume;
    const volume = document.createElement('input');
    volume.type = 'range'; volume.min = 0; volume.max = 1; volume.step = .01;
    volume.className = 'mdc-video-volume';
    accessible(volume, 'volume');
    volume.oninput = () => { video.volume = Number(volume.value); host.muted = false; };
    buttons.append(volume);
    let captionWindow = null;
    let nativeFullscreen = labels.nativeWindow && labels.nativeFullscreen;
    const fullscreen = () => {
        if (captionWindow || compact) return;
        if (labels.nativeWindow) {
            nativeFullscreen = !nativeFullscreen;
            root.dispatchEvent(new CustomEvent('mdcfullscreen', {detail: nativeFullscreen}));
            show();
            return;
        }
        const task = root.getRootNode().fullscreenElement === root ? document.exitFullscreen() : root.requestFullscreen?.();
        task?.catch(() => {});
    };
    // Desktop webviews can route the document PiP window to the OS as an about: link.
    const captionPip = !labels.nativeWindow && subtitleLabels.size && window.top === window &&
        window.documentPictureInPicture?.requestWindow;
    const nativePip = labels.nativeWindow && root.getRootNode().host.hasAttribute('native-pip');
    // Hosts without a native PiP handler can still use the browser's video PiP.
    if (nativePip) video.disablePictureInPicture = true;
    let compact = false;
    let pip;
    const toggleCompact = () => {
        compact = !compact;
        root.classList.toggle('mdc-compact', compact);
        pip.setAttribute('aria-pressed', String(compact));
        root.dispatchEvent(new CustomEvent('mdcpip', {detail: compact}));
        root.dispatchEvent(new Event('mdcwindowchange'));
        show();
    };
    if (nativePip || captionPip || (document.pictureInPictureEnabled && video.requestPictureInPicture)) {
        pip = button('picture_in_picture', 'pictureInPicture', async () => {
            if (nativePip) {
                if (nativeFullscreen) fullscreen();
                toggleCompact();
                return;
            }
            if (captionWindow) return captionWindow.close();
            try {
                if (root.getRootNode().pictureInPictureElement === video) {
                    await document.exitPictureInPicture();
                } else if (captionPip) {
                    await openCaptionWindow(root, video, events.signal, popup => {
                        captionWindow = popup;
                        pip.setAttribute('aria-pressed', String(!!popup));
                        root.focus({preventScroll: true});
                        root.dispatchEvent(new Event('mdcwindowchange'));
                        show();
                    });
                } else await video.requestPictureInPicture();
            } catch {
                if (!stopped) show();
            }
        });
        pip.classList.add('mdc-pip-control');
    }
    if (labels.nativeWindow || root.requestFullscreen)
        button('fullscreen', 'fullscreen', fullscreen).classList.add('mdc-pip-fullscreen');
    let info = {}, base = 0, copying = false, chosen = -1, tried = false, encoding = '', triedGPU = false, triedCPU = false;
    let pendingSeek = null, lastTime = 0, queuedJump = null, jumpTimer, locating;
    let probed = false, earlyFailure = null;
    let playAfterSeek = null;
    let seekRetry, seekTimeout, preroll;
    const isMuted = () => (preroll || video).muted;
    const setMuted = muted => {
        (preroll || video).muted = muted;
        update();
    };
    const stopPreroll = () => {
        if (!preroll) return;
        cancelAnimationFrame(preroll.frame);
        video.pause();
        video.playbackRate = preroll.playbackRate;
        video.muted = preroll.muted;
        preroll = null;
    };
    let seekSubtitleReady = () => true, prepareSeekSubtitle = () => {};
    const containsTime = (ranges, time) => {
        for (let i = 0; i < ranges.length; i++) {
            if (ranges.start(i) <= time && time <= ranges.end(i)) return true;
        }
        return false;
    };
    const seekLoading = document.createElement('div');
    seekLoading.className = 'mdc-video-seek-loading';
    seekLoading.hidden = true;
    seekLoading.setAttribute('role', 'status');
    accessible(seekLoading, 'seeking');
    video.parentElement.append(seekLoading);
    const wantsPlayback = () => waitingAt !== null ? resumeDownload : playAfterSeek ?? !video.paused;
    const showSeekLoading = () => {
        if (!seekLoading.firstChild && video.readyState >= 2 && video.videoWidth && video.videoHeight) {
            const frame = document.createElement('canvas');
            const scale = Math.min(1, 1920 / Math.max(video.videoWidth, video.videoHeight));
            frame.width = Math.round(video.videoWidth * scale);
            frame.height = Math.round(video.videoHeight * scale);
            try {
                frame.getContext('2d').drawImage(video, 0, 0, frame.width, frame.height);
                seekLoading.append(frame);
            } catch {
                // A decoder reset can invalidate the frame. Keep the spinner usable.
            }
        }
        seekLoading.hidden = false;
    };
    const cancelSeek = (keepFrame = false) => {
        clearTimeout(seekRetry);
        seekRetry = undefined;
        clearTimeout(seekTimeout);
        clearTimeout(jumpTimer);
        locating?.abort();
        locating = queuedJump = pendingSeek = playAfterSeek = null;
        stopPreroll();
        if (!keepFrame) {
            seekLoading.hidden = true;
            seekLoading.replaceChildren();
        }
    };
    const finishSeek = () => {
        const resume = playAfterSeek;
        cancelSeek();
        if (resume && !video.error) video.play().catch(show);
        update();
    };
    const failSeek = () => {
        if (encoding === 'gpu' && nextEncoding()) {
            recoverPlayback({code: 4, when: position(), resume: wantsPlayback()});
            return;
        }
        finishSeek();
        report('failed');
        show();
    };
    const position = () => waitingAt ?? queuedJump ?? (base + (pendingSeek ?? video.currentTime));
    const duration = () => Math.max(download.active ? availableEnd : 0, (copying || download.active ? info.duration :
        (Number.isFinite(video.duration) ? video.duration : info.duration)) || 0);
    const clamp = seconds => Math.max(0, Math.min(seconds, duration() ? Math.max(0, duration() - 0.05) : seconds));
    const menu = document.createElement('section');
    menu.className = 'mdc-player-panel mdc-playback-menu';
    accessible(menu, 'settings');
    menu.hidden = true;
    bar.append(menu);
    const settings = button('settings', 'settings', () => {
        ratePopup.hidden = true;
        rateButton.setAttribute('aria-expanded', 'false');
        menu.hidden = !menu.hidden;
        settings.setAttribute('aria-expanded', String(!menu.hidden));
        show();
    });
    const fullscreenButton = buttons.querySelector('.mdc-pip-fullscreen');
    if (fullscreenButton) buttons.insertBefore(settings, fullscreenButton);
    settings.setAttribute('aria-expanded', 'false');
    const rateWrap = document.createElement('span');
    rateWrap.className = 'mdc-video-rate mdc-video-rate-wrap';
    const rateButton = document.createElement('button');
    rateButton.type = 'button';
    rateButton.className = 'mdc-video-rate-button';
    accessible(rateButton, 'speed', true);
    rateButton.setAttribute('aria-expanded', 'false');
    const rateLabel = document.createElement('span');
    rateLabel.className = 'mdc-video-rate-label';
    rateButton.append(rateLabel);
    const ratePopup = document.createElement('div');
    ratePopup.className = 'mdc-video-rate-popup';
    ratePopup.hidden = true;
    const rateSlider = document.createElement('input');
    rateSlider.type = 'range';
    rateSlider.className = 'mdc-video-rate-slider';
    rateSlider.min = '0.5';
    rateSlider.max = '3';
    rateSlider.step = '0.25';
    rateSlider.value = '1';
    accessible(rateSlider, 'speed', true);
    const ticks = document.createElement('div');
    ticks.className = 'mdc-rate-ticks';
    ticks.setAttribute('aria-hidden', 'true');
    for (let speed = Number(rateSlider.min); speed <= Number(rateSlider.max); speed += Number(rateSlider.step)) {
        const tick = document.createElement('span');
        tick.dataset.speed = speed;
        if (Number.isInteger(speed * 2)) tick.textContent = speed + '×';
        ticks.append(tick);
    }
    ratePopup.append(rateSlider, ticks);
    rateWrap.append(rateButton, ratePopup);
    rateButton.addEventListener('click', event => {
        event.stopPropagation();
        ratePopup.hidden = !ratePopup.hidden;
        rateButton.setAttribute('aria-expanded', String(!ratePopup.hidden));
        show();
    });
    buttons.insertBefore(rateWrap, settings);
    const playbackRate = () => (preroll || video).playbackRate;
    const updateRate = () => {
        const value = Math.round(playbackRate() * 4) / 4;
        rateLabel.textContent = value + 'x';
        rateSlider.value = String(value);
        const progress = (value - rateSlider.min) / (rateSlider.max - rateSlider.min);
        rateSlider.style.setProperty('--rate-progress', progress * 100 + '%');
        for (const tick of ticks.children) {
            tick.classList.toggle('active', Number(tick.dataset.speed) === value);
        }
    };
    const setRate = speed => {
          const value = Math.max(0.5, Math.min(3, Math.round(Number(speed) * 4) / 4));
          (preroll || video).playbackRate = value;
        updateRate();
    };
      rateSlider.addEventListener('input', () => setRate(rateSlider.value));
    updateRate();
    const changeRate = amount => setRate(Math.max(0.5, Math.min(3, playbackRate() + amount)));
    const element = (tag, parent, text = '') => {
        const node = document.createElement(tag);
        node.textContent = text;
        parent.append(node);
        return node;
    };
    const field = (key, type) => {
        const row = element('label', menu);
        caption(element('span', row), key);
        const control = element(type, row);
        accessible(control, key);
        return control;
    };
    const streamHeader = element('header', menu);
    streamHeader.className = 'mdc-panel-heading mdc-stream-header';
    const mode = element('strong', streamHeader);
    const streamActions = element('span', streamHeader);
    streamActions.className = 'mdc-stream-actions';
    const changeMode = element('button', streamActions);
    changeMode.className = 'mdc-change-mode';
    changeMode.type = 'button';
    changeMode.hidden = true;
    const changeModeIcon = element('span', changeMode);
    setIcon(changeModeIcon, 'swap_horiz');
    const changeModeLabel = element('span', changeMode);
    const closeSettings = element('button', streamActions, '×');
    closeSettings.className = 'mdc-close-settings';
    closeSettings.type = 'button';
    localize(() => closeSettings.setAttribute('aria-label', labels.settings + ' · ' + labels.close));
    closeSettings.onclick = () => {
        settings.click();
        settings.focus();
    };
    const summary = element('div', menu);
    const currentAudio = element('div', menu);
    // Only known codec identifiers become display text or clipboard content.
    const codecNames = new Map(Object.entries({
        h264: 'H.264', hevc: 'HEVC', av1: 'AV1', vp9: 'VP9', vp8: 'VP8',
        mpeg4: 'MPEG-4 Part 2', mpeg2video: 'MPEG-2', mpeg1video: 'MPEG-1',
        h263: 'H.263', vc1: 'VC-1', wmv3: 'WMV3', mjpeg: 'MJPEG',
        theora: 'Theora', prores: 'ProRes', ffv1: 'FFV1', vvc: 'VVC',
        aac: 'AAC', ac3: 'AC-3', eac3: 'E-AC-3', dts: 'DTS', truehd: 'TrueHD',
        opus: 'Opus', vorbis: 'Vorbis', mp3: 'MP3', mp2: 'MP2', flac: 'FLAC',
        alac: 'ALAC', pcm_s16le: 'PCM', pcm_s24le: 'PCM', pcm_s32le: 'PCM',
    }));
    const codecDisplay = (original, output) => {
        const from = codecNames.get(original) || '—';
        return output && original !== output ? `${from} → ${codecNames.get(output) || '—'}` : from;
    };
    const videoCodec = () => codecDisplay(info.codec, encoding ? 'h264' : null);
    const audioCodec = (track, converted) => codecDisplay(track?.codec, converted ? 'aac' : null);
    const describeVideo = () => {
        const width = info.width || video.videoWidth;
        const height = info.height || video.videoHeight;
        const hdr = {smpte2084:'HDR PQ', 'arib-std-b67':'HDR HLG'}[info.transfer];
        const details = [info.codec || encoding ? videoCodec() : '', width && height ? width + ' × ' + height : '',
            encoding ? 'yuv420p' : info.pixel, !encoding && hdr, !encoding && info.bitrate ? (info.bitrate / 1e6).toFixed(2) + ' Mb/s' : ''].filter(Boolean);
        summary.textContent = details.length ? [labels.video, ...details].join(' · ') : '';
    };
    describeVideo();
    const warning = element('div', menu);
    warning.className = 'mdc-player-warning';
    const notices = element('div', root);
    notices.className = 'mdc-video-notices';
    const message = element('span', notices);
    message.hidden = true;
    message.setAttribute('role', 'status');
    const notice = node => {
        let key;
        const render = () => { node.textContent = key ? labels[key] : ''; };
        localize(render);
        return value => {
            key = value;
            node.hidden = !key;
            render();
        };
    };
    const report = notice(message);
    const source = field('audio', 'select');
    source.parentElement.hidden = true;
    // A browser failure is remembered for this source only. A download can
    // become eligible again when it completes.
    let directFailed = false;
    const directAllowed = () => labels.preferDirect && !directFailed && !download.active;
    const directOption = option('direct', '');
    const updateSourceOptions = () => {
        if (!info.remux) return;
        const allowDirect = directAllowed();
        const multiple = info.audio?.length > 1;
        if (allowDirect && !directOption.parentElement) source.add(directOption, 0);
        else if (!allowDirect) directOption.remove();
        source.value = copying || !allowDirect ? String(chosen) : '';
        source.parentElement.hidden = !multiple;
        changeMode.hidden = multiple || !allowDirect;
    };
    changeMode.onclick = () => {
        if (!directAllowed()) return;
        source.value = copying ? '' : String(chosen);
        source.onchange();
    };
    const delay = field('offset', 'input');
    delay.type = 'number'; delay.min = -600; delay.max = 600; delay.step = 0.1; delay.value = 0;
    delay.parentElement.hidden = !subtitleLabels.size;
    let retime = () => {}, cycleSubtitle = () => {}, resetBitmap = () => {}, syncText = () => {};
    let switchingSource = false;
    let stopTranscodeFeed;
    const webKit = navigator.vendor === 'Apple Computer, Inc.';
    const transcodeURL = (url, hasAudio) => {
        const type = 'video/mp4; codecs="avc1.640028' + (hasAudio ? ', mp4a.40.2' : '') + '"';
        if (!webKit || !window.MediaSource?.isTypeSupported(type)) return url;

        // WebKit requires a byte-range response for native video URLs. Feed the
        // live H.264 fragments to its media decoder through a SourceBuffer.
        const media = new MediaSource();
        const objectURL = URL.createObjectURL(media);
        const controller = new AbortController();
        const {signal} = controller;
        stopTranscodeFeed = () => {
            controller.abort();
            URL.revokeObjectURL(objectURL);
            stopTranscodeFeed = undefined;
        };
        media.addEventListener('sourceopen', async () => {
            try {
                const buffer = media.addSourceBuffer(type);
                const response = await fetch(url, {signal});
                if (!response.ok || !response.body) throw new Error('Transcode stream unavailable');
                const reader = response.body.getReader();
                const updateBuffer = operation => new Promise(resolve => {
                    buffer.onupdateend = resolve;
                    operation();
                });
                signal.addEventListener('abort', () => buffer.onupdateend?.(), {once: true});
                while (!signal.aborted) {
                    const ranges = buffer.buffered;
                    if (ranges.length && ranges.end(ranges.length - 1) > video.currentTime + 12) {
                        await new Promise(resolve => setTimeout(resolve, 250));
                        continue;
                    }
                    if (ranges.length && ranges.start(0) < video.currentTime - 20) {
                        await updateBuffer(() => buffer.remove(0, video.currentTime - 15));
                        if (signal.aborted) return;
                    }
                    const {done, value} = await reader.read();
                    if (signal.aborted) return;
                    if (done) {
                        if (!buffer.buffered.length) throw new Error('Transcode stream contained no playable fragments');
                        media.endOfStream();
                        return;
                    }
                    await updateBuffer(() => buffer.appendBuffer(value));
                }
            } catch {
                if (signal.aborted) return;
                stopTranscodeFeed();
                if (queuedJump === null && !locating && root.isConnected) {
                    recoverPlayback({code: 4, when: position(), resume: playAfterSeek ?? (requested || !video.paused)});
                }
            }
        }, {once: true, signal});
        return objectURL;
    };
    delay.oninput = () => { if (delay.validity.valid) retime(); };
    const renderMode = () => {
        const converted = encoding || info.audio?.find(a => a.index === chosen)?.transcode;
        const stream = copying ? 'fMP4 · ' + (encoding ? encodingLabel() : converted ? labels.convert : labels.remux) : labels.direct;
        mode.textContent = labels.stream + ' · ' + stream;
        setIcon(changeModeIcon, copying ? 'play_arrow' : 'swap_horiz');
        changeModeLabel.textContent = copying ? labels.direct : labels.remux;
    };
    const switchSource = (value, when, playAfter, origin = when, inputStart = when, transcode = '') => {
        loadedRevision = download.revision;
        loadedEnd = availableEnd;
        switchingSource = true;
        syncText();
        resetBitmap();
        queuedJump = null;
        copying = value !== '';
        encoding = copying ? transcode : '';
        chosen = copying ? Number(value) : (info.audio?.find(a => a.default) || info.audio?.[0])?.index ?? -1;
        source.value = value;
        renderMode();
        base = copying ? origin : 0;
        pendingSeek = copying ? (origin < when ? when - origin : null) : when;
        video.autoplay = false;
        if (playAfterSeek !== null) video.preload = 'auto';
        video.defaultPlaybackRate = video.playbackRate;
        const params = new URLSearchParams({audio: chosen, start: inputStart});
        if (encoding) params.set('mode', encoding);
        stopTranscodeFeed?.();
        const url = copying ? api('stream') + '?' + params : original;
        video.src = encoding ? transcodeURL(url, chosen >= 0) : url;
        video.load();
        report('');
        describeVideo();
        video.playbackRate = video.defaultPlaybackRate;
        if (playAfterSeek !== null) {
            prepareSeekSubtitle(when);
            if (pendingSeek !== null) startPreroll();
        } else if (playAfter) video.play().catch(show);
        retime();
        checkAudio();
        update();
    };
    const locateStream = async (value, target) => {
        const request = locating = new AbortController();
        let origin = target, inputStart = target;
        try {
            const query = new URLSearchParams({audio: value, start: target, locate: true});
            const response = await fetch(api('stream') + '?' + query, {signal: request.signal});
            if (response.ok) {
                const {position, start} = await response.json();
                if (Number.isFinite(position) && position >= 0 && position <= target) origin = position;
                if (Number.isFinite(start) && start >= 0 && start <= target) inputStart = start;
            }
        } catch {
            // If the seek probe fails, playback can still use FFmpeg's input seek.
        }
        if (locating === request && !stopped && root.isConnected) {
            locating = null;
            switchSource(value, target, playAfterSeek, origin, inputStart);
        }
    };
    const seekStream = (value, target, playAfter, reuseBuffer = false, transcode = download.active ? '' : encoding) => {
        const relative = target - base;
        const buffered = value !== '' && reuseBuffer && encoding === transcode && Number(value) === chosen && !switchingSource && !video.error &&
            containsTime(video.buffered, relative);
        const immediate = buffered && containsTime(video.seekable, relative);
        // Keep the original still across repeated jumps while the decoder reloads.
        cancelSeek(!immediate);
        resetBitmap();
        if (immediate) {
            prepareSeekSubtitle(target);
            video.currentTime = relative;
            if (playAfter && video.paused) video.play().catch(show);
            update();
            return;
        }
        const prerollBuffered = buffered && relative >= video.currentTime && relative - video.currentTime <= 2;
        playAfterSeek = playAfter;
        showSeekLoading();
        video.pause();
        seekTimeout = setTimeout(failSeek, 20000);
        if (prerollBuffered) {
            pendingSeek = relative;
            prepareSeekSubtitle(target);
            applyPendingSeek();
            if (pendingSeek !== null) startPreroll();
            else resumeAfterSeek();
        } else {
            queuedJump = target;
            jumpTimer = setTimeout(() => {
                if (stopped || !root.isConnected) return;
                if (!transcode && value !== '' && target) void locateStream(value, target);
                else switchSource(value, target, wantsPlayback(), target, target, transcode);
            }, 250);
        }
        syncText();
        update();
    };
    let island = null, loadedEnd = 0, checkTimer, checkingTarget = null, checkId = 0;
    const readWindow = async target => {
        try {
            const response = await fetch(api('seek?time=') + target,
                {signal: events.signal, cache: 'no-store'});
            if (response.status === 429 && checkingTarget === target) {
                await new Promise(resolve => setTimeout(resolve, 350));
                if (checkingTarget === target && !stopped) {
                    const retry = await fetch(api('seek?time=') + target,
                        {signal: events.signal, cache: 'no-store'});
                    if (retry.ok) return await retry.json();
                }
            }
            if (response.ok) return await response.json();
        } catch { /* Keep playing at the old position on failure. */ }
        return null;
    };
    const extendWindow = async () => {
        const current = island;
        if (!current?.more || current.busy || checkingTarget !== null ||
                current.end - position() > 6) return;
        current.busy = true;
        const result = await readWindow(current.start);
        current.busy = false;
        if (current !== island || !result || result.end <= current.end) return;
        Object.assign(current, result);
        paintDownload();
        if (waitingAt !== null && current.end > waitingAt + 1) {
            continueDownload();
        }
    };
    const jump = (seconds, checked = false) => {
        const id = ++checkId;
        clearTimeout(checkTimer);
        checkingTarget = null;
        if (message.textContent === labels.seeking || message.textContent === labels.unavailable) report('');
        const target = clamp(seconds);
        const indexed = download.active && Number.isFinite(download.playable);
        const beyond = indexed ? target > download.playable : target > availableEnd;
        const inWindow = island && target >= island.start && target < island.end &&
            (target <= island.end - 1 || !island.more);
        if (download.active && beyond && !inWindow) {
            if (indexed && !checked) {
                checkingTarget = target;
                update();
                checkTimer = setTimeout(async () => {
                    report('seeking');
                    const result = await readWindow(target);
                    if (id !== checkId || stopped) return;
                    if (result && download.active && target > download.playable) {
                        island = {start: target, ...result};
                        paintDownload();
                    }
                    jump(target, true);
                }, 180);
                return;
            }
            report('unavailable');
            clearTimeout(blockedTimer);
            blockedTimer = setTimeout(() => {
                if (message.textContent === labels.unavailable) report(waitingAt !== null ? 'waitDownload' : '');
            }, 1500);
            update();
            return;
        }
        if (island && !beyond) {
            island = null;
            paintDownload();
        }
        loadedEnd = availableEnd;
        if (waitingAt !== null) {
            waitingAt = null;
            report('');
            seekStream(copying ? String(chosen) : '', target, resumeDownload);
            return;
        }
        if (copying) seekStream(source.value, target, wantsPlayback(), true);
        else {
            pendingSeek = null;
            video.currentTime = target;
            update();
        }
    };
    seek.onchange = () => {
        previewingSeek = false;
        if (duration()) jump(Number(seek.value) / 1000 * duration());
    };
    const cancelPreview = () => {
        if (!previewingSeek) return;
        previewingSeek = false;
        update();
    };
    listen(seek, 'pointercancel', cancelPreview);
    listen(seek, 'blur', cancelPreview);
    const audioMime = {aac:'audio/mp4; codecs="mp4a.40.2"', ac3:'audio/mp4; codecs="ac-3"',
        eac3:'audio/mp4; codecs="ec-3"', opus:'audio/webm; codecs="opus"', mp3:'audio/mpeg'};
    const unsupportedAudio = codec => ['dts', 'truehd'].includes(codec) ||
        (audioMime[codec] && !video.canPlayType(audioMime[codec]));
    const checkAudio = () => {
        const track = info.audio?.find(a => a.index === chosen);
        const converted = copying && track && (encoding || track.transcode);
        currentAudio.textContent = track ? [labels.audio, audioCodec(track, converted),
            converted && '2 ch'].filter(Boolean).join(' · ') : '';
        source.title = currentAudio.textContent;
        const codec = copying && (encoding || track?.transcode) ? 'aac' : track?.codec;
        const profiles = {h264:'avc1.42E01E', hevc:'hvc1.1.6.L93.B0', av1:'av01.0.05M.08', vp9:'vp09.00.10.08'};
        const profile = profiles[encoding ? 'h264' : info.codec];
        const likelyUnsupported = (profile && !video.canPlayType(`video/mp4; codecs="${profile}"`)) ||
            unsupportedAudio(codec);
        warning.textContent = info.missing ? labels.missing : likelyUnsupported ? labels.unsupported : '';
    };
    source.onchange = () => {
        if (source.value === '' && !directAllowed()) return;
        const when = video.error ? lastTime : position();
        if (waitingAt !== null) {
            chosen = Number(source.value);
            return;
        }
        seekStream(source.value, clamp(when), wantsPlayback());
    };
    const nextEncoding = () => {
        if (download.active || encoding === 'cpu') return '';
        if (!encoding && !triedGPU && (info.transcodeOnDemand || info.gpuCandidate)) return 'gpu';
        return !triedCPU && (info.transcodeOnDemand || info.cpuTranscode) ? 'cpu' : '';
    };
    const encodingLabel = () => encoding === 'gpu' ? labels.gpuTranscode : labels.cpuTranscode;
    const recoverPlayback = ({code, when, resume}) => {
        cancelSeek();
        const decodeFailure = [3, 4].includes(code);
        if (!copying && !tried && info.remux && decodeFailure) {
            tried = true;
            if (!download.active) directFailed = true;
            updateSourceOptions();
            seekStream(String(chosen), clamp(when), resume);
        } else if (copying && (decodeFailure || (encoding === 'gpu' && code === 2)) && nextEncoding()) {
            const next = nextEncoding();
            if (next === 'gpu') triedGPU = true;
            else triedCPU = true;
            seekStream(String(chosen), clamp(when), resume, false, next);
        } else report(info.missing ? 'missing' : 'failed');
        show();
    };
    const recoverMissingVideo = () => {
        if (!probed || download.active || (copying && !nextEncoding()) ||
                queuedJump !== null || locating ||
                stopped || !root.isConnected || video.error || video.readyState < 2 || video.videoWidth ||
                (!copying && tried)) return false;
        if (info.missing) {
            if (message.textContent !== labels.missing) report('missing');
            return true;
        }
        if (!info.codec || !info.remux) return false;
        // A successful load can still be audio-only when the browser ignores the video codec.
        recoverPlayback({code: 4, when: position(), resume: wantsPlayback()});
        return true;
    };
    listen(video, 'error', () => {
        const code = video.error?.code;
        if (!code || code === 1 || stopped || !root.isConnected) return;
        // A direct error delivered while a selected remux is queued belongs to the old source.
        if (queuedJump !== null || locating) return;
        stopTranscodeFeed?.();
        if (!download.active && labels.localWatch && !download.complete) void observe();
        // Native decoders read ahead. A decode error at the first missing
        // sample must wait for more bytes instead of retrying the same gap.
        if (download.active && Number.isFinite(download.playable) && lastTime >= availableEnd - 2) {
            loadedRevision = download.revision;
            waitDownload(Math.min(lastTime, availableEnd));
            return;
        }
        if ((download.active || download.revision > loadedRevision) && (copying || !info.remux)) {
            waitDownload(lastTime);
            return;
        }
        const failure = {code, when: lastTime, resume: playAfterSeek ?? (requested || !video.paused)};
        if (!probed) {
            earlyFailure = failure;
            report('reading');
        } else recoverPlayback(failure);
    });
    const resumeAfterSeek = () => {
        if (playAfterSeek === null || pendingSeek !== null || video.readyState < 2 ||
            video.seeking || switchingSource || queuedJump !== null || locating) return;
        if (seekSubtitleReady()) finishSeek();
        else seekRetry ??= setTimeout(finishSeek, 200);
    };
    video.addEventListener('seeked', resumeAfterSeek);
    const applyPendingSeek = () => {
        if (pendingSeek === null || !video.readyState) return;
        const target = pendingSeek;
        // Buffered fragmented MP4 can still lack seekable ranges.
        // Forcing a seek in this case can send playback back to the start.
        const canSeek = !copying || (containsTime(video.buffered, target) && containsTime(video.seekable, target));
        if (!canSeek && video.currentTime < target) return;
        pendingSeek = null;
        stopPreroll();
        if (canSeek && target !== video.currentTime) video.currentTime = target;
    };
    const tickPreroll = () => {
        applyPendingSeek();
        if (preroll) preroll.frame = requestAnimationFrame(tickPreroll);
        else resumeAfterSeek();
    };
    const startPreroll = () => {
        // Browsers may stop buffering fragmented MP4 while paused.
        // Fast-forward silently behind the overlay until playback reaches the target.
        const state = preroll = {muted: video.muted, playbackRate: video.playbackRate};
        video.muted = true;
        video.playbackRate = 4;
        state.frame = requestAnimationFrame(tickPreroll);
        video.play().catch(error => {
            if (error.name !== 'AbortError' && preroll === state) failSeek();
        });
    };
    for (const event of ['loadedmetadata', 'loadeddata', 'canplay', 'progress', 'timeupdate']) {
        video.addEventListener(event, () => {
            if (video.readyState >= 2) switchingSource = false;
            if (recoverMissingVideo()) return;
            applyPendingSeek();
            resumeAfterSeek();
        });
    }
    root.addEventListener('mdcmediainfo', ({detail}) => {
        if (stopped || !root.isConnected || (probed && info.codec)) return;
        // Scale the first availability ranges against the movie, not the
        // duration of the first fragment (or the end of the verified prefix).
        info = detail;
        if (detail.availability) receiveDownload(detail.availability);
        if (download.active && !detail.codec && !detail.missing) {
            loadedRevision = detail.availability?.revision ?? loadedRevision;
            waitDownload(0);
            return;
        }
        const startPlayback = waitingAt === null ? (requested || wantsPlayback()) : resumeDownload;
        if (waitingAt !== null && !probed) waitingAt = null;
        probed = true;
        report('');
        describeVideo();
        const tracks = info.audio || [];
        const preferred = tracks.find(a => a.default) || tracks[0];
        chosen = preferred?.index ?? -1;
        // Audio can fail silently and bad timestamps may not raise a media error.
        if (info.repair_pts || unsupportedAudio(preferred?.codec)) directFailed = true;
        if (info.remux) {
            for (const track of tracks) source.add(new Option(track.label, String(track.index)));
            if (!tracks.length) source.add(option('remux', '-1'));
            updateSourceOptions();
        }
        // A probe succeeding does not by itself warrant remuxing a native source.
        if (earlyFailure && !download.active) recoverPlayback(earlyFailure);
        else if (info.remux && !directAllowed()) {
            if (startPlayback && download.active && download.playable < 1 && !video.hasAttribute('src')) {
                loadedRevision = download.revision;
                waitDownload(0);
            } else if (!video.hasAttribute('src') && !position()) switchSource(String(chosen), 0, startPlayback);
            else seekStream(String(chosen), clamp(position()), startPlayback);
        } else if (download.active) {
            report(info.missing ? 'missing' : 'failed');
        } else if (!video.hasAttribute('src')) {
            if (!direct && !labels.localWatch) return report(info.missing ? 'missing' : 'failed');
            video.src = original;
            if (startPlayback) video.play().catch(show);
            if (!direct && info.missing) report('missing');
        } else recoverMissingVideo();
        checkAudio();
        if (info.chapters?.length) {
            const chapter = field('chapters', 'select');
            menu.insertBefore(chapter.parentElement, about);
            chapter.add(option('chapters', ''));
            info.chapters.forEach((item, index) => {
                chapter.add(new Option(format(item.start) + ' · ' + (item.title || '#' + (index + 1)), item.start));
            });
            chapter.onchange = () => {
                if (chapter.value !== '') jump(Number(chapter.value));
                chapter.value = '';
                settings.click();
            };
        }
        update();
    }, {signal: events.signal});
    root.addEventListener('pointerdown', e => {
          if (!ratePopup.hidden && !rateWrap.contains(e.target)) {
              ratePopup.hidden = true;
              rateButton.setAttribute('aria-expanded', 'false');
          }
          if (!menu.hidden && !menu.contains(e.target) && !settings.contains(e.target)) settings.click();
    });
    video.addEventListener('resize', describeVideo, {signal: events.signal});
    let clearSubtitle = () => {};
    let subtitlesEnabled = () => false;
    let subtitleSnapshot = () => null;
    if (subtitleLabels.size) {
        const select = field('subtitles', 'select');
        menu.insertBefore(select.parentElement, delay.parentElement);
        select.add(option('subtitleOff', ''));
        subtitleLabels.forEach((label, index) => select.add(new Option(label, String(index))));
        const status = element('span', notices);
        status.setAttribute('role', 'status');
        status.hidden = true;
        const setStatus = notice(status);
        const fontSize = field('subtitle_size', 'input');
        fontSize.type = 'number';
        fontSize.min = labels.subtitleScaleMin;
        fontSize.max = labels.subtitleScaleMax;
        fontSize.step = 1;
        let savedScale = labels.subtitleScale;
        const viewport = video.parentElement;
        const fontStyle = document.createElement('style');
        root.append(fontStyle);
        const selector = `video.mdc-plain-subtitles::cue, ` +
            `.mdc-video-text-subtitles`;
        const validFontSize = () => fontSize.validity.valid && Number.isInteger(fontSize.valueAsNumber);
        const updateFontSize = () => {
            const percent = validFontSize() ? fontSize.valueAsNumber : savedScale;
            // Use 60px at 1920 × 1080 and keep text readable in smaller windows.
            const scale = Math.min(viewport.clientWidth / 1920, viewport.clientHeight / 1080);
            const baseSize = Math.max(captionWindow || compact ? 15 : 27, 60 * scale);
            const rule = `${selector}{font-size:${baseSize * percent / 100}px}`;
            if (fontStyle.textContent !== rule) fontStyle.textContent = rule;
        };
        fontSize.value = savedScale;
        updateFontSize();
        fontSize.oninput = updateFontSize;
        fontSize.onchange = () => {
            if (!validFontSize()) fontSize.value = savedScale;
            updateFontSize();
            if (fontSize.valueAsNumber === savedScale) return;
            savedScale = fontSize.valueAsNumber;
            root.dispatchEvent(new CustomEvent('mdcsubtitlefontscale', {detail: savedScale}));
        };
        let serial = 0;
        let subtitleTimer;
        let autoDeadline = 0;
        let mediaReady = !labels.deferPlayback;
        let pendingSubtitle;
        let track;
        let objectURL;
        let cues = [];
        let cueShift;
        // Keep automatic WebVTT cues clear of the controls, including in fullscreen.
        let automatic = [];
        const textOverlay = element('div', viewport);
        textOverlay.className = 'mdc-video-text-subtitles';
        let overlayTrack = null, displayedCues = [];
        syncText = () => {
            const suspended = video.error || video.seeking || switchingSource || pendingSeek !== null ||
                queuedJump !== null || locating;
            if (track && cues.length) {
                track.track.mode = suspended || (overlayTrack && !textOverlay.hidden) ? 'hidden' : 'showing';
            }
            const now = video.currentTime;
            const active = suspended ? [] : Array.from(overlayTrack?.activeCues || [])
                .filter(cue => cue.startTime <= now && now < cue.endTime);
            if (active.length === displayedCues.length && active.every((cue, i) => cue === displayedCues[i])) return;
            displayedCues = active;
            textOverlay.replaceChildren(...active.map(cue => {
                const line = document.createElement('div');
                line.append(cue.getCueAsHTML());
                return line;
            }));
        };
        const bitmap = document.createElement('div');
        bitmap.className = 'mdc-video-pgs';
        bitmap.setAttribute('aria-hidden', 'true');
        viewport.append(bitmap);
        // A browser-initiated video-only PiP can only render native text cues.
        listen(video, 'enterpictureinpicture', () => {
            textOverlay.hidden = bitmap.hidden = true;
            syncText();
        });
        listen(video, 'leavepictureinpicture', () => {
            textOverlay.hidden = bitmap.hidden = false;
            syncText();
        });
        let bitmapFrames, bitmapURL, bitmapRequest, bitmapTick, bitmapPoll, bitmapComplete;
        let visibleFrame, visibleLayers, preparedFrame, preparedLayers;
        subtitlesEnabled = () => select.value !== '';
        let nativeColor = 'white';
        // Freeze the visible cues before awaiting FFmpeg. The playback clock keeps running.
        subtitleSnapshot = () => {
            if (bitmap.children.length) {
                const layers = [...bitmap.children].map(img => ({
                    img, box: ['left', 'top', 'width', 'height'].map(key => parseFloat(img.style[key]) / 100)
                }));
                return async (ctx, width, height) => {
                    await Promise.all(layers.map(({img}) => img.decode()));
                    for (const {img, box: [x, y, w, h]} of layers)
                        ctx.drawImage(img, x * width, y * height, w * width, h * height);
                };
            }
            const videoPlain = video.classList.contains('mdc-plain-subtitles');
            const frame = video.getBoundingClientRect();
            if (!frame.width || !frame.height) return null;
            const style = getComputedStyle(textOverlay);
            const font = style.fontFamily;
            const size = parseFloat(style.fontSize);
            const lines = [];
            if (overlayTrack) {
                // Use browser line breaks, including wrapping for CJK and multiline SRT.
                const walker = root.ownerDocument.createTreeWalker(textOverlay, NodeFilter.SHOW_TEXT);
                const range = root.ownerDocument.createRange();
                while (walker.nextNode()) {
                    const node = walker.currentNode;
                    const css = getComputedStyle(node.parentElement);
                    let line;
                    for (let i = 0; i < node.length; i++) {
                        range.setStart(node, i);
                        range.setEnd(node, i + 1);
                        const box = range.getBoundingClientRect();
                        if (!box.height || node.data[i] === '\n') continue;
                        if (!line || line.top !== box.top) {
                            line = {top: box.top, x: box.left - frame.left, y: box.top + box.height / 2 - frame.top,
                                color: css.color, weight: css.fontWeight, italic: css.fontStyle, text: ''};
                            lines.push(line);
                        }
                        line.text += node.data[i];
                    }
                }
            } else {
                // Native WebVTT cue boxes aren't exposed by the browser.
                let bottom = frame.height * .91;
                for (const cue of [...(track?.track.activeCues || [])].reverse()) {
                    const rows = cue.getCueAsHTML().textContent.split('\n');
                    if (!cue.snapToLines && typeof cue.line === 'number')
                        bottom = frame.height * cue.line / 100 + (cue.lineAlign === 'end' ? 0 : rows.length * size * 1.25);
                    for (const text of rows.reverse()) {
                        const x = frame.width * (typeof cue.position === 'number' ? cue.position / 100 : .5);
                        lines.push({text, x, y: bottom - size * .625, color: nativeColor, align: cue.align});
                        bottom -= size * 1.25;
                    }
                }
            }
            if (!lines.length) return null;
            return (ctx, width, height) => {
                ctx.scale(width / frame.width, height / frame.height);
                ctx.textBaseline = 'middle';
                ctx.strokeStyle = 'black';
                ctx.lineWidth = videoPlain ? 3 : 5;
                ctx.lineJoin = 'round';
                for (const line of lines) {
                    ctx.font = (line.italic || 'normal') + ' ' + (line.weight || 'normal') + ' ' + size + 'px ' + font;
                    ctx.textAlign = line.align || 'left';
                    ctx.fillStyle = line.color;
                    ctx.strokeText(line.text, line.x, line.y, frame.width);
                    ctx.fillText(line.text, line.x, line.y, frame.width);
                }
            };
        };
        const bitmapLayers = ([, width, height, layers]) => layers.map(([image, x, y, w, h]) => {
            const img = document.createElement('img');
            img.alt = '';
            Object.assign(img.style, {left: `${x / width * 100}%`, top: `${y / height * 100}%`,
                width: `${w / width * 100}%`, height: `${h / height * 100}%`});
            img.src = bitmapURL + '?image=' + image;
            return img;
        });
        resetBitmap = () => {
            if (visibleFrame) bitmap.replaceChildren();
            visibleFrame = null;
        };
        const bitmapTime = position => position - Number(delay.value || 0);
        const nextBitmapIndex = now => {
            let lo = 0, hi = bitmapFrames.length;
            while (lo < hi) {
                const mid = (lo + hi) >>> 1;
                if (bitmapFrames[mid][0] <= now) lo = mid + 1;
                else hi = mid;
            }
            return lo;
        };
        const prepareBitmap = frame => {
            if (frame === preparedFrame) return;
            preparedFrame = frame;
            preparedLayers = frame ? bitmapLayers(frame) : [];
            for (const img of preparedLayers) img.decode().catch(() => {});
        };
        prepareSeekSubtitle = target => {
            const now = bitmapTime(target);
            if (!bitmapFrames || (!bitmapComplete && now > bitmapFrames.at(-1)[0])) return;
            prepareBitmap(bitmapFrames[nextBitmapIndex(now) - 1]);
        };
        const syncBitmap = () => {
            if (!bitmapFrames || switchingSource || pendingSeek !== null || video.readyState < 2 || video.error || video.ended ||
                video.seeking || queuedJump !== null || locating) return resetBitmap();
            const now = bitmapTime(base + video.currentTime);
            // Hide the last frame when seeking beyond the decoded range.
            if (!bitmapComplete && now > bitmapFrames.at(-1)?.[0] + 2) return resetBitmap();
            let next = nextBitmapIndex(now);
            const frame = bitmapFrames[next - 1];
            if (frame !== visibleFrame) {
                visibleFrame = frame;
                visibleLayers = !frame ? [] : frame === preparedFrame ? preparedLayers : bitmapLayers(frame);
                bitmap.replaceChildren(...visibleLayers);
            }
            // Skip clear-screen frames and fetch and decode the next subtitle in advance.
            // Mount the prepared nodes when the subtitle is due.
            while (next < bitmapFrames.length && !bitmapFrames[next][3].length) next++;
            prepareBitmap(bitmapFrames[next]);
        };
        seekSubtitleReady = () => {
            if (!bitmapFrames || (!bitmapComplete && bitmapTime(base + video.currentTime) > bitmapFrames.at(-1)[0])) return true;
            syncBitmap();
            return !visibleFrame || visibleLayers.every(img => img.complete);
        };
        const frameClock = video.requestVideoFrameCallback && video.cancelVideoFrameCallback;
        const cancelBitmapTick = () => {
            if (bitmapTick == null) return;
            if (frameClock) video.cancelVideoFrameCallback(bitmapTick);
            else cancelAnimationFrame(bitmapTick);
            bitmapTick = null;
        };
        const tickBitmap = () => {
            cancelBitmapTick();
            syncBitmap();
            if (bitmapFrames && !video.paused && !video.ended) {
                bitmapTick = frameClock ? video.requestVideoFrameCallback(tickBitmap) : requestAnimationFrame(tickBitmap);
            }
        };
        video.addEventListener('loadeddata', () => {
            tickBitmap();
            syncText();
        }, {signal: events.signal});
        for (const event of ['seeked', 'seeking', 'play', 'pause', 'ended', 'error', 'emptied']) {
            video.addEventListener(event, tickBitmap, {signal: events.signal});
            video.addEventListener(event, syncText, {signal: events.signal});
        }
        const positionSubtitles = () => {
            updateFontSize();
            const width = viewport.clientWidth, height = viewport.clientHeight;
            if (!width || !height || !video.videoWidth || !video.videoHeight) return;
            // Match the WebVTT viewport to the decoded frame, excluding letterboxing.
            const scale = Math.min(width / video.videoWidth, height / video.videoHeight);
            const frameHeight = video.videoHeight * scale;
            video.style.width = video.videoWidth * scale + 'px';
            video.style.height = frameHeight + 'px';
            bitmap.style.width = video.style.width;
            bitmap.style.height = video.style.height;
            const frameBottom = (height - frameHeight) / 2;
            const plain = video.classList.contains('mdc-plain-subtitles');
            // Anchor unstyled subtitles 9% above the bottom so toggling the controls does not move them.
            const line = plain ? 91 : Math.max(40, Math.min(85,
                100 * (1 - (bar.offsetHeight + 16 - frameBottom) / frameHeight)));
            textOverlay.style.width = video.style.width;
            textOverlay.style.bottom = `${frameBottom + frameHeight * (1 - line / 100)}px`;
            for (const cue of automatic) {
                cue.snapToLines = false;
                cue.lineAlign = 'end';
                cue.line = line;
            }
        };
        const layout = new ResizeObserver(positionSubtitles);
        listen(root, 'mdcwindowchange', () => {
            positionSubtitles();
            syncText();
            tickBitmap();
        });
        layout.observe(viewport);
        video.addEventListener('resize', positionSubtitles, {signal: events.signal});
        video.addEventListener('loadedmetadata', positionSubtitles, {signal: events.signal});
        layout.observe(bar);
        events.signal.addEventListener('abort', () => layout.disconnect(), {once: true});
        retime = () => {
            const shift = Number(delay.value || 0) - base;
            syncBitmap();
            if (!cues.length || shift === cueShift) return;
            cueShift = shift;
            const textTrack = track?.track;
            for (const [cue, start, end] of cues) {
                if (end + shift <= 0) {
                    // Skip cues that ended before this segment so they do not pile up at time zero.
                    if (cue.track === textTrack) textTrack.removeCue(cue);
                    continue;
                }
                cue.startTime = Math.max(0, start + shift);
                cue.endTime = end + shift;
                if (!cue.track) textTrack.addCue(cue);
            }
            syncText();
        };
        clearSubtitle = () => {
            clearTimeout(subtitleTimer);
            pendingSubtitle = null;
            bitmapRequest?.abort();
            bitmapRequest = bitmapFrames = bitmapURL = null;
            preparedFrame = preparedLayers = null;
            cancelBitmapTick();
            clearTimeout(bitmapPoll);
            resetBitmap();
            video.classList.remove('mdc-plain-subtitles');
            fontSize.parentElement.hidden = false;
            automatic = [];
            cues = [];
            cueShift = undefined;
            if (overlayTrack) overlayTrack.removeEventListener('cuechange', syncText);
            overlayTrack = null;
            syncText();
            if (track) { track.track.mode = 'disabled'; track.remove(); track = null; }
            if (objectURL) { URL.revokeObjectURL(objectURL); objectURL = null; }
        };
        let autoSelecting = true;
        const choose = index => {
            serial++;
            clearSubtitle();
            select.value = index < 0 ? '' : String(index);
            setStatus(index === -1 ? '' : 'subtitleLoading');
            if (index >= 0) {
                const pgs = labels.pgsTracks.includes(index);
                fontSize.parentElement.hidden = pgs;
                const budget = pgs ? 125000 : 65000;
                if (autoSelecting && (!autoDeadline || pgs)) {
                    autoDeadline = Math.max(autoDeadline, performance.now() + budget);
                }
                const timeout = autoSelecting ? Math.min(budget, autoDeadline - performance.now()) : budget;
                subtitleTimer = setTimeout(() => {
                    autoSelecting = false;
                    choose(-1);
                    setStatus('subtitleFailed');
                }, timeout);
            }
            root.dispatchEvent(new CustomEvent('mdcsubtitlechange', {detail: {index, serial}}));
        };
        const failed = (message = 'subtitleFailed') => {
            const next = labels.subtitleOrder[labels.subtitleOrder.indexOf(Number(select.value)) + 1];
            if (autoSelecting && next !== undefined && performance.now() < autoDeadline) return choose(next);
            choose(-1);
            setStatus(message);
        };
        root.addEventListener('mdcsubtitlerevoke', ({detail}) => {
            const removed = new Set(detail);
            labels.subtitleOrder = labels.subtitleOrder.filter(i => !removed.has(i));
            if (select.value !== '' && removed.has(Number(select.value))) {
                autoSelecting = false;
                choose(-1);
            }
            for (const option of [...select.options]) {
                if (option.value !== '' && removed.has(Number(option.value))) option.remove();
            }
        }, {signal: events.signal});
        select.onchange = () => {
            autoSelecting = false;
            choose(select.value === '' ? -1 : Number(select.value));
        };
        cycleSubtitle = () => {
            select.selectedIndex = (select.selectedIndex + 1) % select.options.length;
            select.onchange();
        };
        const attachTrack = ({text, embedded}, retry) => {
            clearSubtitle();
            // Preserve WebVTT STYLE blocks and skip the user's plain-text font scaling.
            const styled = /(?:^|\n[ \t]*\n)STYLE[ \t]*\n/.test(text);
            const color = styled && text.match(/::cue\s*\{[^}]*?(?:^|[;{\s])color\s*:\s*([^;}]+)/i)?.[1].trim();
            nativeColor = color && CSS.supports('color', color) ? color : 'white';
            video.classList.toggle('mdc-plain-subtitles', !styled);
            fontSize.parentElement.hidden = styled;
            const selectedTrack = document.createElement('track');
            track = selectedTrack;
            track.kind = 'subtitles';
            track.label = subtitleLabels.get(Number(select.value));
            track.srclang = 'und';
            objectURL = URL.createObjectURL(new Blob([text], {type: 'text/vtt'}));
            track.src = objectURL;
            track.addEventListener('load', () => {
                if (track !== selectedTrack) return;
                clearTimeout(subtitleTimer);
                cues = Array.from(track.track.cues || [], c => [c, c.startTime, c.endTime]);
                if (!cues.length) return failed();
                autoSelecting = false;
                // Lay out plain-text cues on a separate layer so font size and bottom spacing follow the window size.
                if (!styled && !/<(?:\d+:)?\d{2}:\d{2}\.\d{3}>/.test(text) &&
                    cues.every(([cue]) => cue.vertical === '' && cue.align === 'center' &&
                        (embedded || (cue.line === 'auto' && cue.position === 'auto' &&
                            cue.size === 100 && !cue.region)))) {
                    overlayTrack = track.track;
                    overlayTrack.addEventListener('cuechange', syncText);
                    positionSubtitles();
                    retime();
                    setStatus('');
                    return;
                }
                automatic = cues.map(([cue]) => cue).filter(cue => {
                    if (!embedded) return cue.line === 'auto' && !cue.region;
                    // Use the same bottom-centered layout as external SRT for embedded tracks.
                    // Ignore cue positions and regions from the embedded track.
                    cue.region = null;
                    cue.vertical = '';
                    cue.position = 'auto';
                    cue.positionAlign = 'auto';
                    cue.size = 100;
                    cue.align = 'center';
                    return true;
                });
                positionSubtitles();
                retime();
                setStatus('');
            }, {once: true});
            const recover = () => {
                if (track !== selectedTrack) return;
                if (retry) attachTrack({text, embedded}, false);
                else failed();
            };
            track.addEventListener('error', recover, {once: true});
            const timeout = autoSelecting ? Math.min(5000, autoDeadline - performance.now()) : 5000;
            subtitleTimer = setTimeout(recover, timeout);
            video.append(track);
            track.track.mode = 'hidden';
        };
        const attachSubtitle = detail => {
            if (!detail.pgs) return attachTrack(detail, true);
            const request = bitmapRequest = new AbortController();
            const url = api(detail.pgs);
            const frames = [];
            let after = 0;
            bitmapComplete = false;
            const current = () => request === bitmapRequest && detail.serial === serial;
            const poll = async () => {
                try {
                    const response = await fetch(url + '?after=' + after, {signal: request.signal});
                    if (!response.ok) throw new Error();
                    const batch = await response.json();
                    if (!current()) return;
                    const following = batch.next > after;
                    after = batch.next;
                    frames.push(...batch.frames);
                    if (following) frames.sort((a, b) => a[0] - b[0]);
                    bitmapComplete = batch.status === 'complete';
                    if (!bitmapFrames && batch.frames.some(frame => frame[3].length)) {
                        bitmapFrames = frames;
                        bitmapURL = url;
                        clearTimeout(subtitleTimer);
                        autoSelecting = false;
                        setStatus('');
                        positionSubtitles();
                    }
                    if (batch.status === 'failed') {
                        if (!bitmapFrames) return failed();
                        // Keep displaying fully decoded subtitles if a later display set fails to decode.
                        setStatus('subtitleFailed');
                        tickBitmap();
                        return;
                    }
                    if (following || bitmapComplete) {
                        if (playAfterSeek !== null) prepareSeekSubtitle(position());
                        tickBitmap();
                    }
                    if (!bitmapComplete) bitmapPoll = setTimeout(poll, following ? 100 : 500);
                } catch {
                    if (current()) failed();
                }
            };
            void poll();
        };
        root.addEventListener('mdcsubtitleresult', ({detail}) => {
            if (detail.serial !== serial || select.value === '') return;
            if (!detail.text && !detail.pgs) return failed(detail.missing ? 'subtitleMissing' : undefined);
            if (mediaReady) void attachSubtitle(detail);
            else pendingSubtitle = detail;
        });
        // Extract subtitles while probing the video, then mount them after the initial source change.
        // Manually switching tracks or closing the player clears pending subtitles.
        if (!mediaReady) root.addEventListener('mdcmediainfo', () => {
            mediaReady = true;
            if (pendingSubtitle) void attachSubtitle(pendingSubtitle);
        }, {once: true});
        choose(labels.subtitleOrder[0] ?? -1);
    }
    const about = element('footer', menu);
    about.className = 'mdc-player-about';
    const aboutLink = element('a', about, 'MDC Player');
    element('span', about, `v${labels.version || ''}`);
    aboutLink.href = 'https://github.com/mvdctop/MDCPlayer';
    aboutLink.target = '_blank';
    aboutLink.rel = 'noopener noreferrer';
    const format = value => {
        const seconds = Math.floor(Number.isFinite(value) ? value : 0);
        return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;
    };
    const update = () => {
        const playing = wantsPlayback();
        setIcon(play, playing ? 'pause' : 'play_arrow');
        const label = playing ? labels.pause : labels.play;
        if (play.title !== label) {
            play.title = label;
            play.setAttribute('aria-label', label);
        }
        if (video.readyState && !video.error && playAfterSeek === null && !video.seeking) {
            lastTime = base + video.currentTime;
        }
        const length = duration();
        seek.disabled = !length || (download.active && !availableEnd && !download.ranges?.length);
        if (!previewingSeek) {
            seek.value = length ? position() / length * 1000 : 0;
            seek.style.setProperty('--seek-progress', seek.value / 10 + '%');
        }
        const elapsed = format(position()), total = format(duration());
        if (elapsedText.data !== elapsed) elapsedText.data = elapsed;
        if (durationText.data !== total) durationText.data = total;
        setIcon(mute, isMuted() || !video.volume ? 'volume_off' : 'volume_up');
        const level = isMuted() ? 0 : video.volume;
        if (level !== lastVolume) {
            lastVolume = level;
            volume.value = level;
            volume.style.setProperty('--volume-progress', (Number(volume.value) * 100).toFixed(2) + '%');
        }
    };
    // Only formatted measurements enter the panel or clipboard. Never serialize
    // media URLs, track labels, titles, error objects or the probe response.
    const stats = element('section', root);
    stats.className = 'mdc-player-panel mdc-live-stats';
    stats.hidden = true;
    const heading = element('header', stats);
    heading.className = 'mdc-panel-heading';
    caption(element('strong', heading), 'stats');
    let statsDrag = null;
    const placeStats = (x, y) => {
        const limitX = root.clientWidth - stats.offsetWidth;
        const limitY = root.clientHeight - stats.offsetHeight;
        stats.style.left = Math.max(0, Math.min(Math.round(x), limitX)) + 'px';
        stats.style.top = Math.max(0, Math.min(Math.round(y), limitY)) + 'px';
    };
    const fitStats = () => {
        if (!stats.hidden) placeStats(stats.offsetLeft, stats.offsetTop);
    };
    const statsLayout = new ResizeObserver(fitStats);
    statsLayout.observe(root);
    statsLayout.observe(stats);
    listen(heading, 'pointerdown', e => {
        if (!e.isPrimary || e.button !== 0 || e.target.closest('button') || statsDrag) return;
        e.preventDefault();
        heading.setPointerCapture(e.pointerId);
        statsDrag = {id: e.pointerId, x: e.clientX - stats.offsetLeft, y: e.clientY - stats.offsetTop};
        heading.classList.add('dragging');
    });
    listen(heading, 'pointermove', e => {
        if (statsDrag?.id === e.pointerId) placeStats(e.clientX - statsDrag.x, e.clientY - statsDrag.y);
    });
    const endStatsDrag = () => {
        if (!statsDrag) return;
        if (heading.hasPointerCapture(statsDrag.id)) heading.releasePointerCapture(statsDrag.id);
        statsDrag = null;
        heading.classList.remove('dragging');
    };
    listen(heading, 'lostpointercapture', endStatsDrag);
    const copyStats = element('button', heading);
    copyStats.className = 'mdc-copy-stats';
    copyStats.type = 'button';
    setIcon(copyStats, 'content_copy');
    let copyKey = 'copyStats';
    const copyCaption = document.createTextNode('');
    localize(() => { copyCaption.data = labels[copyKey]; });
    const setCopyCaption = key => {
        copyKey = key;
        copyCaption.data = labels[key];
    };
    copyStats.append(copyCaption);
    const closeStats = element('button', heading, '×');
    localize(() => closeStats.setAttribute('aria-label', labels.stats + ' · ' + labels.close));
    const fields = new Map();
    const metrics = ['transfer', 'videoRate', 'fps', 'buffer'];
    for (const key of [...metrics, 'dropped', 'decode', 'status', 'elapsed', 'speed',
                       'stream', 'video', 'display', 'sourceFps', 'audio']) {
        const row = element('div', stats);
        caption(element('span', row), key);
        let chart;
        if (metrics.includes(key)) {
            chart = element('canvas', row);
            chart.width = 144;
            chart.height = 36;
        }
        const cell = element('b', row);
        const value = key === 'video' ? element('span', cell, '—') : cell;
        if (value === cell) value.textContent = '—';
        const detail = key === 'video' ? element('small', cell) : null;
        if (detail) detail.className = 'mdc-stat-video-color';
        fields.set(key, {value, detail, chart, history: []});
    }
    const downloadRow = element('div', stats);
    downloadRow.hidden = true;
    const downloadTitle = element('span', downloadRow);
    const downloadValue = element('b', downloadRow);
    if (labels.version) {
        const versionLink = aboutLink.cloneNode(true);
        element('span', versionLink, ' v' + labels.version);
        element('footer', stats).append(versionLink);
    }
    const setStat = (key, text, sample) => {
        const {value, chart, history} = fields.get(key);
        if (value.textContent !== text) value.textContent = text;
        if (!chart) return;
        history.push(sample);
        if (history.length > 60) history.shift();
        const ctx = chart.getContext('2d');
        if (!ctx) return;
        ctx.clearRect(0, 0, 144, 36);
        const peak = Math.max(0.01, ...history.filter(Number.isFinite));
        ctx.fillStyle = '#5bdacb';
        history.forEach((n, i) => {
            if (Number.isFinite(n)) ctx.fillRect(144 - (history.length - i) * 2.4, 36, 2, -1 - 34 * n / peak);
        });
    };
    let statsTimer, statsFrame, statsRequest, previousFrame, previousSend, decodeMs, presented;
    const sampleFrame = (_, metadata) => {
        presented = metadata.presentedFrames;
        decodeMs = metadata.processingDuration * 1000;
        statsFrame = video.requestVideoFrameCallback(sampleFrame);
    };
    const resetStats = () => {
        previousFrame = previousSend = decodeMs = presented = undefined;
        statsRequest?.abort();
        statsRequest = null;
    };
    listen(video, 'emptied', resetStats);
    listen(video, 'seeking', () => { previousFrame = undefined; });
    const measureTransfer = async () => {
        if (statsRequest) return;
        if (!api) return setStat('transfer', '—');
        const request = statsRequest = new AbortController();
        const timeout = setTimeout(() => request.abort(), 3000);
        try {
            const response = await fetch(api('stats'), {signal: request.signal, cache: 'no-store'});
            if (!response.ok) throw new Error();
            const {bytes} = await response.json();
            if (request !== statsRequest || !Number.isSafeInteger(bytes)) return;
            const now = performance.now();
            const rate = previousSend && (bytes - previousSend.bytes) / (now - previousSend.now) / 1000;
            setStat('transfer', Number.isFinite(rate) ? rate.toFixed(2) + ' MB/s' : '—', rate);
            previousSend = {bytes, now};
        } catch {
            if (request === statsRequest) {
                previousSend = undefined;
                setStat('transfer', '—');
            }
        } finally {
            clearTimeout(timeout);
            if (request === statsRequest) statsRequest = null;
        }
    };
    const sampleStats = () => {
        void measureTransfer();
        const quality = video.getVideoPlaybackQuality?.();
        const total = quality?.totalVideoFrames, lost = quality?.droppedVideoFrames;
        const frames = presented ?? (total - lost);
        const now = performance.now(), time = video.currentTime;
        const bytes = video.webkitVideoDecodedByteCount;
        const prev = previousFrame;
        const active = !video.seeking && seekLoading.hidden && !video.paused;
        const fps = !active ? 0 : prev && (frames - prev.frames) * 1000 / (now - prev.now);
        // Encoded video bytes per second of media time, independent of playback speed.
        const bitrate = active && prev && time > prev.time && bytes > prev.bytes
            ? (bytes - prev.bytes) * 8 / (time - prev.time) / 1e6 : undefined;
        previousFrame = active ? {frames, now, bytes, time} : undefined;
        setStat('videoRate', bitrate > 0 ? bitrate.toFixed(2) + ' Mb/s' : '—', bitrate);
        setStat('fps', fps >= 0 ? fps.toFixed(1) : '—', fps);
        setStat('dropped', quality ? lost + ' / ' + total + ' (' + (100 * lost / (total || 1)).toFixed(2) + '%)' : '—');
        setStat('decode', active && Number.isFinite(decodeMs) ? decodeMs.toFixed(2) + ' ms' : '—');
        let ahead = 0;
        const ranges = video.buffered;
        for (let i = 0; i < ranges.length; i++) {
            if (ranges.start(i) <= time && time <= ranges.end(i)) ahead = ranges.end(i) - time;
        }
        setStat('buffer', ahead.toFixed(2) + ' s', ahead);
        setStat('status', waitingAt !== null ? labels.waitDownload : video.error ? labels.failed : !seekLoading.hidden || video.seeking ? labels.seeking :
            video.ended ? labels.ended : video.paused ? labels.paused : video.readyState < 3 ? labels.waiting : labels.playing);
        const ms = Math.round(position() * 1000);
        setStat('elapsed', format(Math.floor(ms / 1000)) + '.' + String(ms % 1000).padStart(3, '0'));
        setStat('speed', playbackRate().toFixed(2) + '×');
        const audio = info.audio?.find(t => t.index === chosen);
        const converted = copying && audio && (encoding || audio.transcode);
        setStat('stream', [encoding ? encodingLabel() : copying ? labels.remux : labels.direct, converted && labels.convert,
            copying && !encoding && info.repair_pts && labels.repairPts].filter(Boolean).join(' · '));
        const token = s => /^[a-z0-9_]{1,24}$/i.test(s || '') ? s.toUpperCase() : '';
        const w = video.videoWidth, h = video.videoHeight;
        const scale = Math.min(video.clientWidth / w, video.clientHeight / h);
        setStat('display', w && h ? Math.round(w * scale) + ' × ' + Math.round(h * scale) : '—');
        setStat('video', [videoCodec(), w && h && w + ' × ' + h].filter(Boolean).join(' ') || '—');
        const color = encoding ? 'YUV420P' : [token(info.pixel), token(info.color),
            info.transfer === 'smpte2084' ? 'HDR PQ' : info.transfer === 'arib-std-b67' && 'HDR HLG']
            .filter(Boolean).join(' · ');
        const {detail} = fields.get('video');
        if (detail.textContent !== color) detail.textContent = color;
        setStat('sourceFps', info.fps > 0 ? Number(info.fps).toFixed(3) : '—');
        const hz = converted ? 48000 : Number(audio?.sampleRate);
        const channels = converted ? 2 : Number(audio?.channels);
        setStat('audio', [audioCodec(audio, converted), hz && hz + ' Hz', channels && channels + ' ch']
            .filter(Boolean).join(' · ') || '—');
    };
    const context = element('div', root);
    context.className = 'mdc-player-panel mdc-stream-menu';
    context.hidden = true;
    const toggleStats = () => {
        context.hidden = true;
        stats.hidden = !stats.hidden;
        if (!stopped) root.focus({preventScroll: true});
        if (stats.hidden) {
            endStatsDrag();
            clearInterval(statsTimer);
            if (statsFrame !== undefined) video.cancelVideoFrameCallback(statsFrame);
            resetStats();
            for (const field of fields.values()) field.history.length = 0;
        } else {
            setCopyCaption('copyStats');
            sampleStats();
            fitStats();
            statsFrame = video.requestVideoFrameCallback?.(sampleFrame);
            statsTimer = setInterval(sampleStats, 500);
        }
    };
    closeStats.onclick = toggleStats;
    copyStats.onclick = async () => {
        try {
            await navigator.clipboard.writeText(Array.from(fields, ([key, field]) =>
                labels[key] + '  ' + [field.value.textContent, field.detail?.textContent]
                    .filter(Boolean).join(' ')).join('\n'));
            setCopyCaption('copied');
        } catch {
            setCopyCaption('copyFailed');
        }
        setTimeout(() => { setCopyCaption('copyStats'); }, 1500);
    };
    const menuAction = (icon, key, action, parent = context) => {
        const button = element('button', parent);
        button.type = 'button';
        setIcon(element('span', button), icon);
        caption(element('span', button), key);
        button.onclick = action;
        return button;
    };
    const copyNotice = element('span', notices);
    copyNotice.hidden = true;
    copyNotice.setAttribute('role', 'status');
    const showCopyNotice = notice(copyNotice);
    let noticeTimer;
    const copyAction = action => async () => {
        context.hidden = true;
        try {
            await action();
            showCopyNotice('copied');
        } catch {
            showCopyNotice('copyFailed');
        }
        clearTimeout(noticeTimer);
        noticeTimer = setTimeout(() => { copyNotice.hidden = true; }, 1600);
    };
    const frameBlob = async seconds => {
        if (!api) {
            const canvas = document.createElement('canvas');
            canvas.width = video.videoWidth;
            canvas.height = video.videoHeight;
            canvas.getContext('2d').drawImage(video, 0, 0);
            return new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject()));
        }
        const response = await fetch(api('screenshot?time=') + seconds.toFixed(6), {signal: events.signal, cache: 'no-store'});
        if (!response.ok || response.headers.get('content-type') !== 'image/png') throw new Error();
        return response.blob();
    };
    const composite = async (png, draw) => {
        const image = await createImageBitmap(await png);
        const canvas = document.createElement('canvas');
        canvas.width = image.width;
        canvas.height = image.height;
        const ctx = canvas.getContext('2d');
        try {
            ctx.drawImage(image, 0, 0);
        } finally {
            image.close();
        }
        await draw(ctx, canvas.width, canvas.height);
        return new Promise((resolve, reject) => canvas.toBlob(blob => blob ? resolve(blob) : reject(), 'image/png'));
    };
    const copyFrame = withSubs => copyAction(() => {
        if (!navigator.clipboard?.write || !window.ClipboardItem) throw new Error();
        const seconds = clamp(base + video.currentTime);
        const draw = withSubs && subtitleSnapshot();
        const png = frameBlob(seconds);
        return navigator.clipboard.write([new ClipboardItem({'image/png': draw ? composite(png, draw) : png})]);
    });
    const frameRow = element('div', context);
    frameRow.className = 'mdc-frame-row';
    const menuFrame = menuAction('camera', 'copyFrame', copyFrame(false), frameRow);
    let updateFrameMenu = () => {};
    if (subtitleLabels.size) {
        const arrow = element('button', frameRow, '›');
        arrow.className = 'mdc-frame-arrow';
        arrow.type = 'button';
        accessible(arrow, 'copySubFrame');
        arrow.setAttribute('aria-haspopup', 'true');
        const sub = element('div', frameRow);
        sub.className = 'mdc-player-panel mdc-stream-menu mdc-frame-sub';
        const subFrame = menuAction('camera', 'copySubFrame', copyFrame(true), sub);
        const hide = () => {
            sub.hidden = true;
            arrow.setAttribute('aria-expanded', 'false');
        };
        const expand = () => {
            if (arrow.hidden || arrow.disabled || context.hidden) return;
            sub.hidden = false;
            arrow.setAttribute('aria-expanded', 'true');
            const bounds = root.getBoundingClientRect();
            const row = frameRow.getBoundingClientRect();
            const w = sub.offsetWidth, h = sub.offsetHeight;
            let x = row.width, y = 0;
            if (row.right + w > bounds.right) {
                if (row.left - w >= bounds.left) x = -w;
                else {
                    x = Math.max(bounds.left - row.left, bounds.right - row.left - w);
                    y = row.bottom + h <= bounds.bottom ? row.height : -h;
                }
            }
            sub.style.left = x + 'px';
            sub.style.top = Math.max(bounds.top - row.top, Math.min(y, bounds.bottom - row.top - h)) + 'px';
        };
        updateFrameMenu = () => {
            hide();
            arrow.hidden = !subtitlesEnabled();
            arrow.disabled = subFrame.disabled = menuFrame.disabled;
        };
        updateFrameMenu();
        listen(frameRow, 'pointerenter', e => { if (e.pointerType !== 'touch') expand(); });
        listen(frameRow, 'pointerleave', e => { if (e.pointerType !== 'touch') hide(); });
        listen(arrow, 'click', expand);
        listen(frameRow, 'keydown', e => {
            if (e.key === 'ArrowRight' && !arrow.hidden) {
                expand();
                subFrame.focus();
            } else if (e.key === 'ArrowLeft' && !sub.hidden) {
                hide();
                menuFrame.focus();
            } else return;
            e.preventDefault();
            e.stopPropagation();
        });
        listen(root, 'mdcsubtitlechange', updateFrameMenu);
    }
    menuAction('clock', 'copyTime', copyAction(() => {
        const ms = Math.round(position() * 1000);
        const two = n => String(Math.floor(n)).padStart(2, '0');
        const time = [ms / 3600000, ms / 60000 % 60, ms / 1000 % 60].map(two).join(':');
        return navigator.clipboard.writeText(time + '.' + String(ms % 1000).padStart(3, '0'));
    }));
    const menuStats = menuAction('stats', 'stats', toggleStats);
    element('kbd', menuStats, 'D');
    listen(root, 'contextmenu', e => {
        if (bar.contains(e.target) || e.target.closest('.mdc-video-titlebar')) return;
        e.preventDefault();
        if (!menu.hidden) settings.click();
        menuFrame.disabled = video.readyState < 2 || video.seeking || pendingSeek !== null;
        updateFrameMenu();
        menuStats.setAttribute('aria-pressed', String(!stats.hidden));
        context.hidden = false;
        const rect = root.getBoundingClientRect();
        context.style.left = Math.max(0, Math.min(e.clientX - rect.left, rect.width - context.offsetWidth)) + 'px';
        context.style.top = Math.max(0, Math.min(e.clientY - rect.top, rect.height - context.offsetHeight)) + 'px';
        (menuFrame.disabled ? menuStats : menuFrame).focus({preventScroll: true});
        show();
    });
    let timer;
    const controlAreas = [bar, stats, context, root.querySelector('.mdc-video-titlebar')].filter(Boolean);
    let mouseInPlayer = false;
    const activePointers = new Set();
    const insideControls = target => controlAreas.some(area => area.contains(target));
    const controlsInUse = () => activePointers.size ||
        (mouseInPlayer && controlAreas.some(area => area.matches(':hover'))) ||
        controlAreas.some(area => area.querySelector(':focus-visible')) || !menu.hidden;
    const show = () => {
        clearTimeout(timer);
        if (!root.isConnected) return;
        root.classList.add('mdc-controls-visible');
        if (!video.paused) timer = setTimeout(() => {
            if (!video.paused && !controlsInUse()) root.classList.remove('mdc-controls-visible');
        }, 1500);
    };
    const useNativeControls = () => {
        root.classList.add('mdc-native-player');
        show();
    };
    if (labels.nativeWindow) useNativeControls();
    // Consume both Escape key events so leaving fullscreen does not also close the player.
    let exitingFullscreen = false, closingContext = false;
    const handleEscape = event => {
        if (event.code === 'Escape' && (!context.hidden || closingContext)) {
            event.preventDefault();
            event.stopImmediatePropagation();
            context.hidden = true;
            closingContext = event.type === 'keydown';
            root.focus({preventScroll: true});
            return;
        }
        if (event.code !== 'Escape' || (!compact && !nativeFullscreen && !exitingFullscreen)) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        exitingFullscreen = event.type === 'keydown';
        if (exitingFullscreen && compact) toggleCompact();
        else if (exitingFullscreen && nativeFullscreen) fullscreen();
    };
    for (const event of ['keydown', 'keyup']) {
        root.addEventListener(event, handleEscape, {capture: true, signal: events.signal});
    }
    const changeVolume = amount => {
        video.volume = Math.max(0, Math.min(1, video.volume + amount));
        host.muted = false;
    };
    const changeDelay = amount => {
        if (delay.parentElement.hidden) return;
        delay.value = Math.max(-600, Math.min(600, Math.round((Number(delay.value) + amount) * 10) / 10));
        retime();
    };
    const cycleAudio = () => {
        if (source.parentElement.hidden || source.disabled) return;
        const tracks = [...source.options].filter(option => option.value !== '');
        if (tracks.length < 2) return;
        const current = tracks.findIndex(option => option.value === source.value);
        source.value = tracks[(current + 1) % tracks.length].value;
        source.onchange();
    };
    const shortcuts = {
        Space: toggle,
        KeyK: toggle,
        ArrowUp: () => changeVolume(0.05),
        ArrowDown: () => changeVolume(-0.05),
        KeyF: fullscreen,
        KeyM: toggleMute,
        KeyS: cycleSubtitle,
        KeyA: cycleAudio,
        BracketLeft: () => changeRate(-0.25),
        BracketRight: () => changeRate(0.25),
        KeyZ: () => changeDelay(-0.1),
        KeyX: () => changeDelay(0.1),
        KeyI: () => settings.click(),
        KeyD: toggleStats,
        ...(labels.following && {KeyN: () => episode('mdcnext')}),
        ...(labels.previous && {KeyP: () => episode('mdcprevious')}),
    };
    root.addEventListener('keydown', event => {
        if (context.contains(event.target) && ['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
        if (event.altKey || event.metaKey || event.shiftKey || event.isComposing) return;
        if (event.target.closest('select, textarea, input, [contenteditable]:not([contenteditable="false"])')) return;
        if (event.code === 'Space' && event.target.closest('button')) return;
        const horizontal = ['ArrowLeft', 'ArrowRight'].includes(event.code);
        if (event.ctrlKey && !horizontal) return;
        const action = shortcuts[event.code];
        if (!horizontal && !action) return;
        event.preventDefault();
        event.stopPropagation();
        if (horizontal) {
            if (duration()) {
                const step = event.ctrlKey ? 30 : 5;
                jump((checkingTarget ?? position()) + (event.code === 'ArrowLeft' ? -step : step));
            }
        } else if (!event.repeat || ['ArrowUp', 'ArrowDown', 'KeyZ', 'KeyX'].includes(event.code)) {
            action();
        }
        show();
    }, {capture: true, signal: events.signal});
    for (const event of ['timeupdate', 'loadedmetadata', 'durationchange', 'volumechange']) listen(video, event, update);
    listen(video, 'ratechange', updateRate);
    for (const event of ['play', 'pause', 'ended']) listen(video, event, () => { update(); show(); });
    for (const area of controlAreas) {
        listen(area, 'pointerleave', show);
    }
    const captured = {capture: true, signal: events.signal};
    root.addEventListener('pointerdown', event => {
        if (insideControls(event.target)) activePointers.add(event.pointerId);
        else if (insideControls(root.getRootNode().activeElement)) root.focus({preventScroll: true});
        show();
    }, captured);
    const releasePointer = e => {
        if (activePointers.delete(e.pointerId)) show();
    };
    const resetPointers = () => {
        context.hidden = true;
        activePointers.clear();
        mouseInPlayer = false;
        show();
    };
    let windowEvents;
    const bindWindow = () => {
        windowEvents?.abort();
        windowEvents = new AbortController();
        const {signal} = windowEvents;
        const owner = captionWindow || window;
        for (const event of ['pointerup', 'pointercancel'])
            owner.addEventListener(event, releasePointer, {capture: true, signal});
        owner.addEventListener('pointerdown', e => {
            if (!e.composedPath().includes(context)) context.hidden = true;
        }, {signal});
        owner.addEventListener('blur', resetPointers, {signal});
    };
    bindWindow();
    listen(root, 'mdcwindowchange', () => { bindWindow(); resetPointers(); });
    events.signal.addEventListener('abort', () => windowEvents.abort(), {once: true});
    const pointerActivity = event => {
        mouseInPlayer = event.pointerType !== 'touch';
        show();
    };
    listen(root, 'pointerenter', pointerActivity);
    listen(root, 'pointermove', pointerActivity);
    listen(root, 'pointerleave', () => {
        mouseInPlayer = false;
        show();
    });
    for (const event of ['focusin', 'keydown', 'input', 'change']) {
        root.addEventListener(event, show, captured);
    }
    listen(root, 'focusout', () => queueMicrotask(() => {
        // Keep the native controls hidden when hiding them causes a button to lose focus.
        if (root.classList.contains('mdc-controls-visible')) show();
    }));
    let dragStart;
    listen(video, 'mousedown', e => { dragStart = compact ? [e.screenX, e.screenY] : null; });
    listen(video, 'click', e => {
        if (dragStart && Math.hypot(e.screenX - dragStart[0], e.screenY - dragStart[1]) > 4) return;
        toggle();
    });
    const cleanup = () => {
        if (stopped) return;
        if (compact) toggleCompact();
        stopped = true;
        if (!stats.hidden) toggleStats();
        clearTimeout(timer);
        clearTimeout(watchTimer);
        clearTimeout(blockedTimer);
        cancelSeek();
        clearSubtitle();
        clearTimeout(checkTimer);
        stopTranscodeFeed?.();
        events.abort();
        statsLayout.disconnect();
        clearTimeout(noticeTimer);
        video.pause();
        video.removeAttribute('src');
        video.load();
    };

    listen(root, 'mdcplayerclose', cleanup);
    const downloadInfo = element('span', clockRow);
    downloadInfo.className = 'mdc-download-info';
    const playableLabel = element('span', downloadInfo);
    localize(() => { playableLabel.textContent = labels.playable + ' '; });
    playableLabel.className = 'mdc-playable-label';
    const playableTime = element('span', downloadInfo);
    downloadInfo.hidden = true;
    let blockedTimer;
    let previousRanges;
    const paintRanges = () => {
        const total = duration();
        const indexed = download.active && Number.isFinite(download.playable);
        const ranges = indexed ? [[0, download.playable], ...(download.ranges || [])] : [];
        if (indexed && island) ranges.push([island.start, island.end]);
        if (!indexed) {
            const buffered = video.buffered;
            for (let i = 0; i < buffered.length; i++)
                ranges.push([base + buffered.start(i), base + buffered.end(i)]);
        }
        const signature = [indexed, total, ...ranges].join('|');
        if (signature === previousRanges) return;
        previousRanges = signature;
        const merged = [];
        for (const [start, end] of ranges.sort((a, b) => a[0] - b[0])) {
            if (!(end > start) || !total) continue;
            const last = merged[merged.length - 1];
            if (last && start <= last[1]) last[1] = Math.max(last[1], end);
            else merged.push([start, end]);
        }
        // Describe only availability here; CSS paints the played layer above it.
        const pct = t => Math.max(0, Math.min(100, t * 100 / total)).toFixed(3) + '%';
        const empty = 'var(--mdc-unbuffered)';
        const stops = [empty + ' 0%'];
        for (const [start, end] of merged) {
            const a = pct(start), b = pct(end);
            if (a !== b) stops.push(empty + ' ' + a, 'var(--mdc-buffered) ' + a + ' ' + b, empty + ' ' + b);
        }
        stops.push(empty + ' 100%');
        seek.style.setProperty('--range-track', 'linear-gradient(to right,' + stops.join(',') + ')');
    };
    const paintDownload = () => {
        if (!download.active) return;
        // Native MP4 buffering can include preallocated zeroes, or stop well
        // before the on-disk boundary. Prefer the indexed estimate when present.
        const indexed = Number.isFinite(download.playable);
        if (indexed) {
            if (island && download.playable >= island.end) island = null;
            availableEnd = island?.end ?? download.playable;
            paintRanges();
        } else {
            previousRanges = null;
            seek.style.removeProperty('--range-track');
            const ranges = video.buffered;
            for (let i = 0; i < ranges.length; i++) {
                if (base + ranges.start(i) <= availableEnd + .25)
                    availableEnd = Math.max(availableEnd, base + ranges.end(i));
            }
        }
        const ratio = duration() ? Math.min(100, 100 * availableEnd / duration()) : 0;
        seek.style.setProperty('--available-end', ratio.toFixed(2) + '%');
        const state = download.stalled ? labels.stalled : labels.downloading;
        const speed = download.speed == null ? '' : ' · ' + (download.speed / 1e6).toFixed(2) + ' MB/s';
        const caption = format(availableEnd);
        const until = labels.playable + (indexed ? ' ≈ ' : ' ') + caption +
            (!island && download.scanning ? '…' : '');
        const mb = n => (n / 1e6).toFixed(1) + ' MB';
        const amount = download.downloaded == null ? '' : ' · ' + mb(download.downloaded);
        if (playableTime.textContent !== caption || downloadTitle.textContent !== state || downloadValue.textContent !== until + amount + speed) {
            playableTime.textContent = caption;
            downloadInfo.title = state + speed + ' · ' + until;
            downloadTitle.textContent = state;
            downloadValue.textContent = until + amount + speed;
        }
    };
    const waitDownload = when => {
        if (waitingAt !== null) return;
        resumeDownload = playAfterSeek ?? (requested || !video.paused);
        waitingAt = Math.max(0, when);
        cancelSeek();
        video.pause();
        report('waitDownload');
        update();
        continueDownload();
    };
    const continueDownload = () => {
        if (waitingAt === null || !resumeDownload || probing || stopped) return;
        if (!probed) {
            if (download.ready !== false && (download.complete || performance.now() - lastProbe > 4500)
                    && download.revision !== loadedRevision) {
                loadedRevision = download.revision;
                root.dispatchEvent(new CustomEvent('mdcprobe'));
            }
            return;
        }
        if (island && waitingAt >= island.end - 1 && island.more) return;
        const extended = island && island.end > loadedEnd && island.end > waitingAt + 1;
        if ((!extended && download.revision === loadedRevision) || download.ready === false) return;
        // A revision may be just one 16 KiB block. Reopening FFmpeg on every
        // revision repeatedly drains the same keyframe before playback resumes.
        if (download.active && Number.isFinite(download.playable) && (!island || island.more)) {
            const ahead = availableEnd - waitingAt;
            const target = Math.max(3, 4 * video.playbackRate);
            if (ahead < target && !(download.stalled && ahead >= 1.5)) return;
        }
        loadedEnd = availableEnd;
        const when = waitingAt;
        waitingAt = null;
        loadedRevision = download.revision;
        report('');
        seekStream(info.remux ? String(chosen) : '', when, true);
    };
    const receiveDownload = state => {
        if (state.revision < download.revision || stopped || (download.complete && !state.complete)) return;
        const changed = download.active !== state.active;
        if (state.revision !== download.revision && probed && !info.codec && !info.missing) {
            probed = false;
            earlyFailure = null;
            waitDownload(0);
        }
        download = state;
        if (!Number.isFinite(state.playable)) island = null;
        downloadInfo.hidden = downloadRow.hidden = !state.active;
        downloadRow.classList.toggle('mdc-stalled', !!state.stalled);
        updateSourceOptions();
        if (state.active) {
            paintDownload();
            update();
            void extendWindow();
            if (changed && probed && (!copying || encoding) && info.remux && waitingAt === null) {
                seekStream(String(chosen), clamp(position()), wantsPlayback());
            } else if (changed && (video.ended || video.error)) waitDownload(lastTime);
        } else if (changed) {
            seek.style.removeProperty('--available-end');
            previousRanges = null;
            paintRanges();
        }
        continueDownload();
    };
    const observe = async () => {
        if (stopped || watching || download.complete) return;
        watching = true;
        clearTimeout(watchTimer);
        try {
            const playbackPriority = !download.scanning && observations % 4 !== 3 && (waitingAt !== null ||
                (!video.paused && !video.ended && video.readyState < video.HAVE_FUTURE_DATA));
            const query = playbackPriority ? 'availability?priority=playback' : 'availability';
            const response = await fetch(api(query), {signal: events.signal, cache: 'no-store'});
            if ([404, 410].includes(response.status)) {
                download.complete = true;
                video.pause();
                report('failed');
                return;
            }
            if (response.ok && !stopped) receiveDownload(await response.json());
        } catch { /* A transient disconnect shouldn't interrupt buffered playback. */ }
        finally {
            watching = false;
            observations++;
            const interval = !download.active ? [1000, 2000, 7000][observations]
                : Number.isFinite(download.playable) ? (download.scanning ? 200 : download.stalled ? 1200 : 500)
                : download.stalled ? 5000 : 1000;
            if (!stopped && !download.complete && interval) watchTimer = setTimeout(observe, interval);
        }
    };
    const refreshTrack = () => {
        if (download.active) paintDownload();
        else paintRanges();
    };
    for (const event of ['progress', 'durationchange', 'loadedmetadata', 'emptied', 'seeked'])
        listen(video, event, refreshTrack);
    if (labels.localWatch) {
        watchTimer = setTimeout(observe, initial.availability?.scanning ? 200 : 1000);

        listen(video, 'timeupdate', () => {
            if (download.active && Number.isFinite(download.playable) && (!island || island.more) && !video.paused &&
                waitingAt === null && !video.seeking && !switchingSource && playAfterSeek === null &&
                position() >= availableEnd - Math.max(.25, video.playbackRate * .25)) {
                loadedRevision = download.revision;
                waitDownload(Math.min(position(), availableEnd));
            }
        });
        listen(video, 'ended', () => {
            if (island && !island.more && position() >= island.end - .25) return;
            if (download.active && !download.temporary && info.duration &&
                    base + video.currentTime >= info.duration - .15 && !labels.variableDuration &&
                    download.revision === loadedRevision) {
                // An in-flight poll may still carry an older active state.
                waitingAt = null;
                report('');
                receiveDownload({active: false, revision: loadedRevision, complete: true});
                clearTimeout(watchTimer);
            } else if (download.active || download.revision > loadedRevision) waitDownload(base + video.currentTime);
            else if (!download.complete) void observe();
        });
        listen(video, 'waiting', () => {
            if (download.active && !video.ended && !video.seeking && !switchingSource && playAfterSeek === null &&
                availableEnd > 0 && position() >= availableEnd - .25 && !video.paused &&
                video.networkState !== video.NETWORK_LOADING) waitDownload(position());
        });
    }
    listen(root, 'mdcprobe', async () => {
        if (!api || probing) return;
        probing = true;
        lastProbe = performance.now();
        let detail = {};
        try {
            const response = await fetch(api('info'), {signal: events.signal});
            if (response.ok) detail = await response.json();
        } catch { /* Native playback remains available. */ }
        probing = false;
        if (!stopped && root.isConnected) root.dispatchEvent(new CustomEvent('mdcmediainfo', {detail}));
    });
    bindPipTimeline(video, events.signal, () => {
        if (switchingSource || playAfterSeek !== null || pendingSeek !== null || waitingAt !== null) return null;
        // Fragmented MP4 reports the buffered fragment length, not the movie length.
        const length = copying ? info.duration : video.duration;
        return {duration: length, position: base + video.currentTime, remux: copying};
    }, jump);
    localize(renderMode);
    const setLanguage = messages => {
        Object.assign(labels, messages);
        for (const render of bindings) render();
        describeVideo();
        checkAudio();
        paintDownload();
        update();
    };
    if (!direct) report('reading');
    root.dispatchEvent(new CustomEvent('mdcmediainfo', {detail: initial}));
    update();
    show();
    return {position, duration, jump, setLanguage, setPlayback, isMuted, setMuted, playbackRate,
        setPlaybackRate(value) {
            video.defaultPlaybackRate = value;
            (preroll || video).playbackRate = value;
            updateRate();
        }};

}

export class MDCPlayer extends HTMLElement {
    static observedAttributes = ['src', 'provider', 'controls', 'language', 'muted', 'no-blur'];
    #video = document.createElement('video');
    #request;
    #ready;
    #intent = 0;
    #revoked = new Set();
    #controller;
    #root;
    labels = {};

    constructor() {
        super();
        const shadow = this.attachShadow({mode: 'open'});
        const style = document.createElement('style');
        style.textContent = styles;
        shadow.append(style);
    }

    connectedCallback() { this.#load(); }
    disconnectedCallback() { this.#reset(); }
    attributeChangedCallback(name, oldValue, value) {
        if (value === oldValue) return;
        if (name === 'muted') {
            const muted = value !== null;
            if (this.#controller) this.#controller.setMuted(muted);
            else this.#video.muted = muted;
        } else if (name === 'language') {
            this.#translate();
        } else if (name === 'no-blur') {
            this.#root?.classList.toggle('no-blur', value !== null);
        } else if (name === 'controls') {
            if (this.#root) this.#root.classList.toggle('no-controls', value === null);
        } else if (this.isConnected) this.#load();
    }

    #reset() {
        this.#intent++;
        this.#revoked.clear();
        this.#ready = undefined;
        this.#controller = undefined;
        this.#root?.dispatchEvent(new Event('mdcplayerclose'));
        this.#request?.abort();
        this.#root?.remove();
        this.#root = undefined;
    }

    #load() {
        this.#reset();
        if (!this.src) return;
        this.#request = new AbortController();
        const {signal} = this.#request;
        const root = this.#root = document.createElement('section');
        root.className = 'mdc-video-player';
        // Stop the host's media title from becoming an inherited browser tooltip.
        root.title = '';
        root.tabIndex = 0;
        root.classList.toggle('no-controls', !this.hasAttribute('controls'));
        root.classList.toggle('no-blur', this.hasAttribute('no-blur'));
        root.setAttribute('part', 'player');
        const viewport = document.createElement('div');
        viewport.className = 'mdc-video-viewport';
        const previous = this.#video;
        const video = this.#video = document.createElement('video');
        video.playsInline = true;
        video.volume = previous.volume;
        video.muted = this.hasAttribute('muted');
        video.defaultPlaybackRate = video.playbackRate = previous.defaultPlaybackRate;
        video.setAttribute('part', 'video');
        viewport.append(video);
        root.append(viewport);
        this.shadowRoot.append(root);
        for (const name of ['loadedmetadata', 'play', 'pause', 'timeupdate', 'ended',
                            'error', 'volumechange', 'ratechange', 'seeked', 'waiting', 'playing']) {
            video.addEventListener(name, () => this.dispatchEvent(new Event(name)), {signal});
        }
        for (const name of ['mdcprevious', 'mdcnext', 'mdcfullscreen', 'mdcpip', 'mdcsubtitlefontscale']) {
            root.addEventListener(name, e => this.dispatchEvent(new CustomEvent(name, {detail: e.detail})), {signal});
        }
        this.#ready = this.#resolve(root, signal);
        this.#ready.catch(() => {
            if (!signal.aborted) {
                const status = document.createElement('p');
                status.setAttribute('role', 'alert');
                status.textContent = this.#messages().failed;
                root.classList.remove('no-controls');
                status.style.cssText = 'position:absolute;top:50%;width:100%;text-align:center';
                root.append(status);
                this.dispatchEvent(new Event('error'));
            }
        });
    }

    #messages() {
        const language = (this.getAttribute('language') || navigator.language).toLowerCase().replaceAll('_', '-');
        return {...translations[aliases[language] || aliases[language.split('-')[0]] || 'en'], ...this.labels};
    }

    #translate() {
        if (!this.#root) return;
        const messages = this.#messages();
        const close = this.#root.querySelector('.mdc-demo-close');
        if (close) {
            close.title = messages.close;
            close.setAttribute('aria-label', messages.close);
        }
        const alert = this.#root.querySelector('[role=alert]');
        if (alert) alert.textContent = messages.failed;
        this.#controller?.setLanguage(messages);
    }

    async #resolve(root, signal) {
        const intent = this.#intent;
        const native = this.provider === 'native';
        root.classList.add('mdc-controls-visible');
        if (this.hasAttribute('closable') || this.title) {
            const header = document.createElement('header');
            header.className = 'mdc-video-titlebar';
            if (this.hasAttribute('closable')) {
                const close = document.createElement('button');
                close.className = 'mdc-demo-close';
                close.textContent = '×';
                close.onclick = () => this.dispatchEvent(new Event('mdcclose'));
                root.addEventListener('keydown', event => {
                    if (event.code !== 'Escape' || event.defaultPrevented || event.repeat ||
                        root.getRootNode().fullscreenElement || root.classList.contains('mdc-compact')) return;
                    event.preventDefault();
                    event.stopPropagation();
                    close.click();
                }, {signal});
                header.append(close);
            }
            const title = document.createElement('span');
            title.id = 'player-title';
            title.textContent = this.title;
            header.append(title);
            root.append(header);
        }
        this.#translate();
        const url = new URL(this.src, this.baseURI);
        let info = {direct: true, subtitles: []};
        let api;
        if (!native) {
            if (this.provider !== 'mdc' || url.origin !== location.origin || url.search || url.hash)
                throw new TypeError('Invalid media resource');
            if (!url.pathname.endsWith('/')) url.pathname += '/';
            api = path => new URL(path, url).href;
            const response = await fetch(api('info'), {signal, redirect: 'error'});
            if (!response.ok) throw new Error('Media unavailable');
            info = await response.json();
            signal.throwIfAborted();
        }
        info.subtitles = info.subtitles.filter(track => !this.#revoked.has(track.id));
        const labels = {...this.#messages(), localWatch: info.localWatch, preferDirect: native || info.localWatch,
            partial: !!info.availability?.active, variableDuration: info.variableDuration,
            deferPlayback: !info.direct, nativeWindow: this.hasAttribute('native-window'),
            nativeFullscreen: this.hasAttribute('native-fullscreen'),
            previous: this.hasAttribute('previous'), following: this.hasAttribute('next'),
            subtitleScale: Math.min(200, Math.max(50, Number(this.getAttribute('subtitle-scale')) || 100)),
            subtitleScaleMin: 50, subtitleScaleMax: 200, subtitleOrder: (info.subtitleOrder || []).filter(id => !this.#revoked.has(id)),
            pgsTracks: info.subtitles.filter(t => t.format === 'pgs').map(t => t.id), version};
        let subtitle;
        root.addEventListener('mdcsubtitlechange', async ({detail: {index, serial}}) => {
            subtitle?.abort();
            if (index < 0) return;
            const request = subtitle = new AbortController();
            let data = {};
            try {
                const response = await fetch(api('subtitles/' + index), {signal: request.signal});
                if (response.ok) data = await response.json();
            } catch { /* The controls handle unavailable tracks. */ }
            if (!request.signal.aborted && !signal.aborted)
                root.dispatchEvent(new CustomEvent('mdcsubtitleresult', {detail: {...data, serial}}));
        }, {signal});
        signal.addEventListener('abort', () => subtitle?.abort(), {once: true});
        this.#controller = initialize(root, native ? url.href : api('file'), api, info, labels,
                                      this.hasAttribute('autoplay') && intent === this.#intent);
    }

    async play() {
        const intent = this.#intent;
        if (this.#ready) await this.#ready;
        if (intent !== this.#intent) throw new DOMException('Playback cancelled', 'AbortError');
        if (!this.#controller) throw new DOMException('No source', 'NotSupportedError');
        return this.#controller.setPlayback(true);
    }
    pause() {
        this.#intent++;
        this.#controller?.setPlayback(false);
    }
    revokeSubtitles(indices) {
        for (const index of indices) this.#revoked.add(index);
        this.#root?.dispatchEvent(new CustomEvent('mdcsubtitlerevoke', {detail: indices}));
    }
    get controls() { return this.hasAttribute('controls'); }
    set controls(value) { this.toggleAttribute('controls', value); }
    get src() { return this.getAttribute('src') || ''; }
    set src(value) { this.setAttribute('src', value); }
    get provider() { return this.getAttribute('provider') || 'native'; }
    set provider(value) { this.setAttribute('provider', value); }
    get duration() { return this.#controller?.duration() || this.#video.duration; }
    get paused() { return this.#video.paused; }
    get currentTime() { return this.#controller?.position() ?? this.#video.currentTime; }
    set currentTime(value) {
        if (!Number.isFinite(value)) throw new TypeError('Invalid time');
        if (this.#controller) this.#controller.jump(value);
        else this.#ready?.then(() => this.#controller?.jump(value), () => {});
    }
    get volume() { return this.#video.volume; }
    set volume(value) { this.#video.volume = value; }
    get muted() { return this.#controller?.isMuted() ?? this.#video.muted; }
    set muted(value) { this.toggleAttribute('muted', Boolean(value)); }
    get playbackRate() { return this.#controller?.playbackRate() ?? this.#video.playbackRate; }
    set playbackRate(value) {
        if (this.#controller) this.#controller.setPlaybackRate(value);
        else this.#video.defaultPlaybackRate = this.#video.playbackRate = value;
    }
}

customElements.define('mdc-player', MDCPlayer);
