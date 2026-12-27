"""Exercise the GTK study organizer and reading position on a temporary catalog."""
import os
from pathlib import Path
import signal
import sys
import tempfile
import time
from types import SimpleNamespace

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aegis import dashboard, library, study, updates


def children(widget):
    yield widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            yield from children(child)


def settle():
    until = time.monotonic() + 0.2
    while time.monotonic() < until:
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)
    if errors:
        raise errors[0]


def answer(action):
    def respond():
        dialog = next((d for d in Gtk.Window.list_toplevels()
                       if isinstance(d, Gtk.Dialog) and d.get_mapped()), None)
        if dialog is None:
            return True
        try:
            action(list(children(dialog)))
        except Exception as error:
            errors.append(error)
            dialog.response(Gtk.ResponseType.CANCEL)
        else:
            dialog.response(Gtk.ResponseType.ACCEPT)
        return False
    GLib.timeout_add(25, respond)


def organize(widgets):
    entry = next(w for w in widgets if isinstance(w, Gtk.Entry))
    entry.set_text("Estudo")
    next(w for w in widgets if isinstance(w, Gtk.CheckButton)).set_active(True)


def shortcuts(widgets):
    combo = next(w for w in widgets if isinstance(w, Gtk.ComboBoxText))
    assert combo.set_active_id("saved")


def folder(widgets):
    combo = next(w for w in widgets if isinstance(w, Gtk.ComboBoxText))
    combo.set_active(2)
    assert combo.get_active_text() == "Estudo"


def exercise(root):
    db = root / "study.db"
    library.prepare(db, bundled=library.BUNDLED)
    win = dashboard.Dashboard(db, updates.Updater(root / "settings", True), safe=True)
    win.set_decorated(False)
    win.show_all()
    settle()
    win.show_catalog(0, "Pediatria")
    win.open_row(0)
    settle()
    adj = win.scroll.get_vadjustment()
    span = adj.get_upper() - adj.get_page_size()
    assert span > 0
    adj.set_value(span * .5)
    settle()
    answer(organize)
    win.actions.get_children()[2].clicked()
    settle()
    win.show_home()
    settle()
    item = study.read(db, "organizer")["items"][0]
    assert item["review"] and item["folder"] == "Estudo" and item["saved"]
    assert abs(item["position"] - .5) < .05, item
    win.suggest.clicked()
    assert 0 < len(win.rows) <= 3
    assert all(r["category"] == "Pediatria" and r["id"] != item["id"] for r in win.rows)
    win.navigation[4].clicked()
    assert [r["id"] for r in win.rows] == [item["id"]]
    win.show_home()
    answer(shortcuts)
    win.edit_button.clicked()
    settle()
    assert study.read(db, "settings")["shortcuts"][0] == "saved"
    win.keys(win, SimpleNamespace(keyval=Gdk.KEY_1, state=Gdk.ModifierType.MOD1_MASK))
    assert win.mode == 1
    answer(folder)
    win.folder_button.clicked()
    settle()
    assert win.folder == "Estudo" and len(win.rows) == 1
    win.open_row(0)
    settle()
    ratio = adj.get_value() / (adj.get_upper() - adj.get_page_size())
    assert abs(ratio - .5) < .05, ratio
    assert win.get_size()[0] <= win.get_screen().get_width()
    win.destroy()
    settle()


if __name__ == "__main__":
    errors = []
    def report(cls, err, tb):
        errors.append(err.with_traceback(tb))
        sys.__excepthook__(cls, err, tb)

    sys.excepthook = report
    signal.alarm(40)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["XDG_CONFIG_HOME"] = tmp
        exercise(Path(tmp))
    signal.alarm(0)
    print("GTK · pastas, revisão, posição de leitura, sugestões e atalhos OK")
