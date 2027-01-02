"""Exercise first render, confirmation and live GTK on the installed ARMv6 app."""
from pathlib import Path
import os
import runpy
import sys
import tempfile
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

app = Path.home()/".local/share/aegis-prototipo/aegis.py"
with tempfile.TemporaryDirectory() as tmp:
    stage = Path(tmp)/"stage"
    pulse = Path(tmp)/"pulse"
    os.environ.update(AEGIS_STAGE=str(stage), AEGIS_SAFE="1", AEGIS_WATCH="1", AEGIS_CLASSIC="0",
                      AEGIS_CONFIRM="1", GDK_RENDERING="image", GDK_GL="disable")
    sys.argv = [str(app), "--kiosk", "--db", str(Path(tmp)/"smoke.db")]
    signals = []
    # Observe the installed updater from launch, including the period before PAINT.
    sys.path.insert(0, str(app.parent))
    from aegis.updates import Updater
    from aegis import recovery
    # Exercise the installed Linux binding on ARM and the image filesystem.
    with tempfile.TemporaryDirectory(dir=app.parent.parent) as scratch:
        active, new, old = (Path(scratch)/name for name in ("app", "next", "app-anterior-test"))
        for folder, version in ((active, "before"), (new, "after")):
            folder.mkdir()
            (folder/"manifest.json").write_text(version)
        recovery.arm(new, old, active)
        recovery.exchange(new, active, old)
        assert (active/"manifest.json").read_text() == "after"
        assert (old/"manifest.json").read_text() == "before"
        assert recovery.trial_source(active, "0.5.0-alpha") == old
        print("ARMv6 · troca atômica de diretórios e vínculo com a versão anterior OK")
    request = Updater.request
    ticks = []

    def observe(self, action):
        if action == "tick":
            ticks.append(pulse.exists())
        return request(self, action)

    Updater.request = observe

    def check():
        if not stage.exists():
            return True
        for window in Gtk.Window.list_toplevels():
            if window.get_mapped() and hasattr(window, "rows") and window.rows:
                if stage.read_text() == "PAINT" and not signals:
                    assert window.is_modern and not pulse.exists()
                    assert window.logo.get_pixbuf().get_width() == 132 and window.logo.get_mapped()
                    assert not ticks
                    window.confirm_button.clicked()
                    assert ticks == [True]
                    assert stage.read_text() == "READY" and window.confirm_button is None
                    assert len(window.rows) <= 3 and not window.center
                    window.open_settings()
                    assert window.center.section == "appearance"
                    window.close_settings()
                    window.show_catalog()
                    assert len(window.rows) == 153
                    window.show_home()
                    signals.append(pulse.stat().st_mtime_ns)
                elif signals and pulse.stat().st_mtime_ns != signals[0]:
                    signals.append("alive")
                    window.close()
                    return False
        return True

    GLib.timeout_add(300, check)
    GLib.timeout_add_seconds(85, lambda: Gtk.main_quit() or False)
    try:
        runpy.run_path(str(app), run_name="__main__")
    except SystemExit as result:
        assert result.code == 0
    finally:
        Updater.request = request
    assert len(signals) == 2
    print("ARMv6 · configurações, início, catálogo, 153 documentos, PAINT, confirmação, READY, pulso GTK e saída OK")
