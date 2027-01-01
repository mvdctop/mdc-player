"""Standalone Starlette demo for the MDC Player web component."""

import argparse
import sys
from html import escape
from pathlib import Path
from secrets import token_urlsafe

from starlette.applications import Starlette
from starlette.middleware.sessions import SessionMiddleware
from starlette.responses import HTMLResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.middleware.trustedhost import TrustedHostMiddleware

_SRC = Path(__file__).resolve().parents[1] / "src"
if not __package__ and not getattr(sys, "frozen", False) and (_SRC / "mdc_player" / "__init__.py").is_file():
    sys.path.insert(0, str(_SRC))

from mdc_player import MediaServer, PlaybackSubtitle, PlayerAwareGZipMiddleware
from mdc_player.availability import TEMP

DEFAULT_SOURCE = Path(__file__).with_name("test.mkv")
LANGUAGES = {"en": "English", "zh-Hans": "简体中文", "zh-Hant": "繁體中文", "ja": "日本語",
             "ko": "한국어", "es": "Español"}
SIDECARS = (".srt", ".vtt", ".ass", ".ssa")


def create_app(sources, *, language="en", quick=False, on_fullscreen=None, on_pip=None, ffmpeg=None, ffprobe=None):
    playlist = tuple(source if isinstance(source, str) and "://" in source
                     else Path(source).expanduser().absolute().resolve() for source in sources)
    if not playlist:
        raise ValueError("Select one or more media sources")
    remote = frozenset(source for source in playlist if isinstance(source, str))
    local = frozenset(source for source in playlist if isinstance(source, Path))
    local |= {path.with_suffix("") for path in local if path.suffix.lower() in TEMP}
    local |= {path.with_suffix(ext) for path in local for ext in SIDECARS}
    pointer_dirs = {path.parent for path in local if path.suffix.lower() == ".strm"}

    def allowed(path):
        return path in local or any(path.is_relative_to(folder) for folder in pointer_dirs)

    def title(source):
        return source.name if isinstance(source, Path) else ("RTSP" if source.lower().startswith("rtsp:") else "HTTP(S)")

    media = MediaServer(resolve_owner=lambda request: request.session.get("owner"),
                        allow_local=allowed, allow_remote=remote.__contains__, ffmpeg=ffmpeg, ffprobe=ffprobe)

    async def index(request):
        request.session.setdefault("owner", token_urlsafe())
        options = "".join(f'<option value="{i}">{escape(title(source))}</option>' for i, source in enumerate(playlist))
        languages = "".join(f'<option value="{code}"{" selected" if code == language else ""}>{name}</option>'
                            for code, name in LANGUAGES.items())
        return HTMLResponse(PAGE.replace("__LANGUAGES__", languages)
                            .replace("__NATIVE__", "true" if on_fullscreen else "false")
                            .replace("__PIP__", "true" if on_pip else "false")
                            .replace("__OPTIONS__", options), headers={"Cache-Control": "private, no-store"})

    async def action(request):
        owner = request.session.get("owner")
        if not owner or request.headers.get("x-mdc-demo") != "1":
            return Response(status_code=403)
        command = request.path_params["command"]
        if command == "open":
            try:
                i = int(request.query_params["index"])
                if not 0 <= i < len(playlist):
                    raise ValueError
                source = playlist[i]
                tracks = []
                if not quick and isinstance(source, Path):
                    for ext in SIDECARS:
                        path = source.with_suffix(ext)
                        if path.is_file():
                            tracks.append(PlaybackSubtitle(path, path.name))
                handle = await media.register(source, owner=owner, subtitles=tracks, discover=not quick)
            except (KeyError, ValueError, OSError):
                return Response(status_code=400)
            except RuntimeError:
                return Response(status_code=503)
            return JSONResponse({"url": handle.url, "id": handle.id}, headers={"Cache-Control": "no-store"})
        if command == "close":
            await media.revoke_owned(request.query_params.get("id", ""), owner=owner)
        elif command == "pip" and on_pip:
            try:
                width = int(request.query_params.get("width", 0))
                aspect = float(request.query_params.get("aspect", 16 / 9))
            except ValueError:
                return Response(status_code=400)
            if not 0.5 <= aspect <= 3:
                return Response(status_code=400)
            edge = request.query_params.get("edge")
            if edge is None:
                await on_pip(request.query_params.get("enabled") == "true", aspect)
            elif edge in {"n", "s", "e", "w", "ne", "nw", "se", "sw"} and 0 < width <= 65536:
                await on_pip(True, aspect, edge, width)
            else:
                return Response(status_code=400)
        elif command == "fullscreen" and on_fullscreen:
            await on_fullscreen(request.query_params.get("enabled") == "true")
        else:
            return Response(status_code=404)
        return Response(status_code=204)

    app = Starlette(routes=[Route("/", index), Route("/demo/{command}", action, methods=["POST"]),
                            Mount("/player", media)])
    app.add_middleware(PlayerAwareGZipMiddleware)
    app.add_middleware(SessionMiddleware, secret_key=token_urlsafe(), same_site="strict")
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])
    return app


