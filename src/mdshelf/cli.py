"""Command line entry point: `mdshelf [FOLDER]`."""

from __future__ import annotations

import argparse
import contextlib
import errno
import sys
import webbrowser
from pathlib import Path

from . import __version__
from .server import DEFAULT_EXCLUDES, Config, make_server


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(
        prog="mdshelf",
        description="Browse the Markdown files in a folder: sidebar, outline, highlights, "
        "margin comments, share and archive. Local only; nothing leaves your machine.",
    )
    p.add_argument("folder", nargs="?", default=".", help="folder to browse (default: current)")
    p.add_argument("-p", "--port", type=int, default=8780, help="port on 127.0.0.1 (default 8780)")
    p.add_argument("--no-open", action="store_true", help="don't open a browser tab")
    p.add_argument("--title", default="", help="name shown in the sidebar (default: folder name)")
    p.add_argument(
        "--archive-dir",
        default="archived",
        help="folder, relative to FOLDER, that Archive moves files into (default: archived)",
    )
    p.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="DIR",
        help="extra directory name to skip anywhere (repeatable)",
    )
    p.add_argument(
        "--read-only",
        action="store_true",
        help="disable Archive/Restore, so the server never changes any file",
    )
    p.add_argument("--version", action="version", version=f"mdshelf {__version__}")
    args = p.parse_args(argv)

    root = Path(args.folder).expanduser()
    if not root.is_dir():
        sys.exit(f"mdshelf: {root} is not a folder.")
    archive = args.archive_dir.strip("/")
    if not archive or ".." in Path(archive).parts or Path(archive).is_absolute():
        sys.exit("mdshelf: --archive-dir must be a plain folder name inside FOLDER.")

    cfg = Config(
        root=root,
        title=args.title,
        archive_name=archive,
        exclude=DEFAULT_EXCLUDES | frozenset(args.exclude),
        read_only=args.read_only,
    )
    try:
        server = make_server(cfg, args.port)
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        sys.exit(
            f"mdshelf: port {args.port} is already in use (maybe another mdshelf).\n"
            f"  Use another port: mdshelf --port {args.port + 1}"
        )
    url = f"http://127.0.0.1:{args.port}/"
    print(f"mdshelf: serving {cfg.root}\n  {url}  (Ctrl+C to stop)")
    if not args.no_open:
        webbrowser.open(url)
    with contextlib.suppress(KeyboardInterrupt):
        server.serve_forever()
    server.server_close()
