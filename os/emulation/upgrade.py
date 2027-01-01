"""Offline upgrade using a temporary home, previous launcher and throwaway key."""
from hashlib import sha256
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

PREVIOUS = "8a8f32c5feda871f3a74a329de0733f58bb6245edc21a0fb7b0ac92727dffa77"


def upgrade(media, home):
    # The launcher and its staging --check only see this temporary prefix.
    os.environ.update(HOME=str(home), XDG_DATA_HOME=str(home / "data"),
                      XDG_CONFIG_HOME=str(home / "config"), AEGIS_VIEW="native", DISPLAY=":0")
    previous = media / "previous.zip"
    if sha256(previous.read_bytes()).hexdigest() != PREVIOUS:
        raise RuntimeError("Unexpected 0.4.8 package")
    with ZipFile(previous) as archive:
        archive.extractall(home / "previous")
    launcher = home / "previous/aegis-linux/aegis.py"
    sys.path.insert(0, str(launcher.parents[1]))
    from aegis import __version__, library, recovery, updates
    if __version__ != "0.4.8":
        raise RuntimeError("Expected old client")
    app = home / "data/aegis-prototipo"
    db = home / "data/catalog.db"
    subprocess.run([sys.executable, "-I", "-B", launcher, "--db", db, "--install"],
                   check=True, timeout=120)
    library.prepare(db, bundled=library.BUNDLED)
    key = "pediatria.bronquiolite"
    library.favorite(db, key, True)
    # Change the key *path* in this isolated test process only. The real key
    # policy and signature checks are unchanged. Never install test keys in /etc.
    updates.PUBLIC_KEY = media / "test.pem"
    bad = home / "bad"
    shutil.copytree(media, bad)
    (bad / updates.PACKAGE).write_bytes(b"incomplete")
    try:
        updates.offline_update(bad)
    except ValueError:
        pass
    else:
        raise RuntimeError("Truncated archive accepted")
    sys.argv = [str(app / "aegis.py"), "--db", str(db), "--update-from", str(media)]
    try:
        runpy.run_path(sys.argv[0], run_name="__main__")
    except SystemExit as exc:
        if exc.code != 0:
            raise RuntimeError("Failed offline update") from exc
    installed = subprocess.check_output([sys.executable, "-I", "-B", app / "aegis.py", "--version"],
                                        text=True, timeout=60).strip()
    if installed != "0.4.9" or not any(x["automatic"] for x in recovery.backups(db)):
        raise RuntimeError("Missing update or automatic backup")
    source = recovery.trial_source(app, installed)
    restored, _ = recovery.rollback(app, source)
    if restored != "0.4.8" or not library.read(db, key, view="text")["saved"]:
        raise RuntimeError("Rollback did not preserve the favorite")
    print("AEGIS-LAB UPGRADE PASS 0.4.8->0.4.9->0.4.8 signed=test invalid_package=rejected")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="aegis-media-") as temp:
        upgrade(Path(sys.argv[1]).resolve(), Path(temp))
