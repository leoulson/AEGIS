"""Exercise real GTK widgets on a virtual, keyboard-sized display."""
from pathlib import Path
import os
import sys
import platform
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from aegis import native, library, study, updates, startup
from gi.repository import Gtk, GLib, Gdk
from aegis import panel
from types import SimpleNamespace

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.environ["XDG_CONFIG_HOME"] = str(root/"config")
    db = root/"test.db"
    assert library.prepare(db, bundled=library.BUNDLED) == 63
    updater = updates.Updater(root/"updates", True)
    assert "gi.repository.WebKit2" not in sys.modules
    print("GTK", platform.machine(), "auto", startup.view(), flush=True)
    if os.environ.get("QEMU_CPU") == "arm1176":
        assert platform.machine() == "armv6l" and startup.view() == "native"
    if os.environ.get("QEMU_CPU") == "cortex-a7":
        assert platform.machine() == "armv7l" and startup.view() == "webkit"

    for safe, classic in (("1", "0"), ("1", "1"), ("0", "0")):
        os.environ.update(AEGIS_SAFE=safe, AEGIS_CLASSIC=classic)
        splash = native.splash()
        done = []
        def exercise():
            splash(1, "")
            win = next(w for w in Gtk.Window.list_toplevels() if isinstance(w, native.Window))
            assert win.get_mapped() and (1 <= len(win.rows) <= 3 if win.is_modern else len(win.rows) == 63)
            assert win.is_modern == (classic == "0")
            assert win.logo.get_pixbuf().get_width() == (132 if win.is_modern else 88)
            if win.is_modern:
                mark = win.logo if win.side.get_visible() else win.small_logo
                assert mark.get_mapped() and mark.get_pixbuf().get_width() >= 88
                x, y = mark.translate_coordinates(win, 0, 0)
                assert 0 <= x <= 24 and 0 <= y <= 20, (x,y)
                assert win.cover.get_pixbuf() is not None
                assert all(image.get_pixbuf() is not None for image in win.icons.values())
                assert win.stack.get_visible_child_name() == "home"
                assert len(win.specialties) == 12 and len(win.recent.get_children()) > 0
                assert win.get_size()[0] <= win.get_screen().get_width()
                assert win.get_size()[1] <= win.get_screen().get_height()
                if os.environ.get("AEGIS_SHOTS"):
                    folder = Path(os.environ["AEGIS_SHOTS"])
                    folder.mkdir(exist_ok=True)
                    w, h = win.get_size()
                    shot = Gdk.pixbuf_get_from_window(win.get_window(), 0, 0, w, h)
                    prefix = "home" if safe == "1" else "dark"
                    shot.savev(str(folder/f"{prefix}-{w}.png"), "png", [], [])
                    # The home page now uses dark ink on paper in the light theme.
                    x, y = win.banner.translate_coordinates(win, 12, 18)
                    pos = y * shot.get_rowstride() + x * shot.get_n_channels()
                    color = tuple(shot.get_pixels()[pos:pos+3])
                    print("Dashboard", w, h, prefix, "header", color, flush=True)
                    assert (min(color) > 205 if prefix == 'home' else max(color) < 125), color
                win.specialties["Pediatria"].clicked()
                assert len(win.rows) == 5 and all(r["category"] == "Pediatria" for r in win.rows)
                win.show_home()
                win.recent.get_children()[0].clicked()
                assert win.stack.get_visible_child_name() == "reader"
                win.home()
                assert win.stack.get_visible_child_name() == "home"
                assert win.recent_heading.get_text() == "Leituras recentes"
                win.navigation[1].clicked()
                assert win.mode == 1
                win.show_catalog()
                win.query.set_text("zzznada")
                win.query.emit("activate")
                assert not win.rows and win.empty.get_visible()
                win.keys(win, SimpleNamespace(keyval=Gdk.KEY_k, state=Gdk.ModifierType.CONTROL_MASK))
                assert win.query.get_text() == "zzznada"
                win.theme_btn.clicked()
                win.bigger.clicked()
                assert panel.load_settings() == win.theme
                if safe == "1":
                    assert win.theme == {"theme":"dark", "font":18}
                else:
                    assert win.theme == {"theme":"light", "font":20}
                win.toggle_side()
                win.toggle_side()
            win.query.set_text("bronquiolite apneia")
            win.search(True)
            assert win.rows[0]["id"] == "pediatria.bronquiolite"
            win.open_row(0)
            assert "Bronquiolite" in win.text.get_buffer().props.text
            win.actions.get_children()[1].clicked()
            win.home()
            win.query.set_text("")
            if win.is_modern:
                win.show_home()
                win.navigation[2].clicked()
            else:
                win.filter.set_active(2)
            assert len(win.rows) == 60 and not any("answer" in item for item in win.rows)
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
        limit = GLib.timeout_add_seconds(60, lambda: Gtk.main_quit() or False)
        assert native.main(db, updater, exercise, True) == 0 and done
        GLib.source_remove(limit)
        print("Janela, pesquisa, leitura, favoritos, flashcards e calculadora OK · seguro", safe, "clássico", classic, flush=True)
    assert "gi.repository.WebKit2" not in sys.modules