PAGE = r"""<!doctype html><meta charset="utf-8">
<title>MDC Player</title>
<style>
body{background:#111827;color:white;font:16px system-ui;margin:5vw}
select,button{font:inherit;padding:.5em}
html:has(dialog[open]),body:has(dialog[open]){overflow:hidden}
dialog{overflow:hidden;inset:0;margin:0;background:black;color:white;max-width:none;max-height:none;width:100%;height:100%;border:0;padding:0}
mdc-player{display:block;width:100%;height:100%;aspect-ratio:auto}
.pip-edge{position:absolute;z-index:100;touch-action:none;user-select:none}
</style>
<h1>MDC Player</h1>
<label>Language <select id="language">__LANGUAGES__</select></label>
<label>Media <select id="source">__OPTIONS__</select></label>
<button id="open-player">Play</button><p id="status" role="status"></p>
<dialog id="player-dialog"></dialog>
<script type="module">
import './player/mdc-player.js';
const dialog = document.querySelector('dialog'), source = document.querySelector('#source');
const native = __NATIVE__;
let current, generation = 0;
const post = path => fetch('./demo/' + path, {method:'POST', headers:{'X-MDC-Demo':'1'}, keepalive:true});
let windowAction = Promise.resolve();
function setWindow(mode, enabled, aspect = 16 / 9) {
    windowAction = windowAction.catch(() => {}).then(() => post(mode + '?enabled=' + enabled + '&aspect=' + aspect));
}
function resizeEdges(aspect) {
    for (const node of dialog.querySelectorAll('.pip-edge')) node.remove();
    if (!aspect) return;
    for (const edge of ['n','s','w','e','nw','ne','sw','se']) {
        const grip = document.createElement('div');
        grip.className = 'pip-edge';
        const corner = edge.length === 2;
        const horizontal = edge.includes('w') || edge.includes('e');
        const vertical = edge.includes('n') || edge.includes('s');
        const thickness = corner ? '10px' : '5px';
        grip.style.cursor = edge + '-resize';
        grip.style.width = horizontal ? thickness : '100%';
        grip.style.height = vertical ? thickness : '100%';
        grip.style[edge.includes('w') ? 'left' : 'right'] = '0';
        grip.style[edge.includes('n') ? 'top' : 'bottom'] = '0';
        grip.onpointerdown = start => {
            if (start.button !== 0) return;
            start.preventDefault();
            grip.setPointerCapture(start.pointerId);
            const initial = innerWidth;
            const {screenX, screenY} = start;
            let pending = null;
            grip.onpointermove = event => {
                const dx = (event.screenX - screenX) * (edge.includes('w') ? -1 : 1);
                const dy = (event.screenY - screenY) * (edge.includes('n') ? -1 : 1);
                const delta = corner ? (dx * aspect + dy) / (aspect + 1 / aspect)
                    : horizontal ? dx : dy * aspect;
                const width = Math.max(1, Math.round(initial + delta));
                // Keep only the latest pointer position while the UI thread resizes.
                if (pending === null) {
                    windowAction = windowAction.catch(() => {}).then(() => {
                        const target = pending;
                        pending = null;
                        return post('pip?edge=' + edge + '&aspect=' + aspect + '&width=' + target);
                    });
                }
                pending = width;
            };
            grip.onlostpointercapture = () => { grip.onpointermove = null; };
        };
        dialog.append(grip);
    }
}
function closePlayer() {
    generation++;
    dialog.replaceChildren();
    dialog.close();
    if (current) post('close?id=' + current.id);
    if (native) setWindow('fullscreen', false);
    current = null;
}
async function open(index) {
    closePlayer();
    const ticket = generation;
    source.selectedIndex = index;
    const status = document.querySelector('#status');
    status.textContent = '';
    const response = await post('open?index=' + index);
    if (!response.ok) { if (ticket === generation) status.textContent = 'Unable to open media'; return; }
    const handle = await response.json();
    if (ticket !== generation) return post('close?id=' + handle.id);
    current = handle;
    const player = document.createElement('mdc-player');
    player.provider = 'mdc';
    player.src = './player/' + handle.url;
    player.title = source.selectedOptions[0].textContent;
    player.setAttribute('language', document.querySelector('#language').value);
    for (const attr of ['controls','autoplay','closable']) player.toggleAttribute(attr,true);
    player.toggleAttribute('previous', index > 0);
    player.toggleAttribute('next', index + 1 < source.length);
    player.toggleAttribute('native-window', native);
    player.toggleAttribute('native-pip', __PIP__);
    player.setAttribute('subtitle-scale', localStorage.getItem('subtitle-scale') || '100');
    player.addEventListener('mdcsubtitlefontscale', e => localStorage.setItem('subtitle-scale',e.detail));
    player.addEventListener('mdcclose', closePlayer);
    player.addEventListener('mdcprevious', () => open(index - 1));
    player.addEventListener('mdcnext', () => open(index + 1));
    player.addEventListener('mdcfullscreen', e => setWindow('fullscreen', e.detail));
    player.addEventListener('mdcpip', e => {
        const video = player.shadowRoot.querySelector('video');
        const ratio = video.videoWidth / video.videoHeight || 16 / 9;
        const aspect = Math.max(.5, Math.min(3, ratio));
        resizeEdges(e.detail ? aspect : null);
        setWindow('pip', e.detail, aspect);
    });
    player.addEventListener('mousedown', e => {
        const target = e.composedPath()[0];
        player.classList.toggle('pywebview-drag-region',
            e.button === 0 && target.matches('.mdc-compact video, .mdc-compact .mdc-video-viewport'));
    }, true);
    dialog.append(player);
    dialog.showModal();
    player.shadowRoot.querySelector('section').focus();
}
dialog.addEventListener('cancel', e => {e.preventDefault(); closePlayer()});
window.addEventListener('pagehide',closePlayer);
document.querySelector('#open-player').onclick = () => open(source.selectedIndex);
</script>"""


def cli(description, default_port):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("files", nargs="*", help="Trusted local files or HTTP(S)/RTSP URLs")
    parser.add_argument("--language", choices=LANGUAGES, default="en")
    parser.add_argument("--port", type=int, default=default_port)
    args = parser.parse_args()
    if not args.files:
        args.files = [DEFAULT_SOURCE]
    return args


def main(default_port=8088):
    import uvicorn

    args = cli(__doc__, default_port)
    uvicorn.run(create_app(args.files, language=args.language), host="127.0.0.1", port=args.port,
                ws="none")


if __name__ == "__main__":
    main()
