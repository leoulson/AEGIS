"""Loopback-only bridge. One random URL per application session."""
from contextlib import closing, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from secrets import token_urlsafe
import sqlite3
from threading import Thread
from unicodedata import normalize, combining
from urllib.parse import parse_qs, urlsplit

from . import library

ASSETS = {
    "index.html": "text/html",
    "library.js": "text/javascript",
    "medication-ui.js": "text/javascript",
    "medication-sources.js": "text/javascript",
    "medication-core.js": "text/javascript",
    "medication.css": "text/css",
    "vendor/icons.js": "text/javascript",
}


def fold(value):
    return "".join(c for c in normalize("NFD", value.casefold()) if not combining(c))


def catalog(path, args):
    offset = max(0, int(args.get("offset", "0")))
    category = args.get("category", "")
    saved = args.get("view") == "saved"
    with closing(library.connect(path)) as db:
        db.create_function("fold", 1, fold)
        categories = [r[0] for r in db.execute("SELECT DISTINCT category FROM documents ORDER BY category")]
        rows = db.execute("""
            SELECT d.id,title,category,source,reviewed,f.id IS NOT NULL AS saved
            FROM documents d LEFT JOIN favorites f ON d.id=f.id
            WHERE (?='' OR category=?) AND (?=0 OR f.id IS NOT NULL)
              AND (?='' OR instr(fold(title || ' ' || category || ' ' || source || ' ' || body),?)>0)
            ORDER BY title,d.id LIMIT 31 OFFSET ?""",
            (category, category, saved, args.get("q", ""), fold(args.get("q", "")), offset))
        results = [dict(row) for row in rows]
        return {"categories": categories, "rows": results[:30], "more": len(results) > 30}


@contextmanager
def session(app, database, diagnostics):
    prefix = "/" + token_urlsafe(24) + "/"

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Keep the session URL and search terms out of logs.

        def setup(self):
            super().setup()
            self.connection.settimeout(5)

        def reply(self, data, status=200, mime="application/json"):
            if mime == "application/json":
                data = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                             "base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(data)

        def handle_request(self):
            parts = urlsplit(self.path)
            if self.headers.get("Host") != host or not parts.path.startswith(prefix):
                return self.reply({}, 404)
            endpoint = parts.path[len(prefix):]
            args = {k: v[0] for k, v in parse_qs(parts.query).items()}
            if self.command == "POST":
                if (endpoint != "favorite" or self.headers.get("Origin") != origin
                        or self.headers.get_content_type() != "application/json"):
                    return self.reply({}, 403)
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length <= 16384:
                    return self.reply({}, 400)
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    return self.reply({}, 400)
                library.favorite(database, body.get("id"), body.get("saved"))
                return self.reply({"ok": True})
            if endpoint in ASSETS:
                return self.reply((app / endpoint).read_bytes(), mime=ASSETS[endpoint])
            if endpoint == "books":
                return self.reply(catalog(database, args))
            if endpoint == "read":
                document = library.read(database, args.get("id"))
                return self.reply(document, 200 if document else 404)
            if endpoint == "status":
                return self.reply(diagnostics())
            self.reply({}, 404)

        def do_GET(self):
            try:
                self.handle_request()
            except (ValueError, OverflowError, UnicodeError):
                self.reply({}, 400)
            except (sqlite3.Error, OSError, RuntimeError):
                self.reply({}, 503)

        do_POST = do_GET

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        host = "127.0.0.1:" + str(server.server_port)
        origin = "http://" + host
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield origin + prefix + "index.html"
        finally:
            server.shutdown()
            thread.join()
