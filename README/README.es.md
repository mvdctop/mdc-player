# MDC Player · Web Components + Starlette

> Esta página puede estar desactualizada con respecto a la [versión en inglés](../README.md).

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Español**

[![MDC Player v0.3.0](https://img.shields.io/badge/MDC%20Player-v0.3.0-0E8870)](../pyproject.toml)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

El componente web reproduce URLs compatibles con el navegador. Con Starlette y FFmpeg también admite remultiplexado, transcodificación, cambio de pista de audio y subtítulos.

MDC Player es un componente de código abierto de [mvdctop/Movie_Data_Capture](https://github.com/mvdctop/Movie_Data_Capture).

![](screenshot1.jpg)

## Inicio rápido

```html
<script type="module" src="/assets/mdc-player.js"></script>
<mdc-player src="/movies/demo.mp4" controls language="es"></mdc-player>
```

[mdc-player.js](../src/mdc_player/frontend/mdc-player.js) · [static.html](../examples/static.html)

Al cambiar `language` durante la reproducción se actualizan los controles sin perder la posición, la pista de audio ni los subtítulos seleccionados. El atributo `muted`, `player.muted` y el botón de silencio se mantienen sincronizados. Elimina el atributo para activar el sonido.

Ejecuta la demo desde la raíz del repositorio y abre http://127.0.0.1:18081. Úsala solo en local con archivos de confianza.

```sh
python -m pip install ".[demo]"
python examples/demo_web.py --language es "demo.mp4" "next.mkv"
```

```sh
python -m pip install ".[native]"
python examples/demo_native_window.py --language es "demo.mp4"
```

## Formatos y compatibilidad

| Modo de reproducción | Extensiones | Requisitos |
| --- | --- | --- |
| Reproducción directa en el navegador como primera opción | `.mp4`, `.m4v`, `.webm` | El navegador debe admitir el contenedor y sus códecs. Los archivos compatibles se reproducen sin FFmpeg. |
| Remultiplexado bajo demanda a MP4 fragmentado (fMP4) | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | Requiere `ffmpeg` y `ffprobe`. FFmpeg debe poder copiar el vídeo al contenedor fMP4 y el navegador debe poder decodificar el códec de vídeo original. |

**Prioridad de reproducción predeterminada para archivos locales completos:** Reproducción directa en el navegador → remultiplexado con FFmpeg (sin recodificar el vídeo) → codificación de vídeo por hardware con GPU → codificación de vídeo por software con CPU (`libx264`).

Si se conoce un problema de compatibilidad con la reproducción directa, se puede pasar directamente al remultiplexado. Durante el remultiplexado se puede convertir el audio sin cambiar el códec de vídeo.

**Transcodificación de vídeo en tiempo real (solo archivos locales completos).** Se prioriza la reproducción directa. Si falla la decodificación o no aparece imagen, se intenta remultiplexar. Si tampoco funciona, FFmpeg emite H.264 y AAC estéreo en MP4 fragmentado sin guardar un archivo convertido. El servidor prueba cuando es necesario los codificadores NVIDIA NVENC, Intel QSV, AMD AMF y Apple VideoToolbox. Se prefiere la codificación por hardware; si no está disponible o falla, se reintenta con `libx264` cuando esté instalado. La decodificación sigue usando la CPU. Un salto fuera del búfer reinicia el codificador. Se necesitan `ffmpeg` y `ffprobe`; se excluyen las descargas incompletas y las fuentes HTTP(S)/RTSP. Se permite una transcodificación por proceso, que cuenta para `set_remux_limit`. En 4K puede haber pausas si la codificación no es lo bastante rápida.

La reproducción HEVC depende del navegador, del sistema operativo y del dispositivo.

### URL remotas, RTSP y `.strm`

La reproducción remota requiere allow_remote y FFmpeg. Restringe el tráfico saliente, incluidas las redirecciones. Cada referencia .strm se comprueba por separado.

### Reproducir durante la descarga

Usa la llamada habitual con la ruta del archivo multimedia tal como aparece en el disco, incluido el sufijo temporal. Para reproducir durante la descarga, instala FFmpeg y ffprobe.

Se reconocen `.part`, `.crdownload`, `.downloading`, `.!qB` y `.td`. Si existe un archivo de control `.aria2` con el mismo nombre, abre el archivo multimedia. Algunos MP4 requieren que llegue el índice situado al final.

El intervalo reproducible es una estimación y no indica el porcentaje descargado. La reproducción se reanuda cuando llegan los datos pendientes.

### Probar las pistas de audio y los capítulos

Al remultiplexar se copia el audio AAC-LC mono o estéreo, y se convierten los demás formatos de audio o distribuciones de canales a AAC estéreo.

Detén la demostración básica y comprueba que `ffmpeg` y `ffprobe` estén en `PATH`. Estos comandos generan un vídeo de prueba con dos pistas de audio y dos capítulos e inician la demostración avanzada. Si ya tienes tu propio `demo.mkv`, omite el primer comando.

```sh
python tests/remux_smoke.py
python examples/demo_web.py demo.mkv
```

## Subtítulos compatibles

| Origen de los subtítulos | Compatibilidad |
| --- | --- |
| SRT y WebVTT externos | Admite `.srt` y `.vtt`. SRT se convierte a WebVTT sin FFmpeg. |
| ASS y SSA externos | FFmpeg los convierte a WebVTT. Algunos estilos y efectos de ASS/SSA pueden perderse en la conversión. |
| Texto incorporado | FFmpeg extrae la pista de texto seleccionada de MKV, MP4 o M4V. |
| PGS incorporado | FFmpeg extrae PGS de MKV. El reproductor muestra los subtítulos de mapa de bits en sus coordenadas originales. |

El reproductor prueba los subtítulos externos antes que los incorporados y da prioridad a las pistas con `default=True` dentro de cada grupo. El retardo de texto y PGS admite valores de −600 a +600 segundos. Los valores positivos retrasan la aparición del subtítulo. El tamaño del texto sin estilo se puede ajustar entre el 50 % y el 200 %.

Pasa las pistas que seleccione la aplicación anfitriona a `register(..., subtitles=...)`. Para una pista incorporada, indica el archivo de vídeo en `path`. Usa en `stream` el índice relativo entre las pistas de subtítulos, comenzando en cero. Para usar el índice absoluto del flujo en el contenedor, indica `absolute_stream=True`. PGS requiere el índice absoluto y `format="pgs"`. El ejemplo supone que los archivos existen y que las pistas incorporadas tienen los índices indicados.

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

## Atajos de teclado

Los atajos funcionan cuando el reproductor tiene el foco. Los deslizadores, campos de entrada y menús de selección conservan sus propios controles de teclado.

| Tecla | Acción |
| --- | --- |
| `Espacio` / `K` | Reproducir o pausar |
| `←` / `→` | Retroceder o avanzar 5 segundos |
| `Ctrl+←` / `Ctrl+→` | Retroceder o avanzar 30 segundos |
| `↑` / `↓` | Subir o bajar el volumen 5 puntos porcentuales |
| `F` / `M` | Alternar la pantalla completa o el silencio |
| `A` / `S` | Cambiar la pista de audio o de subtítulos |
| `[` / `]` | Reducir o aumentar la velocidad en 0,25× |
| `Z` / `X` | Reducir o aumentar el retardo de subtítulos en 0,1 segundos |
| `I` | Abrir o cerrar los ajustes |
| `D` | Mostrar u ocultar las estadísticas en vivo |
| `P` / `N` | Episodio anterior / siguiente (`previous` → `mdcprevious`, `next` → `mdcnext`) |
| `Esc` | Salir de pantalla completa o cerrar (`closable` → `mdcclose`) |

Haz clic derecho para copiar un fotograma o la posición de reproducción. El portapapeles requiere HTTPS o localhost. El modo nativo usa Canvas para capturar vídeos del mismo origen a su resolución original. El navegador puede bloquear las capturas de otros orígenes. El modo MDC requiere FFmpeg y limita las capturas a 1920 × 1080.

### Estadísticas en vivo

La tasa de transferencia (MB/s) mide los datos enviados por el servidor. El navegador estima la tasa de bits del vídeo (Mb/s).

## HTTP API · ASGI

Monta MediaServer en la aplicación. Comprueba los permisos de la sesión antes de registrar el archivo. Añade el prefijo público a handle.url y revoca el acceso al cerrar.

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

Para cada identificador nuevo, solicita `GET info` y confirma que `remux=true` antes de solicitar `GET stream`. Si solicitas el flujo antes, recibirás HTTP 410. El componente sigue este orden automáticamente.

`await server.revoke(handle)` · [Starlette](../examples/starlette_demo.py)

## Compilación y comprobación de los archivos empaquetados

El límite de importación oficial es `src/mdc_player`. `examples/` y `tests/`
son archivos de desarrollo y no deben copiarse como datos durante la
compilación. El repositorio incluye las configuraciones de PyInstaller:

```sh
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_native_window.spec
pyinstaller --clean --noconfirm packaging/pyinstaller/demo_web.spec
```

Con Nuitka, usa un único ejemplo como entrada y evita que busque estos
directorios:

```sh
python -m nuitka --standalone --onefile --include-package-data=mdc_player \
  --nofollow-import-to=examples --nofollow-import-to=tests \
  examples/demo_native_window.py
```

Para `demo_web.py`, añade también
`--nofollow-import-to=pywebview --nofollow-import-to=webview`. No uses
`--include-data-dir=examples` ni `--include-data-dir=tests`. Después de compilar,
comprueba que el resultado no contenga `examples/`, `tests/` ni `test.mkv`.
En Windows PowerShell:

```powershell
Get-ChildItem -Recurse dist | Where-Object FullName -match '\\(examples|tests)\\|test\.mkv$'
```

El resultado esperado está vacío.

## Verificación

Añade `ffmpeg` y `ffprobe` a `PATH`. `component_smoke.py` usa Chromium de Playwright. Para ejecutar `subtitle_browser_smoke.py` y `download_smoke.py`, instala Google Chrome por separado.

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

## Patrocinio

Este proyecto no necesita donaciones. La mejor manera de apoyarlo es [suscribirse a MDC](https://www.mvdc.top).
