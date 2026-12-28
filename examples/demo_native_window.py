"""Run MDC Player in a native NiceGUI window."""

from __future__ import annotations

import argparse
from secrets import token_urlsafe

from nicegui import ui

if __package__:
    from .demo_page import LANGUAGES, PlayerAwareGZipMiddleware, demo_page
else:
    from demo_page import LANGUAGES, PlayerAwareGZipMiddleware, demo_page


def main() -> None:
    parser = argparse.ArgumentParser(description="Play a local or HTTP/RTSP source in a native MDC Player window.")
    parser.add_argument(
        "movie",
        nargs="?",
        default="./examples/test.mkv",
        help="Path or HTTP/HTTPS/RTSP URL.",
    )
    parser.add_argument("--language", choices=LANGUAGES, default="en")
    args = parser.parse_args()

    @ui.page("/")
    def index() -> None:
        demo_page(args.movie, args.language)

    ui.run(
        host="127.0.0.1",
        port=18081,
        show=False,
        reload=False,
        native=True,
        window_size=(1280, 800),
        storage_secret=token_urlsafe(),
        gzip_middleware_factory=PlayerAwareGZipMiddleware,
    )


if __name__ in {"__main__", "__mp_main__"}:
    main()
