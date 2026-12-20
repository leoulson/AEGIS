"""Optional NetworkManager D-Bus client. No subprocess, shell, key file or saved secrets in AEGIS."""
import os
import pwd
import re
from threading import Lock
import time
from uuid import uuid4

NM = "org.freedesktop.NetworkManager"
BASE = "/org/freedesktop/NetworkManager"
DEVICE = NM + ".Device"
WIRELESS = DEVICE + ".Wireless"
STORED = NM + ".Settings.Connection"
WIFI = "802-11-wireless"
SEC = WIFI + "-security"
PROPS = "org.freedesktop.DBus.Properties"
NO_RADIO = "Nenhum adaptador Wi-Fi detectado. No Raspberry Pi 1 Model B+, conecte um adaptador USB compatível."


class Problem(Exception):
    """Only messages authored here may be shown in the UI."""


class Bus:
    def __init__(self):
        try:
            from gi.repository import GLib, Gio
        except (ImportError, ValueError):
            raise Problem("Wi-Fi indisponível. Use o Python do sistema com python3-gi e NetworkManager.") from None
        self.gio = Gio
        self.variant = GLib.Variant
        self.error = GLib.Error
        try:
            self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        except GLib.Error:
            raise Problem("D-Bus do sistema indisponível.") from None

    def call(self, path, interface, method, signature=None, args=()):
        try:
            params = self.variant(signature, args) if signature else None
            result = self.bus.call_sync(NM, path, interface, method, params, None,
                                        self.gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,
                                        12000, None)
            return result.unpack()
        except self.error as error:
            kind = self.gio.DBusError.get_remote_error(error) or ""
            if kind.endswith(("AccessDenied", "PermissionDenied", "NotAuthorized")):
                raise Problem("Sem permissão. Confira as permissões da sessão no NetworkManager e no Polkit.") from None
            if kind.endswith(("ServiceUnknown", "NameHasNoOwner")):
                raise Problem("NetworkManager indisponível. Confira se o serviço está ativo.") from None
            raise Problem("O NetworkManager não concluiu a operação. Confira a rede e as permissões.") from None

    def props(self, path, interface):
        return self.call(path, PROPS, "GetAll", "(s)", (interface,))[0]

    def get(self, path, interface, name):
        return self.call(path, PROPS, "Get", "(ss)", (interface, name))[0]


def security(ap):
    flags = ap["RsnFlags"] | ap["WpaFlags"]
    if flags & (0x200 | 0x2000):
        return "enterprise"
    if ap["RsnFlags"] & 0x400:
        return "sae"
    if ap["RsnFlags"] & 0x100:
        return "wpa-psk"
    return "unsupported" if flags or ap["Flags"] & 1 else "open"


def ssid(raw):
    try:
        name = bytes(raw).decode("utf-8")
    except UnicodeError:
        return ""
    return name if name.isprintable() and name.strip() else ""


def profile(variant, name, mode, password, remember, hidden):
    if (not isinstance(name, str) or not name.strip() or not name.isprintable()
            or len(name.encode()) > 32 or mode not in ("open", "wpa-psk", "sae")
            or type(remember) is not bool or type(hidden) is not bool or not isinstance(password, str)):
        raise Problem("Confira o nome e o tipo de segurança da rede.")
    if mode == "open" and (password or remember):
        raise Problem("Use uma conexão temporária sem senha para rede aberta.")
    if mode == "wpa-psk" and not (8 <= len(password.encode()) <= 63 or re.fullmatch("[a-fA-F0-9]{64}", password)):
        raise Problem("Confira o comprimento da senha WPA2.")
    if mode == "sae" and not 1 <= len(password.encode()) <= 63:
        raise Problem("Confira a senha WPA3.")
    if "\x00" in password:
        raise Problem("Confira a senha.")
    user = pwd.getpwuid(os.getuid()).pw_name
    config = {
        "connection": {"id": variant("s", name), "type": variant("s", WIFI),
                       "uuid": variant("s", str(uuid4())), "autoconnect": variant("b", remember),
                       "permissions": variant("as", ["user:" + user + ":"])},
        WIFI: {"ssid": variant("ay", name.encode()), "mode": variant("s", "infrastructure"),
               "hidden": variant("b", hidden)},
        "ipv4": {"method": variant("s", "auto")},
        "ipv6": {"method": variant("s", "auto")},
    }
    if mode != "open":
        config[SEC] = {"key-mgmt": variant("s", mode), "psk": variant("s", password),
                       "proto": variant("as", ["rsn"])}
    return config


