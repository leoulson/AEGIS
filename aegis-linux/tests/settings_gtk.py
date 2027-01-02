"""Exercise the installed GTK controls in Xvfb, using temporary data and fake devices."""
from contextlib import ExitStack
import os
from pathlib import Path
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Event
import time
from types import SimpleNamespace
from unittest.mock import Mock, patch

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aegis import control, dashboard, device, hardware, library, panel, settings, updates, wifi


def wait_for(predicate, timeout=12):
    end = time.monotonic() + timeout
    while not predicate():
        if time.monotonic() >= end:
            raise AssertionError("Tempo excedido ao testar a central GTK")
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)
    if errors:
        raise errors.pop(0)


def settle():
    until = time.monotonic() + .15
    wait_for(lambda: time.monotonic() >= until)


def capture(window, prefix):
    folder = os.environ.get("AEGIS_SHOTS")
    if folder:
        path = Path(folder)
        path.mkdir(exist_ok=True, parents=True)
        w, h = window.get_size()
        frame = Gdk.pixbuf_get_from_window(window.get_window(), 0, 0, w, h)
        assert frame is not None
        frame.savev(str(path / f"{prefix}-{w}.png"), "png", [], [])


def descendants(widget):
    yield widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from descendants(child)


def find(container, kind, name):
    return next(w for w in descendants(container)
                if isinstance(w, kind) and w.get_accessible().get_name() == name)


def dialog_response(accept):
    """Exercise the real nested Gtk.Dialog.run loop and its cancellation path."""
    answers = []

    def answer():
        for dialog in Gtk.Window.list_toplevels():
            if isinstance(dialog, Gtk.MessageDialog) and dialog.get_visible():
                answers.append(accept)
                dialog.response(Gtk.ResponseType.ACCEPT if accept else Gtk.ResponseType.CANCEL)
                return False
        return True

    GLib.timeout_add(20, answer)
    return answers


def simulated(command, *args):
    assert command in control.TOOLS
    if command == "nmcli":
        return "eth0:ethernet:unavailable"
    if command == "bluetoothctl":
        return "Powered: yes"
    if command == "amixer":
        return "Simple mixer control 'Master',0" if args[0] == "scontrols" else "Playback [45%]"
    if command == "timedatectl":
        return "America/Sao_Paulo" if "Timezone" in args else "no"
    if command == "brightnessctl":
        return "panel,backlight,64,50%,128"
    return ""


def wireless(body):
    assert body["action"] in ("status", "scan")
    if body["action"] == "scan":
        return {"message": "Busca concluída."}
    return {
        "device": "wlan0", "devices": ["wlan0"], "enabled": True, "managed": True,
        "hardware": True, "active": "/test", "connected": True, "saved": [],
        "networks": [
            dict(name="Biblioteca", mode="wpa-psk", signal=95, active=True),
            dict(name="Sala de estudos", mode="sae", signal=75, active=False),
            dict(name="Visitantes", mode="open", signal=51, active=False),
        ]}


