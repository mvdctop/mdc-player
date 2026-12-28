# MDC Player

[English](../README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Español**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](../pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](../LICENSE)

MDC Player es un reproductor independiente de vídeo basado en la web para NiceGUI. Admite reproducción en el navegador, remultiplexado con FFmpeg, selección de audio y subtítulos, navegación por capítulos y una barra de controles propia.

![](screenshot1.jpg)

## Inicio rápido

Usa Python 3.12. Guarda un archivo `demo.mp4` compatible con tu navegador en la raíz del repositorio y ejecuta allí estos comandos. La reproducción directa funciona sin FFmpeg.

```sh
python -m pip install .
python examples/basic.py
```

Abre [la demostración](http://127.0.0.1:18081).

En una función asíncrona de NiceGUI, pasa a `play()` un origen de confianza (archivo local, ruta UNC de Windows o URL HTTP(S) o RTSP). Usa cadenas para las URL. Las rutas relativas parten del directorio de trabajo. La cuenta del servidor necesita permiso de lectura en la carpeta compartida. Configura `storage_secret` en `ui.run()`. Cada llamada reutiliza y devuelve el reproductor de la página. Para entradas de usuarios, limita los archivos con `MDCPlayer(roots=[...])` y valida por separado los destinos remotos.

```python
from mdc_player import play

async def start():
    await play("demo.mp4")
    # await play(r"\\nas\media\movie.mkv")
    # await play("https://media.example/video.mp4", allow_remote=True)
    # await play("rtsp://camera.example/live", allow_remote=True)
```

### Idioma de las demos

Las demos web y de ventana nativa se abren en inglés. Elige el idioma en el desplegable antes de reproducir o usa `--language`. Ejecuta uno de estos comandos desde la raíz del repositorio. Para la ventana nativa, ejecuta antes `python -m pip install ".[native]"`. Al iniciarse desde el código fuente, ambas demos dan prioridad al directorio `src` del proyecto.

```sh
python examples/demo_web.py --language es
python examples/demo_native_window.py --language es
```

Las demos arrancan sin FFmpeg. Las funciones locales de FFmpeg requieren que tanto `ffmpeg` como `ffprobe` incluyan `fd` en la salida de `-protocols`. Si `examples/test.mkv` requiere transcodificación, instala `ffmpeg` y `ffprobe`. Las demos son para uso local individual: antes del análisis se limita la ruta a la carpeta del archivo inicial o, si no está disponible, al directorio de trabajo. No las expongas como servicio compartido. Indica la URL remota al arrancar.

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

> Utiliza solo fuentes de confianza. `allow_remote` comprueba únicamente la URL inicial. Limita las conexiones salientes de FFmpeg y ffprobe en la red para cubrir las redirecciones y los cambios de DNS. No se admiten URL HTTP(S) con credenciales ni listas de reproducción remotas. Las demos ocultan la URL inicial en el campo de entrada, pero el navegador recibe la URL en la reproducción directa por HTTP(S).

Las fuentes remotas están desactivadas por defecto: la aplicación debe habilitarlas. Incluso en reproducción directa, el servidor analiza el medio si dispone de las herramientas.

`MDCPlayer.open()` también acepta URL multimedia `http://` y `https://`. Los MP4, M4V y WebM compatibles con el navegador se reproducen directamente; el resto de medios HTTP se leen mediante FFmpeg. Las fuentes `rtsp://` siempre se remultiplexan con FFmpeg y la dirección RTSP no se expone al navegador.

Un archivo `.strm` es un archivo de texto UTF-8 dentro de una de las raíces multimedia configuradas. Su primera línea no vacía y que no sea un comentario debe contener una URL compatible o una ruta local dentro de las raíces autorizadas:

```text
https://media.example/video.mp4
```

Ábrelo como un archivo local: `await player.open("camera.strm")`. El archivo `.strm` debe permanecer dentro de la raíz multimedia autorizada y el destino remoto se valida antes de reproducir. RTSP y los medios remotos que no se puedan reproducir directamente requieren `ffmpeg` y `ffprobe`.

### Reproducir durante la descarga

Usa la llamada habitual con la ruta del archivo multimedia tal como aparece en el disco, incluido el sufijo temporal. Para reproducir durante la descarga, instala FFmpeg y ffprobe.

Se reconocen `.part`, `.crdownload`, `.downloading`, `.!qB` y `.td`. Si existe un archivo de control `.aria2` con el mismo nombre, abre el archivo multimedia. Algunos MP4 requieren que llegue el índice situado al final.

El intervalo reproducible es una estimación y no indica el porcentaje descargado. La reproducción se reanuda cuando llegan los datos pendientes.

### Probar las pistas de audio y los capítulos

Al remultiplexar se copia el audio AAC-LC mono o estéreo, y se convierten los demás formatos de audio o distribuciones de canales a AAC estéreo.

Detén la demostración básica y comprueba que `ffmpeg` y `ffprobe` estén en `PATH`. Estos comandos generan un vídeo de prueba con dos pistas de audio y dos capítulos e inician la demostración avanzada. Si ya tienes tu propio `demo.mkv`, omite el primer comando.

```sh
python tests/remux_smoke.py
python examples/advanced.py
```

## Subtítulos compatibles

| Origen de los subtítulos | Compatibilidad |
| --- | --- |
| SRT y WebVTT externos | Admite `.srt` y `.vtt`. SRT se convierte a WebVTT sin FFmpeg. |
| ASS y SSA externos | FFmpeg los convierte a WebVTT. Algunos estilos y efectos de ASS/SSA pueden perderse en la conversión. |
| Texto incorporado | FFmpeg extrae la pista de texto seleccionada de MKV, MP4 o M4V. |
| PGS incorporado | FFmpeg extrae PGS de MKV. El reproductor muestra los subtítulos de mapa de bits en sus coordenadas originales. |

El reproductor prueba los subtítulos externos antes que los incorporados y da prioridad a las pistas con `default=True` dentro de cada grupo. El retardo de texto y PGS admite valores de −600 a +600 segundos. Los valores positivos retrasan la aparición del subtítulo. El tamaño del texto sin estilo se puede ajustar entre el 50 % y el 200 %.

Pasa las pistas que seleccione la aplicación anfitriona a `open(..., subtitles=...)`. Para una pista incorporada, indica el archivo de vídeo en `path`. Usa en `stream` el índice relativo entre las pistas de subtítulos, comenzando en cero. Para usar el índice absoluto del flujo en el contenedor, indica `absolute_stream=True`. PGS requiere el índice absoluto y `format="pgs"`. El ejemplo supone que los archivos existen y que las pistas incorporadas tienen los índices indicados.

```python
from mdc_player import PlaybackSubtitle


async def play_demo(player):
    await player.open(
        "demo.mkv",
        subtitles=[
            PlaybackSubtitle("demo.srt", "SRT externo"),
            PlaybackSubtitle("demo.mkv", "Texto incorporado", stream=0),
            PlaybackSubtitle("demo.mkv", "PGS", stream=4, absolute_stream=True, format="pgs"),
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
| `P` / `N` | Abrir el episodio anterior o siguiente si la aplicación ofrece la función correspondiente |
| `Esc` | Salir de la pantalla completa o cerrar el reproductor |

Haz clic derecho para copiar un fotograma o la posición de reproducción. El portapapeles requiere HTTPS o localhost. Las capturas requieren FFmpeg y tienen una resolución máxima de 1920 × 1080.

### Estadísticas en vivo

La tasa de transferencia (MB/s) mide los datos enviados por el servidor y excluye la reproducción remota directa. El navegador estima la tasa de bits del vídeo (Mb/s).

## Integración con NiceGUI

Crea un reproductor por página. Por defecto, `MDCPlayer()` confía solo en los vídeos y subtítulos indicados. Las rutas relativas parten del directorio de trabajo. Para entradas del navegador, fija las raíces; `roots=["."]` restaura el límite anterior. Los destinos locales de `.strm` requieren raíces explícitas y las URL remotas requieren `allow_remote`. Puedes indicar las rutas de los ejecutables con `MDCPlayer(ffmpeg=..., ffprobe=...)`.

**Migración: sustituye** `MDCPlayer(path)` o `MDCPlayer(root=path)` por `MDCPlayer(roots=[path])`.

```python
from secrets import token_urlsafe

from nicegui import ui
from mdc_player import MDCPlayer, PlayerAwareGZipMiddleware


@ui.page("/")
def index():
    player = MDCPlayer(roots=["."])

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

### Configuración de la aplicación anfitriona

- **Medios y sesión.** Usa `roots=[...]` para autorizar una o más raíces multimedia. Las raíces se resuelven, se deduplican y se comparan en el orden indicado. El vídeo y los subtítulos externos pueden estar en raíces distintas. Se rechazan los symlink / junction que salen de una raíz y los objetivos locales de `.strm` fuera de las raíces. Usa un `storage_secret` privado para firmar la sesión del navegador y proporciona solo archivos locales autorizados bajo `roots`. Las pestañas de una misma sesión pueden compartir el acceso a las URL de medios activas. Al cambiar de archivo o cerrar el reproductor, dejan de funcionar las URL anteriores de medios y PGS. Usa `PlayerAwareGZipMiddleware` para excluir el flujo de reproducción de la compresión GZip.
- **Navegación entre episodios.** Pasa las funciones sin argumentos `previous` y `following` a `open()`. Pueden ser síncronas o asíncronas. El reproductor muestra solo los controles para los que se haya proporcionado una función.
- **Textos, preferencias y pantalla completa.** Pasa `language="en"`, `"zh-Hans"`, `"zh-Hant"`, `"ja"`, `"ko"` o `"es"` para usar los textos integrados en inglés, chino simplificado, chino tradicional, japonés, coreano o español. `translate(key)` sigue permitiendo sobrescribir textos individuales y usa el idioma seleccionado como alternativa. Usa `subtitle_font_scale` para restaurar el tamaño inicial y `on_subtitle_font_scale(percent)` para guardar cambios. Se utiliza la pantalla completa del navegador por defecto. Una aplicación con ventana nativa puede gestionar su estado con `on_fullscreen(enabled)`. `player.set_language("es")` cambia el idioma a español en la siguiente llamada a `open()` y conserva las traducciones personalizadas.

Las rutas relativas usan el primer archivo encontrado en el orden de las raíces. Se admite `..` si el archivo resuelto queda en una raíz autorizada. Cada `.strm` admite hasta 64 KiB y cada cadena hasta 8 archivos sin ciclos. Para recursos de red usa `await player.set_roots(paths)`. Asignar `player.roots` valida de forma síncrona. Si el vídeo o un archivo de la cadena pierde el permiso, se cierra la reproducción. Los subtítulos revocados se eliminan hasta la próxima apertura.

`MDCPlayer(allow_remote=check)` llama a una función síncrona o asíncrona con la URL inicial HTTP(S) o RTSP, incluso si procede de un archivo. Debe devolver `True`. Sin función, la reproducción remota está desactivada. Restringe por separado las conexiones salientes para redirecciones y recursos anidados. La caché de análisis HTTP(S) dura 60 segundos. RTSP no se comparte entre sesiones.

Importa `from mdc_player import set_remux_limit` y llama a `set_remux_limit(4)` para permitir cuatro remultiplexaciones simultáneas por proceso. Las solicitudes adicionales reciben HTTP 503. Las existentes continúan. `set_remux_limit(None)` restaura el valor predeterminado sin límite. Se excluyen el análisis, las capturas y la extracción de subtítulos.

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

La reproducción en el navegador se probó en Windows 10 con Chrome, Python 3.12, NiceGUI 3.10.0 y FFmpeg 9.1. La comprobación abarcó la reproducción directa, dos pistas de audio, capítulos, subtítulos de texto y PGS, y la búsqueda en MPEG-TS. Las pruebas con FFmpeg también comprueban la corrección de marcas de tiempo de H.264 y HEVC en MP4, MKV, TS y M2TS. Tras la instalación, ejecuta las pruebas sin conexión.

```sh
python -m unittest discover -s tests
```

Con Chrome, FFmpeg y ffprobe instalados, ejecuta estas pruebas desde la raíz del repositorio. Comprueban la copia de fotogramas con subtítulos, el desplazamiento del panel, la detección de archivos en crecimiento y preasignados, los saltos y la reanudación automática.

```sh
python -m pip install ".[browser-tests]"
python tests/subtitle_browser_smoke.py
python tests/download_smoke.py
```

[basic.py](../examples/basic.py) · [advanced.py](../examples/advanced.py) · [MIT](../LICENSE)

## Patrocinio

Este proyecto no necesita donaciones. La mejor manera de apoyarlo es [suscribirse a MDC](https://www.mvdc.top).
