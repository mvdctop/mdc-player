"""Run against examples/basic.py with a six-second H.264 demo.mp4."""
from time import sleep

from playwright.sync_api import expect, sync_playwright


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    print(browser.version)
    page = browser.new_context().new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://127.0.0.1:18081")
    for action in ("close", "escape", "disconnect"):
        page.get_by_text("Play", exact=True).click()
        video = page.locator("video")
        expect(video).to_be_visible(timeout=8000)
        video.evaluate("v => v.play()")
        page.wait_for_function("document.querySelector('video').currentTime > 0.3")
        url = video.evaluate("v => v.currentSrc")
        assert browser.new_context().request.get(url).status == 404
        assert page.request.get(url, headers={"Range": "bytes=0-15"}).status == 206
        if action == "disconnect":
            page.close()
        else:
            if action == "escape":
                page.keyboard.press("Escape")
            else:
                page.locator(".q-dialog").get_by_text("Close", exact=True).click()
            expect(video).to_have_count(0)
        for _ in range(30):
            if page.context.request.get(url).status == 404:
                break

            sleep(0.1)
        else:
            raise AssertionError("Media route still active")
        print(action, "passed")
    assert not errors, errors
    browser.close()
