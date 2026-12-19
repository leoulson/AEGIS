"""Exercise the actual GTK window and private HTML view on an Xvfb display."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gtk, GLib, WebKit2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from aegis import control, desktop, library, local, updates, __version__


def run(temp):
    database = temp / "test.db"
    library.prepare(database, bundled=library.BUNDLED)
    marker = temp / "image-version"
    marker.write_text(__version__)
    controls = control.Controls(database, temp, lambda *args: None, marker)
    updater = updates.Updater(temp / "updates", True, lambda *args: b"")
    done = []
    def finish(view, result):
        try:
            value = view.evaluate_javascript_finish(result).to_string()
            if value == "ready":
                done.append(True)
                view.get_toplevel().destroy()
        except GLib.Error as exc:
            print(exc, flush=True)
    def poll():
        windows = [w for w in Gtk.Window.list_toplevels() if isinstance(w.get_child(),WebKit2.WebView)]
        if windows and not done:
            view = windows[0].get_child()
            view.evaluate_javascript("""
              (() => {
                const first = document.querySelector('#control-dialog[open]');
                const finish = first?.querySelector('.ctl-primary');
                if (finish) { finish.click(); return 'setup'; }
                return !first && document.querySelector('#control-dialog .ctl-primary') && document.querySelectorAll('.book').length === 30 &&
                  document.querySelector('#show-control')?.hidden === false ? 'ready' : 'loading';
              })()
            """, -1, None, None, None, finish)
        return not done
    GLib.timeout_add(400, poll)
    GLib.timeout_add_seconds(45, lambda: Gtk.main_quit() or False)
    with local.session(ROOT/"app", database, lambda: {"erros":[]}, updater, controls=controls) as url:
        assert desktop.main(url, "kiosk") == 0
    assert done and controls.settings()["setup"], "Interface ou assistente indisponível"
    print("GTK + WebKitGTK · assistente e catálogo local OK")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run(Path(tmp))
