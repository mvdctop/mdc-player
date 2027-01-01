"""Exercise real subtitles, playback shortcuts, and host callbacks in Chrome."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from secrets import token_urlsafe

from test_subtitles import sup_fixture


def serve():
    import uvicorn
    from starlette.applications import Starlette
    from starlette.middleware.sessions import SessionMiddleware
    from starlette.responses import FileResponse, HTMLResponse, JSONResponse, Response
    from starlette.routing import Mount, Route

    from mdc_player import MediaServer, PlaybackSubtitle, PlayerAwareGZipMiddleware

    root = Path.cwd()
    remote = f"http://127.0.0.1:{os.environ['MDC_TEST_PORT']}/fixture.mp4?token=test"
    sources = ["videos/demo.mkv", "videos/demo.mkv", "private-demo.mp4", "demo.ts", remote]
    tracks = (
        PlaybackSubtitle("bad.srt", "Broken", default=True),
        PlaybackSubtitle("demo.srt", "Sidecar"),
        PlaybackSubtitle("demo.vtt", "Styled"),
        PlaybackSubtitle("videos/demo.mkv", "Embedded", stream=0),
        PlaybackSubtitle("videos/demo.mkv", "PGS", stream=2, absolute_stream=True, format="pgs"),
    )
    allowed = root
    media = MediaServer(resolve_owner=lambda r: r.session.get("owner"),
                        allow_local=lambda p: p.is_relative_to(allowed), allow_remote=lambda url: url == remote)
    handles = {}

    async def index(request):
        request.session["owner"] = token_urlsafe()
        return HTMLResponse("""<!doctype html><style>dialog,mdc-player{width:100%;height:100%;max-width:none;
        max-height:none;margin:0;padding:0;border:0}</style>
        <button data-i=0>Open player</button><button data-i=2>Open MP4</button>
        <button data-i=3>Open transport stream</button><button data-i=4>Open HTTP</button>
        <button id=restrict>Restrict</button><p id=feedback></p><dialog></dialog>
        <script type=module>
        import './player/mdc-player.js';
        const dialog=document.querySelector('dialog'), feedback=document.querySelector('#feedback');
        const native=location.search.includes('native=true');
        let scale=125;
        async function close() {
            dialog.replaceChildren(); dialog.close();
            if(native) feedback.textContent='Window False';
            await fetch('./close',{method:'POST'});
        }
        async function open(i) {
            if(dialog.open) await close();
            const url=await (await fetch('./open?i='+i,{method:'POST'})).json();
            const p=document.createElement('mdc-player');
            p.setAttribute('language','en'); p.labels={close:'Dismiss'};
            p.title=['First episode','Second episode','Private title','Transport stream','HTTP'][i];
            p.provider='mdc'; p.src='./player/'+url;
            for(const attr of ['controls','closable','autoplay']) p.setAttribute(attr,'');
            p.toggleAttribute('native-window',native);
            p.toggleAttribute('native-pip',native && !location.search.includes('external=true'));
            p.addEventListener('mdcpip',e=>feedback.textContent='PiP '+e.detail);
            p.toggleAttribute('previous',i===1); p.toggleAttribute('next',i===0);
            p.setAttribute('subtitle-scale',scale);
            p.addEventListener('mdcprevious',()=>open(0));
            p.addEventListener('mdcnext',()=>open(1));
            p.addEventListener('mdcclose',close);
            p.addEventListener('mdcfullscreen',e=>feedback.textContent='Window '+(e.detail?'True':'False'));
            p.addEventListener('mdcsubtitlefontscale',e=>{scale=e.detail; feedback.textContent='Size '+scale});
            dialog.append(p);dialog.showModal();p.shadowRoot.querySelector('section').focus();
        }
        dialog.oncancel=e=>{e.preventDefault();close()};
        for(const b of document.querySelectorAll('[data-i]')) b.onclick=()=>open(Number(b.dataset.i));
        document.querySelector('#restrict').onclick=async()=>dialog.firstChild.revokeSubtitles(
            await (await fetch('./restrict',{method:'POST'})).json());
        </script>""")

    async def action(request):
        nonlocal allowed
        owner = request.session["owner"]
        command = request.path_params["command"]
        if command == "restrict":
            allowed = root / "videos"
            return JSONResponse(await media.refresh_permissions(handles[owner]))
        if command == "close":
            if owner in handles:
                await media.revoke(handles.pop(owner))
            return Response(status_code=204)
        allowed = root
        i = int(request.query_params["i"])
        handles[owner] = await media.register(sources[i], owner=owner, subtitles=tracks if i < 2 else (), discover=False)
        return JSONResponse(handles[owner].url)

    async def fixture(request):
        return FileResponse("private-demo.mp4")

    child = Starlette(routes=[Route("/", index), Route("/{command}", action, methods=["POST"]), Mount("/player", media)])
    child.add_middleware(SessionMiddleware, secret_key=token_urlsafe())
    child.add_middleware(PlayerAwareGZipMiddleware)
    server = Starlette(routes=[Mount("/gateway", child), Route("/fixture.mp4", fixture)])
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
        "ffmpeg", "-nostdin", "-v", "error", "-i", "demo.mkv", "-map", "0:v", "-c", "copy", "private-demo.mp4",
    ], cwd=directory, check=True)
    subprocess.run([
        "ffmpeg", "-nostdin", "-v", "error", "-i", "demo.mkv", "-map", "0:v", "-c", "copy", "demo.ts",
    ], cwd=directory, check=True)


def check_subtitle_capture(page, video, *, bitmap=False, empty=False, edge=False):
    from playwright.sync_api import expect

    page.evaluate("""() => {
        window.framesCopied = [];
        Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
            write: async ([item]) => {
                const image = await createImageBitmap(await item.getType('image/png'));
                const canvas = document.createElement('canvas');
                canvas.width = image.width;
                canvas.height = image.height;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(image, 0, 0);
                framesCopied.push(ctx.getImageData(0, 0, image.width, image.height));
                image.close();
            }
        }});
    }""")
    video.click(button="right")
    main = page.get_by_role("button", name="Copy video frame", exact=True)
    main.click()
    page.wait_for_function("framesCopied.length === 1")
    if edge:
        video.click(button="right", position={"x": video.bounding_box()["width"] - 10, "y": 130})
    else:
        video.click(button="right")
    arrow = page.locator(".mdc-frame-arrow")
    expect(arrow).to_be_visible()
    if edge:
        arrow.click()
    else:
        main.hover()
    child = page.locator(".mdc-frame-sub button")
    expect(child).to_be_in_viewport(ratio=1)
    if edge:
        assert child.bounding_box()["x"] < main.bounding_box()["x"]
    child.click()
    page.wait_for_function("framesCopied.length === 2")
    diff = page.evaluate("""() => {
        const [a,b] = framesCopied;
        if (a.width !== b.width || a.height !== b.height) throw Error('frame size changed');
        const changed = [];
        for (let i = 0; i < a.data.length; i += 4)
            if (a.data[i] !== b.data[i] || a.data[i+1] !== b.data[i+1] || a.data[i+2] !== b.data[i+2])
                changed.push(i / 4);
        return changed;
    }""")
    if empty:
        assert not diff
    elif bitmap:
        assert diff == [20 * 320 + 12, 20 * 320 + 13], diff[:10]
    else:
        assert len(diff) > 20, len(diff)


def check_caption_window(page, *, bitmap=False):
    if not page.evaluate("!!window.documentPictureInPicture"):
        return
    page.evaluate("""() => {
        const shadow = document.querySelector('mdc-player').shadowRoot;
        window.originalVideo = shadow.querySelector('video');
        window.originalTime = originalVideo.currentTime;
    }""")
    page.get_by_role("button", name="Picture-in-Picture").click()
    page.wait_for_function("""bitmap => {
        const doc = window.documentPictureInPicture.window?.document;
        const shadow = doc?.body.firstElementChild?.shadowRoot;
        if (!shadow || shadow.querySelector('video') !== originalVideo) return false;
        const layer = shadow.querySelector(bitmap ? '.mdc-video-pgs img' : '.mdc-video-text-subtitles');
        return layer?.getBoundingClientRect().width > 0 &&
            (bitmap ? layer.complete && layer.naturalWidth === 2 : layer.textContent.includes('Sidecar cue'));
    }""", arg=bitmap)
    assert page.locator("mdc-player video").count() == 0
    page.evaluate("window.documentPictureInPicture.window.close()")
    page.wait_for_function("""() =>
        document.querySelector('mdc-player').shadowRoot.querySelector('video') === originalVideo""")
    assert page.evaluate("originalVideo.paused && Math.abs(originalVideo.currentTime - originalTime) < .1")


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
    settings = player.get_by_role("button", name="Settings", exact=True)
    text = player.locator(".mdc-video-text-subtitles")
    expect(player.get_by_role("button", name="Previous episode")).to_have_count(0)
    expect(player.get_by_role("button", name="Next episode")).to_be_visible()

    page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > 0.8")
    video.click()
    expect(text).to_have_text("Sidecar cue")
    check_caption_window(page)
    check_subtitle_capture(page, video)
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
    check_subtitle_capture(page, video, empty=True)
    settings.click()
    delay.fill("0")
    expect(text).to_have_text("Sidecar cue")
    delay.press("m")
    assert not video.evaluate("v => v.muted")

    subtitle.select_option("2")
    expect(video.locator("track")).to_have_count(1)
    expect(size).to_be_hidden()
    page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('track')?.track.activeCues?.length > 0")
    check_subtitle_capture(page, video, edge=True)
    settings.click()
    page.get_by_role("button", name="Restrict", include_hidden=True).evaluate("el => el.click()")
    expect(subtitle).to_have_value("")
    expect(video.locator("track")).to_have_count(0)
    expect(subtitle.locator("option[value='1']")).to_have_count(0)
    video.click(button="right")
    expect(page.locator(".mdc-frame-arrow")).to_be_hidden()
    expect(page.locator(".mdc-frame-sub")).to_be_hidden()
    page.keyboard.press("Escape")
    settings.click()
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
    check_caption_window(page, bitmap=True)
    check_subtitle_capture(page, video, bitmap=True)
    image = pgs.evaluate("img => img.src")
    assert "/gateway/player/v1/media/" in image
    other = browser.new_context()
    assert other.request.get(image).status == 404
    other.close()
    assert page.request.get(image).status == 200
    assert page.request.get(image.split("?")[0] + "?image=-1").status == 404

    player.focus()
    page.keyboard.press("f")
    page.wait_for_function("document.querySelector('mdc-player').shadowRoot.fullscreenElement?.classList.contains('mdc-video-player')")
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


def check_stats(browser, url):
    from playwright.sync_api import expect

    from mdc_player import __version__

    for name in ("Open MP4", "Open transport stream"):
        page = browser.new_page()
        page.add_init_script("""Object.defineProperty(navigator, 'clipboard', {
            value: {
                writeText: async text => {window.copiedStats = text;},
                write: async ([item]) => {
                    const image = await createImageBitmap(await item.getType('image/png'));
                    window.frameSize = [image.width, image.height];
                    image.close();
                }
            }
        })""")
        page.set_default_timeout(8000)
        requests = []
        page.on("request", lambda r, requests=requests: requests.append(r.url) if r.url.endswith("/stats") else None)
        page.goto(url, wait_until="networkidle")
        page.get_by_role("button", name=name).click()
        page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > 0.4")
        assert not requests
        video = page.locator(".mdc-video-player video")
        video.click(button="right")
        buttons = page.locator(".mdc-stream-menu button")
        expect(buttons).to_have_count(3)
        expect(page.locator(".mdc-frame-arrow, .mdc-frame-sub")).to_have_count(0)
        buttons.nth(1).click()
        assert re.fullmatch(r"00:00:\d{2}\.\d{3}", page.evaluate("window.copiedStats"))
        video.click(button="right")
        buttons.first.click()
        page.wait_for_function("window.frameSize")
        assert page.evaluate("window.frameSize") == video.evaluate("v => [v.videoWidth, v.videoHeight]")
        video.click(button="right")
        item = buttons.last
        expect(item.locator('[data-icon="stats"] svg')).to_be_visible()
        expect(item.locator("kbd")).to_have_text("D")
        expect(item).to_have_attribute("aria-pressed", "false")
        item.click()
        panel = page.locator(".mdc-live-stats")
        expect(panel).to_be_visible()
        before = panel.bounding_box()
        panel.locator("header strong").hover()
        page.mouse.down()
        page.mouse.move(before["x"] + 650, before["y"] + 115, steps=5)
        page.mouse.up()
        moved = panel.bounding_box()
        assert moved["x"] > before["x"] + 200 and moved["y"] > before["y"]
        page.keyboard.press("d")
        page.keyboard.press("d")
        expect(panel).to_be_visible()
        again = panel.bounding_box()
        assert abs(again["x"] - moved["x"]) < 1, (again, moved)
        footer = panel.locator("footer")
        expect(footer).to_have_text(f"MDC Player v{__version__}")
        link = footer.get_by_role("link", name=f"MDC Player v{__version__}")
        expect(link).to_have_attribute("href", "https://github.com/mvdctop/MDCPlayer")
        expect(link).to_have_attribute("target", "_blank")
        expect(link).to_have_attribute("rel", "noopener noreferrer")
        expect(footer).to_have_css("text-align", "right")
        expect(link.locator("span")).to_have_text(f"v{__version__}")
        expect(panel.locator("header")).to_have_css("border-bottom-color", "rgba(255, 255, 255, 0.1)")
        expect(panel).to_contain_text("Mb/s")
        expect(panel).to_contain_text("MB/s")
        data = page.request.get(requests[-1]).json()
        assert set(data) == {"bytes"} and data["bytes"] > 0
        if name == "Open MP4":
            media = requests[-1].rsplit("/", 1)[0] + "/file"
            response = page.request.get(media, headers={"Range": "bytes=0-65535"}, max_redirects=0)
            assert response.status == 206 and len(response.body()) == 65536
            expect(panel).to_contain_text(re.compile(r"0\.\d*[1-9]\d* MB/s|[1-9]\d*\.\d+ MB/s"))
        copy_stats = panel.get_by_role("button", name="Copy stats")
        expect(copy_stats.locator("svg")).to_be_visible()
        copy_stats.click()
        expect(panel).to_contain_text("Copied")
        expect(panel.locator(".mdc-copy-stats svg")).to_be_visible()
        copied = page.evaluate("window.copiedStats")
        for value in (panel.inner_text(), copied):
            assert "Video bitrate" in value
            assert all(s not in value for s in ("private-demo", "Private title", "demo.ts", "://", "_mdc",
                                               requests[-1].split("/")[-2]))
        page.keyboard.press("d")
        expect(panel).to_be_hidden()
        page.set_viewport_size({"width": 420, "height": 360})
        page.keyboard.press("d")
        expect(panel).to_be_visible()
        page.wait_for_function("""() => {
            const box = document.querySelector('mdc-player')?.shadowRoot.querySelector('.mdc-live-stats').getBoundingClientRect();
            return box.left >= 0 && box.top >= 0 && box.right <= innerWidth && box.bottom <= innerHeight;
        }""")
        footer.scroll_into_view_if_needed()
        expect(footer).to_be_in_viewport(ratio=1)
        page.keyboard.press("d")
        expect(panel).to_be_hidden()
        count = len(requests)
        page.wait_for_timeout(650)
        assert len(requests) == count
        video.click(button="right")
        item.click()
        expect(panel).to_be_visible()
        player = page.locator(".mdc-video-player")
        player.click(button="right", position={"x": 400, "y": 100})
        expect(item).to_have_attribute("aria-pressed", "true")
        item.click()
        expect(panel).to_be_hidden()
        if name == "Open MP4":
            page.keyboard.press("Escape")
            expect(video).to_have_count(0)
            page.get_by_role("button", name="Open HTTP").click()
            page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > 0.4")
            page.keyboard.press("d")
            expect(panel).to_be_visible()
            assert "fixture.mp4" not in panel.inner_text()
        page.close()


def check_transport(browser, url):
    from playwright.sync_api import expect

    page = browser.new_page()
    page.goto(url, wait_until="networkidle")
    player = page.locator(".mdc-video-player")
    video = player.locator("video")
    page.get_by_role("button", name="Open transport stream").click()
    page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > 0.4")
    video.click()
    source = video.evaluate("v => v.currentSrc")
    assert "/gateway/player/v1/media/" in source
    media_url = source.split("?")[0].rsplit("/", 1)[0] + "/stream"
    located = page.request.get(media_url + "?audio=-1&start=3.25&locate=true").json()
    assert 0 <= located["position"] <= 3.25
    assert located.get("start", 3.25) <= 3.25
    # Force the reload path even when Chrome has buffered the entire short fixture.
    assert page.get_by_label("Position").evaluate("""slider => {
        const v = document.querySelector('mdc-player')?.shadowRoot.querySelector('video');
        const overlay = document.querySelector('mdc-player')?.shadowRoot.querySelector('.mdc-video-seek-loading');
        const expected = document.createElement('canvas');
        expected.width = v.videoWidth;
        expected.height = v.videoHeight;
        expected.getContext('2d').drawImage(v, 0, 0);
        Object.defineProperty(v, 'buffered', {value: {length: 0}, configurable: true});
        const jump = value => {
            slider.value = value;
            slider.dispatchEvent(new Event('change'));
        };
        jump(500);
        const frame = overlay.querySelector('canvas');
        jump(675);
        delete v.buffered;
        return !overlay.hidden && frame && frame === overlay.firstChild &&
            frame.toDataURL() === expected.toDataURL();
    }""")
    expect(player.get_by_label("Elapsed")).to_have_text(re.compile(r"0:06 / 0:(?:09|10)"))
    page.wait_for_function("""() => {
        const v = document.querySelector('mdc-player')?.shadowRoot.querySelector('video');
        return v.paused && !v.muted && v.readyState >= 2 &&
            document.querySelector('mdc-player')?.shadowRoot.querySelector('.mdc-video-seek-loading').hidden;
    }""")
    expect(player.locator(".mdc-video-seek-loading canvas")).to_have_count(0)
    page.close()


def check_native_callback(browser, url):
    from playwright.sync_api import expect

    page = browser.new_page()
    page.add_init_script("""(() => {
        Object.defineProperty(window, 'documentPictureInPicture', {value: {
            requestWindow: () => { window.documentPipRequested = true; }
        }});
        Object.defineProperty(document, 'pictureInPictureEnabled', {value: true});
        HTMLVideoElement.prototype.requestPictureInPicture = async () => {
            window.videoPipRequested = true;
        };
    })()""")
    page.goto(url + "?native=true&external=true", wait_until="networkidle")
    page.get_by_role("button", name="Open player").click()
    page.get_by_role("button", name="Picture-in-Picture").click()
    assert page.evaluate("window.videoPipRequested && !window.documentPipRequested")

    page.goto(url + "?native=true", wait_until="networkidle")
    page.get_by_role("button", name="Open player").click()
    player = page.locator(".mdc-video-player")
    video = player.locator("video")
    page.wait_for_function("document.querySelector('mdc-player')?.currentTime > 0.8")
    video.click()
    pip = player.get_by_role("button", name="Picture-in-Picture")
    pip.click()
    expect(page.locator("#feedback")).to_have_text("PiP true")
    expect(page.locator(".mdc-compact .mdc-video-text-subtitles")).to_have_text("Sidecar cue")
    assert video.evaluate("v => v.disablePictureInPicture")
    assert page.evaluate("!window.videoPipRequested && !window.documentPipRequested")
    pip.click()
    expect(page.locator("#feedback")).to_have_text("PiP false")
    expect(player.locator(".mdc-video-text-subtitles")).to_have_text("Sidecar cue")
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
        videos = Path(directory) / "videos"
        videos.mkdir()
        shutil.copyfile(Path(directory) / "demo.mkv", videos / "demo.mkv")
        env = dict(os.environ, MDC_TEST_PORT=str(port),
                   PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))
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
                    raise RuntimeError("Starlette fixture server exited before serving the page")
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(channel="chrome")
                    check_stats(browser, url)
                    check(browser, url)
                    check_native_callback(browser, url)
                    check_transport(browser, url)
                    browser.close()
            finally:
                server.terminate()
    print("Subtitle, fullscreen, navigation, and MPEG-TS smoke checks passed")


if __name__ == "__main__":
    serve() if "--serve" in sys.argv else main()
