import asyncio
import tempfile
import unittest
from pathlib import Path

import httpx
from starlette.applications import Starlette

from mdc_player import MediaServer


class MediaContract(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name).resolve() / "private.mp4"
        self.path.write_bytes(b"0123456789")
        self.allowed = True

        async def owner(request):
            return request.headers.get("x-test-session")

        self.server = MediaServer(resolve_owner=owner, capacity=1,
                                  allow_local=lambda path: self.allowed and path == self.path)
        app = Starlette()
        app.mount("/prefix/player", self.server)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                        base_url="http://test/prefix/player/",
                                        headers={"x-test-session": "a"})
        self.addAsyncCleanup(self.client.aclose)
        self.handle = await self.server.register(self.path, owner="a")
        self.addAsyncCleanup(self.server.revoke, self.handle)
        self.file = self.handle.url + "/file"

    async def test_direct(self):
        self.assertIn("customElements.define", (await self.client.get("mdc-player.js")).text)
        info = await self.client.get(self.handle.url + "/info")
        self.assertTrue(info.json()["direct"])
        self.assertIsNone(info.json()["duration"])
        self.assertNotIn(self.path.name, info.text)
        self.assertEqual((await self.client.get(self.file)).content, b"0123456789")
        head = await self.client.head(self.file)
        self.assertEqual(head.headers["content-length"], "10")
        self.assertEqual(head.content, b"")
        part = await self.client.get(self.file, headers={"Range": "bytes=2-4"})
        self.assertEqual((part.status_code, part.content), (206, b"234"))
        self.assertEqual(part.headers["content-range"], "bytes 2-4/10")
        invalid = await self.client.get(self.file, headers={"Range": "bytes=12-"})
        self.assertEqual(invalid.status_code, 416)

    async def test_access(self):
        for url in (self.file, self.handle.url + "/info"):
            for method in ("GET", "HEAD"):
                response = await self.client.request(method, url, headers={"x-test-session": "b"})
                self.assertEqual(response.status_code, 404)
        self.allowed = False
        self.assertEqual((await self.client.get(self.file)).status_code, 404)
        self.allowed = True
        self.assertEqual((await self.client.get(self.file)).status_code, 404)

    async def test_replaced(self):
        self.path.rename(self.path.with_suffix(".old"))
        self.path.write_bytes(b"replacement")
        self.assertEqual((await self.client.get(self.file)).status_code, 404)

    async def test_lifetime(self):
        with self.assertRaises(RuntimeError):
            await self.server.register(self.path, owner="a")
        await self.server.revoke(self.handle)
        self.assertEqual((await self.client.get(self.file)).status_code, 404)
        self.server.ttl = 0.01
        handle = await self.server.register(self.path, owner="a")
        await asyncio.sleep(0.05)
        self.assertEqual((await self.client.get(handle.url + "/info")).status_code, 404)

    async def test_all_routes_require_owner(self):
        for suffix in ("file", "info", "stream?audio=0", "stats", "availability", "seek?time=1",
                       "screenshot?time=1", "subtitles/0", "subtitles/0/images/unknown"):
            for method in ("GET", "HEAD"):
                with self.subTest(suffix=suffix, method=method):
                    response = await self.client.request(method, self.handle.url + "/" + suffix,
                                                         headers={"x-test-session": "other"})
                    self.assertEqual(response.status_code, 404)

    async def test_stream_requires_info(self):
        for query in ("audio=-1", "audio=-1&locate=true"):
            response = await self.client.get(self.handle.url + "/stream?" + query)
            self.assertEqual(response.status_code, 410, query)
        # An early request does not revoke the handle.
        self.assertEqual((await self.client.get(self.handle.url + "/info")).status_code, 200)

    async def test_invalid_queries(self):
        for suffix in ("file?stats", "stats?audio=1", "info?path=demo", "stream?audio=1&audio=2",
                       "seek?time=nan", "screenshot?time=-1"):
            response = await self.client.get(self.handle.url + "/" + suffix)
            self.assertEqual(response.status_code, 400, suffix)
        self.assertEqual((await self.client.head(self.handle.url + "/stream")).status_code, 405)

    async def test_preallocated_file(self):
        from unittest.mock import patch

        from mdc_player.mp4_prefix import MP4Prefix

        self.path.write_bytes(bytes(2 * 1024 * 1024))
        await self.server.revoke(self.handle)
        handle = await self.server.register(self.path, owner="a", discover=False)
        self.addAsyncCleanup(self.server.revoke, handle)
        with patch("mdc_player.availability.inspect_mp4", return_value=MP4Prefix(self.path.stat().st_size, 16384, [])):
            for method in ("GET", "HEAD"):
                response = await self.client.request(method, handle.url + "/file", headers={"range": "bytes=500000-"})
                self.assertEqual(response.status_code, 409)

    async def test_sidecar_and_pointer(self):
        from mdc_player import PlaybackSubtitle

        await self.server.revoke(self.handle)
        track = self.path.with_suffix(".srt")
        track.write_text("1\n00:00:00,000 --> 00:00:02,000\nDemo cue\n")
        pointer = self.path.with_suffix(".strm")
        pointer.write_text(self.path.name)
        allowed = {self.path, track, pointer}
        self.server.allow_local = allowed.__contains__
        handle = await self.server.register(pointer, owner="a", subtitles=[PlaybackSubtitle(track, "English")])
        self.addAsyncCleanup(self.server.revoke, handle)
        info = (await self.client.get(handle.url + "/info")).json()
        self.assertEqual(info["subtitles"][0]["label"], "English")
        url = handle.url + "/subtitles/0"
        self.assertIn("Demo cue", (await self.client.get(url)).json()["text"])
        allowed.remove(track)
        self.assertEqual(await self.server.refresh_permissions(handle), [0])
        info = (await self.client.get(handle.url + "/info")).json()
        self.assertEqual(info["subtitles"], [])
        self.assertEqual(info["subtitleOrder"], [])
        self.assertEqual((await self.client.get(url)).status_code, 404)
        self.assertEqual((await self.client.get(handle.url + "/file")).status_code, 200)
        allowed.remove(pointer)
        self.assertEqual((await self.client.get(handle.url + "/file")).status_code, 404)

    async def test_remote_is_opt_in_and_never_redirects(self):
        await self.server.revoke(self.handle)
        source = "https://example.org/movie.mp4?token=secret"
        with self.assertRaises(ValueError):
            await self.server.register(source, owner="a")
        self.server.allow_remote = lambda url: url == source
        handle = await self.server.register(source, owner="a")
        self.addAsyncCleanup(self.server.revoke, handle)
        response = await self.client.get(handle.url + "/file")
        self.assertEqual(response.status_code, 409)
        self.assertNotIn("location", response.headers)
        self.server.allow_remote = None
        self.assertEqual((await self.client.get(handle.url + "/stats")).status_code, 404)

    async def test_refresh_remote_permissions(self):
        await self.server.revoke(self.handle)

        async def policy(url):
            return self.allowed

        self.server.allow_remote = policy
        handle = await self.server.register("https://example.org/movie.mp4", owner="a")
        streams = self.server._entries[handle.id].routes.streams
        self.assertEqual(await self.server.refresh_permissions(handle), [])
        self.allowed = False
        self.assertIsNone(await self.server.refresh_permissions(handle))
        self.assertTrue(streams.cancel.is_set())
        self.allowed = True
        self.assertEqual((await self.client.get(handle.url + "/stats")).status_code, 404)

    async def test_missing_tools_and_standalone(self):
        missing = str(self.path.parent / "missing-tool.exe")
        server = MediaServer(resolve_owner=lambda _: "a", allow_local=lambda p: p == self.path,
                             ffmpeg=missing, ffprobe=missing)
        handle = await server.register(self.path, owner="a")
        self.addAsyncCleanup(server.revoke, handle)
        transport = httpx.ASGITransport(app=server)
        async with httpx.AsyncClient(transport=transport, base_url="http://test/") as client:
            info = (await client.get(handle.url + "/info")).json()
            self.assertTrue(info["direct"])
            self.assertTrue(info["missing"])
            self.assertEqual((await client.get(handle.url + "/file")).content, self.path.read_bytes())

    async def test_fastapi_mount(self):
        try:
            from fastapi import FastAPI
        except ImportError:
            self.skipTest("FastAPI host is optional")
        app = FastAPI()
        app.mount("/player", self.server)
        transport = httpx.ASGITransport(app=app, root_path="/gateway")
        async with httpx.AsyncClient(transport=transport, base_url="http://test/gateway/player/",
                                     headers={"x-test-session": "a"}) as client:
            response = await client.get(self.file, headers={"Range": "bytes=0-2"})
            self.assertEqual((response.status_code, response.content), (206, b"012"))

    async def test_revoke_during_owner_lookup(self):
        waiting = asyncio.Event()
        resume = asyncio.Event()

        async def owner(request):
            waiting.set()
            await resume.wait()
            return "a"

        self.server.resolve_owner = owner
        task = asyncio.create_task(self.client.get(self.file))
        await waiting.wait()
        await self.server.revoke(self.handle)
        resume.set()
        self.assertEqual((await task).status_code, 404)

    async def test_wrong_owner_cannot_revoke(self):
        await self.server.revoke_owned(self.handle.id, owner="b")
        self.assertEqual((await self.client.get(self.file)).status_code, 200)
        await self.server.revoke_owned(self.handle.id, owner="a")
        self.assertEqual((await self.client.get(self.file)).status_code, 404)
