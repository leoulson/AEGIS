"""Test migration from the published numeric version to a signed alpha in a sandbox."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

PREVIOUS = "f8532c20c6af5d120a5c58bbc9243674445ae5835808e5e0233b485db9dd6099"


def upgrade(media, home):
    # The released 0.4.9 updater accepts only numeric versions. Verify the
    # alpha separately with the trusted image, then run its normal --upgrade.
    from aegis import library, recovery, updates, __version__
    env = dict(os.environ, HOME=str(home), XDG_DATA_HOME=str(home / "data"),
               XDG_CONFIG_HOME=str(home / "config"), AEGIS_VIEW="native", DISPLAY=":0")
    previous = media / "previous.zip"
    if sha256(previous.read_bytes()).hexdigest() != PREVIOUS:
        raise RuntimeError("Unexpected 0.4.9 package")
    with ZipFile(previous) as archive:
        archive.extractall(home / "previous")
    launcher = home / "previous/aegis-linux/aegis.py"
    app = home / "data/aegis-prototipo"
    db = home / "data/catalog.db"
    key = "pediatria.bronquiolite"

    def run(*args):
        subprocess.run([sys.executable, "-I", "-B", *args], env=env, check=True, timeout=180)

    run(launcher, "--db", db, "--install")
    run("-c", """import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from aegis import library, __version__
if __version__ != "0.4.9":
    raise RuntimeError("Expected previous installation")
db = Path(sys.argv[2])
library.prepare(db, bundled=library.BUNDLED)
library.favorite(db, sys.argv[3], True)""", app, db, key)
    raw = (media / "update.json").read_bytes()
    updates.verify_signature(raw, (media / "update.sig").read_bytes(), key=(media / "test.pem").read_bytes())
    info = json.loads(raw, object_pairs_hook=updates.unique_fields)
    if info["version"] != __version__ or __version__ != "0.5.0-alpha":
        raise RuntimeError("Unexpected edition")
    try:
        updates.verify(b"incomplete", info)
    except ValueError:
        pass
    else:
        raise RuntimeError("Truncated package accepted")
    package = media / updates.PACKAGE
    updates.verify(package.read_bytes(), info)
    with ZipFile(package) as archive:
        archive.extractall(home / "alpha")
    run(home / "alpha/aegis-linux/aegis.py", "--db", db, "--upgrade")
    installed = subprocess.check_output([sys.executable, "-I", "-B", app / "aegis.py", "--version"],
                                        env=env, text=True, timeout=60).strip()
    if installed != __version__ or not any(x["automatic"] for x in recovery.backups(db)):
        raise RuntimeError("Missing update or automatic backup")
    if library.prepare(db, bundled=library.BUNDLED) != 153 or not library.read(db, key, view="text")["saved"]:
        raise RuntimeError("Migration failed")
    source = recovery.trial_source(app, installed)
    restored, _ = recovery.rollback(app, source)
    if restored != "0.4.9" or not library.read(db, key, view="text")["saved"]:
        raise RuntimeError("Rollback did not preserve the favorite")
    print("AEGIS-LAB UPGRADE PASS 0.4.9->0.5.0-alpha->0.4.9 signed=test invalid_package=rejected")


if __name__ == "__main__":
    sys.path.insert(0, str(Path.home() / ".local/share/aegis-prototipo"))
    with TemporaryDirectory(prefix="aegis-media-") as temp:
        upgrade(Path(sys.argv[1]).resolve(), Path(temp))
