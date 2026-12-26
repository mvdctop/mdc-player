import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nicegui import app, ui
from mdc_player import MDCPlayer
from mdc_player.player import _resolve


class PlaybackTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "demo.mp4").touch()

    def test_boundary(self):
        self.assertEqual(_resolve(self.root, "demo.mp4"), self.root / "demo.mp4")
        child = self.root / "child"
        child.mkdir()
        (child / "file.txt").touch()
        for source in ("../demo.mp4", "file.txt", "missing.mp4", "https://example.org/demo.mp4"):
            with self.assertRaises(ValueError):
                _resolve(child, source)

    @patch.object(ui, 'run_javascript')
    async def test_switch_and_close(self, send):
        with patch.object(type(app.storage), "browser", {"id": "test"}):
            player = MDCPlayer(self.root)
        self.addCleanup(ui.context.client.disconnect_handlers.remove, player.close)
        before = list(app.routes)
        await player.open("demo.mp4")
        first = player._dialog
        await player.open("demo.mp4")
        self.assertTrue(first.is_deleted)
        self.assertEqual(len(app.routes), len(before) + 1)
        await player.close()
        await player.close()
        self.assertEqual(app.routes, before)
        await player.open("demo.mp4")
        player._dialog.delete()
        self.assertEqual(app.routes, before)
