import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from mdc_player.probe import (
    _cached_media,
    _input,
    _needs_dts2pts,
    probe_playback_track_counts,
)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    @patch("mdc_player.probe._run_probe", return_value=b"Supported codecs: h264")
    @patch("mdc_player.probe.playback_tool", return_value=__file__)
    @patch("mdc_player.probe._probe_json")
    def test_samples_midpoint_only(self, probe, _tool, _run):
        def sample(*pts):
            return {"frames": [{"pts": p, "pict_type": "B"} for p in pts]}

        probe.return_value = sample(100, 102, 101, 104, 103)
        key = (str(self.root / "intro.mp4"),)
        self.assertTrue(_needs_dts2pts("ffprobe", key, 0, "h264", None, "ffmpeg", 240))
        probe.assert_called_once()
        self.assertIn("120.000000%+#64", probe.call_args.args)

    @patch("mdc_player.probe._playback_metadata")
    @patch("mdc_player.probe.playback_tool", return_value="ffprobe")
    def test_supported_container_returns_audio_and_subtitle_counts(self, _tool, metadata):
        media = self.root / "demo.mkv"
        media.write_bytes(b"fixture")
        metadata.return_value = {"streams": [
            {"codec_type": "video", "disposition": {}},
            {"codec_type": "audio"},
            {"codec_type": "audio"},
            {"codec_type": "subtitle"},
            {"codec_type": "subtitle"},
        ]}
        self.assertEqual(probe_playback_track_counts(media), (2, 2))

    @patch("mdc_player.probe.playback_tool", return_value="ffprobe")
    def test_unknown_container_hides_counts(self, _tool):
        media = self.root / "demo.xyz"
        media.write_bytes(b"fixture")
        self.assertIsNone(probe_playback_track_counts(media))

    @patch("mdc_player.probe._playback_metadata", return_value={})
    @patch("mdc_player.probe.playback_tool", return_value="ffprobe")
    def test_probe_failure_hides_counts(self, _tool, _metadata):
        media = self.root / "demo.mp4"
        media.write_bytes(b"fixture")
        self.assertIsNone(probe_playback_track_counts(media))

    def test_http_restricts_nested_inputs(self):
        args = _input("https://example.org/movie")
        self.assertNotIn("http", args[1].split(","))
        formats = args[args.index("-format_whitelist") + 1].split(",")
        self.assertIn("mov", formats)
        self.assertTrue({"hls", "dash", "concat"}.isdisjoint(formats))

    def test_remote_cache_and_protocols(self):
        with patch("mdc_player.probe.time.monotonic") as clock:
            for scheme, expected in (("https", [1, 1, 3]), ("rtsp", [1, 2, 3])):
                url = f"{scheme}://example.org/{self.root.name}"
                self.assertNotIn("file", _input(url)[1].split(","))
                values = []
                for n, now in enumerate((0, 59, 60), 1):
                    clock.return_value = now
                    values.append(_cached_media("test", "probe", (url,), lambda n=n: n, None))
                self.assertEqual(values, expected)
