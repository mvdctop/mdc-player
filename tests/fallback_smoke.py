"""Direct-play recovery against examples/demo_web.py with deterministic probe failures."""
import re

from playwright.sync_api import expect, sync_playwright

ERROR = """(video, code) => {
    Object.defineProperty(video, 'error', {configurable: true, value: {code}});
    video.dispatchEvent(new Event('error'));
    delete video.error;
}"""


def check(browser, *, early=False, remux=True, code=3, closed=False):
    page = browser.new_page()
    errors, copies = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))
    def copy_or_locate(route):
        if route.request.url.endswith("&locate=true"):
            route.fulfill(json={"position": 0})
        else:
            copies.append(route.request.url)
            route.abort()

    page.route(re.compile(r"/player/v1/media/[^/?]+/stream\?audio="), copy_or_locate)

    def probe(route):
        if closed:
            page.keyboard.press("Escape")
        route.fulfill(json={
            "direct": True, "localWatch": True, "subtitles": [], "codec": "h264", "duration": 6, "remux": remux, "missing": not remux,
            "audio": [{"index": 2, "codec": "aac", "label": "AAC", "default": True}],
        })

    page.route(re.compile(r"/player/v1/media/[^/?]+/info$"), probe)
    page.goto("http://127.0.0.1:18081")
    page.get_by_text("Play", exact=True).click()
    video = page.locator("video")
    if closed:
        expect(video).to_have_count(0)
    elif early:
        page.locator(".mdc-video-controls").wait_for()
        video.evaluate(ERROR, code)
    else:
        page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > 0.35")
        assert not copies, copies
        assert "?" not in video.evaluate("v => v.currentSrc")
        if code is not None:
            video.evaluate(ERROR, code)
    if remux and code in (3, 4) and not closed:
        expect(page.get_by_role("status").filter(has_text="Playback failed")).to_be_visible(timeout=4000)
        assert len(copies) == 1 and "audio=2" in copies[0], copies
        if not early:
            assert float(copies[0].split("start=")[-1]) > 0.2, copies
        video.evaluate(ERROR, 3)
    elif not closed and code not in (None, 1):
        expect(page.get_by_role("status").filter(has_text="FFmpeg")).to_be_visible()
    assert len(copies) == int(remux and code in (3, 4) and not closed), copies
    assert not errors, errors
    page.close()


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(channel="chrome")
    check(browser, code=None)
    check(browser)
    check(browser, early=True, code=4)
    check(browser, early=True, remux=False, code=4)
    check(browser, early=True, code=4, closed=True)
    check(browser, early=True, code=1)
    browser.close()
    print("Direct-play recovery passed")
