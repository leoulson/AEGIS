"""Device integration, with no real power commands."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from test_launcher import aegis

updates = aegis.updates


class DeviceTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)
        self.up = updates.Updater(self.path, True)
        self.system = Mock()
        self.power = aegis.device.Power(self.up, self.system)

    def test_confirmation_is_bound_to_action_and_single_use(self):
        begin = self.power.request({"action": "poweroff"})
        self.system.assert_not_called()
        self.assertIn("error", self.power.request({"action": "reboot", **begin}))
        self.assertIn("error", self.power.request({"action": "poweroff", **begin}))
        with self.assertRaises(ValueError):
            self.power.request({"action": "hibernate"})
        with patch.object(aegis.device, "monotonic", return_value=0):
            expired = self.power.request({"action": "reboot"})
        with patch.object(aegis.device, "monotonic", return_value=31):
            self.assertIn("error", self.power.request({"action": "reboot", **expired}))
        self.system.assert_not_called()

    def test_power_never_during_upgrade(self):
        self.up.busy = True
        self.assertIn("error", self.power.request({"action": "reboot"}))
        self.up.busy = False
        begin = self.power.request({"action": "reboot"})
        self.up.pending = ("1.0.0", b"")
        self.assertIn("error", self.power.request({"action": "reboot", **begin}))
        self.system.assert_not_called()

    @patch.object(Path, "is_file", return_value=True)
    def test_denied_then_confirmed(self, _):
        for cmd in ("poweroff", "reboot"):
            self.system.side_effect = OSError() if cmd == "poweroff" else None
            begin = self.power.request({"action": cmd})
            result = self.power.request({"action": cmd, **begin})
            self.assertIn("error" if cmd == "poweroff" else "ok", result)
            self.assertEqual(self.system.call_args.args[0], ["/usr/bin/systemctl", "--no-ask-password",
                                                           "--no-block", cmd])
        self.assertFalse(self.up.request("check")["busy"])

    def test_log_survives_reopening_and_tolerates_corruption(self):
        for i in range(25):
            updates.record(self.path, "Instalação", f"1.0.{i}")
        rows = updates.Updater(self.path, True).request("status")["history"]
        self.assertEqual(len(rows), 20)
        self.assertEqual(rows[0]["version"], "1.0.24")
        (self.path / "history.json").write_text("corrupt")
        self.assertEqual(self.up.request("status")["history"], [])

    def test_reconnect_does_not_enable_network_by_itself(self):
        self.up.download = Mock()
        self.up.request("online")
        self.up.download.assert_not_called()
        self.up.retry = True
        self.up.next_check = float("inf")
        with patch.object(updates, "Thread") as worker:
            self.assertTrue(self.up.request("online")["busy"])
            worker.return_value.start.assert_called_once()

    @unittest.skipUnless(os.getenv("GITHUB_REPOSITORY", "").lower() == "leoulson/aegis"
                         and os.getenv("GITHUB_EVENT_NAME") == "pull_request",
                         "Real GitHub download only in project PR checks")
    def test_real_public_update_channel(self):
        # Exercise the installed client's fixed HTTPS endpoints. Never run the payload.
        with patch.object(updates, "__version__", "0.0.0"):
            self.up._check()
        result = self.up.request("status")
        self.assertTrue(result["pending"], result["message"])
        release, data = self.up.pending
        print("HTTPS main", release, len(data), updates.sha256(data).hexdigest())
