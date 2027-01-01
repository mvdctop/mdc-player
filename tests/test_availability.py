import asyncio
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mdc_player.availability import Availability, initial_state
from mdc_player.mp4_prefix import BLOCK, MP4Prefix, QuarterScan, inspect_mp4
from mdc_player.player import _resolve_media
from mdc_player.probe import _input
from mdc_player.streams import PlayerStreams


class DownloadTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.path = self.root / "movie.mkv"
        self.path.write_bytes(b"abc")

    def monitor(self):
        return Availability.acquire(self.path, initial_state(self.path))

    def test_scan_budget_respects_playback_and_network(self):
        prefix = MP4Prefix(64 * 1024 * 1024, 0, [])
        prefix.quarters = False
        with (patch("mdc_player.mp4_prefix.open_verified", side_effect=lambda *_: (io.BytesIO(), None)),
              patch.object(prefix, "advance") as advance):
            for path, priority, blocks in ((self.path, False, 512), (r"\\nas\video.mp4", False, 128),
                                           (self.path, True, 64)):
                inspect_mp4(path, prefix.size, prefix, playback_priority=priority)
                self.assertEqual(advance.call_args.kwargs["blocks"], blocks)
            prefix.scan_blocks = 512  # Start a fresh local slow-read scenario.
            with patch("mdc_player.mp4_prefix.time.monotonic", side_effect=[0, .2]):
                inspect_mp4(self.path, prefix.size, prefix)
            self.assertEqual(prefix.scan_blocks, 256)

    def test_fast_share_scans_past_initial_budget_but_stops_at_gap(self):
        gap = 400 * BLOCK
        data = b"x" * gap + bytes(BLOCK) + b"x" * BLOCK
        prefix = MP4Prefix(len(data), 0, [object()])
        prefix.quarters = False
        with (patch("mdc_player.mp4_prefix.open_verified", return_value=(io.BytesIO(data), None)),
              patch("mdc_player.mp4_prefix.time.monotonic", return_value=1),
              patch("mdc_player.mp4_prefix._track_time", side_effect=lambda _, pos: pos / BLOCK / 50)):
            inspect_mp4(r"\\nas\movie.mp4", len(data), prefix)
        self.assertEqual(prefix.offset, gap)
        self.assertEqual(prefix.seconds, 8)
        self.assertFalse(prefix.scanning)

    async def test_preallocated_poll_catches_up_then_backs_off_at_gap(self):
        self.path = self.root / "fixed.mp4"
        size = 2 * 1024 * 1024
        self.path.write_bytes(bytes(size))
        monitor = self.monitor()
        prefix = MP4Prefix(size, BLOCK, [])
        with (patch("mdc_player.availability.inspect_mp4", return_value=prefix),
              patch("mdc_player.availability.time") as timer):
            clock = timer.monotonic
            clock.return_value = 10
            await monitor.poll()
            self.assertAlmostEqual(monitor.next_check, 10.15)
            clock.return_value = 10.2
            prefix.scanning = False
            prefix.offset += BLOCK
            await monitor.poll()
            self.assertAlmostEqual(monitor.next_check, 10.65)
            self.assertEqual(monitor.read_limit, 2 * BLOCK)

    def test_quarter_scans_expand_merge_and_join_prefix(self):
        # One second per block, with isolated pieces around all three cuts.
        file = io.BytesIO(bytes(40 * BLOCK))
        def fill(start, end):
            for block in range(start, end):
                file.seek(block * BLOCK)
                file.write(b"x")

        prefix = MP4Prefix(40 * BLOCK, 2 * BLOCK, [object()])
        for center in (10, 20, 30):
            fill(center - 3, center + 3)
        with (patch("mdc_player.mp4_prefix._track_tables", return_value=(True,)),
              patch("mdc_player.mp4_prefix.time.monotonic", return_value=100) as clock,
              patch("mdc_player.mp4_prefix._track_time", side_effect=lambda _, pos: pos / BLOCK),
              patch("mdc_player.mp4_prefix._seek_start",
                    side_effect=lambda _, t, **kw: (t, int(t) * BLOCK))):
            scan = prefix.quarters = QuarterScan(prefix)
            def rounds(n, start):
                for second in range(start, start + n):
                    clock.return_value = second
                    scan.advance(file, prefix, float("inf"), 100)

            rounds(1, 100)
            self.assertEqual(scan.spans[1:], [[20 * BLOCK] * 2, [30 * BLOCK] * 2])
            rounds(2, 101)
            self.assertEqual([end for _, end in scan.ranges], [13, 23, 33])
            self.assertEqual(prefix.offset, 2 * BLOCK)
            fill(13, 17)
            rounds(3, 103)
            self.assertEqual([end for _, end in scan.ranges], [23, 33])
            fill(2, 7)
            prefix.advance(file)
            rounds(3, 106)
            self.assertEqual(prefix.seconds, 23)
            self.assertEqual([end for _, end in scan.ranges], [33])

    async def test_preallocated_mp4_waits_for_short_tail_before_direct(self):
        self.path = self.root / "tail.mp4"
        size = 2 * 1024 * 1024 + 100
        self.path.write_bytes(b"x" * (size - 100) + bytes(100))
        prefix = MP4Prefix(size, size - 100, [object()])
        prefix.quarters = False
        monitor = self.monitor()
        with (patch.object(MP4Prefix, "detect", return_value=prefix),
              patch("mdc_player.mp4_prefix._track_time", return_value=3)):
            await monitor.poll()
            self.assertEqual(monitor.limit, size - 100)
            self.assertFalse(monitor.direct_allowed)
            with self.path.open("r+b") as f:
                f.seek(-100, 2)
                f.write(b"x" * 100)
            monitor.next_check = 0
            await monitor.poll()
            self.assertTrue(monitor.direct_allowed)

    async def test_growth_and_shared_poll(self):
        monitor = self.monitor()
        self.assertIs(monitor, self.monitor())
        with patch.object(monitor, "_read", wraps=monitor._read) as read:
            await asyncio.gather(monitor.poll(), monitor.poll())
            await monitor.poll()
            self.assertEqual(read.call_count, 1)
        self.assertFalse(monitor.snapshot()["active"])
        self.path.write_bytes(b"abcdef")
        monitor.next_check = 0
        await monitor.poll()
        self.assertEqual(monitor.limit, 6)
        self.assertTrue(monitor.snapshot()["active"])
        self.assertNotIn(str(self.root), str(monitor.snapshot()))
        self.path.write_bytes(b"a")
        monitor.next_check = 0
        await monitor.poll()
        self.assertTrue(monitor.invalid)

    async def test_rename_with_sidecar_waits_for_completion(self):
        final = self.path
        self.path = final.rename(final.with_suffix(".mkv.part"))
        monitor = self.monitor()
        self.path.rename(final)
        sidecar = final.with_suffix(".mkv.aria2")
        sidecar.touch()
        await monitor.poll()
        self.assertFalse(monitor.complete)
        self.assertFalse(monitor.direct_allowed)
        self.assertEqual(monitor.read_limit, 0)
        sidecar.unlink()
        monitor.next_check = 0
        await monitor.poll()
        self.assertTrue(monitor.complete)
        self.assertTrue(monitor.direct_allowed)

    async def test_rename_checks_identity(self):
        for suffix in (".part", ".crdownload", ".!qB", ".td", ".downloading"):
            self.path = self.root / ("video.mp4" + suffix)
            self.path.touch()
            self.assertEqual(_resolve_media(lambda p: p == self.path, self.path)[0].suffix, ".mp4")
            monitor = self.monitor()
            self.assertTrue(monitor.partial)
            final = self.path.with_suffix("")
            self.path.rename(final)
            await monitor.poll()
            self.assertEqual(monitor.path, final)
            self.assertTrue(monitor.complete)
            final.unlink()
        self.path = self.root / "movie.mkv.part"
        self.path.write_bytes(b"abc")
        monitor = self.monitor()
        self.path.rename(self.root / "different")
        await monitor.poll()
        self.assertTrue(monitor.invalid)

    async def test_unverified_pieces_not_probed(self):
        self.path.with_name("movie.mkv.aria2").touch()
        player = PlayerStreams(self.path, "ffmpeg", "ffprobe")
        player.monitor = self.monitor()
        with patch("mdc_player.streams.probe_playback") as probe:
            await player.probe()
            probe.assert_not_called()
        self.assertFalse(player.monitor.snapshot()["ready"])
        self.assertFalse(player.sync_limit())

    async def test_no_reprobe_when_data_arrives(self):
        self.path = self.path.rename(self.root / "movie.mkv.part")
        self.path.write_bytes(b"a")
        player = PlayerStreams(self.path, "ffmpeg", "ffprobe")
        player.monitor = self.monitor()
        await player.monitor.poll()
        with (patch("mdc_player.streams.probe_playback", return_value={"codec": "h264"}) as probe,
              patch("mdc_player.streams.playback_tool", return_value="ffmpeg")):
            await player.probe()
            self.assertEqual(probe.call_args.kwargs["limit"], 1)
            self.assertIn("subfile:" + str(self.path), _input(self.path, 1))
            with self.path.open("ab") as file:
                file.write(b"bc")
            self.path.rename(self.root / "movie.mkv")
            player.monitor.next_check = 0
            await player.monitor.poll()
            await player.probe()
            self.assertTrue(player.monitor.complete)
            self.assertNotIn("_limit", player.info)
            self.assertEqual(probe.call_count, 1)

    def test_unknown_temp_format_rejected(self):
        file = self.root / "secret.txt.part"
        file.touch()
        with self.assertRaises(ValueError):
            _resolve_media(lambda p: p == file, file)
