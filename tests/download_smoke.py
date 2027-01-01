"""Exercise growing local files in Chrome, using real FFmpeg snapshots."""
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def serve(port):
    import uvicorn
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
    from starlette_demo import create_app

    app = create_app(["fixed.mp4", "pieces.mkv.!qB", "late.mp4.part", "test.mp4.crdownload",
                      "test.mkv.part", "regular.mkv"], quick=True)
    uvicorn.run(app, host="127.0.0.1", port=port, access_log=False)


def check(browser, url, folder, name, *, rename=True):
    full = folder / ("front.mp4" if ".mp4" in name else "source.mkv")
    data = full.read_bytes()
    movie = folder / name
    movie.write_bytes(data[:len(data)//3])
    page = browser.new_page()
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url, wait_until="networkidle")
    page.get_by_label("Media").select_option(label=name)
    page.get_by_role("button", name="Play").click()
    video = page.locator("video")
    notice = page.locator(".mdc-video-notices")
    status = page.locator(".mdc-download-info")
    try:
        page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > 0.15")
        if not rename:
            with movie.open("ab") as output:
                output.write(data[len(data)//3:len(data)//2])
        expect(status).to_be_visible()
        expect(notice).to_contain_text("Waiting for downloaded data", timeout=14000)
        first = video.evaluate("v => v.currentTime")
        print(name, "first boundary", first, status.text_content(), flush=True)
        assert 0 < first < 8
        page.keyboard.press("Space")
        with movie.open("ab") as output:
            output.write(data[movie.stat().st_size:2*len(data)//3])
        page.wait_for_timeout(1800)
        assert video.evaluate("v => v.paused")
        page.keyboard.press("Space")
        page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video').currentTime > 0.2 && !document.querySelector('mdc-player')?.shadowRoot.querySelector('video').paused")
        expect(notice).to_contain_text("Waiting for downloaded data", timeout=14000)
        print(name, "next boundary", status.text_content(), flush=True)
        end = status.text_content().rsplit(":", 1)[1]
        assert int(end) >= 6, end
        with movie.open("ab") as output:
            output.write(data[movie.stat().st_size:])
        if rename:
            movie.rename(movie.with_suffix(""))
            expect(status).to_be_hidden(timeout=8000)
        page.wait_for_function("!document.querySelector('mdc-player')?.shadowRoot.querySelector('video').paused")
        page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video').ended")
        print(name, "final", page.locator(".mdc-video-time").inner_text(), flush=True)
        expect(status).to_be_hidden()
        assert not errors, errors
    except Exception:
        print(page.locator("body").inner_text()[:650], errors)
        print(video.evaluate("v=>[v.currentSrc,v.currentTime,v.duration,v.error?.message,v.paused]"))
        raise
    finally:
        page.close()


def check_unmarked_mp4(browser, url, folder):
    """No API, suffix or growth. Only the bytes inside the file change."""
    full = folder / "complete.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24",
                    "-t", "12", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15",
                    "-g", "48", "-movflags", "+faststart", str(full)], check=True)
    data = full.read_bytes()
    assert len(data) > 1024 * 1024
    first, second, tail = (len(data) * n // 8 // 16384 * 16384 for n in (2, 5, 7))
    movie = folder / "fixed.mp4"
    movie.write_bytes(data[:first] + bytes(second - first) + data[second:tail] + bytes(len(data) - tail))
    page = browser.new_page()
    page.goto(url, wait_until="networkidle")
    page.get_by_label("Media").select_option(label=movie.name)
    page.get_by_role("button", name="Play").click()
    page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > .1", timeout=10000)
    page.locator("video").evaluate("v => v.pause()")
    info = page.locator(".mdc-download-info")
    expect(info).to_have_attribute("title", re.compile("Playable to ≈"))
    expect(info).not_to_contain_text("≈")
    expect(info).not_to_contain_text("…")
    seek = page.locator(".mdc-video-seek")
    value = "e => parseFloat(e.style.getPropertyValue('--available-end'))"
    initial = seek.evaluate(value)
    assert 5 < initial < 45, initial
    assert info.evaluate("e => e.previousElementSibling.classList.contains('mdc-video-time')")
    # The 75% cut exposes a second span before the first manual seek.
    page.wait_for_function("""() => (document.querySelector('mdc-player')?.shadowRoot.querySelector('.mdc-video-seek').style
        .getPropertyValue('--range-track').match(/--mdc-buffered/g) || []).length === 2""", timeout=12000)
    assert seek.evaluate("e => CSS.supports('background', e.style.getPropertyValue('--range-track'))")
    # A paused video supplies no timeupdate to undo an unverified range input.
    before = seek.input_value()
    progress = "e => parseFloat(e.style.getPropertyValue('--seek-progress'))"
    seek.fill("430")
    assert seek.input_value() == before
    assert seek.evaluate(progress) == int(before) / 10
    expect(page.locator(".mdc-video-notices")).to_contain_text("Not downloaded yet")
    assert page.locator("video").evaluate("v => v.currentTime < 3")
    assert seek.input_value() == before
    assert seek.evaluate(progress) == int(before) / 10
    seek.fill("735")
    # Remuxing starts near the target; the video element's clock starts at the
    # fragment origin, while the player seekbar represents absolute media time.
    page.wait_for_function("""() => {
        const video = document.querySelector('mdc-player')?.shadowRoot.querySelector('video');
        const seek = document.querySelector('mdc-player')?.shadowRoot.querySelector('.mdc-video-seek');
        return video.readyState >= 2 && video.paused &&
            Math.abs(parseFloat(seek.style.getPropertyValue('--seek-progress')) - 73.5) <= .2;
    }""")
    assert abs(int(seek.input_value()) - 735) <= 2
    assert seek.evaluate(value) > 75
    # The 43% gap stays in the availability layer, but the opaque played layer
    # must cover it continuously from 0% after a successful seek to 73.5%.
    assert seek.evaluate("""e => {
        const probe = document.createElement('span');
        probe.style.backgroundImage = 'var(--track)';
        e.parentElement.append(probe);
        for (const name of ['--track', '--range-track', '--seek-progress'])
            probe.style.setProperty(name, getComputedStyle(e).getPropertyValue(name));
        const background = getComputedStyle(probe).backgroundImage;
        const played = e.style.getPropertyValue('--seek-progress');
        probe.style.backgroundImage = `linear-gradient(to right, #409eff 0% ${played}, transparent ${played})`;
        const overlay = getComputedStyle(probe).backgroundImage;
        probe.remove();
        return background.startsWith(overlay + ', linear-gradient(');
    }""")
    with movie.open("r+b", buffering=0) as stream:
        stream.seek(tail)
        stream.write(data[tail:])
    page.wait_for_function("""() => parseFloat(document.querySelector('mdc-player')?.shadowRoot.querySelector('.mdc-video-seek')
        .style.getPropertyValue('--available-end')) > 97""", timeout=9000)
    seek.fill("50")
    page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video').currentTime < 1")
    assert seek.evaluate(value) == initial
    with movie.open("r+b", buffering=0) as stream:
        stream.seek(first)
        stream.write(data[first:second - 16384])
        page.wait_for_function("""() => parseFloat(document.querySelector('mdc-player')?.shadowRoot.querySelector('.mdc-video-seek')
            .style.getPropertyValue('--available-end')) > 45""", timeout=9000)
        advanced = seek.evaluate(value)
        assert initial < advanced < 85
        stream.write(data[second - 16384:])
    expect(info).to_be_hidden(timeout=9000)
    assert movie.stat().st_size == len(data)
    assert page.locator("video").evaluate("v => v.paused")
    print("Unmarked MP4: estimated playable percentages", initial, advanced, "then complete", flush=True)
    page.close()


def check_preallocated(browser, url, folder):
    data = (folder / "source.mkv").read_bytes()
    path = folder / "pieces.mkv.!qB"
    path.write_bytes(data)
    page = browser.new_page()
    page.set_default_timeout(12000)
    page.goto(url, wait_until="networkidle")
    page.get_by_label("Media").select_option(label=path.name)
    page.get_by_role("button", name="Play").click()
    notice = page.locator(".mdc-video-notices")
    expect(notice).to_contain_text("Waiting for downloaded data")
    assert not page.locator("video").evaluate("v => v.currentSrc")
    path.rename(path.with_suffix(""))
    page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > .2")
    expect(page.locator(".mdc-download-info")).to_be_hidden()
    print("Preallocated MKV waits for completion before playback", flush=True)
    page.close()


def check_late_index(browser, url, folder):
    pending = folder / "late.mp4.part"
    data = (folder / "tail.mp4").read_bytes()
    pending.write_bytes(data[:len(data)//2])
    page = browser.new_page()
    page.goto(url, wait_until="networkidle")
    page.get_by_label("Media").select_option(label=pending.name)
    page.get_by_role("button", name="Play").click()
    expect(page.locator(".mdc-video-notices")).to_contain_text("Waiting for downloaded data")
    with pending.open("ab") as output:
        output.write(data[len(data)//2:])
    pending.rename(pending.with_suffix(""))
    page.wait_for_function("document.querySelector('mdc-player')?.shadowRoot.querySelector('video')?.currentTime > .3", timeout=10000)
    print("Late MP4 index recovery passed", flush=True)
    page.close()


def main():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24",
                        "-t", "12", "-c:v", "libx264", "-g", "48", "source.mkv"], cwd=directory, check=True)
        for target, options in (("tail.mp4", []), ("front.mp4", ["-movflags", "+faststart"])):
            subprocess.run(["ffmpeg", "-v", "error", "-i", "source.mkv", "-c", "copy", *options, target],
                           cwd=directory, check=True)
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))
        with subprocess.Popen([sys.executable, str(Path(__file__).resolve()), str(port)], cwd=directory,
                              env=env) as server:
            try:
                for _ in range(100):
                    with socket.socket() as client:
                        client.settimeout(.1)
                        if not client.connect_ex(("127.0.0.1", port)):
                            break
                    time.sleep(.1)
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel="chrome")
                    url = f"http://127.0.0.1:{port}"
                    check_unmarked_mp4(browser, url, folder)
                    check_preallocated(browser, url, folder)
                    check_late_index(browser, url, folder)
                    check(browser, url, folder, "test.mp4.crdownload")
                    check(browser, url, folder, "test.mkv.part")
                    check(browser, url, folder, "regular.mkv", rename=False)
                    browser.close()
            finally:
                server.terminate()


if __name__ == "__main__":
    serve(int(sys.argv[1])) if len(sys.argv) > 1 else main()
