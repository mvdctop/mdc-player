"""Open the Starlette player in a pywebview desktop window."""

import asyncio
import socket
import sys
from threading import Event, Thread
from time import monotonic, sleep

if __package__:
    from .starlette_demo import cli, create_app
else:
    from starlette_demo import cli, create_app


def run_native(sources, *, language="en", port=0, quick=False):
    import uvicorn
    import webview

    window = None
    closed = Event()
    fullscreen = False

    def set_fullscreen(enabled):
        nonlocal fullscreen
        if window is not None and not closed.is_set() and fullscreen != enabled:
            window.toggle_fullscreen()
            fullscreen = enabled

    async def on_fullscreen(enabled):
        await asyncio.to_thread(set_fullscreen, enabled)

    saved_window = None

    def set_pip(enabled, aspect, edge, requested_width):
        if window is None or closed.is_set():
            return
        from ctypes import c_void_p, windll
        from System import Action
        from System.Drawing import Rectangle, Size
        from System.Windows.Forms import FormBorderStyle, FormWindowState, Screen

        form = window.native

        def apply():
            nonlocal saved_window
            if enabled:
                # Read the current monitor DPI independently of pywebview's internal fields.
                get_dpi = getattr(windll.user32, "GetDpiForWindow", None)
                dpi = get_dpi(c_void_p(form.Handle.ToInt64())) if get_dpi else 0
                scale = (dpi or getattr(form, "DeviceDpi", 96)) / 96
                area = Screen.FromControl(form).WorkingArea
                if edge:
                    if saved_window is None:
                        return
                    width = min(max(240, requested_width) * scale, area.Width, area.Height * aspect)
                    width = round(width)
                    height = round(width / aspect)
                    x = form.Right - width if 'w' in edge else form.Left
                    y = form.Bottom - height if 'n' in edge else form.Top
                    x = max(area.Left, min(x, area.Right - width))
                    y = max(area.Top, min(y, area.Bottom - height))
                    form.Bounds = Rectangle(x, y, width, height)
                    return
                if saved_window is not None:
                    return
                width = min(480, 420 * aspect)
                size = Size(round(width * scale), round(width / aspect * scale))
                state = form.WindowState
                form.WindowState = FormWindowState.Normal
                saved_window = form.Bounds, state, form.TopMost, form.FormBorderStyle, form.MinimumSize
                form.MinimumSize = Size.Empty
                form.FormBorderStyle = getattr(FormBorderStyle, "None")
                form.ClientSize = size
                form.Left = area.Right - form.Width - 16
                form.Top = area.Bottom - form.Height - 16
                form.TopMost = True
            elif not enabled and saved_window is not None:
                bounds, state, topmost, border, minimum = saved_window
                form.WindowState = FormWindowState.Normal
                form.TopMost = topmost
                form.FormBorderStyle = border
                form.MinimumSize = minimum
                form.Bounds = bounds
                form.WindowState = state
                saved_window = None

        form.Invoke(Action(apply))

    async def on_pip(enabled, aspect, edge="", width=0):
        await asyncio.to_thread(set_pip, enabled, aspect, edge, width)

    app = create_app(sources, language=language, quick=quick, on_fullscreen=on_fullscreen,
                     on_pip=on_pip if sys.platform == "win32" else None)
    with socket.socket() as listener:
        # Bind before starting the server; no race to reclaim an ephemeral port.
        listener.bind(("127.0.0.1", port))
        port = listener.getsockname()[1]
        server = uvicorn.Server(uvicorn.Config(app, ws="none",
                                               timeout_graceful_shutdown=5))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, name="mdc-player-server", daemon=True)
        thread.start()
        try:
            deadline = monotonic() + 10
            while not server.started:
                if not thread.is_alive() or monotonic() >= deadline:
                    raise RuntimeError("MDC Player server failed to start")
                sleep(0.02)
            window = webview.create_window("MDC Player", f"http://127.0.0.1:{port}/", width=1280, height=800)
            window.events.closed += closed.set
            # pywebview owns the GUI loop on the main thread.
            webview.start(gui="edgechromium" if sys.platform == "win32" else None)
        finally:
            closed.set()
            server.should_exit = True
            thread.join(timeout=8)


def main(*, quick=False):
    args = cli(__doc__, default_port=0)
    run_native(args.files, language=args.language, port=args.port, quick=quick)


if __name__ == "__main__":
    main()
