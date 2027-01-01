"""Exercise the HTTP protocol with real FFmpeg fixtures, without a browser or sockets."""
import asyncio
import tempfile
from pathlib import Path

import httpx

from mdc_player import MediaServer
from subtitle_browser_smoke import build_fixture


async def check(folder):
    server = MediaServer(resolve_owner=lambda request: "test", allow_local=lambda path: path.parent == folder)
    transport = httpx.ASGITransport(app=server)
    async with httpx.AsyncClient(transport=transport, base_url="http://test/") as client:
        for name in ("private-demo.mp4", "demo.mkv", "demo.ts"):
            handle = await server.register(folder / name, owner="test")

            async def get(path):
                response = await client.get(handle.url + "/" + path)
                response.raise_for_status()
                return response

            try:
                early = await client.get(handle.url + "/stream?audio=-1&start=0")
                assert early.status_code == 410
                info = (await get("info")).json()
                assert info["codec"] == "h264" and info["remux"], info
                assert (await get("screenshot?time=1")).content.startswith(b"\x89PNG")
                stream = await get("stream?audio=-1&start=0")
                assert b"ftyp" in stream.content[:64]
                if name == "private-demo.mp4":
                    encoded = await get("stream?audio=-1&start=0&mode=cpu")
                    assert b"ftyp" in encoded.content[:64]
                if name == "demo.ts":
                    assert "position" in (await get("stream?audio=-1&start=2&locate=true")).json()
                if name == "demo.mkv":
                    assert [t["format"] for t in info["subtitles"]] == ["text", "pgs"]
                    text = (await get("subtitles/0")).json()
                    assert "Embedded cue" in text["text"]
                    manifest = (await get("subtitles/1")).json()["pgs"]
                    async with asyncio.timeout(15):
                        while True:
                            data = (await get(manifest + "?after=0")).json()
                            if data["status"] != "loading":
                                break
                            await asyncio.sleep(0.05)
                    assert data["status"] == "complete" and data["frames"]
                    assert (await get(manifest + "?image=0")).content.startswith(b"\x89PNG")
                print(name, "OK")
            finally:
                await server.revoke(handle)
            assert (await client.get(handle.url + "/file")).status_code == 404


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp).resolve()
        build_fixture(directory)
        asyncio.run(check(directory))
