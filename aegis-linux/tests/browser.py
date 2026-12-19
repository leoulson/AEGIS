"""Run the graphical smoke test against a temporary database."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent))
from aegis import device, library, local, updates, wifi, __version__
from test_wifi import Network
from test_controls import Simulated
from aegis import control
from test_updates import archive, manifest
import json


def offline(name, limit):
    raise OSError("Offline test")

with TemporaryDirectory() as temporary:
    database = Path(temporary) / "test.db"
    library.prepare(database, bundled=library.BUNDLED)
    def status():
        report = {}
        count = library.inspect_db(database, report=report)
        return {"versao": __version__, "acervo": "Verificado", "documentos": count,
                "pacotes": report, "erros": []}
    updater = updates.Updater(Path(temporary) / "settings", True, download=offline)
    power = device.Power(updater, run=lambda *a, **kw: None)  # Never submit a real power request.
    simulated = Network()
    package = archive()
    checks = []
    def release(name, limit):
        if name == "update.json":
            checks.append(name)
            return json.dumps(manifest(package, __version__ if len(checks) == 1 else "9.0.0")).encode()
        assert name == updates.PACKAGE
        return package
    direct = updates.Updater(Path(temporary) / "direct", False, release)
    controls = control.Controls(database, Path(temporary), Simulated(), Path(temporary)/"image")
    with local.session(ROOT / "app", database, status, updater, power, wifi.Wifi(lambda: simulated), controls) as url, \
            local.session(ROOT / "app", database, status, direct) as extracted:
        result = subprocess.run(["node", str(ROOT / "tests/verify-interface.cjs")],
                                env=dict(os.environ, AEGIS_TEST_URL=url, AEGIS_DIRECT_URL=extracted))
        if not result.returncode:
            assert direct.reopen and direct.pending[0] == "9.0.0"
        sys.exit(result.returncode)
