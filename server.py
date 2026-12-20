import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from auth import is_authorized
from providers import ProviderError, call_provider, get_provider_configs, public_provider
from router import select_provider
from settings import load_settings
from storage import Database

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"


def make_handler(database, providers, settings):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlparse(self.path).path
            if path != "/api/health" and not self.authorized():
                return
            if path == "/api/health":
                self.send_json(200, {"status": "ok"})
            elif path == "/api/providers":
                self.send_json(
                    200,
                    [public_provider(provider) for provider in providers],
                )
            elif path == "/api/runs":
                self.send_json(200, database.list_runs())
            elif path.startswith("/api/runs/"):
                self.get_run(path)
            elif path in {"/", "/index.html"}:
                self.serve_static("index.html")
            elif path in {"/tutorial", "/tutorial/"}:
                self.serve_static("tutorial.html")
            elif path.startswith("/static/"):
                self.serve_static(path.removeprefix("/static/"))
            else:
                self.send_json(404, {"error": "Nicht gefunden."})

        def do_POST(self):
            if not self.authorized():
                return
            path = urlparse(self.path).path
            if path == "/api/runs":
                self.create_run()
            else:
                self.send_json(404, {"error": "Nicht gefunden."})

        def authorized(self):
            if is_authorized(self.headers.get("Authorization"), settings):
                return True
            self.send_json(
                401,
                {"error": "Authentifizierung erforderlich."},
                headers={"WWW-Authenticate": 'Basic realm="ki-router"'},
            )
            return False

        def create_run(self):
            try:
                payload = self.read_json()
            except ValueError as error:
                self.send_json(400, {"error": str(error)})
                return
            task = payload.get("task")
            if not isinstance(task, str) or not task.strip():
                self.send_json(400, {"error": "task ist erforderlich."})
                return
            task = task.strip()
            requested = payload.get("provider")
            selection = select_provider(task, providers)
            category = selection["category"]
            if requested:
                config = next(
                    (provider for provider in providers if provider["name"] == requested),
                    None,
                )
                if not config or not config["configured"]:
                    self.send_json(400, {"error": "Provider ist nicht verfügbar."})
                    return
            else:
                config = next(
                    provider
                    for provider in providers
                    if provider["name"] == selection["provider"]
                )
            run = database.create_run(task, config["name"], category)
            try:
                result = call_provider(config, task)
                run = database.update_run(run["id"], "completed", result=result)
            except ProviderError as error:
                run = database.update_run(run["id"], "failed", error=str(error))
            self.send_json(200, run)

        def get_run(self, path):
            run_id = path.rsplit("/", 1)[-1]
            if not run_id.isdigit():
                self.send_json(404, {"error": "Nicht gefunden."})
                return
            run = database.get_run(int(run_id))
            if not run:
                self.send_json(404, {"error": "Nicht gefunden."})
                return
            self.send_json(200, run)

        def read_json(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError as error:
                raise ValueError("Ungültiger Content-Length-Header.") from error
            if length <= 0 or length > 1_000_000:
                raise ValueError("Ungültiger Request-Body.")
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValueError("Ungültiges JSON.") from error
            if not isinstance(payload, dict):
                raise ValueError("JSON-Objekt erwartet.")
            return payload

        def send_json(self, status, payload, headers=None):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def serve_static(self, filename):
            target = (STATIC_DIR / filename).resolve()
            static_root = STATIC_DIR.resolve()
            if target != static_root and static_root not in target.parents:
                self.send_json(404, {"error": "Nicht gefunden."})
                return
            if not target.is_file():
                self.send_json(404, {"error": "Nicht gefunden."})
                return
            body = target.read_bytes()
            content_type = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            if target.suffix == ".html":
                content_type += "; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return Handler


def main():
    settings = load_settings()
    database = Database(ROOT / "data" / "app.db")
    providers = get_provider_configs(settings)
    handler = make_handler(database, providers, settings)
    port = int(settings.get("PORT", "8000"))
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    server.daemon_threads = True
    print(f"WebApp: http://127.0.0.1:{port}")
    print(f"API-Tutorial: http://127.0.0.1:{port}/tutorial")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
