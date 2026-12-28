import asyncio
import io
import json
import struct
import sys
from types import SimpleNamespace
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from mdc_player import PlaybackSubtitle
from mdc_player.pgs import decode_sup
from mdc_player.player import _prepare_track
from mdc_player.streams import PlayerStreams
from mdc_player.subtitles import PlayerSubtitles, embedded_tracks, load_playback_subtitle
from mdc_player.tools import expected_files, identity


def sup_fixture():
    """A two-pixel image at (12, 20) from 1 to 4 seconds."""
    def segment(time, kind, payload=b""):
        return struct.pack(">2sIIBH", b"PG", time * 90_000, 0, kind, len(payload)) + payload

    def composition(time, layers=b""):
        header = struct.pack(">HHBHBBBB", 320, 180, 0x10, time, 0x80 if layers else 0, 0, 0, bool(layers))
        return segment(time, 0x16, header + layers)

    pixels = bytes([1, 1, 0, 0])
    object_data = struct.pack(">HBB", 1, 0, 0xC0) + (len(pixels) + 4).to_bytes(3, "big")
    return (composition(1, struct.pack(">HBBHH", 1, 0, 0, 12, 20))
            + segment(1, 0x17, bytes([1, 0]) + struct.pack(">HHHH", 0, 0, 320, 180))
            + segment(1, 0x14, bytes([0, 0, 1, 235, 128, 128, 128]))
            + segment(1, 0x15, object_data + struct.pack(">HH", 2, 1) + pixels)
            + segment(1, 0x80) + composition(4) + segment(4, 0x80))


class SubtitleTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.media = self.root / "demo.mkv"
        self.media.touch()
        self.text = self.root / "demo.srt"
        self.text.write_bytes(b"1\r\n00:00:00,500 --> 00:00:03,000\r\nText\r\n")
        self.pgs = PlaybackSubtitle(self.media, "PGS", 3, True, "pgs")
        self.sidecar = PlaybackSubtitle(self.text, "Text")
        self.streams = PlayerStreams(self.media, "ffmpeg", "ffprobe")
        self.subtitles = PlayerSubtitles((self.pgs, self.sidecar), self.streams, "/pgs/", lambda _: True)
        self.addCleanup(self.subtitles.close)

    def test_mediainfo_fallback_uses_verified_stream(self):
        self.media.write_bytes(b"original")
        info = self.media.stat()
        streams = []

        def parse(stream):
            streams.append(stream)
            self.assertEqual(stream.read(), b"original")
            track = SimpleNamespace(format="UTF-8", language="en", title="Text")
            return SimpleNamespace(text_tracks=[track])

        module = SimpleNamespace(MediaInfo=SimpleNamespace(parse=parse))
        token = expected_files.set({self.media: (identity(info), info.st_size)})
        self.addCleanup(expected_files.reset, token)
        with (patch.dict(sys.modules, pymediainfo=module),
              patch("mdc_player.subtitles.probe_playback_subtitle_streams", return_value=None)):
            tracks = embedded_tracks(self.media, "ffprobe")
            self.assertEqual(tracks[0].stream, 0)
            self.assertTrue(streams[0].closed)
            self.media.rename(self.root / "old.mkv")
            self.media.write_bytes(b"replacement")
            self.assertEqual(embedded_tracks(self.media, "ffprobe"), ())
            self.assertEqual(len(streams), 1)

    def test_host_paths_and_text(self):
        vtt = load_playback_subtitle(_prepare_track(lambda p: p.is_relative_to(self.root), self.media, self.sidecar))
        self.assertEqual(vtt, "WEBVTT\n\n00:00:00.500 --> 00:00:03.000\nText\n")
        other = self.root / "other.mkv"
        other.touch()
        for track in (PlaybackSubtitle(other, "Other", 0), PlaybackSubtitle(self.media, "Negative", -1),
                      PlaybackSubtitle(self.media, "Relative PGS", 0, False, "pgs"),
                      PlaybackSubtitle(self.text, "Bogus stream", 1)):
            with self.assertRaises(ValueError):
                _prepare_track(lambda p: p.is_relative_to(self.root), self.media, track)

    def test_media_and_sidecar_can_use_different_roots(self):
        second = self.root / "subtitles"
        second.mkdir()
        sidecar = second / "demo.srt"
        sidecar.write_bytes(self.text.read_bytes())
        track = PlaybackSubtitle(sidecar, "Text")
        result = _prepare_track(lambda p: p == sidecar, self.media, track)
        self.assertEqual(result.path, sidecar)
        self.assertEqual(load_playback_subtitle(result).splitlines()[-1], "Text")

    def test_pgs_coordinates_and_pixels(self):
        result = decode_sup(sup_fixture())
        self.assertEqual(result.frames, [(1, 320, 180, [(0, 12, 20, 2, 1)]), (4, 320, 180, [])])
        with Image.open(io.BytesIO(result.images[0])) as image:
            self.assertEqual(image.convert("RGBA").getpixel((0, 0)), (255, 255, 255, 128))
        with self.assertRaises(ValueError):
            decode_sup(sup_fixture()[:-1])

    async def test_late_track_cannot_publish_after_switch(self):
        started = threading.Event()
        cancelled = threading.Event()
        release = threading.Event()
        results = []

        def decode(track, *, cancel, ffmpeg, on_frame):
            started.set()
            if cancel.wait(3):
                cancelled.set()
            if release.wait(3):
                decode_sup_data(on_frame)

        def decode_sup_data(publish):
            result = decode_sup(sup_fixture())
            for frame in result.frames:
                publish(frame, result.images)

        with patch("mdc_player.subtitles.load_playback_pgs", decode):
            old = asyncio.create_task(self.subtitles.select({"serial": 1, "index": 0}, results.append))
            self.assertTrue(await asyncio.to_thread(started.wait, 2))
            key = results[0]["pgs"].rsplit("/", 1)[1]
            new = asyncio.create_task(self.subtitles.select({"serial": 2, "index": 1}, results.append))
            try:
                self.assertTrue(await asyncio.to_thread(cancelled.wait, 2))
                self.assertEqual(self.subtitles.response(key, {"after": "0"}).status_code, 404)
            finally:
                release.set()
            await asyncio.wait_for(asyncio.gather(old, new), 3)
        self.assertEqual([item["serial"] for item in results], [1, 2])
        self.assertIn("Text", results[1]["text"])
        self.assertNotIn(0, self.subtitles.cache)

    async def test_pgs_incremental_results_and_eviction(self):
        events = []
        self.subtitles.max_tracks = 1

        def extract(track, *, cancel, ffmpeg, on_frame):
            result = decode_sup(sup_fixture())
            on_frame(result.frames[0], result.images)
            self.assertEqual(manifest({"after": "0"})["status"], "loading")
            on_frame(result.frames[1], result.images)

        def manifest(params):
            return json.loads(self.subtitles.response(key(), params).body)

        def key():
            return events[0]["pgs"].rsplit("/", 1)[1]

        with patch("mdc_player.subtitles.load_playback_pgs", extract):
            await self.subtitles.select({"serial": 1, "index": 0}, events.append)
        self.assertEqual(manifest({"after": "1"}), {"frames": [[4, 320, 180, []]], "next": 2, "status": "complete"})
        self.assertEqual(self.subtitles.response(key(), {"image": "0"}).media_type, "image/png")
        self.assertEqual(self.subtitles.response(key(), {"image": "-1"}).status_code, 404)
        self.assertEqual(self.subtitles.response(key(), {"after": "3"}).status_code, 400)
        self.assertEqual(self.subtitles.response(key(), {"after": "nan"}).status_code, 400)
        await self.subtitles.select({"serial": 2, "index": 1}, events.append)
        self.assertEqual(self.subtitles.response(key(), {"image": "0"}).status_code, 404)
