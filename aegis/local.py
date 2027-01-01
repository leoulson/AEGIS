"""Loopback-only bridge. One random URL per application session."""
from contextlib import closing, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from secrets import token_urlsafe
import sqlite3
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from . import library, cards, lookup, study

ASSETS = {
    "index.html": "text/html",
    "brand.png": "image/png",
    "brand-light.png": "image/png",
    "library.js": "text/javascript",
    "control.js": "text/javascript",
    "control.css": "text/css",
    "wifi.js": "text/javascript",
    "wifi.css": "text/css",
    "notebook.js": "text/javascript",
    "study.js": "text/javascript",
    "study.css": "text/css",
    "medication-ui.js": "text/javascript",
    "medication-sources.js": "text/javascript",
    "medication-core.js": "text/javascript",
    "medication.css": "text/css",
    "vendor/icons.js": "text/javascript",
}


def catalog(path, args):
    offset = max(0, int(args.get("offset", "0")))
    category = args.get("category", "")
    saved = args.get("view") == "saved"
    with closing(library.connect(path)) as db:
        db.execute("BEGIN")
        categories = [r[0] for r in db.execute("SELECT DISTINCT category FROM documents ORDER BY category")]
        results = lookup.find(db, args.get("q", ""), 31, offset, category, saved)
        return {"categories": categories, "rows": results[:30], "more": len(results) > 30}


@contextmanager
def session(app, database, diagnostics, updater=None, power=None, wifi=None, controls=None):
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
            self.send_header("Content-Type", mime if mime.startswith("image/") else mime + "; charset=utf-8")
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
                if (endpoint not in ("favorite", "import", "update", "power", "study", "wifi", "control", "learning", "notebook", "practice", "clinical") or self.headers.get("Origin") != origin
                        or self.headers.get_content_type() != "application/json"):
                    return self.reply({}, 403)
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length <= (cards.LIMIT if endpoint == "import" else 16384):
                    return self.reply({}, 400)
                raw = self.rfile.read(length)
                if endpoint == "import":
                    try:
                        package = cards.decode(raw)
                        with library.exclusive(database.with_suffix(".lock")):
                            changed = library.import_cards(database, package)
                    except ValueError as error:
                        return self.reply({"error": str(error)}, 400)
                    return self.reply({"changed": changed})
                body = json.loads(raw)
                if not isinstance(body, dict):
                    return self.reply({}, 400)
                if endpoint == "learning":
                    from . import learning
                    if body == {"action": "export"}:
                        return self.reply(learning.export(database))
                    return self.reply({}, 400)
                if endpoint == "notebook":
                    from . import notebook
                    try:
                        return self.reply(notebook.change(database, body))
                    except ValueError as error:
                        return self.reply({"error": str(error)})
                if endpoint in ("practice", "clinical"):
                    from . import practice, clinical
                    try:
                        if endpoint == "clinical" and set(body) == {"id", "values"}:
                            return self.reply(dict(result=clinical.calculate(body["id"], body["values"])))
                        if endpoint == "practice":
                            if body.get("action") == "start" and set(body) <= {"action", "category", "limit", "errors", "focus"}:
                                return self.reply(practice.start(database, body.get("category", ""),
                                    body.get("limit", 5), body.get("errors", False), body.get("focus", False)))
                            if body.get("action") == "finish" and set(body) == {"action","session","answers","seconds"}:
                                return self.reply(practice.finish(database, body["session"], body["answers"], body["seconds"]))
                    except ValueError as error:
                        return self.reply({"error": str(error)})
                    return self.reply({}, 400)
                if endpoint == "control":
                    if controls is None:
                        return self.reply({}, 403)
                    return self.reply(controls.request(body))
                if endpoint == "wifi":
                    if wifi is None:
                        return self.reply({}, 403)
                    return self.reply(wifi.request(body))
                if endpoint == "study":
                    if body.get("action") == "verify-backup" and set(body) == {"action", "name"}:
                        from .recovery import inspect_backup
                        return self.reply(inspect_backup(database, body["name"]))
                    return self.reply(study.change(database, body))
                if endpoint == "power":
                    if power is None:
                        return self.reply({}, 403)
                    return self.reply(power.request(body))
                if endpoint == "update":
                    if updater is None or set(body) != {"action"}:
                        return self.reply({}, 400)
                    return self.reply(updater.request(body["action"]))
                library.favorite(database, body.get("id"), body.get("saved"))
                return self.reply({"ok": True})
            if endpoint == "learning":
                from . import learning
                if "q" in args:
                    with closing(library.connect(database)) as db:
                        return self.reply(learning.search_terms(db, args["q"]))
                return self.reply(learning.summary(database))
            if endpoint == "notebook":
                from . import notebook
                return self.reply(notebook.read(database))
            if endpoint == "practice":
                from . import practice
                return self.reply(practice.overview(database))
            if endpoint == "clinical":
                from . import clinical
                return self.reply(clinical.tools())
            if endpoint in ASSETS:
                return self.reply((app / endpoint).read_bytes(), mime=ASSETS[endpoint])
            if endpoint == "study":
                if args.get("page") == "backups":
                    from .recovery import backups
                    return self.reply(backups(database))
                return self.reply(study.read(database, args.get("page")))
            if endpoint == "books":
                return self.reply(catalog(database, args))
            if endpoint == "read":
                view = "sections" if args.get("structured") == "1" else "full"
                document = library.read(database, args.get("id"), view=view)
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
