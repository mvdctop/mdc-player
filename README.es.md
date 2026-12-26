# MDC Player

[English](README.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Español**

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![NiceGUI 3.10.0](https://img.shields.io/badge/NiceGUI-3.10.0-2563EB)](https://nicegui.io/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![MIT](https://img.shields.io/badge/License-MIT-7651B5)](LICENSE)

MDC Player es un reproductor independiente de vídeo local para NiceGUI. Admite reproducción en el navegador, remultiplexado con FFmpeg, selección de audio y subtítulos, navegación por capítulos y una barra de controles propia.

## Inicio rápido

Usa Python 3.12. Guarda un archivo `demo.mp4` compatible con tu navegador en la raíz del repositorio y ejecuta allí estos comandos. La reproducción directa funciona sin FFmpeg.

```sh
python -m pip install .
python examples/basic.py
```

Abre [la demostración](http://127.0.0.1:18081) y pulsa **Play**. Para cerrar el reproductor, pulsa **Esc** o haz clic en **Close**.

## Formatos y compatibilidad

| Modo de reproducción | Extensiones | Requisitos |
| --- | --- | --- |
| Reproducción directa en el navegador como primera opción | `.mp4`, `.m4v`, `.webm` | El navegador debe admitir el contenedor y sus códecs. Los archivos compatibles se reproducen sin FFmpeg. |
| Remultiplexado bajo demanda a MP4 fragmentado (fMP4) | `.mkv`, `.mp4`, `.m4v`, `.webm`, `.mov`, `.avi`, `.ts`, `.m2ts` | Requiere `ffmpeg` y `ffprobe`. FFmpeg debe poder copiar el vídeo al contenedor fMP4 y el navegador debe poder decodificar el códec de vídeo original. |

Si la reproducción directa falla por un error de decodificación o de origen, el reproductor puede reintentar una vez mediante remultiplexado desde la última posición con la pista de audio seleccionada. Si el remultiplexado está disponible, **Ajustes (Settings) → Audio → Directo (Direct)** vuelve al archivo original. La reproducción HEVC depende del navegador, del sistema operativo y del dispositivo.

## Audio, capítulos y desplazamiento

- Cambia entre las pistas de audio detectadas en **Ajustes**. Al remultiplexar se copia el audio AAC-LC mono o estéreo, y se convierten los demás formatos de audio o distribuciones de canales a AAC estéreo. El vídeo se copia. Los ajustes muestran el modo de reproducción, la pista de audio activa y los datos de vídeo disponibles, como códec, resolución, formato HDR y tasa de bits.
- La barra de progreso cubre todo el vídeo. Puedes saltar a un capítulo si el archivo contiene marcadores. Durante el remultiplexado se puede reutilizar un tramo de la misma pista que ya esté en el búfer y admita el desplazamiento. Si hace falta un fragmento nuevo, el reproductor comienza en un fotograma clave y, cuando es necesario, avanza en silencio hasta el punto elegido antes de restaurar el estado de reproducción o pausa, el volumen, el silencio y la velocidad.
- Si la compilación de FFmpeg admite el filtro `dts2pts` para el códec correspondiente, el remultiplexado puede corregir las marcas de tiempo de algunos vídeos H.264 y HEVC.

### Probar las pistas de audio y los capítulos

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

El reproductor prueba los subtítulos externos antes que los incorporados y da prioridad a las pistas con `default=True` dentro de cada grupo. Elige **Desactivados (Off)** en el menú para ocultarlos. El retardo de texto y PGS admite valores de −600 a +600 segundos. Los valores positivos retrasan la aparición del subtítulo. El tamaño del texto sin estilo se puede ajustar entre el 50 % y el 200 %.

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

## Controles y atajos

Haz clic en el vídeo o en el botón de reproducción para reproducir o pausar. La barra muestra el tiempo transcurrido y ofrece controles de volumen, velocidad (0,5×–3×), pantalla completa y ajustes. Los atajos funcionan cuando el reproductor tiene el foco. Los deslizadores, campos de entrada y menús de selección conservan sus propios controles de teclado.

| Tecla | Acción |
| --- | --- |
| `Espacio` | Reproducir o pausar |
| `←` / `→` | Retroceder o avanzar 5 segundos |
| `Ctrl+←` / `Ctrl+→` | Retroceder o avanzar 30 segundos |
| `↑` / `↓` | Subir o bajar el volumen 5 puntos porcentuales |
| `F` / `M` | Alternar la pantalla completa o el silencio |
| `A` / `S` | Cambiar la pista de audio o de subtítulos |
| `[` / `]` | Reducir o aumentar la velocidad en 0,25× |
| `Z` / `X` | Reducir o aumentar el retardo de subtítulos en 0,1 segundos |
| `I` | Abrir o cerrar los ajustes |
| `P` / `N` | Abrir el episodio anterior o siguiente si la aplicación ofrece la función correspondiente |
| `Esc` | Salir de la pantalla completa o cerrar el reproductor |

## Integración con NiceGUI

Crea un reproductor por página. La raíz multimedia predeterminada es el directorio de trabajo. Puedes indicar las rutas de los ejecutables con `MDCPlayer(ffmpeg=..., ffprobe=...)`.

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

### Configuración de la aplicación anfitriona

- **Medios y sesión.** Usa un `storage_secret` privado para firmar la sesión del navegador. Proporciona solo archivos locales autorizados bajo `root`. Las pestañas de una misma sesión pueden compartir el acceso a las URL de medios activas. Al cambiar de archivo o cerrar el reproductor, dejan de funcionar las URL anteriores de medios y PGS. Usa `PlayerAwareGZipMiddleware` para excluir el flujo de reproducción de la compresión GZip.
- **Navegación entre episodios.** Pasa las funciones sin argumentos `previous` y `following` a `open()`. Pueden ser síncronas o asíncronas. El reproductor muestra solo los controles para los que se haya proporcionado una función.
- **Textos, preferencias y pantalla completa.** Usa `translate(key)` para proporcionar los textos, con el inglés como opción predeterminada. Usa `subtitle_font_scale` para restaurar el tamaño inicial y `on_subtitle_font_scale(percent)` para guardar cambios. Se utiliza la pantalla completa del navegador por defecto. Una aplicación con ventana nativa puede gestionar su estado con `on_fullscreen(enabled)`.

## Verificación

La reproducción en el navegador se probó en Windows 10 con Chrome, Python 3.12, NiceGUI 3.10.0 y FFmpeg 9.1. La comprobación abarcó la reproducción directa, dos pistas de audio, capítulos, subtítulos de texto y PGS, y la búsqueda en MPEG-TS. Las pruebas con FFmpeg también comprueban la corrección de marcas de tiempo de H.264 y HEVC en MP4, MKV, TS y M2TS. Tras la instalación, ejecuta las pruebas sin conexión.

```sh
python -m unittest discover -s tests
```

[basic.py](examples/basic.py) · [advanced.py](examples/advanced.py) · [MIT](LICENSE)

## Patrocinio

Este proyecto no necesita donaciones. La mejor manera de apoyarlo es [suscribirse a MDC](https://www.mvdc.top).
