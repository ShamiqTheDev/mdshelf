"""Local Markdown browser: point it at a folder and read every .md file in it.

Standard library only, and works offline (marked, mermaid and two fonts ship inside the package).
Binds to 127.0.0.1 and serves .md files under the folder, common image types linked from those
docs, plus the bundled assets. The only write it allows is moving a .md file to or from the
archive folder (see --read-only).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

STATIC = Path(__file__).with_name("static")
VENDOR = STATIC / "vendor"
VENDOR_TYPES = {".js": "text/javascript", ".woff2": "font/woff2"}
# Images referenced from Markdown (relative paths rewritten to /file/… in the viewer).
ASSET_TYPES = {
    ".png": "image/png",
    ".gif": "image/gif",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".bmp": "image/bmp",
}
DEFAULT_EXCLUDES = frozenset(
    {
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "dist",
        "build",
        "vendor",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        ".mypy_cache",
    }
)
CSRF_HEADER = ("X-Requested-With", "mdshelf")


@dataclass(frozen=True)
class Config:
    root: Path
    title: str = ""
    archive_name: str = "archived"
    exclude: frozenset[str] = DEFAULT_EXCLUDES
    read_only: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "root", self.root.resolve())
        if not self.title:
            object.__setattr__(self, "title", self.root.name or "Docs")

    @property
    def archive(self) -> Path:
        return self.root / self.archive_name

    @property
    def project_id(self) -> str:
        """Stable per folder, so notes and highlights from different projects never mix."""
        return hashlib.sha1(str(self.root).encode()).hexdigest()[:10]

    def public(self) -> dict:
        return {
            "title": self.title,
            "id": self.project_id,
            "archiveName": self.archive_name,
            "readOnly": self.read_only,
        }


class MoveError(Exception):
    def __init__(self, message: str, status: HTTPStatus):
        super().__init__(message)
        self.status = status


def list_markdown(cfg: Config) -> list[str]:
    files = []
    for path in cfg.root.rglob("*.md"):
        rel = path.relative_to(cfg.root)
        if rel.parts[0] != cfg.archive_name and not cfg.exclude.intersection(rel.parts[:-1]):
            files.append(rel.as_posix())
    # Top-level files first, then grouped by folder.
    return sorted(files, key=lambda p: ("/" in p, p.rpartition("/")[0].lower(), p.lower()))


def list_archived(cfg: Config) -> list[str]:
    """Archived docs, as root-relative paths that start with the archive folder name."""
    if not cfg.archive.is_dir():
        return []
    return sorted(p.relative_to(cfg.root).as_posix() for p in cfg.archive.rglob("*.md"))


def _resolve_under_root(cfg: Config, rel: str, suffixes: frozenset[str]) -> Path | None:
    """Map a request path to a file under the root with an allowed suffix, else None."""
    path = (cfg.root / rel).resolve()
    if path.suffix.lower() not in suffixes or not path.is_file() or not path.is_relative_to(cfg.root):
        return None
    dirs = path.relative_to(cfg.root).parts[:-1]
    if dirs[:1] == (cfg.archive_name,):
        dirs = dirs[1:]
    if cfg.exclude.intersection(dirs):
        return None
    return path


def resolve_markdown(cfg: Config, rel: str) -> Path | None:
    """Map a request path to a .md file under the root (or the archive), else None."""
    return _resolve_under_root(cfg, rel, frozenset({".md"}))


def resolve_asset(cfg: Config, rel: str) -> Path | None:
    """Map a request path to an image under the root (or the archive), else None."""
    return _resolve_under_root(cfg, rel, frozenset(ASSET_TYPES))


def move_doc(cfg: Config, rel: str, archive: bool) -> str:
    """Archive `rel` into <archive>/<same path>, or restore it from there. Returns the new path."""
    if cfg.read_only:
        raise MoveError("Read-only mode.", HTTPStatus.FORBIDDEN)
    src = resolve_markdown(cfg, rel)
    if src is None:
        raise MoveError("No such Markdown file.", HTTPStatus.NOT_FOUND)
    in_archive = src.is_relative_to(cfg.archive)
    if archive and in_archive:
        raise MoveError("Already archived.", HTTPStatus.BAD_REQUEST)
    if not archive and not in_archive:
        raise MoveError("Not in the archive.", HTTPStatus.BAD_REQUEST)
    rel_path = src.relative_to(cfg.archive if in_archive else cfg.root)
    dest = cfg.root / rel_path if in_archive else cfg.archive / rel_path
    if dest.exists():
        where = "the original location" if in_archive else "the archive"
        raise MoveError(
            f"A file already exists at {dest.relative_to(cfg.root).as_posix()} ({where}). "
            "Rename or remove it first.",
            HTTPStatus.CONFLICT,
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    src.rename(dest)
    return dest.relative_to(cfg.root).as_posix()


def vendor_files() -> set[str]:
    return {p.name for p in VENDOR.iterdir() if p.suffix in VENDOR_TYPES}


class Handler(BaseHTTPRequestHandler):
    server: MdServer  # type: ignore[assignment]

    @property
    def cfg(self) -> Config:
        return self.server.cfg

    def do_GET(self) -> None:
        route = unquote(urlparse(self.path).path)
        if route == "/":
            self._send(self._page(), "text/html; charset=utf-8")
        elif route == "/api/config":
            self._send_json(self.cfg.public())
        elif route == "/api/files":
            self._send_json(list_markdown(self.cfg))
        elif route == "/api/archived":
            self._send_json(list_archived(self.cfg))
        elif route.startswith("/raw/") and (
            path := resolve_markdown(self.cfg, route.removeprefix("/raw/"))
        ):
            self._send(path.read_bytes(), "text/markdown; charset=utf-8")
        elif route.startswith("/file/") and (
            path := resolve_asset(self.cfg, route.removeprefix("/file/"))
        ):
            self._send(path.read_bytes(), ASSET_TYPES[path.suffix.lower()], cache="max-age=60")
        elif (
            route.startswith("/vendor/")
            and (name := route.removeprefix("/vendor/")) in vendor_files()
        ):
            # File names carry the version, so the browser can keep them.
            self._send(
                (VENDOR / name).read_bytes(),
                VENDOR_TYPES[Path(name).suffix],
                cache="max-age=86400",
            )
        else:
            self.send_error(HTTPStatus.NOT_FOUND)

    def _page(self) -> bytes:
        # Hand the folder's settings to the page; "</" is escaped so the JSON can't end the script.
        cfg_json = json.dumps(self.cfg.public()).replace("</", "<\\/")
        html = (STATIC / "index.html").read_text(encoding="utf-8")
        return html.replace("__MDSHELF_CONFIG__", cfg_json).encode()

    def do_POST(self) -> None:
        route = urlparse(self.path).path
        if route not in ("/api/archive", "/api/restore"):
            return self.send_error(HTTPStatus.NOT_FOUND)
        # Only our own page may call this: block DNS rebinding (Host) and cross-site posts
        # (Origin, plus a custom header that browsers won't send cross-origin without a preflight).
        port = self.server.server_port
        allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        if (
            self.headers.get("Host") not in allowed
            or (origin and origin.removeprefix("http://") not in allowed)
            or self.headers.get(CSRF_HEADER[0]) != CSRF_HEADER[1]
        ):
            return self.send_error(HTTPStatus.FORBIDDEN)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            rel = json.loads(self.rfile.read(min(length, 4096)))["path"]
            if not isinstance(rel, str):
                raise TypeError
            new = move_doc(self.cfg, rel, archive=route == "/api/archive")
        except MoveError as exc:
            return self._send_json({"error": str(exc)}, exc.status)
        except (ValueError, KeyError, TypeError):
            return self._send_json({"error": "Bad request."}, HTTPStatus.BAD_REQUEST)
        except OSError as exc:
            return self._send_json(
                {"error": f"Move failed: {exc.strerror}"}, HTTPStatus.INTERNAL_SERVER_ERROR
            )
        self._send_json({"path": new})

    def _send_json(self, data: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        self._send(json.dumps(data).encode(), "application/json", status=status)

    def _send(
        self,
        body: bytes,
        content_type: str,
        cache: str = "no-store",
        status: HTTPStatus = HTTPStatus.OK,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args) -> None:  # keep the terminal quiet
        pass


class MdServer(ThreadingHTTPServer):
    def __init__(self, cfg: Config, port: int):
        super().__init__(("127.0.0.1", port), Handler)
        self.cfg = cfg


def make_server(cfg: Config, port: int = 0) -> MdServer:
    """Create (but don't start) a server bound to 127.0.0.1. Port 0 picks a free one."""
    return MdServer(cfg, port)
