from secrets import token_urlsafe

from nicegui import ui

from mdc_player import PlayerAwareGZipMiddleware, play


@ui.page("/")
def index():
    async def start():
        await play("demo.mp4")

    ui.button("Play", on_click=start)


ui.run(gzip_middleware_factory=PlayerAwareGZipMiddleware,
       host="127.0.0.1", port=18081, show=False, reload=False, storage_secret=token_urlsafe())
