"""Exercise the installed launcher's own startup marker and shutdown on ARMv6."""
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
    os.environ.update(AEGIS_STAGE=str(stage), AEGIS_SAFE="0")
    sys.argv = [str(app), "--kiosk", "--db", str(Path(tmp)/"smoke.db")]
    done = []

    def check():
        if not stage.exists() or stage.read_text() != "READY":
            return True
        for window in Gtk.Window.list_toplevels():
            if window.get_mapped() and hasattr(window, "rows") and len(window.rows) == 63:
                done.append(True)
                window.close()
                return False
        return True

    GLib.timeout_add(300, check)
    try:
        runpy.run_path(str(app), run_name="__main__")
    except SystemExit as result:
        assert result.code == 0
    assert done
    print("ARMv6 · lançador instalado, abertura de 63 documentos e saída OK")
