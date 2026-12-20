import base64
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from auth import is_authorized
from providers import extract_text, get_provider_configs, public_provider
from router import categorize, select_provider
from server import make_handler
from settings import read_env_file
from storage import Database


class SettingsTests(unittest.TestCase):
    def test_read_env_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            path.write_text("A=1\n# comment\nB=\"two\"\ninvalid\n", encoding="utf-8")
            self.assertEqual(read_env_file(path), {"A": "1", "B": "two"})


class RouterTests(unittest.TestCase):
    def test_mock_fallback(self):
        providers = get_provider_configs({})
        selection = select_provider("Schreibe Python Code", providers)
        self.assertEqual(selection["provider"], "mock")
        self.assertEqual(selection["category"], "coding")

    def test_research_provider(self):
        providers = get_provider_configs(
            {"MISTRAL_API_KEY": "m", "OPENAI_API_KEY": "o"}
        )
        selection = select_provider("Recherchiere aktuelle Web Informationen", providers)
        self.assertEqual(selection["provider"], "openai")
        self.assertEqual(selection["category"], "research")

    def test_coding_provider(self):
        providers = get_provider_configs(
            {"MISTRAL_API_KEY": "m", "OPENAI_API_KEY": "o"}
        )
        selection = select_provider("Schreibe Python Code", providers)
        self.assertEqual(selection["provider"], "mistral")
        self.assertEqual(categorize("Schreibe Python Code"), "coding")


class AuthTests(unittest.TestCase):
    def test_basic_auth(self):
        settings = {"APP_USER": "user", "APP_PASSWORD": "pass"}
        header = "Basic " + base64.b64encode(b"user:pass").decode("ascii")
        self.assertTrue(is_authorized(header, settings))
        self.assertFalse(is_authorized("Basic invalid", settings))
        self.assertTrue(is_authorized(None, {}))


class StorageTests(unittest.TestCase):
    def test_run_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Database(Path(directory) / "app.db")
            run = database.create_run("Hallo", "mock", "general")
            self.assertEqual(run["status"], "pending")
            updated = database.update_run(run["id"], "completed", result="Fertig")
            self.assertEqual(updated["status"], "completed")
            self.assertEqual(updated["result"], "Fertig")
            self.assertEqual(len(database.list_runs()), 1)


class ProviderTests(unittest.TestCase):
    def test_extract_openai_text(self):
        data = {"choices": [{"message": {"content": "Antwort"}}]}
        self.assertEqual(extract_text(data), "Antwort")

    def test_extract_anthropic_text(self):
        data = {"content": [{"type": "text", "text": "Claude Antwort"}]}
        self.assertEqual(extract_text(data), "Claude Antwort")

    def test_public_provider_hides_key(self):
        providers = get_provider_configs({"MISTRAL_API_KEY": "secret"})
        public = public_provider(providers[0])
        self.assertNotIn("api_key", public)
        self.assertTrue(public["configured"])


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        database = Database(Path(self.tempdir.name) / "app.db")
        providers = get_provider_configs({})
        handler = make_handler(database, providers, {})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.tempdir.cleanup()

    def request_json(self, path, method="GET", payload=None):
        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers=headers,
            method=method,
        )
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    def test_health(self):
        status, data = self.request_json("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")

    def test_mock_run(self):
        status, run = self.request_json(
            "/api/runs", method="POST", payload={"task": "Hallo"}
        )
        self.assertEqual(status, 200)
        self.assertEqual(run["status"], "completed")
        self.assertEqual(run["provider"], "mock")
        self.assertIn("Mock-Antwort", run["result"])
        status, fetched = self.request_json(f"/api/runs/{run['id']}")
        self.assertEqual(status, 200)
        self.assertEqual(fetched["id"], run["id"])

    def test_tutorial_page(self):
        with urllib.request.urlopen(self.base_url + "/tutorial") as response:
            content = response.read().decode("utf-8")
        self.assertIn("API-Tutorial", content)

    def test_invalid_task(self):
        with self.assertRaises(urllib.error.HTTPError) as context:
            self.request_json("/api/runs", method="POST", payload={"task": ""})
        self.assertEqual(context.exception.code, 400)


if __name__ == "__main__":
    unittest.main()
