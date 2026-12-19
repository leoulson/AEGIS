"""Fake NetworkManager only. Never change networking on the machine running the tests."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from test_launcher import aegis
from aegis import wifi


class Network:
    variant = staticmethod(lambda kind, value: value)

    def __init__(self):
        self.enabled = True
        self.connected = False
        self.last = 1
        self.saved = False
        self.activates = True
        self.calls = []
        self.devices = ["/eth", "/wlan"]

    def get(self, path, interface, name):
        return {"DeviceType": 2 if path == "/wlan" else 1, "WirelessEnabled":self.enabled,
                "WirelessHardwareEnabled":True, "State":2 if self.activates else 4,
                "LastScan":self.last, "Connection":"/profile", "Unsaved":False}[name]

    def props(self, path, interface):
        if interface == wifi.DEVICE:
            return dict(Interface="wlan0", Managed=True, State=100 if self.connected else 30,
                        ActiveConnection="/active" if self.connected else "/", AvailableConnections=["/profile"])
        if interface == wifi.WIRELESS:
            return dict(ActiveAccessPoint="/ap" if self.connected else "/", LastScan=self.last,
                        AccessPoints=["/ap","/weak","/open","/corporate"])
        name, strength, flags = {"/ap":("Clínica",85,256), "/weak":("Clínica",33,256),
                                 "/open":("Visitas",48,0), "/corporate":("Campus",67,512)}[path]
        return dict(Ssid=name.encode(), Strength=strength, RsnFlags=flags, WpaFlags=0, Flags=int(bool(flags)))

    def call(self, path, interface, method, signature=None, args=()):
        self.calls.append(method)
        if method == "GetDevices":
            return (self.devices,)
        if method == "ListConnections":
            return (["/ethernet"] + (["/profile"] if self.saved else []),)
        if method == "GetSettings":
            return ({"connection":{"type": wifi.WIFI if path=="/profile" else "802-3-ethernet",
                                   "id":"Clínica", "uuid":path[1:]}, wifi.WIFI:{"ssid":"Clínica".encode()}},)
        if method == "RequestScan":
            self.last += 1
        elif method == "Set":
            self.enabled = args[2]
        elif method == "AddAndActivateConnection2":
            self.persist = args[-1]["persist"]
            self.connected = self.activates
            return "/profile","/active",{}
        elif method == "ActivateConnection":
            self.connected = True
            return ("/active",)
        elif method == "Save":
            self.saved = True
        elif method == "Disconnect":
            self.connected = False
        elif method == "Delete":
            self.saved = self.connected = False
        else:
            raise AssertionError(method)
        return ()


class WifiTests(unittest.TestCase):
    def setUp(self):
        self.nm = Network()
        self.wifi = wifi.Wifi(lambda:self.nm)
        self.params = dict(name="Clínica", hidden=False, mode="wpa-psk", password="test-only", remember=True)

    def send(self, action, **args):
        return self.wifi.request(dict(action=action,device="wlan0",**args))

    @patch("aegis.wifi.time.sleep")
    def test_scan_sort_and_connect(self, sleep):
        self.assertIn("message", self.send("scan"))
        state = self.send("status")
        self.assertEqual([x["signal"] for x in state["networks"]],[85,67,48])
        self.assertEqual(state["devices"], ["wlan0"])
        self.assertTrue(self.send("connect",**self.params)["connected"])
        self.assertEqual(self.nm.persist, "memory")
        self.assertTrue(self.nm.saved)
        self.assertNotIn(self.params["password"],json.dumps(self.send("status")))
        self.assertNotIn("GetSecrets",self.nm.calls)
        self.assertIn("error",self.send("disconnect",active="/wrong",confirm=True))
        self.assertIn("message",self.send("disconnect",active="/active",confirm=True))
        self.assertTrue(self.send("saved",uuid="profile")["connected"])
        self.assertIn("error",self.send("forget",uuid="ethernet",confirm=True))
        self.assertIn("error",self.send("forget",uuid="profile",confirm=False))
        self.assertIn("message",self.send("forget",uuid="profile",confirm=True))
        self.assertFalse(self.nm.saved)

    def test_temporary_hidden_and_open(self):
        for args in [dict(self.params,hidden=True,name="Oculta",mode="sae",remember=False),
                     dict(self.params,name="Visitas",mode="open",password="",remember=False)]:
            self.assertTrue(self.send("connect",**args)["connected"])
            self.assertEqual(self.nm.persist,"volatile")
            self.assertFalse(self.nm.saved)

    def test_security_change_and_invalid_input(self):
        for data in [dict(mode="open",password="",remember=False), dict(mode="enterprise"),
                     dict(password="x"), dict(hidden=True,name="á"*17), dict(remember=1),
                     dict(name="Campus"), dict(extra=True)]:
            self.assertIn("error",self.send("connect",**dict(self.params,**data)))
        self.assertNotIn("AddAndActivateConnection2",self.nm.calls)

    def test_bad_password_is_not_returned_or_saved(self):
        self.nm.activates = False
        result = self.send("connect",**self.params)
        self.assertIn("error",result)
        self.assertNotIn("test-only",str(result))
        self.assertNotIn("Save",self.nm.calls)
        self.assertIn("Delete",self.nm.calls)

    def test_radio_off_absent_and_busy(self):
        self.assertIn("error", self.send("radio",enabled=False))
        self.send("radio",enabled=False,confirm=True)
        self.assertFalse(self.send("status")["enabled"])
        self.assertIn("error",self.send("connect",**self.params))
        self.send("radio",enabled=True,confirm=True)
        self.assertTrue(self.send("status")["enabled"])
        self.nm.devices=["/eth"]
        self.assertIn("USB", self.send("status")["error"])
        with self.wifi.lock:
            self.assertIn("andamento",self.send("scan")["error"])

    def test_endpoint_requires_local_origin(self):
        with TemporaryDirectory() as tmp, aegis.local.session(
                Path(tmp), Path(tmp)/"db", lambda:{}, wifi=self.wifi) as url:
            target = url.rsplit("/",1)[0]+"/wifi"
            body = json.dumps(dict(action="radio",device="wlan0",enabled=False,confirm=True)).encode()
            headers = {"Content-Type":"application/json","Origin":"https://example.org"}
            with self.assertRaises(HTTPError) as failure:
                urlopen(Request(target,body,headers),timeout=3)
            self.assertEqual(failure.exception.code,403)
            self.assertTrue(self.nm.enabled)
            headers["Origin"]="http://"+urlsplit(url).netloc
            with urlopen(Request(target,body,headers),timeout=3) as response:
                self.assertIn("message", json.load(response))
            self.assertFalse(self.nm.enabled)
