import http.server
import json
import os
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parent.parent / "bin" / "qwen-writer"


class FakeOllamaHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == "/api/tags":
            body = json.dumps({"models": [{"name": m} for m in self.server.models]}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        self.server.requests.append((self.path, payload))
        if self.server.fail_chat:
            self.send_response(500)
            self.end_headers()
            return
        reply = self.server.reply
        body = json.dumps({"message": {"role": "assistant", "content": reply}}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)


class QwenWriterTests(unittest.TestCase):
    def setUp(self):
        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FakeOllamaHandler)
        self.server.models = ["qwen-writer:27b"]
        self.server.requests = []
        self.server.reply = "Drafted passage in Claudio's voice.\n"
        self.server.fail_chat = False
        self.port = self.server.server_address[1]
        self.host = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True)
        self.thread.start()
        self.tmp = tempfile.TemporaryDirectory()
        self.rules = Path(self.tmp.name) / "WRITING.md"
        self.rules.write_text("---\nname: test\n---\n\n1. Write plainly.\n", encoding="utf-8")

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def run_cli(self, *args, stdin=None, rules=True, bin=BIN):
        env = dict(os.environ)
        env["OLLAMA_HOST"] = self.host
        env["QWEN_WRITER_LOG"] = str(Path(self.tmp.name) / "drafts.jsonl")
        return subprocess.run(
            [str(bin), *(["--rules", str(self.rules)] if rules else []), *args],
            input=stdin,
            capture_output=True,
            text=True,
            env=env,
        )

    def test_check_ready_and_missing(self):
        res = self.run_cli("--check")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("ok: qwen-writer:27b", res.stdout)

        self.server.models = ["other:7b"]
        res = self.run_cli("--check")
        self.assertEqual(res.returncode, 2)
        self.assertIn("not found", res.stderr)

    def test_check_unreachable_returns_2(self):
        res = subprocess.run(
            [str(BIN), "--host", "http://127.0.0.1:1", "--check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 2)
        self.assertIn("unreachable", res.stderr)

    def test_draft_payload_strips_frontmatter_and_disables_thinking(self):
        res = self.run_cli(
            "--register", "ui",
            "--title", "Surface Maps",
            "--budget", "80",
            stdin="- Shows every shipped planet and moon texture.\n- Links each source.\n",
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.strip(), "Drafted passage in Claudio's voice.")
        self.assertEqual(len(self.server.requests), 1)
        path, payload = self.server.requests[0]
        self.assertEqual(path, "/api/chat")
        self.assertEqual(payload["model"], "qwen-writer:27b")
        self.assertFalse(payload["stream"])
        self.assertFalse(payload["think"])
        self.assertEqual(payload["options"]["temperature"], 0.3)
        system = payload["messages"][0]["content"]
        user = payload["messages"][1]["content"]
        self.assertIn("public-facing UI copy", system)
        self.assertIn("1. Write plainly.", system)
        self.assertNotIn("name: test", system)
        self.assertIn('Draft the UI copy for "Surface Maps". Cover these points:', user)
        self.assertIn("Keep the passage to about 80 words.", user)
        self.assertIn("Shows every shipped planet and moon texture.", user)

    def test_rewrite_mode_and_brief_file(self):
        brief = Path(self.tmp.name) / "draft.txt"
        brief.write_text("The module handles caching neatly.", encoding="utf-8")
        res = self.run_cli("--register", "docs", "--mode", "rewrite", "--brief", str(brief))
        self.assertEqual(res.returncode, 0, res.stderr)
        _, payload = self.server.requests[0]
        self.assertIn("You rewrite drafts of Markdown documentation", payload["messages"][0]["content"])
        self.assertEqual(payload["messages"][1]["content"], "The module handles caching neatly.")

    def test_raw_mode_and_inline_args(self):
        res = self.run_cli("--register", "instructions", "--raw", "Custom", "prompt")
        self.assertEqual(res.returncode, 0, res.stderr)
        _, payload = self.server.requests[0]
        self.assertIn("instruction files", payload["messages"][0]["content"])
        self.assertEqual(payload["messages"][1]["content"], "Custom prompt")

    def test_default_rules_are_the_writing_skill_found_through_a_symlink(self):
        link = Path(self.tmp.name) / "qwen-writer"
        link.symlink_to(BIN)
        res = self.run_cli("--mode", "rewrite", rules=False, bin=link, stdin="A draft.")
        self.assertEqual(res.returncode, 0, res.stderr)
        system = self.server.requests[0][1]["messages"][0]["content"]
        self.assertIn("1. Use the most plain vocabulary", system)
        self.assertIn('cited in the reference cards below as "core rule N"', system)
        self.assertNotIn("name: writing", system)
        self.assertFalse(system.split("\n\n", 1)[1].startswith("---"))

    def test_empty_brief_and_server_error_exit_2(self):
        res = self.run_cli(stdin="   \n")
        self.assertEqual(res.returncode, 2)
        self.assertIn("empty brief", res.stderr)

        self.server.fail_chat = True
        res = self.run_cli(stdin="- One fact.")
        self.assertEqual(res.returncode, 2)
        self.assertIn("failed to query ollama", res.stderr)


if __name__ == "__main__":
    unittest.main()
