import asyncio
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from starlette.responses import Response

from mdc_player.probe import copy_command
from mdc_player.streams import CopyResponse, PlayerAwareGZipMiddleware, PlayerStreams


def request(**params):
    connected = asyncio.Event()

    async def receive():
        await connected.wait()
        return {"type": "http.disconnect"}

    return Mock(query_params={"audio": "1", **params}, is_disconnected=AsyncMock(return_value=False),
                receive=receive, disconnect=connected.set)


class StreamTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.player = PlayerStreams(Path("test.mkv"), "ffmpeg", "ffprobe")
        self.player.info = dict(remux=True, duration=20, video=0, codec="h264",
                                audio=[dict(index=1, transcode=False), dict(index=2, transcode=True)])

    async def asyncTearDown(self):
        self.player.stop()
        await asyncio.wait_for(self.player.wait(), 4)
        self.assertIsNone(self.player.active)
        self.assertFalse(self.player.jobs)

    async def start_response(self, response):
        headers = asyncio.Event()
        disconnect = asyncio.Event()

        async def send(message):
            if message["type"] == "http.response.start":
                headers.set()

        async def receive():
            await disconnect.wait()
            return {"type": "http.disconnect"}

        scope = {"type": "http", "path": "/_mdc/media/test", "headers": [(b"accept-encoding", b"gzip")]}
        running = asyncio.create_task(PlayerAwareGZipMiddleware(response)(scope, receive, send))
        await asyncio.wait_for(headers.wait(), 3)
        return running, disconnect

    async def test_close_before_response_starts(self):
        response = self.player.active = CopyResponse([sys.executable, "-c", "import time; time.sleep(30)"], self.player)
        self.player.stop()
        await asyncio.wait_for(self.player.wait(), 3)
        self.assertIsNotNone(response.process.returncode)
        self.assertTrue(response.process.stdout.closed)

    async def test_disconnect_before_first_fragment(self):
        response = CopyResponse([sys.executable, "-c", "import time; time.sleep(30)"], self.player)
        self.player.active = response
        running, disconnect = await self.start_response(response)
        self.assertIsNone(response.process.poll())
        disconnect.set()
        await asyncio.wait_for(running, 3)
        self.assertIsNotNone(response.process.returncode)
        self.assertTrue(response.process.stdout.closed)
        self.assertFalse(response.reader.is_alive())

    async def test_late_request_and_replacement(self):
        ready = threading.Event()
        release = threading.Event()

        def command(path, info, audio, start, **kwargs):
            if start == 1:
                ready.set()
                release.wait(5)
            return [sys.executable, "-c", "import time; time.sleep(30)"]

        with patch("mdc_player.streams.copy_command", command):
            stale = asyncio.create_task(self.player.open(request(start="1")))
            self.assertTrue(await asyncio.to_thread(ready.wait, 3))
            current = await self.player.open(request(start="2"))
            running, _ = await self.start_response(current)
            release.set()
            self.assertEqual((await stale).status_code, 410)
            self.assertIs(self.player.active, current)
            next_response = await asyncio.wait_for(self.player.open(request(start="3")), 3)
            await running
            self.assertIsNotNone(current.process.returncode)
            running, _ = await self.start_response(next_response)
            self.player.stop()
            await asyncio.wait_for(running, 3)
            self.assertIsNotNone(next_response.process.returncode)

    async def test_close_during_location(self):
        ready = threading.Event()

        def locate(path, info, start, cancel, **kwargs):
            ready.set()
            cancel.wait(5)
            return start

        with patch("mdc_player.streams.copy_command"), patch("mdc_player.streams.playback_keyframe", locate):
            job = asyncio.create_task(self.player.open(request(locate="true", start="2")))
            self.assertTrue(await asyncio.to_thread(ready.wait, 3))
            self.player.stop()
            self.assertEqual((await asyncio.wait_for(job, 2)).status_code, 410)

    async def test_new_location_cancels_previous_and_disconnect_stops_worker(self):
        first_started = threading.Event()
        second_started = threading.Event()

        def locate(path, info, start, cancel, **kwargs):
            if start != 3:
                (first_started if start == 1 else second_started).set()
                if not cancel.wait(5):
                    raise AssertionError("Location was not cancelled")
            return start

        with patch("mdc_player.streams.copy_command"), patch("mdc_player.streams.playback_keyframe", locate):
            old = asyncio.create_task(self.player.open(request(locate="true", start="1")))
            self.assertTrue(await asyncio.to_thread(first_started.wait, 3))
            next_request = request(locate="true", start="2")
            next_location = asyncio.create_task(self.player.open(next_request))
            self.assertTrue(await asyncio.to_thread(second_started.wait, 3))
            self.assertEqual((await asyncio.wait_for(old, 1)).status_code, 410)
            next_request.disconnect()
            self.assertEqual((await asyncio.wait_for(next_location, 1)).status_code, 410)
            latest = await self.player.open(request(locate="true", start="3"))
            self.assertEqual(latest.body, b'{"position":3.0}')

    async def test_disconnect_while_backpressured(self):
        command = [sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'x' * 32_000_000)"]
        response = self.player.active = CopyResponse(command, self.player)
        first_chunk = asyncio.Event()
        disconnect = asyncio.Event()

        async def send(message):
            if message["type"] == "http.response.body":
                first_chunk.set()
                await asyncio.Future()

        async def receive():
            await disconnect.wait()
            return {"type": "http.disconnect"}

        task = asyncio.create_task(response({"type": "http"}, receive, send))
        await asyncio.wait_for(first_chunk.wait(), 3)
        disconnect.set()
        await asyncio.wait_for(task, 3)
        self.assertIsNotNone(response.process.returncode)
        self.assertTrue(response.process.stdout.closed)
        self.assertFalse(response.reader.is_alive())

    async def test_gzip_exception_under_root_path(self):
        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def encoded(path):
            messages = []

            async def send(message):
                messages.append(message)

            scope = {"type": "http", "path": path, "root_path": "/gateway",
                     "headers": [(b"accept-encoding", b"gzip")]}
            await PlayerAwareGZipMiddleware(Response("x" * 1024))(scope, receive, send)
            return dict(messages[0]["headers"]).get(b"content-encoding")

        self.assertIsNone(await encoded("/gateway/_mdc/media/video"))
        self.assertEqual(await encoded("/gateway/assets/page"), b"gzip")

    async def test_invalid_requests(self):
        for params in (dict(audio="9"), dict(start="-1"), dict(start="20"),
                       dict(start="nan"), dict(start="inf")):
            self.assertEqual((await self.player.open(request(**params))).status_code, 400)

    @patch("mdc_player.probe.playback_tool", return_value="ffmpeg")
    def test_video_copy_and_audio_policy(self, tool):
        info = self.player.info
        command = copy_command(Path("demo.ts"), info, 1, 0)
        self.assertIn("aac_adtstoasc", command)
        self.assertNotIn("-c:a", command)
        command = copy_command(Path("demo.mkv"), info, 2, 5)
        self.assertEqual(command[command.index("-c") + 1], "copy")
        self.assertEqual(command[command.index("-c:a") + 1], "aac")
        self.assertIn("0:2", command)
