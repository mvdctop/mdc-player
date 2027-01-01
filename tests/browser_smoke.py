"""Run against examples/demo_web.py with a six-second H.264 demo.mp4."""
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
        page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video').currentTime > 0.3")
        if action == "close":
            titlebar = page.locator(".mdc-video-titlebar")
            controls = page.locator(".mdc-video-controls")
            page.mouse.move(400, 200)
            for native in (False, True):
                # The pywebview shell uses the same CSS with this extra class.
                video.evaluate("(v, native) => v.closest('.mdc-video-player').classList.toggle('mdc-native-player', native)", native)
                page.mouse.move(401 + int(native), 200)
                for bar in (titlebar, controls):
                    expect(bar).to_have_css("opacity", "1")
                    expect(bar).to_have_css("display", "flex")
                for bar in (titlebar, controls):
                    if native:
                        expect(bar).to_have_css("display", "none")
                    else:
                        expect(bar).to_have_css("opacity", "0")
            video.evaluate("v => v.closest('.mdc-video-player').classList.remove('mdc-native-player')")
            page.mouse.move(410, 200)
        colors = page.evaluate("""() => {
            const style = (selector, pseudo) => getComputedStyle(document.querySelector('mdc-player')?.shadowRoot.querySelector(selector), pseudo);
            const seek = style('.mdc-video-seek');
            const volume = style('.mdc-video-volume');
            return [seek.getPropertyValue('--mdc-blue').trim().toLowerCase(),
                    seek.getPropertyValue('--mdc-buffered').replaceAll(' ', ''),
                    seek.getPropertyValue('--mdc-unbuffered').replaceAll(' ', ''),
                    style('.mdc-video-time').color, style('.mdc-download-info').color,
                    style('.mdc-download-info', '::before').color, style('.mdc-time-divider').color,
                    style('.mdc-mute').color, volume.getPropertyValue('--track').replaceAll(' ', '')];
        }""")
        assert colors[:-1] == ['#409eff', 'rgba(64,158,255,0.40)', 'rgba(255,255,255,0.15)',
                               'rgba(255, 255, 255, 0.95)', 'rgba(255, 255, 255, 0.72)',
                               'rgba(255, 255, 255, 0.3)', 'rgba(255, 255, 255, 0.3)', 'rgb(255, 255, 255)']
        assert 'rgba(255,255,255,0.20)' in colors[-1]
        video.evaluate("v => { v.muted = false; v.volume = .35; }")
        fill = "parseFloat(getComputedStyle(document.querySelector('mdc-player')?.shadowRoot.querySelector('.mdc-video-volume')).getPropertyValue('--volume-progress'))"
        page.wait_for_function(fill + " === 35")
        video.evaluate("v => { v.muted = true; }")
        page.wait_for_function(fill + " === 0")
        url = video.evaluate("v => v.currentSrc")
        assert browser.new_context().request.get(url).status == 404
        assert page.request.get(url, headers={"Range": "bytes=0-15"}).status == 206
        if action == "disconnect":
            page.close()
        else:
            if action == "escape":
                page.keyboard.press("Escape")
            else:
                page.mouse.move(420, 200)
                page.locator("#player-dialog").get_by_role("button", name="Close", exact=True).click()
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
