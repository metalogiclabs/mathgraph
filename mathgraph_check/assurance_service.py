"""HTTP transport for the assurance ledger. Never execute uploaded subjects."""
from __future__ import annotations

import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from .assurance_store import Conflict, Store, encoded
from .casebook import parse
from .assurance_ui import HTML, SCRIPT, STYLE

MAX_BODY = 2_000_000


class AssuranceServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, store, admin_token):
        if not isinstance(admin_token, str) or len(admin_token) < 32:
            raise ValueError("use an admin token of at least 32 characters")
        self.store, self.admin_token = store, admin_token
        super().__init__(address, Handler)

    def get_request(self):
        sock, address = super().get_request()
        sock.settimeout(15)
        return sock, address


class Handler(BaseHTTPRequestHandler):
    server_version = "MathGraphAssurance/1"

    def log_message(self, *args):
        # Do not log credentials, project names or receipt data by default.
        pass

    def send(self, value, status=200, content_type="application/json; charset=utf-8"):
        body = (encoded(value) if content_type.startswith("application/json") else value).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def credential(self):
        value = self.headers.get("Authorization", "")
        if not value.startswith("Bearer ") or len(value) > 1000:
            raise PermissionError("Bearer credential required")
        return value[7:]

    def admin(self):
        if not hmac.compare_digest(self.credential(), self.server.admin_token):
            raise PermissionError("administrator credential required")

    def read_body(self):
        if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1:
            raise ValueError("one Content-Length required")
        length = int(self.headers["Content-Length"])
        if length <= 0 or length > MAX_BODY:
            raise ValueError("request body must be between 1 and 2000000 bytes")
        if self.headers.get_content_type() != "application/json":
            raise ValueError("application/json required")
        raw = self.rfile.read(length)
        if len(raw) != length:
            raise ValueError("incomplete request")
        return parse(raw)

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    def dispatch(self, post):
        try:
            url = urlsplit(self.path)
            parts = [unquote(p) for p in url.path.strip("/").split("/")]
            query = parse_qs(url.query)

            def param(key):
                values = query.get(key)
                if not values or len(values) != 1:
                    raise ValueError("one query value required: " + key)
                return values[0]

            if not post and url.path == "/health":
                return self.send({"service": "mathgraph-assurance", "schema": 1, "status": "ready"})
            if not post and url.path in ("/", "/app.js", "/style.css"):
                value, kind = {"/": (HTML, "text/html"), "/app.js": (SCRIPT, "text/javascript"),
                               "/style.css": (STYLE, "text/css")}[url.path]
                return self.send(value, content_type=kind + "; charset=utf-8")
            if parts[:3] != ["api", "v1", "projects"]:
                return self.send({"error": "not found"}, 404)
            store = self.server.store
            if len(parts) == 3:
                self.admin()
                if post:
                    body = self.read_body()
                    if not isinstance(body, dict) or set(body) != {"id", "title", "repository"}:
                        raise ValueError("expected project id, title and repository")
                    return self.send(store.create_project(body["id"], body["title"], body["repository"]), 201)
                return self.send({"projects": store.projects()})
            project = parts[3]
            if post and parts[4:] == ["credentials"]:
                self.admin()
                body = self.read_body()
                if body != {"rotate": True}:
                    raise ValueError("explicit credential rotation required")
                return self.send(store.rotate_project(project))
            store.authorize(project, self.credential(), write=post)
            route = parts[4:]
            if not post and route == ["refs"]:
                return self.send({"refs": store.refs(project)})
            if not post and route == ["compare"]:
                return self.send(store.compare(project, param("before"), param("after")))
            if not post and len(route) == 2 and route[0] == "events":
                return self.send(store.event(project, route[1]))
            if len(route) >= 2 and route[0] == "branches":
                branch = route[1]
                if not post and len(route) == 2:
                    revision = param("revision") if "revision" in query else None
                    return self.send(store.current(project, branch, revision))
                if not post and route[2:] == ["history"]:
                    return self.send({"events": store.history(project, branch)})
                if post and route[2:] == ["events"]:
                    return self.send(store.append(project, branch, self.read_body()), 201)
            return self.send({"error": "not found"}, 404)
        except PermissionError as exc:
            self.send({"error": str(exc)}, 403)
        except Conflict as exc:
            self.send({"error": str(exc)}, 409)
        except (ValueError, KeyError, TypeError, UnicodeError) as exc:
            self.send({"error": str(exc)[:400]}, 400)
        except Exception:
            self.send({"error": "service error; observation remains unresolved"}, 500)


def make_server(database, token, host="127.0.0.1", port=8766):
    return AssuranceServer((host, port), Store(database), token)
