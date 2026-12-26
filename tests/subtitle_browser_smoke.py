"""Exercise real subtitles, playback shortcuts, and host callbacks in Chrome."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from secrets import token_urlsafe

from test_subtitles import sup_fixture


def serve():
    import uvicorn
    from fastapi import FastAPI
    from nicegui import ui
    from mdc_player import MDCPlayer, PlaybackSubtitle, PlayerAwareGZipMiddleware

    @ui.page("/")
    def index(native: bool = False):
        feedback = ui.label()

        def window(enabled):
            feedback.set_text(f"Window {enabled}")

        player = MDCPlayer(root=".", translate=lambda key: "Dismiss" if key == "close" else None,
                           subtitle_font_scale=125, on_subtitle_font_scale=lambda scale: feedback.set_text(f"Size {scale}"),
                           on_fullscreen=window if native else None)
        tracks = (
            PlaybackSubtitle("bad.srt", "Broken", default=True),
            PlaybackSubtitle("demo.srt", "Sidecar"),
            PlaybackSubtitle("demo.vtt", "Styled"),
            PlaybackSubtitle("demo.mkv", "Embedded", stream=0),
            PlaybackSubtitle("demo.mkv", "PGS", stream=2, absolute_stream=True, format="pgs"),
        )

        async def play(title, previous=None, following=None):
            await player.open("demo.mkv", title=title, subtitles=tracks, previous=previous, following=following)

        async def first():
            await play("First episode", following=second)

        async def second():
            await play("Second episode", previous=first)

        async def transport():
            await player.open("demo.ts", title="Transport stream")

        ui.button("Open player", on_click=first)
        ui.button("Open transport stream", on_click=transport)

    server = FastAPI()
    ui.run_with(server, mount_path="/gateway", storage_secret=token_urlsafe(),
                gzip_middleware_factory=PlayerAwareGZipMiddleware)
    uvicorn.run(server, host="127.0.0.1", port=int(os.environ["MDC_TEST_PORT"]), access_log=False)


def build_fixture(directory):
    (directory / "bad.srt").write_text("Broken subtitle", encoding="utf8")
    (directory / "demo.srt").write_text("1\n00:00:00,500 --> 00:00:03,000\nSidecar cue\n", encoding="utf8")
    (directory / "embedded.srt").write_text("1\n00:00:00,500 --> 00:00:03,000\nEmbedded cue\n", encoding="utf8")
    (directory / "demo.vtt").write_text(
        "WEBVTT\n\nSTYLE\n::cue { color: yellow; }\n\n00:00:00.500 --> 00:00:03.000\nStyled cue\n", encoding="utf8")
    (directory / "fixture.sup").write_bytes(sup_fixture())
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
        "-i", "embedded.srt", "-i", "fixture.sup", "-map", "0:v", "-map", "1:s", "-map", "2:s",
        "-t", "10", "-c:v", "libx264", "-g", "48", "-c:s", "copy", "demo.mkv",
    ], cwd=directory, check=True)
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-i", "demo.mkv", "-map", "0:v", "-c", "copy", "demo.ts",
    ], cwd=directory, check=True)


def check(browser, url):
    from playwright.sync_api import expect

    page = browser.new_page()
    page.set_default_timeout(8000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url, wait_until="networkidle")
    page.get_by_role("button", name="Open player").click()
    player = page.locator(".mdc-video-player")
    video = player.locator("video")
    settings = player.get_by_role("button", name="Settings")
    text = player.locator(".mdc-video-text-subtitles")
    expect(player.get_by_role("button", name="Previous episode")).to_have_count(0)
    expect(player.get_by_role("button", name="Next episode")).to_be_visible()

    page.wait_for_function("document.querySelector('video')?.currentTime > 0.8")
    video.click()
    expect(text).to_have_text("Sidecar cue")
    settings.click()
    subtitle = player.get_by_label("Subtitles", exact=True)
    expect(subtitle).to_have_value("1")
    size = player.get_by_label("Subtitle size (%)")
    expect(size).to_have_value("125")
    size.fill("140")
    size.press("Tab")
    expect(page.get_by_text("Size 140")).to_have_text("Size 140")

    # Editing controls must keep their own keys. Video-focused keys operate playback.
    delay = player.get_by_label("Subtitle delay (seconds)")
    delay.fill("2")
    expect(text).to_be_empty()
    delay.fill("0")
    expect(text).to_have_text("Sidecar cue")
    delay.press("m")
    assert not video.evaluate("v => v.muted")

    subtitle.select_option("2")
    expect(video.locator("track")).to_have_count(1)
    expect(size).to_be_hidden()
    subtitle.select_option("3")
    expect(text).to_have_text("Embedded cue")
    subtitle.select_option("4")
    expect(size).to_be_hidden()
    settings.click()
    position = player.get_by_label("Position")
    position.focus()
    position.press("f")
    assert page.evaluate("document.fullscreenElement === null")
    position.fill("200")
    pgs = player.locator(".mdc-video-pgs img")
    expect(pgs).to_be_visible()
    assert pgs.evaluate("img => img.complete && img.naturalWidth === 2 && img.style.left === '3.75%'")
    image = pgs.evaluate("img => img.src")
    assert "/gateway/_mdc/media/" in image
    other = browser.new_context()
    assert other.request.get(image).status == 404
    other.close()
    assert page.request.get(image).status == 200
    assert page.request.get(image.split("?")[0] + "?image=-1").status == 404

    player.focus()
    page.keyboard.press("f")
    page.wait_for_function("document.fullscreenElement?.classList.contains('mdc-video-player')")
    page.keyboard.press("f")
    page.wait_for_function("document.fullscreenElement === null")
    page.keyboard.press("m")
    assert video.evaluate("v => v.muted")
    player.press("n")
    expect(player.get_by_text("Second episode")).to_be_visible()
    assert page.request.get(image).status == 404
    expect(player.get_by_role("button", name="Next episode")).to_have_count(0)
    expect(player.get_by_role("button", name="Previous episode")).to_be_visible()
    settings.click()
    expect(size).to_have_value("140")
    player.get_by_role("button", name="Previous episode").click()
    expect(player.get_by_text("First episode")).to_be_visible()
    player.get_by_role("button", name="Dismiss").click()
    expect(player).to_have_count(0)
    assert not errors, errors
    page.close()


def check_transport(browser, url):
    from playwright.sync_api import expect

    page = browser.new_page()
    page.goto(url, wait_until="networkidle")
    player = page.locator(".mdc-video-player")
    video = player.locator("video")
    page.get_by_role("button", name="Open transport stream").click()
    page.wait_for_function("document.querySelector('video')?.currentTime > 0.4")
    video.click()
    source = video.evaluate("v => v.currentSrc")
    assert "/gateway/_mdc/media/" in source
    media_url = source.split("?")[0]
    located = page.request.get(media_url + "?audio=-1&start=3.25&locate=true").json()
    assert 0 <= located["position"] <= 3.25
    assert located.get("start", 3.25) <= 3.25
    page.get_by_label("Position").fill("675")
    expect(player.get_by_label("Elapsed")).to_have_text(re.compile(r"0:06 / 0:(?:09|10)"))
    page.wait_for_function("""() => {
        const v = document.querySelector('video');
        return v.paused && !v.muted && v.readyState >= 2 &&
            document.querySelector('.mdc-video-seek-loading').hidden;
    }""")
    page.close()


def check_native_callback(browser, url):
    from playwright.sync_api import expect

    page = browser.new_page()
    page.goto(url + "?native=true", wait_until="networkidle")
    page.get_by_role("button", name="Open player").click()
    player = page.locator(".mdc-video-player")
    player.get_by_role("button", name="Fullscreen").click()
    expect(page.get_by_text("Window True")).to_have_text("Window True")
    page.keyboard.down("Escape")
    expect(page.get_by_text("Window False")).to_have_text("Window False")
    page.keyboard.up("Escape")
    expect(player).to_be_visible()
    player.get_by_role("button", name="Fullscreen").click()
    expect(page.get_by_text("Window True")).to_have_text("Window True")
    player.get_by_role("button", name="Dismiss").click()
    expect(page.get_by_text("Window False")).to_have_text("Window False")
    expect(player).to_have_count(0)
    page.close()


def main():
    import socket
    from urllib.error import URLError
    from urllib.request import urlopen

    from playwright.sync_api import sync_playwright

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}/gateway/"
    with tempfile.TemporaryDirectory() as directory:
        build_fixture(Path(directory))
        env = dict(os.environ, MDC_TEST_PORT=str(port))
        with subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--serve"], cwd=directory, env=env) as server:
            try:
                import time
                deadline = time.monotonic() + 15
                while server.poll() is None:
                    try:
                        with urlopen(url, timeout=1):
                            break
                    except URLError:
                        if time.monotonic() > deadline:
                            raise
                        time.sleep(0.1)
                else:
                    raise RuntimeError("NiceGUI fixture server exited before serving the page")
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(channel="chrome")
                    check(browser, url)
                    check_native_callback(browser, url)
                    check_transport(browser, url)
                    browser.close()
            finally:
                server.terminate()
    print("Subtitle, fullscreen, navigation, and MPEG-TS smoke checks passed")


if __name__ == "__main__":
    serve() if "--serve" in sys.argv else main()
