from pathlib import Path
from secrets import token_urlsafe

from nicegui import ui

from mdc_player import MDCPlayer, PlayerAwareGZipMiddleware


@ui.page("/")
def index():
    player = MDCPlayer(allow_local=lambda path: path == Path.cwd() / "demo.mkv")

    async def play():
        await player.open(Path("demo.mkv"), title="Demo")

    ui.button("Play", on_click=play)
    ui.button("Close", on_click=player.close)


ui.run(gzip_middleware_factory=PlayerAwareGZipMiddleware,
       host="127.0.0.1", port=18081, show=False, reload=False, storage_secret=token_urlsafe())
