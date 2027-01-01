import tempfile
import unittest
from contextlib import chdir
from pathlib import Path, PureWindowsPath
from unittest.mock import patch

from mdc_player.player import _resolve_file, _resolve_media, _MEDIA_TYPES


def _resolve_source(root, source):
    path = source if "://" in str(source) else root / source
    return _resolve_media(lambda p: p.is_relative_to(root), path)[0]


class PlaybackTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.enterContext(chdir(self.root))
        self.allowed = self.root
        (self.root / "demo.mp4").touch()

    def test_boundary(self):
        self.assertEqual(_resolve_source(self.root, "demo.mp4").target, self.root / "demo.mp4")
        child = self.root / "child"
        child.mkdir()
        (child / "file.txt").touch()
        for source in ("../demo.mp4", "file.txt", "missing.mp4", "https://example.org/demo.mp4"):
            with self.assertRaises(ValueError):
                _resolve_file(lambda p: p.is_relative_to(child), child / source, _MEDIA_TYPES)

    def test_local_containers_prefer_direct_playback(self):
        for suffix in (".mkv", ".mov", ".avi", ".ts", ".m2ts"):
            with self.subTest(suffix=suffix):
                local = self.root / ("native" + suffix)
                local.touch()
                self.assertTrue(_resolve_source(self.root, local.name).direct)

    def test_invalid_remote_authorities(self):
        for url in ("https://user:secret@example.org/a.mp4", "http://example.org:99999/a", "http://ex ample.org/a"):
            with self.assertRaises(ValueError):
                _resolve_source(self.root, url)

    def test_remote_and_strm_sources(self):
        source = _resolve_source(self.root, "https://example.org/video.mp4?token=abc")
        self.assertEqual(source.target, "https://example.org/video.mp4?token=abc")
        self.assertFalse(source.is_strm)
        self.assertFalse(source.direct)

        (self.root / "remote.strm").write_text(
            "# a comment\nrtsp://camera.example/live\n", encoding="utf-8"
        )
        source = _resolve_source(self.root, "remote.strm")
        self.assertEqual(source.target, "rtsp://camera.example/live")
        self.assertEqual(source.pointers[-1], self.root / "remote.strm")
        self.assertFalse(source.direct)

    def test_strm_rejects_non_url_content(self):
        (self.root / "invalid.strm").write_text("not a URL", encoding="utf-8")
        with self.assertRaises(ValueError):
            _resolve_source(self.root, "invalid.strm")

    @unittest.skipUnless(isinstance(Path(), PureWindowsPath), "Windows paths")
    def test_unc_and_device_policy_before_io(self):
        for source in (r"\\nas\share\movie.mkv", r"Z:movie.mkv", r"\\.\pipe\movie.mkv", r"\\?\C:\movie.mkv"):
            with self.subTest(source=source), patch.object(Path, "resolve") as resolve:
                with self.assertRaises(ValueError):
                    _resolve_source(self.root, source)
                resolve.assert_not_called()

    def test_symlink_outside_root_is_rejected(self):
        outside = self.root.parent / "outside.mkv"
        outside.touch()
        self.addCleanup(outside.unlink)
        link = self.root / "link.mkv"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("symlinks are unavailable")
        with self.assertRaises(ValueError):
            _resolve_source(self.root, link.name)

    def test_nested_strm_targets_are_relative_to_each_pointer(self):
        second = self.root / "second"
        second.mkdir()
        target = second / "episode.mkv"
        target.touch()
        (self.root / "local.strm").write_text("second/next.strm", encoding="utf-8")
        (second / "next.strm").write_text("episode.mkv", encoding="utf-8-sig")
        source = _resolve_source(self.root, "local.strm")
        self.assertEqual(source.target, target)
        self.assertEqual(len(source.pointers), 2)

        outside = self.root.parent / "outside.mkv"
        outside.touch()
        self.addCleanup(outside.unlink)
        (self.root / "outside.strm").write_text(str(outside), encoding="utf-8")
        with self.assertRaises(ValueError):
            _resolve_source(self.root, "outside.strm")

    def test_strm_remote_protocols_remain_remote(self):
        for scheme in ("http", "https", "rtsp"):
            path = self.root / f"{scheme}.strm"
            path.write_text(f"{scheme}://example.org/live\n", encoding="utf-8")
            source = _resolve_source(self.root, path.name)
            self.assertEqual(source.target, f"{scheme}://example.org/live")
            self.assertEqual(source.pointers[-1], path)

    def test_pointer_limits(self):
        pointer = self.root / "file.strm"
        for data in (b"file.strm", b"demo.mp4\n" + b"x" * 65536):
            pointer.write_bytes(data)
            with self.assertRaises(ValueError):
                _resolve_source(self.root, pointer)
