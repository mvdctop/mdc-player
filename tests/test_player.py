import asyncio
import tempfile
import threading
import unittest
from contextlib import chdir
from pathlib import Path, PureWindowsPath
from unittest.mock import patch

from nicegui import Client, app, ui

from mdc_player import MDCPlayer, PlaybackSubtitle, play
from mdc_player.player import _resolve_file, _resolve_media, _MEDIA_TYPES
from mdc_player.tools import expected_files, identity


def _resolve_source(root, source):
    path = source if "://" in str(source) else root / source
    return _resolve_media(lambda p: p.is_relative_to(root), path)[0]


def page_context(test):
    async def run(self, *args):
        client = Client(ui.page("/"))
        self.addCleanup(client.delete)
        with client:
            await test(self, *args)
    return run


class PlaybackTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.enterContext(chdir(self.root))
        self.allowed = self.root
        (self.root / "demo.mp4").touch()

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_quick_play_latest_request_wins_during_prepare(self, send):
        import mdc_player.player as module

        first, second = self.root / "demo.mp4", self.root / "next.mp4"
        second.touch()
        client = ui.context.client
        self.enterContext(patch.object(type(app.storage), "browser", {"id": "test"}))
        self.enterContext(patch.object(module, "_optional_tools", return_value=("ffmpeg", "ffprobe")))
        preparing, release, resolving, finish = (threading.Event() for _ in range(4))
        prepare, resolve = module._prepare, module._resolve_media

        def block_prepare(policy, media, *args):
            if media.target == first:
                preparing.set()
                self.assertTrue(release.wait(5))
            return prepare(policy, media, *args)

        def block_resolve(policy, source):
            if source == second:
                resolving.set()
                self.assertTrue(finish.wait(5))
            return resolve(policy, source)

        async def request(path):
            with client:
                return await play(path)

        with patch.object(module, "_prepare", block_prepare), patch.object(module, "_resolve_media", block_resolve):
            a = asyncio.create_task(request(first))
            try:
                self.assertTrue(await asyncio.to_thread(preparing.wait, 3))
                b = asyncio.create_task(request(second))
                self.assertTrue(await asyncio.to_thread(resolving.wait, 3))
                release.set()
                player = await a
                self.addAsyncCleanup(player.close)
                self.addCleanup(client.disconnect_handlers.remove, player.close)
                self.assertIsNone(player._dialog)
                finish.set()
                self.assertIs(await b, player)
                self.assertEqual(player._dialog.routes.streams.path, second)
                send.assert_called_once()

                resolving.clear()
                finish.clear()
                pending = asyncio.create_task(request(second))
                self.assertTrue(await asyncio.to_thread(resolving.wait, 3))
                await player.close()
                finish.set()
                await pending
                self.assertIsNone(player._dialog)
            finally:
                release.set()
                finish.set()

    async def test_play_path(self):
        other = self.root / "other"
        other.mkdir()
        movie = other / "影片.mkv"
        movie.touch()
        client = Client(ui.page("/"))
        self.addCleanup(client.delete)
        with (client, patch.object(type(app.storage), "browser", {"id": "test"}),
              patch.object(ui, "run_javascript") as send):
            player = await play(str(self.root / "demo.mp4"))
            self.addCleanup(ui.context.client.disconnect_handlers.remove, player.close)
            self.addAsyncCleanup(player.close)
            first = player._dialog
            root = next(element for element in client.elements.values() if isinstance(element, ui.card))
            self.assertEqual(first.player_id, root.html_id)
            self.assertIn(f'(...["{root.html_id}",', send.call_args.args[0])
            self.assertIs(await play(movie), player)
            self.assertTrue(first.is_deleted)
            self.assertEqual(player._dialog.routes.streams.path, movie)
            self.assertNotIn("影片", send.call_args.args[0])
            for url in ("http://media.example/movie.mp4?token=secret",
                        "https://media.example/movie.mkv", "rtsp://camera.example/live"):
                with self.assertRaisesRegex(ValueError, "Remote media denied"):
                    await play(url)
                self.assertIs(await play(url, allow_remote=True), player)
                self.assertEqual(player._dialog.routes.streams.path, url)
                self.assertNotIn(url, send.call_args.args[0])
                self.assertNotIn("token=secret", send.call_args.args[0])
            if Path(r"\\nas\media\movie.mp4").is_absolute():
                unc = Path(r"\\nas\media\movie.mp4")
                # Simulate an accessible share without contacting a network host.
                with (patch.object(Path, "resolve", lambda path, **kwargs: path),
                      patch("mdc_player.player._verify"),
                      patch.object(Path, "is_file", return_value=True),
                      patch("mdc_player.player.initial_state", return_value=(((1, 2), 0, 0), False))):
                    self.assertIs(await play(str(unc)), player)
                    self.assertEqual(player._dialog.routes.streams.path, unc)
            self.assertIs(await play(movie), player)
            with self.assertRaisesRegex(ValueError, "Remote media denied"):
                await player.open("https://media.example/movie.mp4")
            for invalid in ("ftp://example.org/video.mp4", "rtsp:///live", self.root, Path(__file__)):
                with self.assertRaises(ValueError):
                    await play(invalid)
            self.assertEqual(player._dialog.routes.streams.path, movie)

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
        self.assertTrue(source.direct)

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

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_resolved_media_scope_and_identity(self, _send):
        player = self.make_player()
        movie = self.root / "demo.mp4"
        media = await player.resolve_media(movie)
        with self.assertRaises(ValueError):
            await self.make_player().open(media)
        movie.rename(self.root / "old.mp4")
        movie.touch()
        with self.assertRaises(ValueError):
            await player.open(media)
        with self.assertRaises(ValueError):
            await player.embedded_subtitles(media)

        with patch("mdc_player.player.probe_playback_track_counts") as probe:
            with self.assertRaises(ValueError):
                await player.track_counts(media)
            probe.assert_not_called()

    @page_context
    async def test_track_counts_use_authorized_snapshot(self):
        player = self.make_player(ffprobe="custom-probe", allow_remote=lambda _: True)
        movie = self.root / "demo.mp4"
        pointer = self.root / "demo.strm"
        pointer.write_text(movie.name, encoding="utf8")
        media = await player.resolve_media(pointer)
        remote = await player.resolve_media("https://example.org/demo.mp4")

        def counts(path, *, ffprobe):
            self.assertEqual(ffprobe, "custom-probe")
            self.assertEqual(path, movie)
            for file in (movie, pointer):
                self.assertEqual(expected_files.get()[file][0], identity(file.stat()))
            return (2, 3)

        with patch("mdc_player.player.probe_playback_track_counts", side_effect=counts) as probe:
            self.assertEqual(await player.track_counts(media), (2, 3))
            self.assertIsNone(await player.track_counts(remote))
            with self.assertRaises(ValueError):
                await self.make_player().track_counts(media)
            player.refresh_permissions()
            with self.assertRaises(ValueError):
                await player.track_counts(media)
            probe.assert_called_once()

    @page_context
    async def test_track_counts_discard_replacement_during_probe(self):
        player = self.make_player()
        media = await player.resolve_media("demo.mp4")

        def replace_file(path, **kwargs):
            path.rename(self.root / "old.mp4")
            path.touch()
            return (1, 0)

        with patch("mdc_player.player.probe_playback_track_counts", side_effect=replace_file):
            with self.assertRaises(ValueError):
                await player.track_counts(media)

    @page_context
    async def test_local_policy_fails_closed(self):
        for policy in (None, lambda _: 1, lambda _: 1 / 0):
            with self.assertRaises(ValueError):
                await self.make_player(allow_local=policy).resolve_media("demo.mp4")

    @page_context
    async def test_refresh_invalidates_remote_handles(self):
        player = self.make_player(allow_remote=lambda _: True)
        media = await player.resolve_media("https://example.org/demo.mp4")
        player.refresh_permissions()
        with self.assertRaises(ValueError):
            await player.open(media)

    @page_context
    async def test_close_invalidates_handles(self):
        player = self.make_player()
        media = await player.resolve_media("demo.mp4")
        await player.close()
        with self.assertRaises(ValueError):
            await player.open(media)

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

    @page_context
    @patch.object(ui, 'run_javascript')
    async def test_switch_and_close(self, send):
        with (
            patch.object(type(app.storage), "browser", {"id": "test"}),
            patch("mdc_player.player.find_ffmpeg_tools",
                  return_value=("detected-ffmpeg", "detected-ffprobe")),
        ):
            player = MDCPlayer(allow_local=lambda p: p.is_relative_to(self.root))
        self.assertEqual(player._tools, ("detected-ffmpeg", "detected-ffprobe"))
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

    def test_pointer_limits(self):
        pointer = self.root / "file.strm"
        for data in (b"file.strm", b"demo.mp4\n" + b"x" * 65536):
            pointer.write_bytes(data)
            with self.assertRaises(ValueError):
                _resolve_source(self.root, pointer)

    def make_player(self, **kwargs):
        with patch.object(type(app.storage), "browser", {"id": "test"}):
            kwargs.setdefault("allow_local", lambda p: p.is_relative_to(self.allowed))
            player = MDCPlayer(**kwargs)
        self.addCleanup(ui.context.client.disconnect_handlers.remove, player.close)
        self.addAsyncCleanup(player.close)
        return player

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_trusted_files_without_directory_grants(self, _send):
        from contextlib import chdir

        player = self.make_player()
        movie = self.root / "demo.mp4"
        sidecar = self.root / "demo.srt"
        sidecar.touch()
        neighbor = self.root / "other.mp4"
        neighbor.touch()
        await player.open(movie, subtitles=[PlaybackSubtitle(sidecar, "Text")])
        routes = player._dialog.routes
        self.assertTrue(routes._contains(movie))
        self.assertTrue(routes._contains(sidecar))
        self.assertFalse(routes._contains(neighbor))
        with chdir(self.root):
            await player.open(movie.name)
        self.assertFalse(player._dialog.routes._contains(sidecar))
        pointer = self.root / "local.strm"
        pointer.write_text(str(movie), encoding="utf-8")
        await player.open(pointer)
        restricted = self.root / "restricted"
        restricted.mkdir()
        self.allowed = restricted
        player.refresh_permissions()
        self.assertIsNone(player._dialog)
        with self.assertRaises(ValueError):
            await player.open(movie)

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_revoke_permissions(self, _send):
        player = self.make_player()
        videos = self.root / "videos"
        videos.mkdir()
        (videos / "a.mp4").touch()
        (self.root / "a.srt").write_text("1\n00:00:00,000 --> 00:00:01,000\nTest\n")
        await player.open("videos/a.mp4", subtitles=[PlaybackSubtitle("a.srt", "Text")])
        dialog = player._dialog
        await dialog.routes.subtitles.select({"index": 0, "serial": 1}, lambda _: None)
        self.assertIn(0, dialog.routes.subtitles.cache)
        with patch.object(dialog, "dispatch") as dispatch:
            self.allowed = videos
            player.refresh_permissions()
            dispatch.assert_called_once_with("mdcsubtitlerevoke", [0])
        self.assertIs(player._dialog, dialog)
        self.assertFalse(dialog.routes.subtitles.cache)
        other = self.root / "other"
        other.mkdir()
        self.allowed = other
        player.refresh_permissions()
        self.assertTrue(dialog.is_deleted)
        self.assertTrue(dialog.routes.streams.cancel.is_set())

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_remote_policy_and_stale_open(self, _send):
        started, resume = asyncio.Event(), asyncio.Event()

        async def authorize(url):
            if url.endswith("slow"):
                started.set()
                await resume.wait()
                return True
            return False

        player = self.make_player(allow_remote=authorize)
        (self.root / "link.strm").write_text("https://example.org/video.mp4")
        for source in ("link.strm", "rtsp://example.org/live"):
            with self.assertRaises(ValueError):
                await player.open(source)
            with self.assertRaisesRegex(ValueError, "Remote media denied"):
                await self.make_player().open(source)
        stale = asyncio.create_task(player.open("https://example.org/slow"))
        await asyncio.wait_for(started.wait(), 2)
        await player.open("demo.mp4")
        resume.set()
        await stale
        self.assertEqual(player._dialog.routes.streams.path, self.root / "demo.mp4")

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_direct_without_tools(self, _send):
        with (patch("mdc_player.player.find_ffmpeg_tools", side_effect=RuntimeError),
              patch("mdc_player.player.find_tool", return_value=None)):
            player = self.make_player()
        await player.open("demo.mp4")
        self.assertEqual(player._tools, ("ffmpeg", "ffprobe"))

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_file_resolution_runs_off_loop(self, _send):
        player = self.make_player()
        main_thread = threading.get_ident()
        resolve = Path.resolve
        threads = []

        def record(path, **kwargs):
            threads.append(threading.get_ident())
            return resolve(path, **kwargs)

        with patch.object(Path, "resolve", record):
            await player.open("demo.mp4")
        self.assertTrue(threads)
        self.assertNotIn(main_thread, threads)

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_pointer_revocation_even_when_target_stays_allowed(self, _send):
        player = self.make_player()
        folder = self.root / "media"
        folder.mkdir()
        (folder / "film.mp4").touch()
        (self.root / "film.strm").write_text("media/film.mp4")
        await player.open("film.strm")
        self.allowed = folder
        player.refresh_permissions()
        self.assertIsNone(player._dialog)

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_preallocated_direct_route(self, _send):
        from starlette.requests import Request

        from mdc_player.mp4_prefix import MP4Prefix

        video = self.root / "preallocated.mp4"
        size = 2 * 1024 * 1024
        video.write_bytes(bytes(size))
        player = self.make_player()
        await player.open(video)
        dialog = player._dialog
        route = next(route for route in app.routes if route.path == dialog.routes.media_url)
        prefix = MP4Prefix(size, 16384, [])
        with patch("mdc_player.availability.inspect_mp4", return_value=prefix) as inspect:
            for method, headers in (("GET", []), ("GET", [(b"range", b"bytes=500000-")]), ("HEAD", [])):
                request = Request({"type": "http", "method": method, "path": dialog.routes.media_url,
                                   "session": {"id": "test"}, "query_string": b"", "headers": headers})
                self.assertEqual((await route.endpoint(request)).status_code, 409)
            inspect.assert_called_once()
        self.assertEqual(dialog.routes.streams.monitor.limit, prefix.offset)
        self.assertFalse(dialog.routes.streams.monitor.direct_allowed)
        dialog.routes.streams.monitor.complete = True
        for method, status in (("HEAD", 200), ("GET", 200)):
            request = Request({"type": "http", "method": method, "path": dialog.routes.media_url,
                               "session": {"id": "test"}, "query_string": b"", "headers": []})
            self.assertEqual((await route.endpoint(request)).status_code, status)

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_stats_cannot_be_combined_with_file_operations(self, _send):
        from starlette.requests import Request

        player = self.make_player()
        await player.open("demo.mp4")
        dialog = player._dialog
        route = next(route for route in app.routes if route.path == dialog.routes.media_url)
        with patch("mdc_player.media_routes._unchanged") as validate:
            for query, status in ((b"stats", 200), (b"stats&check_seek=5", 400),
                                  (b"stats&probe", 400), (b"stats&stats", 400),
                                  (b"probe&audio=1", 400)):
                request = Request({"type": "http", "method": "GET", "session": {"id": "test"},
                                   "query_string": query, "headers": []})
                self.assertEqual((await route.endpoint(request)).status_code, status)
            validate.assert_not_called()

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_media_routes_isolate_browser_sessions_and_close_with_view(self, _send):
        from starlette.requests import Request

        def request(session, query=b"", **scope):
            return Request({"type": "http", "method": "GET", "session": session, "query_string": query,
                            "headers": [], **scope})

        player = self.make_player()
        (self.root / "caption.vtt").touch()
        await player.open("demo.mp4", subtitles=[PlaybackSubtitle("caption.vtt", "Caption")])
        first = player._dialog.routes
        self.assertIn(first.media_url, {route.path for route in app.routes})
        self.assertIn(first.subtitle_route, {route.path for route in app.routes})
        self.assertEqual((await first.serve(request({"id": "test"}, b"stats"))).status_code, 200)
        with patch.object(first.subtitles, "response", wraps=first.subtitles.response) as response:
            for session in ({}, {"id": "other"}):
                self.assertEqual((await first.serve(request(session, b"stats"))).status_code, 404)
                self.assertEqual((await first.serve_subtitle(request(
                    session, path_params={"token": "unknown"},
                ))).status_code, 404)
            response.assert_not_called()

        await player.open("demo.mp4")
        self.assertTrue(first.streams.cancel.is_set())
        self.assertTrue(first.subtitles.closed)
        self.assertNotIn(first.media_url, {route.path for route in app.routes})
        self.assertNotIn(first.subtitle_route, {route.path for route in app.routes})
        self.assertEqual((await first.serve(request({"id": "test"}, b"stats"))).status_code, 404)

        second = player._dialog.routes
        self.assertNotEqual(first.media_url, second.media_url)
        await player.close()
        self.assertTrue(second.streams.cancel.is_set())
        self.assertNotIn(second.media_url, {route.path for route in app.routes})

    @page_context
    @patch.object(ui, "run_javascript")
    async def test_close_rechecks_authorization_after_file_validation(self, _send):
        from starlette.requests import Request

        player = self.make_player()
        (self.root / "video.mkv").touch()
        await player.open("video.mkv")
        routes = player._dialog.routes
        entered, resume = threading.Event(), threading.Event()

        def validate(_path, _expected):
            entered.set()
            return resume.wait(2)

        request = Request({"type": "http", "method": "GET", "session": {"id": "test"},
                           "query_string": b"", "headers": []})
        with patch("mdc_player.media_routes._unchanged", side_effect=validate):
            pending = asyncio.create_task(routes.serve(request))
            try:
                self.assertTrue(await asyncio.to_thread(entered.wait, 2))
                await player.close()
            finally:
                resume.set()
            self.assertEqual((await pending).status_code, 404)
