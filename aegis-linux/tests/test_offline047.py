"""Exercise the loopback API across offline use and a simulated reconnect."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request, build_opener

from test_launcher import SOURCE, aegis


class OfflineSessionTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.db = root / "catalog.db"
        aegis.library.prepare(self.db, bundled=aegis.library.BUNDLED)
        self.opener = build_opener(ProxyHandler({}))
        key = patch.object(aegis.updates, "PUBLIC_KEY", root / "absent.pem")
        key.start()
        self.addCleanup(key.stop)
        self.calls = []
        self.entered = Event()
        self.release = Event()
        self.addCleanup(self.release.set)
        self.updater = aegis.updates.Updater(root / "updates", True, self.download)

    def download(self, name, limit):
        self.calls.append(name)
        if len(self.calls) == 1:
            raise OSError("offline")
        self.entered.set()
        if not self.release.wait(5):
            raise OSError("simulated reconnect exceeded timeout")
        return json.dumps(dict(version=aegis.__version__, size=1, sha256="0" * 64)).encode()

    def request(self, endpoint, **fields):
        base = self.session_url.rsplit("/", 1)[0] + "/"
        origin = "http://" + urlsplit(base).netloc
        data = json.dumps(fields).encode() if fields else None
        req = Request(base + endpoint, data, {"Origin": origin, "Content-Type": "application/json"})
        with self.opener.open(req, timeout=3) as response:
            return json.load(response)

    def settled(self):
        deadline = monotonic() + 5
        while monotonic() < deadline:
            state = self.request("update", action="status")
            if not state["busy"]:
                return state
            sleep(.01)
        self.fail("Updater remained busy")

    def test_reviews_do_not_trigger_updates_or_get_replayed_when_online(self):
        with patch("aegis.reviews.time", return_value=1800000000), \
                aegis.local.session(SOURCE / "app", self.db, dict, self.updater) as self.session_url:
            for signal in ("tick", "online"):
                self.assertFalse(self.request("update", action=signal)["busy"])
            card = self.request("study?page=reviews")["queue"][0]
            key = card["id"]
            self.request("study", action="open", id=key)
            self.request("study", action="position", id=key, position=.45)
            result = self.request("study", action="grade", id=key, digest=card["digest"], grade="again")
            self.assertEqual(result["interval"], 600)
            self.assertEqual(self.calls, [])

            self.request("update", action="check")
            self.assertTrue(self.settled()["retry"])
            self.assertEqual(self.calls, ["update.json"])
            self.request("update", action="online")
            try:
                self.assertTrue(self.entered.wait(3))
                for signal in ("online", "tick", "online"):
                    self.assertTrue(self.request("update", action=signal)["busy"])
                self.assertEqual(self.request("study?page=history")[0]["id"], key)
                self.assertEqual(self.request("study?page=reviews")["today"], 1)
            finally:
                self.release.set()
            state = self.settled()
            self.assertFalse(state["retry"] or state["pending"] or state["auto"])
            self.assertEqual(state["github"], "connected")
            self.assertFalse(self.request("update", action="online")["busy"])
            self.assertEqual(self.calls, ["update.json", "update.json"])

        # Reopen the same database without any update bridge, exactly when due.
        with patch("aegis.reviews.time", return_value=result["due_at"]), \
                aegis.local.session(SOURCE / "app", self.db, dict) as self.session_url:
            summary = self.request("study?page=reviews")
            self.assertEqual((summary["due"], summary["queue"][0]["id"]), (1, key))
            self.assertEqual(sum(c["attempts"] for c in summary["categories"]), 1)
            self.assertEqual(self.request("study", action="open", id=key)["position"], .45)