def exercise(root, mocks):
    database = root / "test.db"
    assert library.prepare(database, bundled=library.BUNDLED) == 153
    updater = updates.Updater(root / "updates", True)
    controls = control.Controls(database, folder=root / "prefs", run=simulated, image=root / "image")
    wireless_api = Mock(request=Mock(side_effect=wireless))
    executor = Mock()
    power = device.Power(updater, run=executor)
    mocks.enter_context(patch.object(device, "Power", return_value=power))
    mocks.enter_context(patch.object(control, "Controls", return_value=controls))
    mocks.enter_context(patch.object(wifi, "Wifi", return_value=wireless_api))
    mocks.enter_context(patch.object(panel, "system_status", return_value=("Wi-Fi", "6,2 GB livres")))
    mocks.enter_context(patch.object(settings, "machine", return_value=[("Arquitetura", "Teste GTK")]))
    mocks.enter_context(patch.object(hardware, "outputs", return_value=("pulse", {"fake": "HDMI"}, "fake")))
    mocks.enter_context(patch.object(hardware, "video", return_value={
        "current": ("HDMI-1", "800x480", "normal", "60.00"),
        "modes": ["800x480", "1280x720"], "rotations": ["normal", "inverted"]}))
    blocked = mocks.enter_context(patch.object(subprocess, "Popen", side_effect=AssertionError("Unexpected command")))

    win = dashboard.Dashboard(database, updater, safe=True)
    win.set_decorated(False)
    screen = win.get_screen()
    width, height = screen.get_width(), screen.get_height()
    win.resize(width, height)
    win.move(0, 0)
    win.show_all()
    settle()
    assert win.areas.get_visible_child_name() == "library" and win.center is None
    win.open_settings()
    center = win.center
    assert win.areas.get_visible_child_name() == "settings"

    def section(key):
        center.buttons[key].clicked()
        wait_for(lambda: not center.busy)
        settle()
        assert center.section == key and center.title.get_text() == settings.SECTIONS[key]
        assert center.body.get_children(), key
        assert win.get_size()[0] <= width and win.get_size()[1] <= height, (key, win.get_size())
        assert center.side.get_sensitive() and center.reload.get_sensitive()

    for key in settings.SECTIONS:
        section(key)
        if key == "appearance":
            capture(win, "settings")
        elif key == "network":
            assert any(isinstance(w, Gtk.Label) and w.get_text() == "Sala de estudos"
                       for w in descendants(center.body))
            capture(win, "network")
            find(center.body, Gtk.Button, "Buscar redes").clicked()
            wait_for(lambda: not center.busy)
            assert any(c.args[0]["action"] == "scan" for c in wireless_api.request.call_args_list)
        elif key == "storage":
            replies = dialog_response(True)
            find(center.body, Gtk.Button, "Criar cópia").clicked()
            wait_for(lambda: replies and not center.busy)
            saved = list(root.glob("backup-*.sqlite3"))
            assert len(saved) == 1 and library.inspect_db(saved[0]) == 153
            find(center.body, Gtk.Button, "Verificar").clicked()
            wait_for(lambda: not center.busy)
            assert "Cópia verificada · 153 documentos" in center.notice.get_text()
        print(f"GTK {width}x{height} · {key} OK", flush=True)

    # An operation must not block GTK, allow overlapping changes, or echo
    # details from a failing subprocess in the notice.
    gate = Event()
    late = Mock()
    def fail():
        gate.wait(3)
        raise OSError("sensitive-test-string")
    center.run(fail, late)
    assert center.busy and win.guard_exit()
    win.close_settings()
    center.open("network")
    assert win.areas.get_visible_child_name() == "settings" and center.section == "power"
    gate.set()
    wait_for(lambda: not center.busy)
    late.assert_not_called()
    assert center.notice.get_text() and "sensitive-test-string" not in center.notice.get_text()

    section("appearance")
    for name, key in [("Tema", "dark"), ("Tamanho dos menus", "120"), ("Tamanho do texto", "22")]:
        assert find(center.body, Gtk.ComboBoxText, name).set_active_id(key)
    next(w for w in descendants(center.body) if isinstance(w, Gtk.CheckButton)).set_active(True)
    center.apply_appearance.clicked()
    settle()
    assert panel.load_settings() == dict(theme="dark", scale=120, font=22, contrast=True)
    assert win.get_size()[0] <= width and win.get_size()[1] <= height
    win.keys(win, SimpleNamespace(keyval=Gdk.KEY_Escape, state=0))
    settle()
    assert win.areas.get_visible_child_name() == "library"
    win.keys(win, SimpleNamespace(keyval=Gdk.KEY_s, state=Gdk.ModifierType.MOD1_MASK))
    assert win.areas.get_visible_child_name() == "settings"
    center = win.center
    section("power")
    pending = root / ".local/state/aegis/video-pending"
    pending.parent.mkdir(parents=True, exist_ok=True)
    pending.touch()
    replies = dialog_response(False)
    find(center.body, Gtk.Button, "Reiniciar").clicked()
    wait_for(lambda: replies and not center.busy)
    assert pending.exists() and not updater.stopping
    executor.assert_not_called()
    updater.busy = True
    find(center.body, Gtk.Button, "Desligar").clicked()
    wait_for(lambda: not center.busy)
    executor.assert_not_called()
    assert "atualização" in center.notice.get_text()
    updater.busy = False
    replies = dialog_response(True)
    find(center.body, Gtk.Button, "Desligar").clicked()
    wait_for(lambda: replies and updater.stopping and not pending.exists())
    settle()
    assert executor.call_count == 1 and executor.call_args.args[0][-1] == "poweroff"
    blocked.assert_not_called()
    assert not errors
    print("Acessibilidade, retorno e confirmação de energia simulada OK", flush=True)


if __name__ == "__main__":
    # PyGObject routes callback exceptions to sys.excepthook instead of re-raising.
    errors = []
    signal.alarm(90)
    with TemporaryDirectory() as tmp, ExitStack() as mocks:
        mocks.enter_context(patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, AEGIS_WATCH="1"))
        mocks.enter_context(patch.object(sys, "excepthook", lambda _, err, tb: errors.append(err.with_traceback(tb))))
        exercise(Path(tmp), mocks)
    signal.alarm(0)
