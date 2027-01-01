import asyncio
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch

from starlette.responses import Response

from mdc_player import set_remux_limit
from mdc_player.probe import _input, copy_command
from mdc_player.streams import (
    CopyResponse,
    MediaFileResponse,
    PlayerAwareGZipMiddleware,
    PlayerStreams,
)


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
        self.player.info = {"remux": True, "duration": 20, "video": 0, "codec": "h264",
                            "audio": [{"index": 1, "transcode": False}, {"index": 2, "transcode": True}]}

    async def asyncTearDown(self):
        self.player.stop()
        await asyncio.wait_for(self.player.wait(), 4)
        self.assertIsNone(self.player.active)
        self.assertFalse(self.player.jobs)

    async def test_growth_cancels_direct_without_cancelling_remux(self):
        started = asyncio.Event()

        async def send(message):
            started.set()
            await asyncio.Event().wait()

        response = MediaFileResponse(Path(__file__), self.player)
        scope = {"type": "http", "method": "GET", "headers": []}
        task = asyncio.create_task(response(scope, asyncio.Event().wait, send))
        await asyncio.wait_for(started.wait(), 2)
        self.player.stop_direct()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertFalse(self.player.cancel.is_set())
        self.assertFalse(self.player.transfers)

    async def test_direct_reads_from_verified_file_with_range(self):
        from mdc_player.tools import identity

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder).resolve() / "video.mp4"
            path.write_bytes(b"0123456789")
            info = path.stat()
            self.player.identities[path] = identity(info), info.st_size
            events = []

            async def send(event):
                events.append(event)

            async def run(method, headers):
                scope = {"type": "http", "method": method, "headers": headers,
                         "extensions": {"http.response.pathsend": {}}}
                await MediaFileResponse(path, self.player)(scope, asyncio.Event().wait, send)

            await run("GET", [(b"range", b"bytes=2-4")])
            self.assertEqual(events[0]["status"], 206)
            self.assertEqual(events[1]["body"], b"234")
            events.clear()
            await run("GET", [(b"range", b"bytes=0-1,7-9")])
            body = b"".join(event["body"] for event in events[1:])
            self.assertEqual(int(dict(events[0]["headers"])[b"content-length"]), len(body))
            self.assertIn(b"\r\n\r\n01\r\n", body)
            self.assertIn(b"\r\n\r\n789\r\n", body)
            events.clear()
            await run("GET", [(b"range", b"bytes=99-")])
            self.assertEqual(events[0]["status"], 416)
            events.clear()
            await run("HEAD", [])
            self.assertEqual(dict(events[0]["headers"])[b"content-length"], b"10")
            self.assertEqual(events[1]["body"], b"")
            other = path.with_name("new.mp4")
            other.write_bytes(b"abcdefghij")
            other.replace(path)
            events.clear()
            await run("GET", [])
            self.assertEqual(events[0]["status"], 404)

    async def test_screenshot_capacity_survives_abandoned_request(self):
        second = PlayerStreams(Path("second.mkv"), "ffmpeg", "ffprobe")
        third = PlayerStreams(Path("third.mkv"), "ffmpeg", "ffprobe")
        release = threading.Event()
        started = threading.Semaphore(0)

        def capture(*_):
            started.release()
            release.wait(3)
            return b"png"

        with patch("mdc_player.streams.capture_png", side_effect=capture):
            tasks = [asyncio.create_task(player.screenshot("0")) for player in (self.player, second)]
            try:
                for _ in tasks:
                    self.assertTrue(await asyncio.to_thread(started.acquire, True, 2))
                tasks[0].cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await tasks[0]
                self.assertEqual((await self.player.screenshot("0")).status_code, 429)
                self.assertEqual((await third.screenshot("0")).status_code, 429)
            finally:
                release.set()
                await asyncio.gather(*tasks, return_exceptions=True)
                await self.player.wait()
                await second.wait()
            self.assertEqual((await third.screenshot("0")).status_code, 200)

    async def test_stop_cancels_direct_transfer(self):
        started = asyncio.Event()

        async def send(message):
            started.set()
            await asyncio.Event().wait()

        response = MediaFileResponse(Path(__file__), self.player)
        task = asyncio.create_task(response({"type": "http", "method": "GET", "headers": []}, asyncio.Event().wait, send))
        await asyncio.wait_for(started.wait(), 2)
        self.player.stop()
        with self.assertRaises(asyncio.CancelledError):
            await asyncio.wait_for(task, 2)
        self.assertFalse(self.player.transfers)

    async def test_process_limit_and_release(self):
        self.addCleanup(set_remux_limit, None)
        set_remux_limit(1)
        command = [sys.executable, "-c", "import time; time.sleep(30)"]
        with patch("mdc_player.streams.subprocess.Popen", side_effect=OSError), self.assertRaises(OSError):
            CopyResponse(command, self.player)
        self.player.active = CopyResponse(command, self.player)
        with self.assertRaises(OSError):
            CopyResponse(command, PlayerStreams("other", "ffmpeg", "ffprobe"))
        self.player.active.stop()
        await asyncio.wait_for(self.player.wait(), 4)
        self.player.active = CopyResponse(command, self.player)

    async def start_response(self, response):
        headers = asyncio.Event()
        disconnect = asyncio.Event()

        async def send(message):
            if message["type"] == "http.response.start":
                headers.set()

        async def receive():
            await disconnect.wait()
            return {"type": "http.disconnect"}

        scope = {"type": "http", "path": "/v1/media/test/stream", "headers": [(b"accept-encoding", b"gzip")]}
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

        self.assertIsNone(await encoded("/gateway/player/v1/media/video/file"))
        self.assertEqual(await encoded("/gateway/assets/page"), b"gzip")

    async def test_invalid_requests(self):
        for params in ({"audio": "9"}, {"start": "-1"}, {"start": "20"},
                       {"start": "nan"}, {"start": "inf"}):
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

    async def test_encoders_are_discovered_only_when_requested(self):
        info = self.player.info.copy()
        self.player.info = {}
        with (patch("mdc_player.streams.probe_playback", return_value=info),
              patch("mdc_player.streams.playback_tool", return_value="ffmpeg"),
              patch("mdc_player.streams.playback_encoders", return_value=("h264_nvenc",)) as discover):
            await self.player.probe()
            discover.assert_not_called()
            for _ in range(2):
                self.assertEqual((await self.player.open(request(mode="cpu"))).status_code, 409)
            discover.assert_called_once()

    async def test_cpu_rejects_partial_remote_and_unavailable_encoder(self):
        self.assertEqual((await self.player.open(request(mode="cpu"))).status_code, 409)
        self.player.info["cpuTranscode"] = True
        self.player.monitor = Mock(partial=True, complete=False, direct_allowed=False, read_limit=10)
        self.assertEqual((await self.player.open(request(mode="cpu"))).status_code, 409)
        self.player.monitor = None
        self.player.path = "https://media.example/test.mkv"
        self.assertEqual((await self.player.open(request(mode="cpu"))).status_code, 409)
        self.assertEqual((await self.player.open(request(mode="unknown"))).status_code, 400)

    async def test_gpu_uses_only_the_detected_encoder(self):
        self.player.info.update(gpuCandidate=True, cpuTranscode=True)
        self.player.encoders = ('h264_nvenc', 'libx264')
        command = [sys.executable, "-c", "import time; time.sleep(30)"]
        with patch("mdc_player.streams.usable_gpu_encoder", return_value=None) as detect:
            self.assertEqual((await self.player.open(request(mode="gpu"))).status_code, 503)
            detect.assert_called_once_with("ffmpeg", self.player.encoders, self.player.cancel)
            self.assertIsNone(self.player.active)
        with patch("mdc_player.streams.usable_gpu_encoder", return_value="h264_nvenc"), \
                patch("mdc_player.streams.copy_command", return_value=command) as build:
            response = await self.player.open(request(mode="gpu", start="5", encoder="arbitrary"))
            self.assertTrue(response.transcode)
            build.assert_called_once_with(self.player.path, self.player.info, 1, 5,
                                          ffmpeg="ffmpeg", transcode=True, gpu_encoder="h264_nvenc")

    @patch("mdc_player.probe.playback_tool", return_value="ffmpeg")
    def test_gpu_command_keeps_software_decode(self, tool):
        args = copy_command(Path("demo.mkv"), self.player.info, 1, 0,
                            transcode=True, gpu_encoder="h264_qsv")
        self.assertEqual(args[args.index("-hwaccel") + 1], "none")
        self.assertEqual(args[args.index("-c:v") + 1], "h264_qsv")
        self.assertEqual(args[args.index("-pix_fmt") + 1], "nv12")
        self.assertNotIn("libx264", args)

    async def test_cpu_starts_at_requested_time_and_releases_slot(self):
        self.player.info["cpuTranscode"] = True
        command = [sys.executable, "-c", "import time; time.sleep(30)"]
        with patch("mdc_player.streams.copy_command", return_value=command) as build:
            response = await self.player.open(request(mode="cpu", start="5.25"))
            self.assertTrue(response.transcode)
            build.assert_called_once_with(self.player.path, self.player.info, 1, 5.25,
                                          ffmpeg="ffmpeg", transcode=True)
            with self.assertRaises(OSError):
                CopyResponse(command, self.player, transcode=True)
            self.player.stop_transcode()
            await asyncio.wait_for(self.player.wait(), 3)
            self.assertIsNotNone(response.process.returncode)
            self.player.active = CopyResponse(command, self.player, transcode=True)

    @patch("mdc_player.probe.playback_tool", return_value="ffmpeg")
    def test_cpu_command_software_only_with_accurate_seek(self, tool):
        info = dict(self.player.info, codec="hevc", repair_pts=True)
        command = copy_command(Path("demo.mkv"), info, 1, 5.25, transcode=True)
        self.assertEqual(command[command.index("-hwaccel") + 1], "none")
        self.assertEqual(command[command.index("-c:v") + 1], "libx264")
        self.assertEqual(command[command.index("-c:a") + 1], "aac")
        self.assertEqual(command[command.index("-ss") + 1], "5.250000")
        self.assertLess(command.index("-ss"), command.index("-i"))
        for option in ("-noaccurate_seek", "-bsf:v", "-tag:v"):
            self.assertNotIn(option, command)
        self.assertIn("empty_moov", command[command.index("-movflags") + 1])

    def test_remote_inputs(self):
        http = _input("https://media.example/video.mp4?token=abc")
        self.assertEqual(http[-2:], ["-i", "https://media.example/video.mp4?token=abc"])
        self.assertIn("https", http[1])

        rtsp = _input("rtsp://camera.example/live")
        self.assertIn("-rtsp_transport", rtsp)
        self.assertEqual(rtsp[rtsp.index("-rtsp_transport") + 1], "tcp")
        self.assertEqual(rtsp[-2:], ["-i", "rtsp://camera.example/live"])
