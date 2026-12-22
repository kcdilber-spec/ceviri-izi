"""Yalnız 127.0.0.1 üzerinde çalışan inceleme ekranı. Kimlik doğrulama yoktur."""
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

from . import report, store
from .analyze import analyze
from .model import ProjectError, load

def make_server(project_path, log_path, port=8765, context_mode="onceki"):
    token = secrets.token_urlsafe(24)

    class Handler(BaseHTTPRequestHandler):
        def _host_ok(self):
            port_now = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port_now}", f"localhost:{port_now}")

        def _page(self, status=200, message=""):
            try:
                project = load(project_path)
                result = store.attach(analyze(project, context_mode), store.read(log_path))
                nonce = secrets.token_urlsafe(12)
                body = report.html(project, result, token=token, nonce=nonce, message=message)
            except (ProjectError, OSError) as exc:
                self.send_error(500, "Proje okunamadi", str(exc))
                return
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if not self._host_ok():
                return self.send_error(403)
            if self.path.split("?")[0] != "/":
                return self.send_error(404)
            self._page()

        def do_POST(self):
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return self.send_error(400)
            if not self._host_ok() or self.path != "/review":
                return self.send_error(403)
            if not 0 < length <= 20000:
                return self.send_error(413)
            form = {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode("utf-8", "replace")).items()}
            if not secrets.compare_digest(form.get("token", "").encode(), token.encode()):
                return self.send_error(403)
            try:
                result = analyze(load(project_path), context_mode)
                store.append(log_path, result, form.get("card_id", ""), form.get("reviewer", ""),
                             form.get("decision", ""), form.get("note", ""), form.get("effect") or None)
            except (ProjectError, OSError) as exc:
                return self._page(400, "Kaydedilmedi: " + str(exc))
            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.token = token
    return server
