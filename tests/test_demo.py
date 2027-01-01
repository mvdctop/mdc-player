import tempfile
import unittest
from pathlib import Path

import httpx

from examples.starlette_demo import create_app


class Demo(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "a & b.mp4"
        self.path.write_bytes(b"x" * 2048)
        transport = httpx.ASGITransport(app=create_app([self.path], quick=True))
        self.client = httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1/")
        self.addAsyncCleanup(self.client.aclose)
        page = await self.client.get("/")
        self.assertIn("a &amp; b.mp4", page.text)
        self.assertNotIn("WebSocket", page.text)

    async def test_playlist(self):
        self.assertEqual((await self.client.post("/demo/open?index=0")).status_code, 403)
        self.client.headers["x-mdc-demo"] = "1"
        for query in ("index=-1", "index=1", "path=file.mp4"):
            self.assertEqual((await self.client.post("/demo/open?" + query)).status_code, 400)
        handle = (await self.client.post("/demo/open?index=0")).json()
        url = "/player/" + handle["url"] + "/file"
        response = await self.client.get(url)
        self.assertEqual(response.content, self.path.read_bytes())
        self.assertNotIn("content-encoding", response.headers)
        await self.client.post("/demo/close?id=" + handle["id"])
        self.assertEqual((await self.client.get(url)).status_code, 404)

    async def test_cookie_isolation(self):
        self.client.headers["x-mdc-demo"] = "1"
        handle = (await self.client.post("/demo/open?index=0")).json()
        self.client.cookies.clear()
        await self.client.get("/")
        self.assertEqual((await self.client.get("/player/" + handle["url"] + "/file")).status_code, 404)
