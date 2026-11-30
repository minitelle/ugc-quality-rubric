import json
import pathlib
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import run  # noqa: E402


class LoadPromptTest(unittest.TestCase):
    def test_front_matter_is_removed(self):
        body = run.load_prompt(ROOT / "SKILL.md")
        self.assertNotIn("name:", body.splitlines()[0])
        self.assertTrue(body.startswith("You are"))


class EndToEndTest(unittest.TestCase):
    """Runs run.py against a local fake OpenAI-compatible server."""

    def test_request_shape_and_output(self):
        seen = {}

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers["Content-Length"])
                seen["path"] = self.path
                seen["auth"] = self.headers.get("Authorization")
                seen["body"] = json.loads(self.rfile.read(length))
                reply = json.dumps({"choices": [{"message": {"content": "FAKE REVIEW"}}]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(reply)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base_url = f"http://127.0.0.1:{server.server_port}/v1"
        result = subprocess.run(
            [sys.executable, str(ROOT / "run.py"), str(ROOT / "examples" / "listings" / "generic.txt"),
             "--base-url", base_url, "--model", "any-model"],
            capture_output=True, text=True, env={"LLM_API_KEY": "secret", "PATH": ""},
        )
        server.shutdown()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "FAKE REVIEW")
        self.assertEqual(seen["path"], "/v1/chat/completions")
        self.assertEqual(seen["auth"], "Bearer secret")
        self.assertEqual(seen["body"]["model"], "any-model")
        self.assertEqual(seen["body"]["messages"][0]["role"], "system")
        self.assertIn("**Verdict:**", seen["body"]["messages"][0]["content"])
        self.assertIn("Elevate your space", seen["body"]["messages"][1]["content"])


if __name__ == "__main__":
    unittest.main()
