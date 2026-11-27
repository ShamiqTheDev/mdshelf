import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from mdshelf.server import DEFAULT_EXCLUDES, Config, make_server


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        (self.root / "docs").mkdir()
        (self.root / "README.md").write_text("# Hi\n")
        (self.root / "docs" / "a.md").write_text("# A\n")
        (self.root / "node_modules").mkdir()
        (self.root / "node_modules" / "skip.md").write_text("skip")
        (self.root / "secret.txt").write_text("nope")
        (self.root / "docs" / "pic.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        (self.root / "docs" / "anim.gif").write_bytes(b"GIF89a")
        (self.root / "node_modules" / "pkg.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        self.start(Config(root=self.root))

    def start(self, cfg):
        if hasattr(self, "server"):
            self.server.shutdown()
            self.server.server_close()
        self.server = make_server(cfg, 0)
        self.port = self.server.server_port
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def req(self, path, method="GET", body=None, headers=None):
        h = {"Content-Type": "application/json", "X-Requested-With": "mdshelf"}
        h.update(headers or {})
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data, h, method=method)
        try:
            with urllib.request.urlopen(r) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()

    def post(self, kind, path, **kw):
        status, body = self.req(f"/api/{kind}", "POST", {"path": path}, **kw)
        return status, json.loads(body) if body.startswith(b"{") else {}

    def test_lists_markdown_only_and_skips_excluded(self):
        _, body = self.req("/api/files")
        self.assertEqual(json.loads(body), ["README.md", "docs/a.md"])

    def test_page_gets_config(self):
        _, body = self.req("/")
        self.assertIn(b'"archiveName": "archived"', body)
        self.assertNotIn(b"__MDSHELF_CONFIG__", body)

    def test_raw_serves_markdown_only(self):
        self.assertEqual(self.req("/raw/docs/a.md")[0], 200)
        self.assertEqual(self.req("/raw/secret.txt")[0], 404)
        self.assertEqual(self.req("/raw/docs/pic.png")[0], 404)
        self.assertEqual(self.req("/raw/node_modules/skip.md")[0], 404)
        self.assertEqual(self.req("/raw/../../etc/passwd")[0], 404)

    def test_file_serves_images_only(self):
        status, body = self.req("/file/docs/pic.png")
        self.assertEqual(status, 200)
        self.assertEqual(body[:4], b"\x89PNG")
        self.assertEqual(self.req("/file/docs/anim.gif")[0], 200)
        self.assertEqual(self.req("/file/docs/a.md")[0], 404)
        self.assertEqual(self.req("/file/secret.txt")[0], 404)
        self.assertEqual(self.req("/file/node_modules/pkg.png")[0], 404)
        self.assertEqual(self.req("/file/../../etc/passwd")[0], 404)

    def test_archive_and_restore_round_trip(self):
        status, data = self.post("archive", "docs/a.md")
        self.assertEqual((status, data["path"]), (200, "archived/docs/a.md"))
        self.assertFalse((self.root / "docs" / "a.md").exists())
        self.assertEqual(json.loads(self.req("/api/archived")[1]), ["archived/docs/a.md"])
        self.assertEqual(json.loads(self.req("/api/files")[1]), ["README.md"])
        status, data = self.post("restore", "archived/docs/a.md")
        self.assertEqual((status, data["path"]), (200, "docs/a.md"))
        self.assertTrue((self.root / "docs" / "a.md").exists())

    def test_restore_refuses_to_overwrite(self):
        self.post("archive", "docs/a.md")
        (self.root / "docs" / "a.md").write_text("new")
        status, data = self.post("restore", "archived/docs/a.md")
        self.assertEqual(status, 409)
        self.assertEqual((self.root / "docs" / "a.md").read_text(), "new")

    def test_archive_rejects_bad_targets(self):
        self.assertEqual(self.post("archive", "secret.txt")[0], 404)
        self.assertEqual(self.post("archive", "../x.md")[0], 404)
        self.assertEqual(self.post("restore", "docs/a.md")[0], 400)

    def test_post_needs_same_origin_markers(self):
        status, _ = self.req("/api/archive", "POST", {"path": "docs/a.md"}, {"X-Requested-With": ""})
        self.assertEqual(status, 403)
        status, _ = self.req("/api/archive", "POST", {"path": "docs/a.md"}, {"Host": "evil.example"})
        self.assertEqual(status, 403)
        status, _ = self.req(
            "/api/archive", "POST", {"path": "docs/a.md"}, {"Origin": "http://evil.example"}
        )
        self.assertEqual(status, 403)
        self.assertTrue((self.root / "docs" / "a.md").exists())

    def test_read_only_blocks_moves(self):
        self.start(Config(root=self.root, read_only=True))
        self.assertEqual(self.post("archive", "docs/a.md")[0], 403)
        self.assertTrue((self.root / "docs" / "a.md").exists())

    def test_custom_archive_dir_and_exclude(self):
        self.start(Config(root=self.root, archive_name="old", exclude=DEFAULT_EXCLUDES | {"docs"}))
        self.assertEqual(json.loads(self.req("/api/files")[1]), ["README.md"])
        self.assertEqual(self.post("archive", "README.md")[1]["path"], "old/README.md")


if __name__ == "__main__":
    unittest.main()
