"""Run the graphical smoke test against a temporary database."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from aegis import device, library, local, updates, __version__


def offline(name, limit):
    raise OSError("Offline test")

with TemporaryDirectory() as temporary:
    database = Path(temporary) / "test.db"
    library.prepare(database, bundled=library.BUNDLED)
    status = {"versao": __version__, "acervo": "Íntegro", "documentos": library.inspect_db(database), "erros": []}
    updater = updates.Updater(Path(temporary) / "settings", True, download=offline)
    power = device.Power(updater, run=lambda *a, **kw: None)  # Never submit a real power request.
    with local.session(ROOT / "app", database, lambda: status, updater, power) as url:
        result = subprocess.run(["node", str(ROOT / "tests/verify-interface.cjs")],
                                env=dict(os.environ, AEGIS_TEST_URL=url))
        sys.exit(result.returncode)
