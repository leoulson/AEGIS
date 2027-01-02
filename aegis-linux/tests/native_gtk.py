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
    assert library.prepare(db, bundled=library.BUNDLED) == 153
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
            assert win.get_mapped() and (1 <= len(win.rows) <= 3 if win.is_modern else len(win.rows) == 153)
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
                assert len(win.specialties) == 30 and len(win.recent.get_children()) > 0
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
            assert len(win.rows) == 150 and not any("answer" in item for item in win.rows)
            win.open_row(0)
            win.actions.get_children()[2].clicked()
            assert len(win.actions.get_children()) == 5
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
            if win.is_modern:
                def key(symbol):
                    assert win.keys(win, SimpleNamespace(keyval=symbol, state=0))

                key(Gdk.KEY_F7)
                work = win.areas.get_visible_child()
                assert len(work.tools) == 18
                for tool in work.tools:
                    assert work.picker.set_active_id(tool["id"])
                    for widget in work.fields.values():
                        assert not (widget.get_text() if isinstance(widget, Gtk.Entry) else widget.get_active_id())
                work.picker.set_active_id("imc")
                for field, value in (("age", "30"), ("height", "180"), ("weight", "72")):
                    work.fields[field].set_text(value)
                work.fields["weight"].emit("activate")
                assert "22,22 kg/m²" in work.result.get_text()
                work.fields["weight"].set_text("70")
                assert not work.result.get_text()
                key(Gdk.KEY_Escape)
                assert win.areas.get_visible_child_name() == "library"
                key(Gdk.KEY_F6)
                work = win.areas.get_visible_child()
                if safe == "1":
                    from aegis import notebook
                    def edit_note():
                        dlg = next(w for w in Gtk.Window.list_toplevels()
                                   if isinstance(w, Gtk.Dialog) and w.get_title() == "Meu caderno")
                        def widgets(item):
                            yield item
                            if isinstance(item, Gtk.Container):
                                for child in item.get_children():
                                    yield from widgets(child)
                        try:
                            fields = list(widgets(dlg))
                            note = next(w for w in fields if isinstance(w, Gtk.TextView))
                            note.get_buffer().set_text("Revisar a ficha")
                            goal = next(w for w in fields if isinstance(w, Gtk.SpinButton))
                            goal.set_value(8)
                            highlight = next(w for w in fields if isinstance(w, Gtk.Entry)
                                             and w.get_accessible().get_name() == "Destaque")
                            highlight.set_text("Ponto principal")
                            dlg.response(Gtk.ResponseType.ACCEPT)
                            def export_note():
                                dlg.response(1)
                                GLib.idle_add(lambda: dlg.response(Gtk.ResponseType.CLOSE))
                                return False
                            GLib.idle_add(export_note)
                        except Exception:
                            dlg.response(Gtk.ResponseType.CLOSE)
                            raise
                        return False
                    GLib.idle_add(edit_note)
                    next(b for b in work.footer.get_children()
                         if isinstance(b, Gtk.Button) and b.get_label() == "Meu caderno").clicked()
                    saved = notebook.read(db)
                    assert saved["goal"] == 8 and saved["items"][0]["note"] == "Revisar a ficha"
                    assert saved["items"][0]["highlight"] == "Ponto principal" and len(saved["week"]) == 7
                    assert "Revisar a ficha" in next(root.glob("caderno-*.txt")).read_text(encoding="utf-8")
                work.begin.clicked()
                assert len(work.questions) == 5
                key(Gdk.KEY_b)
                key(Gdk.KEY_Return)
                assert work.index == 1
                key(Gdk.KEY_Left)
                assert work.index == 0 and work.answers[0] == 1
                for _ in range(4):
                    key(Gdk.KEY_Right)
                work.next.clicked()
                assert work.timer is None and work.grade["total"] == 5
                assert work.grade["items"][0]["selected"] == 1
                assert len(work.grade["items"][0]["reasons"]) == 3
                key(Gdk.KEY_Escape)
                assert win.areas.get_visible_child_name() == "library"
                key(Gdk.KEY_F8)
                work = win.areas.get_visible_child()
                work.report(30)
                work.csv()
                assert list(root.glob("desempenho-*.csv"))
                work.training()
                assert work.area.get_active_id() == "@focus"
                key(Gdk.KEY_Escape)
                assert win.areas.get_visible_child_name() == "library"
            done.append(True)
            win.destroy()
        limit = GLib.timeout_add_seconds(60, lambda: Gtk.main_quit() or False)
        assert native.main(db, updater, exercise, True) == 0 and done
        GLib.source_remove(limit)
        print("Janela, pesquisa, leitura, favoritos, flashcards e calculadora OK · seguro", safe, "clássico", classic, flush=True)
    assert "gi.repository.WebKit2" not in sys.modules
