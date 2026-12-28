import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from examples import demo_page as demo


class DemoTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        ui = self.enterContext(patch.object(demo, "ui"))
        self.enterContext(patch.object(demo, "_install_reset_handler"))
        self.enterContext(patch.object(demo, "find_tool", return_value=None))
        self.factory = self.enterContext(patch.object(demo, "MDCPlayer"))
        self.player = self.factory.return_value
        self.player.track_counts = AsyncMock(return_value=(1, 0))
        media = SimpleNamespace(is_remote=False, target=Path("demo.mp4"))
        self.player.resolve_media = AsyncMock(return_value=media)
        self.player.embedded_subtitles = AsyncMock(return_value=())
        self.player.open = AsyncMock()
        self.player.close = AsyncMock()
        ui.select.return_value.classes.return_value.value = "en"
        self.build(ui, "demo.mp4")

    def build(self, ui, movie):
        ui.button.reset_mock()
        ui.input.return_value.classes.return_value.value = movie
        self.status = MagicMock()
        self.status.classes.return_value = self.status
        ui.label.side_effect = [MagicMock(), self.status, MagicMock(), MagicMock()]
        demo.demo_page(movie, "en")
        self.warm = ui.timer.call_args.args[1]
        self.play, self.close = [call.kwargs["on_click"] for call in ui.button.call_args_list]

    async def test_launch_from_linked_folder(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        real = folder / "media"
        real.mkdir()
        link = folder / "alias"
        if os.name == "nt":
            import _winapi
            _winapi.CreateJunction(str(real), str(link))
            self.addCleanup(link.rmdir)
        else:
            link.symlink_to(real, target_is_directory=True)
        movie = real / "demo.mp4"
        movie.touch()
        self.build(demo.ui, str(link / movie.name))
        await self.play()
        self.player.resolve_media.assert_awaited_once_with(movie)
        policy = self.factory.call_args.kwargs["allow_local"]
        self.assertTrue(policy(movie))
        self.assertFalse(policy(folder / "outside.mp4"))
        self.player.track_counts.assert_awaited_once_with(self.player.resolve_media.return_value)

    async def test_probe_and_open_errors(self):
        self.player.embedded_subtitles.side_effect = OSError("changed")
        await self.warm()
        await self.play()
        self.player.open.assert_not_awaited()
        self.status.set_text.assert_called_with(demo.TEXT["en"]["missing"])
        self.player.embedded_subtitles.side_effect = None
        self.player.open.side_effect = ValueError("expired")
        await self.play()
        self.status.set_text.assert_called_with(demo.TEXT["en"]["missing"])

    async def test_close_during_probe_ignores_stale_error(self):
        started, resume = asyncio.Event(), asyncio.Event()

        async def probe(media):
            started.set()
            await resume.wait()
            raise ValueError("closed")

        self.player.embedded_subtitles.side_effect = probe
        pending = asyncio.create_task(self.play())
        await asyncio.wait_for(started.wait(), 3)
        await self.close()
        resume.set()
        await pending
        self.player.open.assert_not_awaited()
        self.status.set_text.assert_called_once_with("")
