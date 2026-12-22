"""Settings integration with a synchronous fake host and no hardware access."""
import unittest
from unittest.mock import Mock, patch
from aegis import network_page as page


class Host:
    def __init__(self):
        self.controls = Mock()
        self.wifi = Mock()
        self.rows = {}
        self.confirm = Mock()
        self.heading = Mock()
        self.note = Mock()
        self.feedback = Mock()
        self.refresh = Mock()

    def row(self, title, widget=None, detail=""):
        self.rows[title] = (widget, detail)

    def button(self, name, callback):
        return callback

    def run(self, work, done):
        done(work())


class NetworkPageTests(unittest.TestCase):
    def setUp(self):
        self.h = Host()
        self.h.controls.run.return_value = "eth0:ethernet:connected\nwlan0:wifi:connected"
        self.h.wifi.request.return_value = {"error": "Sem adaptador Wi-Fi."}

    def test_cable_still_usable_without_wifi_and_requires_confirmation(self):
        page.build(self.h, "network")
        self.h.note.assert_called_once_with("Sem adaptador Wi-Fi.")
        self.assertEqual(set(self.h.rows), {"eth0"})
        self.h.rows["eth0"][0]()
        self.h.confirm.assert_called_once()
        self.assertEqual(self.h.controls.run.call_count, 1)
        self.h.refresh.assert_not_called()
        self.h.confirm.call_args.args[1]()
        self.h.controls.run.assert_called_with("nmcli", "--wait", "3", "device", "disconnect", "eth0")
        self.h.refresh.assert_called_once()

    def test_only_current_safe_ethernet_names_can_be_changed(self):
        run = Mock(return_value="eth1:ethernet:disconnected\n--help:ethernet:disconnected\n"
                                "a;b:ethernet:connected\nwlan0:wifi:disconnected\n")
        self.assertEqual(page.ethernet(run), {"eth1": "disconnected"})
        for name, state in [("--help", "disconnected"), ("a;b", "connected"),
                            ("wlan0", "disconnected"), ("eth1", "connected")]:
            self.assertIn("error", page.change_ethernet(run, name, state))
        self.assertEqual(run.call_count, 5)
        self.assertNotIn("error", page.change_ethernet(run, "eth1", "disconnected"))
        run.assert_called_with("nmcli", "--wait", "3", "device", "connect", "eth1")
        run.side_effect = ["eth1:ethernet:disconnected", None]
        self.assertIn("error", page.change_ethernet(run, "eth1", "disconnected"))

    def test_wireless_actions_bound_to_selected_adapter(self):
        self.h.wifi.request.return_value = dict(device="wlan1", devices=["wlan1"], enabled=True,
            managed=True, hardware=True, connected=True, active="/active",
            networks=[dict(name="Sala", mode="wpa-psk", signal=70, active=True),
                      dict(name="Campus", mode="enterprise", signal=39, active=False)],
            saved=[dict(label="Perfil", available=True, active=True, uuid="u1", automatic=True)])
        page.build(self.h, "network")
        self.assertIsNone(self.h.rows["Campus"][0])
        self.h.wifi.request.return_value = {"message": "Concluído"}
        for title, expected in [("Sala", dict(action="disconnect", active="/active")),
                                ("Perfil", dict(action="forget", uuid="u1")),
                                ("wlan1", dict(action="radio", enabled=False))]:
            self.h.wifi.request.reset_mock()
            self.h.rows[title][0]()
            self.h.wifi.request.assert_not_called()
            self.h.confirm.call_args.args[1]()
            self.h.wifi.request.assert_called_once_with(dict(expected, device="wlan1", confirm=True))
        self.h.rows["Redes próximas"][0]()
        self.h.wifi.request.assert_called_with(dict(action="scan", device="wlan1"))

    def test_connection_clears_password_and_reports_failure(self):
        self.h.wifi.request.return_value = {"error": "Recusada"}
        page._send(self.h, action="connect", password="test-only", device="wlan0")
        self.assertNotIn("password", self.h.wifi.request.call_args.args[0])
        self.h.feedback.assert_called_once_with("Recusada")
        self.h.refresh.assert_not_called()

    def test_bluetooth_pairing_and_confirmed_power_change(self):
        self.h.controls.run.return_value = "  Powered: yes\n"
        self.h.controls.request.return_value = {"ok": True}
        with patch.object(page.Path, "is_file", return_value=True):
            page.build(self.h, "bluetooth")
        self.h.rows["Adaptador"][0]()
        self.h.controls.request.assert_not_called()
        self.h.confirm.call_args.args[1]()
        self.h.controls.request.assert_called_once_with(dict(action="bluetooth", value=False, confirm=True))
        self.h.rows["Dispositivos"][0]()
        self.h.controls.request.assert_called_with(dict(action="pair", value=True, confirm=True))
        self.h.controls.run.return_value = None
        self.h.rows.clear()
        page.build(self.h, "bluetooth")
        self.assertEqual(self.h.rows, {})
        self.assertIn("indisponível", self.h.note.call_args.args[0])