def adapters(bus):
    for path in bus.call(BASE, NM, "GetDevices")[0]:
        if bus.get(path, DEVICE, "DeviceType") == 2:
            yield path, bus.props(path, DEVICE)


def profiles(bus):
    result = {}
    for path in bus.call(BASE + "/Settings", NM + ".Settings", "ListConnections")[0]:
        try:
            data = bus.call(path, STORED, "GetSettings")[0]
            con = data["connection"]
            if con["type"] != WIFI or data[WIFI].get("mode", "infrastructure") != "infrastructure":
                continue
            if bus.get(path, STORED, "Unsaved"):
                continue
            result[con["uuid"]] = (path, con["id"], ssid(data[WIFI]["ssid"]), con.get("autoconnect", True))
        except (KeyError, Problem):
            continue  # Removed or inaccessible between listing and lookup.
    return result


def nearby(bus, wireless):
    entries = {}
    for path in wireless["AccessPoints"]:
        try:
            props = bus.props(path, NM + ".AccessPoint")
        except Problem:
            continue
        name = ssid(props["Ssid"])
        if not name:
            continue
        mode = security(props)
        active = path == wireless["ActiveAccessPoint"]
        key = (name, mode)
        entry = dict(name=name, mode=mode, signal=props["Strength"], active=active)
        if key not in entries or (active, entry["signal"]) > (entries[key][1]["active"], entries[key][1]["signal"]):
            entries[key] = (path, entry)
    return entries


def await_activation(bus, active):
    for _ in range(80):
        state = bus.get(active, NM + ".Connection.Active", "State")
        if state == 2:
            return
        if state in (3, 4):
            raise Problem("Conexão recusada. Confira a senha, o sinal e o tipo de segurança.")
        time.sleep(.5)
    raise Problem("Tempo de conexão esgotado. Atualize a lista para conferir a rede.")


