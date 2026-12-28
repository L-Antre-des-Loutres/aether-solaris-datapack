import contextlib
import email
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools"))

from modrinth_publish import main, read_settings, split  # noqa: E402

SETTINGS = REPO_ROOT / ".github" / "publish.properties"


class FakeModrinth(BaseHTTPRequestHandler):
    def reply(self, status, data=None):
        raw = b"" if data is None else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def handle_any(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        server = self.server
        server.calls.append((self.command, self.path, dict(self.headers), body))
        if self.path == "/project/PROJET/version":
            self.reply(200, server.online)
        elif self.command == "GET":
            slug = self.path.rsplit("/", 1)[1]
            self.reply(404, {}) if slug == server.missing else self.reply(200, {"id": f"id-{slug}"})
        elif self.command == "POST":
            self.reply(*server.post_reply)
        else:
            self.reply(*server.patch_reply)

    do_GET = do_POST = do_PATCH = handle_any

    def log_message(self, *args):
        pass


class PublishTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        for suffix in ("zip", "jar"):
            (self.tmp / f"aether-solaris-1.2.3.{suffix}").write_bytes(b"\x00\r\n" + suffix.encode())
        (self.tmp / "changelog.md").write_text("Nouveautés", encoding="utf-8")
        (self.tmp / "MODRINTH.md").write_text("# Æther", encoding="utf-8")
        self.set_project("PROJET")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeModrinth)
        self.server.calls, self.server.online, self.server.missing = [], [], None
        self.server.post_reply, self.server.patch_reply = (200, {"id": "nouvelle"}), (204,)
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def set_project(self, project):
        lines = SETTINGS.read_text(encoding="utf-8").splitlines()
        lines = [f"modrinth_id={project}" if line.startswith("modrinth_id=") else line for line in lines]
        (self.tmp / "publish.properties").write_text("\n".join(lines), encoding="utf-8")

    def run_main(self, *extra, token="jeton"):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {"MODRINTH_TOKEN": token}), contextlib.redirect_stdout(out):
            code = main(["--version", "1.2.3", "--files", str(self.tmp), "--changelog", str(self.tmp / "changelog.md"),
                         "--body", str(self.tmp / "MODRINTH.md"), "--settings", str(self.tmp / "publish.properties"),
                         *extra], f"http://127.0.0.1:{self.server.server_port}")
        return code, out.getvalue()

    def sent(self, method):
        return [call for call in self.server.calls if call[0] == method]

    def uploads(self):
        result = []
        for _, _, headers, body in self.sent("POST"):
            message = email.message_from_bytes(b"Content-Type: " + headers["Content-Type"].encode() + b"\r\n\r\n" + body)
            data, file = message.get_payload()
            result.append((json.loads(data.get_payload(decode=True)), file.get_filename(), file.get_payload(decode=True)))
        return result

    def test_publishes_both_files_then_updates_the_project(self):
        code, out = self.run_main("--type", "beta")
        self.assertEqual(code, 0, out)
        (zip_data, zip_name, zip_bytes), (jar_data, jar_name, jar_bytes) = self.uploads()
        self.assertEqual((zip_name, zip_data["loaders"]), ("aether-solaris-1.2.3.zip", ["datapack"]))
        self.assertEqual((jar_name, jar_data["loaders"]), ("aether-solaris-1.2.3.jar", ["fabric"]))
        self.assertEqual((zip_bytes, jar_bytes), (b"\x00\r\nzip", b"\x00\r\njar"))
        self.assertEqual((zip_data["version_type"], zip_data["changelog"]), ("beta", "Nouveautés"))
        required = [[d["project_id"] for d in data["dependencies"] if d["dependency_type"] == "required"]
                    for data in (zip_data, jar_data)]
        self.assertEqual(required, [["id-cobblemon"], ["id-cobblemon", "id-fabric-api"]])
        method, path, headers, body = self.server.calls[-1]
        self.assertEqual((method, path), ("PATCH", "/project/PROJET"))
        self.assertEqual(json.loads(body), {"client_side": "required", "server_side": "required", "body": "# Æther"})
        self.assertEqual(headers["Authorization"], "jeton")

    def test_version_already_online_is_not_sent_again(self):
        self.server.online = [{"version_number": "1.2.3", "loaders": ["datapack"]},
                              {"version_number": "1.2.2", "loaders": ["fabric"]}]
        self.assertEqual(self.run_main()[0], 0)
        self.assertEqual([name for _, name, _ in self.uploads()], ["aether-solaris-1.2.3.jar"])

    def test_nothing_is_sent_when_a_dependency_or_file_is_missing(self):
        self.server.missing = "fabric-api"
        self.assertEqual(self.run_main()[0], 1)
        self.server.missing = None
        (self.tmp / "aether-solaris-1.2.3.jar").unlink()
        self.assertEqual(self.run_main()[0], 1)
        self.assertEqual(self.sent("POST") + self.sent("PATCH"), [])

    def test_refusal_is_an_error_except_during_review(self):
        self.server.post_reply = (400, {"error": "invalid_input", "description": "autre"})
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("autre", out)
        self.server.post_reply = (400, {"error": "invalid_input",
                                        "description": "project cannot have required validation nags while in review"})
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("::warning::", out)

    def test_missing_settings(self):
        self.assertEqual(self.run_main(token="")[0], 1)
        self.set_project("")
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("::warning::", out)
        self.assertEqual(self.server.calls, [])

    def test_dry_run_sends_nothing(self):
        code, out = self.run_main("--dry-run", token="")
        self.assertEqual(code, 0)
        self.assertIn('"version_number": "1.2.3"', out)
        self.assertEqual({call[0] for call in self.server.calls}, {"GET"})

    def test_missing_description_is_left_alone(self):
        (self.tmp / "MODRINTH.md").unlink()
        self.assertEqual(self.run_main()[0], 0)
        (patch,) = self.sent("PATCH")
        self.assertEqual(json.loads(patch[3]), {"client_side": "required", "server_side": "required"})

    def test_missing_scope_is_explained(self):
        self.server.patch_reply = (401, {"error": "invalid_credentials"})
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("Write projects", out)

    def test_repository_settings(self):
        settings = read_settings(SETTINGS)
        self.assertEqual(split(settings["minecraft_versions"]), ["1.21.1"])
        self.assertNotIn("cobblemon-trainers", split(settings["modrinth_optional"]))


if __name__ == "__main__":
    unittest.main()
