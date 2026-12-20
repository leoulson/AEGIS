"""Exercise real GTK widgets on a virtual, keyboard-sized display."""
from pathlib import Path
import os
import sys
import platform
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aegis import native, library, study, updates, startup
from gi.repository import Gtk, GLib

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    db = root/"test.db"
    assert library.prepare(db, bundled=library.BUNDLED) == 63
    updater = updates.Updater(root/"updates", True)
    assert "gi.repository.WebKit2" not in sys.modules
    print("GTK", platform.machine(), "auto", startup.view(), flush=True)
    if os.environ.get("QEMU_CPU") == "arm1176":
        assert platform.machine() == "armv6l" and startup.view() == "native"
    if os.environ.get("QEMU_CPU") == "cortex-a7":
        assert platform.machine() == "armv7l" and startup.view() == "webkit"

    for safe in ("0", "1"):
        os.environ["AEGIS_SAFE"] = safe
        splash = native.splash()
        done = []
        def exercise():
            splash(1, "")
            win = next(w for w in Gtk.Window.list_toplevels() if isinstance(w, native.Window))
            assert win.get_mapped() and len(win.rows) == 63
            win.query.set_text("bronquiolite apneia")
            win.search(True)
            assert win.rows[0]["id"] == "pediatria.bronquiolite"
            win.open_row(0)
            assert "Bronquiolite" in win.text.get_buffer().props.text
            win.actions.get_children()[1].clicked()
            win.home()
            win.query.set_text("")
            win.filter.set_active(2)
            assert len(win.rows) == 60
            win.open_row(0)
            win.actions.get_children()[2].clicked()
            assert len(win.actions.get_children()) == 4
            win.home()
            calc = native.Calculator(win)
            f = calc.fields
            f["age"].set_text("60")
            f["weight"].set_text("20")
            f["dose"].set_text("15")
            f["frequency"].set_active(4)
            f["strength"].set_text("120")
            f["volume"].set_text("5")
            assert "12,5 mL" in calc.result()
            f["drug"].set_active(1)
            assert not f["dose"].get_text()
            f["frequency"].set_active(4)
            calc.reviewed.set_active(True)
            assert "300 mg" in calc.result()
            f["age"].set_text("61")
            assert not calc.reviewed.get_active()
            calc.destroy()
            done.append(True)
            win.destroy()
        limit = GLib.timeout_add_seconds(30, lambda: Gtk.main_quit() or False)
        assert native.main(db, updater, exercise, True) == 0 and done
        GLib.source_remove(limit)
        print("Janela, pesquisa, leitura, favoritos, flashcards e calculadora OK · seguro", safe, flush=True)
    assert "gi.repository.WebKit2" not in sys.modules