class Wifi:
    def __init__(self, factory=Bus):
        self.factory = factory
        self.lock = Lock()

    def request(self, body):
        if not self.lock.acquire(False):
            return {"error": "Operação de Wi-Fi em andamento. Aguarde e atualize a lista."}
        try:
            return self.execute(self.factory(), body)
        except Problem as error:
            return {"error": str(error)}
        except (KeyError, ValueError, TypeError, OSError, OverflowError, RuntimeError, AttributeError):
            return {"error": "Não foi possível configurar o Wi-Fi. Confira o adaptador e o NetworkManager."}
        finally:
            self.lock.release()

    def execute(self, bus, body):
        action = body.get("action")
        fields = {
            "status": set(), "scan": set(), "radio": {"enabled", "confirm"},
            "disconnect": {"confirm", "active"}, "forget": {"uuid", "confirm"},
            "saved": {"uuid"}, "connect": {"name", "mode", "password", "remember", "hidden"}
        }
        if (action not in fields or set(body) != fields[action] | {"action", "device"}
                or not isinstance(body["device"], str)
                or ("confirm" in body and body["confirm"] is not True)):
            raise Problem("Pedido de rede inválido.")
        devices = dict(adapters(bus))
        if not devices:
            raise Problem(NO_RADIO)
        selected = next(((p, d) for p, d in devices.items() if d["Interface"] == body["device"]), None)
        if not selected:
            if action != "status":
                raise Problem("Adaptador ausente. Atualize a lista.")
            selected = max(devices.items(), key=lambda item: (item[1]["State"] == 100, item[1]["Managed"]))
        dev, info = selected
        enabled = bus.get(BASE, NM, "WirelessEnabled")
        hardware = bus.get(BASE, NM, "WirelessHardwareEnabled")
        if action == "radio":
            if type(body["enabled"]) is not bool or not hardware:
                raise Problem("Wi-Fi bloqueado pelo dispositivo. Confira o adaptador e o país da WLAN.")
            bus.call(BASE, PROPS, "Set", "(ssv)", (NM, "WirelessEnabled", bus.variant("b", body["enabled"])))
            return {"message": "Wi-Fi ativado." if body["enabled"] else "Wi-Fi desativado."}
        if action == "forget":
            item = profiles(bus).get(body["uuid"])
            if not item:
                raise Problem("Perfil Wi-Fi não encontrado.")
            bus.call(item[0], STORED, "Delete")
            return {"message": "Perfil removido do NetworkManager."}
        if action != "status" and not (enabled and hardware and info["Managed"]):
            raise Problem("Ative o Wi-Fi e confira se o NetworkManager gerencia o adaptador.")
        if action == "disconnect":
            if info["ActiveConnection"] == "/" or info["ActiveConnection"] != body["active"]:
                raise Problem("A conexão mudou. Atualize a lista.")
            bus.call(dev, DEVICE, "Disconnect")
            return {"message": "Desconexão solicitada."}
        if action == "saved":
            item = profiles(bus).get(body["uuid"])
            if not item or item[0] not in info["AvailableConnections"]:
                raise Problem("Rede salva indisponível neste adaptador.")
            active = bus.call(BASE, NM, "ActivateConnection", "(ooo)", (item[0], dev, "/"))[0]
            await_activation(bus, active)
            return {"message": "Conexão Wi-Fi estabelecida.", "connected": True}
        wireless = bus.props(dev, WIRELESS)
        if action == "scan":
            bus.call(dev, WIRELESS, "RequestScan", "(a{sv})", ({},))
            for _ in range(16):
                time.sleep(.4)
                if bus.get(dev, WIRELESS, "LastScan") != wireless["LastScan"]:
                    return {"message": "Busca concluída."}
            return {"message": "Busca solicitada. Atualize a lista em alguns segundos."}
        if action == "connect":
            name, mode = body["name"], body["mode"]
            remember = body["remember"]
            config = profile(bus.variant, name, mode, body["password"], remember, body["hidden"])
            ap = "/"
            if not body["hidden"]:
                found = nearby(bus, wireless).get((name, mode))
                if not found:
                    raise Problem("A rede ou a segurança mudou. Faça uma nova busca.")
                ap = found[0]
            options = {"persist": bus.variant("s", "memory" if remember else "volatile")}
            path, active, _ = bus.call(BASE, NM, "AddAndActivateConnection2", "(a{sa{sv}}ooa{sv})",
                                       (config, dev, ap, options))
            try:
                await_activation(bus, active)
            except Problem:
                try:
                    bus.call(path, STORED, "Delete")
                except Problem:
                    pass
                raise
            if remember:
                try:
                    bus.call(path, STORED, "Save")
                except Problem:
                    return {"message": "Conectado, mas o Linux não confirmou a gravação do perfil.", "connected": True}
            return {"message": "Conexão Wi-Fi estabelecida.", "connected": True}
        saved = profiles(bus)
        active = info["ActiveConnection"]
        current = bus.get(active, NM + ".Connection.Active", "Connection") if active != "/" else "/"
        networks = nearby(bus, wireless) if enabled and hardware and info["Managed"] else {}
        return dict(device=info["Interface"], devices=[d["Interface"] for d in devices.values()],
                    enabled=enabled, hardware=hardware, managed=info["Managed"], active=active,
                    connected=info["State"] == 100, state=info["State"],
                    networks=sorted((entry for _, entry in networks.values()),
                                    key=lambda row: (not row["active"], -row["signal"], row["name"])),
                    saved=[dict(uuid=key, label=label, name=name, active=path == current,
                                automatic=automatic, available=path in info["AvailableConnections"])
                           for key, (path, label, name, automatic) in saved.items()])
