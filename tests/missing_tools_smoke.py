"""Verify the missing-tool notice against examples/test.mkv in Chrome."""
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def serve(port, mode):
    from unittest.mock import patch

    from demo_page import demo_page
    from nicegui import ui

    from mdc_player.tools import find_tool

    def tools(name):
        if name == "ffmpeg" or mode == "both":
            # An explicit unavailable executable also prevents PATH discovery.
            return str(ROOT / "examples" / f"missing-{name}.exe")
        value = find_tool(name)
        if not value:
            raise RuntimeError("The ffmpeg-only test requires ffprobe")
        return value

    @ui.page("/")
    def index():
        with patch("demo_page.find_tool", side_effect=tools):
            demo_page(str(ROOT / "examples" / "test.mkv"), "en")

    ui.run(host="127.0.0.1", port=port, show=False, reload=False, storage_secret="smoke-test")


def main():
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, (ROOT / "src", ROOT / "examples"))))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        for mode in ("both", "ffmpeg"):
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            with subprocess.Popen([sys.executable, "-B", __file__, str(port), mode], env=env,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as server:
                try:
                    for _ in range(100):
                        if server.poll() is not None:
                            raise RuntimeError("Demo server stopped before startup")
                        with socket.socket() as client:
                            client.settimeout(.1)
                            if not client.connect_ex(("127.0.0.1", port)):
                                break
                        time.sleep(.1)
                    page = browser.new_page()
                    errors = []
                    page.on("pageerror", lambda error, errors=errors: errors.append(str(error)))
                    page.goto(f"http://127.0.0.1:{port}")
                    with page.expect_response(lambda response: response.url.endswith("?probe")) as probe:
                        page.get_by_role("button", name="Play", exact=True).click()
                    result = probe.value.json()
                    assert result["missing"] is True, result
                    if mode == "ffmpeg":
                        assert result["codec"] == "mpeg4", result
                    notice = page.locator(".mdc-video-notices [role=status]").first
                    expect(notice).to_have_text(
                        "FFmpeg or ffprobe is unavailable. Install or configure FFmpeg to play this file.",
                        timeout=10000,
                    )
                    expect(notice).to_be_visible()
                    assert not errors, errors
                    page.close()
                    print(f"Missing tools ({mode}): playback notice visible", flush=True)
                finally:
                    server.terminate()
        browser.close()


if __name__ == "__main__":
    serve(int(sys.argv[1]), sys.argv[2]) if len(sys.argv) > 1 else main()
