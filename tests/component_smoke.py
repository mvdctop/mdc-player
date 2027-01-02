"""Run against the installed wheel in Chromium, with no ASGI server."""
import subprocess
import tempfile
from importlib.resources import files
from pathlib import Path

from playwright.sync_api import sync_playwright


def main():
    module = files("mdc_player").joinpath("frontend/mdc-player.js").read_text("utf8")
    with tempfile.TemporaryDirectory() as folder:
        clip = Path(folder) / "sample.webm"
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "lavfi", "-i",
                        "testsrc2=size=320x180:rate=15", "-t", "4", "-c:v", "libvpx", str(clip)], check=True)
        video = clip.read_bytes()
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_default_timeout(8000)
        errors, requests = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("websocket", lambda socket: errors.append(socket.url))

        def respond(route):
            path = route.request.url.removeprefix("https://test.invalid")
            requests.append(path)
            if path == "/":
                route.fulfill(content_type="text/html", body="""
                    <script type="module" src="/mdc-player.js"></script>
                    <mdc-player id="a" title="Demo" muted controls src="/a.webm"></mdc-player>
                    <mdc-player id="b" previous next controls src="/b.webm"></mdc-player>
                """)
            elif path == "/mdc-player.js":
                route.fulfill(content_type="text/javascript", body=module)
            elif path == "/invalid/info":
                route.fulfill(status=404)
            elif path.startswith("/fallback/"):
                if path.endswith("/info"):
                    route.fulfill(json={"direct": True, "localWatch": True, "codec": "vp8",
                                        "remux": True, "subtitles": []})
                elif path.endswith("/file"):
                    route.fulfill(content_type="video/webm", body=b"invalid")
                elif "/stream?" in path:
                    route.fulfill(content_type="video/webm", body=video)
                else:
                    route.fulfill(json={"complete": True, "active": False})
            elif path == "/tracks/info":
                route.fulfill(json={"direct": True, "localWatch": True, "subtitleOrder": [0, 1],
                                    "subtitles": [{"id": 0, "label": "Removed"}, {"id": 1, "label": "Kept"}]})
            elif path == "/tracks/file":
                route.fulfill(content_type="video/webm", body=video)
            elif path == "/tracks/subtitles/1":
                route.fulfill(json={"text": "WEBVTT\n\n"})
            elif path in ("/a.webm", "/b.webm", "/gateway/v1/media/one/file"):
                route.fulfill(content_type="video/webm", body=video)
            elif path == "/gateway/v1/media/one/info":
                route.fulfill(json={"direct": True, "localWatch": True, "subtitles": []})
            elif path == "/gateway/v1/media/one/availability":
                route.fulfill(json={"complete": True, "active": False})
            else:
                route.abort()

        page.route("**/*", respond)
        page.goto("https://test.invalid/")
        page.wait_for_function("a.duration > 3 && b.duration > 3")
        assert page.evaluate("""() => {
            const row = b.shadowRoot.querySelector('.mdc-video-buttons');
            const play = row.querySelector('.mdc-pip-play');
            if (play.previousElementSibling.dataset.icon !== 'skip_previous' ||
                play.nextElementSibling.dataset.icon !== 'skip_next') return false;
            const root = a.shadowRoot.querySelector('section');
            if (root.getAttribute('title') !== '' || root.querySelector('#player-title').textContent !== 'Demo') return false;
            const video = root.querySelector('video');
            const bars = [...root.querySelectorAll('.mdc-video-titlebar,.mdc-video-controls')];
            const panels = [...root.querySelectorAll('.mdc-playback-menu,.mdc-live-stats,.mdc-video-player > .mdc-stream-menu')];
            const blur = (node, pseudo) => getComputedStyle(node, pseudo).backdropFilter;
            if (bars.length !== 2 || panels.length !== 3) return false;
            const popup = root.querySelector('.mdc-video-rate-popup');
            root.querySelector('.mdc-video-rate-button').click();
            if (blur(popup) !== 'none' || popup.querySelectorAll('.mdc-rate-ticks span').length !== 11 ||
                popup.querySelector('.active').dataset.speed !== '1') return false;
            root.querySelector('.mdc-video-rate-button').click();
            for (const native of [false, true]) {
                root.classList.toggle('mdc-native-player', native);
                root.classList.add('mdc-controls-visible');
                if (bars.some(b => !getComputedStyle(b, '::before').backgroundImage.startsWith('linear-gradient'))) return false;
                for (const panel of panels) {
                    panel.hidden = false;
                    if (blur(panel) !== 'blur(8px)' || bars.some(b => blur(b, '::before') !== 'none')) return false;
                    a.toggleAttribute('no-blur', true);
                    if (blur(panel) !== 'none' || bars.some(b => blur(b, '::before') !== 'none')) return false;
                    a.removeAttribute('no-blur');
                    panel.hidden = true;
                    if (blur(panel) !== 'none') return false;
                }
                root.classList.remove('mdc-controls-visible');
                if (bars.some(b => blur(b, '::before') !== 'none')) return false;
            }
            // Simulate a renderer that skips the backdrop-filter feature query.
            const sheet = a.shadowRoot.querySelector('style').sheet;
            const index = [...sheet.cssRules].findIndex(rule =>
                rule instanceof CSSSupportsRule && rule.conditionText.includes('backdrop-filter'));
            if (index < 0) return false;
            const rule = sheet.cssRules[index].cssText;
            sheet.deleteRule(index);
            root.classList.add('mdc-controls-visible');
            for (const panel of panels) {
                panel.hidden = false;
                if (blur(panel) !== 'none' || getComputedStyle(panel).backgroundColor !== 'rgba(14, 20, 29, 0.95)')
                    return false;
                panel.hidden = true;
            }
            sheet.insertRule(rule, index);
            root.classList.remove('mdc-native-player');
            return a.shadowRoot.querySelector('video') === video;
        }""")
        page.evaluate("a.play()")
        page.wait_for_function("a.currentTime > 0.1")
        assert page.evaluate("""() => {
            const video = a.shadowRoot.querySelector('video');
            const before = a.currentTime;
            a.setAttribute('language', 'zh-CN');
            return a.shadowRoot.querySelector('video') === video && !a.paused && a.currentTime >= before &&
                a.shadowRoot.querySelector('.mdc-pip-play').title === '暂停' &&
                a.shadowRoot.querySelector('.mdc-playback-menu').getAttribute('aria-label') === '设置';
        }""")
        assert page.evaluate("""() => {
            const video = a.shadowRoot.querySelector('video');
            a.removeAttribute('muted');
            if (a.muted || video.muted) return false;
            a.setAttribute('muted', '');
            if (!a.muted || !video.muted) return false;
            a.muted = false;
            if (a.hasAttribute('muted') || video.muted) return false;
            a.shadowRoot.querySelector('[data-icon=volume_up]').click();
            if (!a.hasAttribute('muted') || !a.muted || !video.muted) return false;
            a.removeAttribute('language');
            if (a.shadowRoot.querySelector('video') !== video || !video.muted) return false;
            a.pause(); a.volume = 0.4; a.playbackRate = 1.5;
            const button = a.shadowRoot.querySelector('[data-icon=settings]');
            for (const [language, expected] of [
                ['zh-Hant', '設定'], ['ja-JP', '設定'], ['ko', '설정'],
                ['es-MX', 'Configuración'], ['en', 'Settings'], ['unknown', 'Settings']
            ]) {
                a.setAttribute('language', language);
                if (button.title !== expected || button.getAttribute('aria-label') !== expected ||
                    a.shadowRoot.querySelector('video') !== video || !a.paused ||
                    a.volume !== 0.4 || a.playbackRate !== 1.5 || !a.muted) return false;
            }
            return a.paused && b.paused && b.volume === 1 && b.playbackRate === 1 &&
                a.shadowRoot.querySelectorAll('.mdc-video-controls').length === 1;
        }""")
        page.evaluate("""() => {
            const player = document.querySelector('#a');
            player.remove(); player.src = '/b.webm'; document.body.append(player);
        }""")
        page.wait_for_function("a.duration > 3")
        assert not any("/v1/" in path for path in requests)
        page.evaluate("""() => {
            const player = document.createElement('mdc-player');
            player.id = 'enhanced'; player.provider = 'mdc'; player.src = '/gateway/v1/media/one';
            document.body.append(player);
            player.setAttribute('language', 'es');
            player.setAttribute('muted', '');
        }""")
        page.wait_for_function("enhanced.duration > 3")
        assert page.evaluate("""enhanced.muted && enhanced.shadowRoot.querySelector('video').muted &&
            enhanced.shadowRoot.querySelector('[data-icon=settings]').title === 'Configuración'""")
        assert requests.count("/gateway/v1/media/one/info") == 1
        assert requests.index("/gateway/v1/media/one/info") < requests.index("/gateway/v1/media/one/file")
        for autoplay in (False, True):
            page.evaluate("""autoplay => {
                const player = document.createElement('mdc-player');
                player.provider = 'mdc';
                player.src = '/fallback/' + autoplay;
                player.muted = true;
                player.toggleAttribute('autoplay', autoplay);
                if (autoplay) player.addEventListener('error', () => setTimeout(() => player.pause(), 0));
                window.fallback = player;
                document.body.append(player);
            }""", autoplay)
            page.wait_for_function("fallback.shadowRoot.querySelector('video').readyState >= 2")
            assert page.evaluate("fallback.paused && fallback.currentTime === 0")
            page.evaluate("fallback.play()")
            page.wait_for_function("fallback.currentTime > 0.1")
            page.evaluate("fallback.remove()")
        page.evaluate("""() => {
            enhanced.toggleAttribute('closable', true);
            enhanced.addEventListener('mdcclose', () => window.closedByButton = true);
            enhanced.src = '/invalid';
        }""")
        page.locator('#enhanced [role=alert]').wait_for()
        page.evaluate("enhanced.setAttribute('language', 'ja')")
        assert page.locator('#enhanced [role=alert]').inner_text().startswith("再生に失敗")
        assert requests.count("/invalid/info") == 1
        page.locator('#enhanced .mdc-demo-close').click()
        assert page.evaluate("window.closedByButton")
        page.evaluate("enhanced.src = '/tracks'; enhanced.revokeSubtitles([0])")
        page.wait_for_function("enhanced.duration > 3")
        assert "/tracks/subtitles/1" in requests and "/tracks/subtitles/0" not in requests
        assert not page.locator('#enhanced option', has_text="Removed").count()
        assert page.evaluate("""() => {
            const root = enhanced.shadowRoot;
            const video = root.querySelector('video');
            const track = root.querySelector('option[value="1"]').parentElement;
            const selected = track.value;
            enhanced.setAttribute('language', 'zh-Hans');
            return root.querySelector('video') === video && track.isConnected && track.value === selected &&
                track.options[0].text === '关闭' && track.options[1].text === 'Kept' &&
                root.querySelector('.mdc-demo-close').title === '关闭';
        }""")
        assert requests.count("/tracks/info") == 1
        page.evaluate("enhanced.addEventListener('mdcclose', () => window.escapeCount = (window.escapeCount || 0) + 1)")
        page.locator('#enhanced section.mdc-video-player').press('Escape')
        assert page.evaluate("window.escapeCount === 1")
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
