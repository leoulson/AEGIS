"""Build the Linux archive and its update metadata together, from a clean checkout."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aegis import __version__, library, local, updates


def sources():
    paths = set(library.BUNDLED)
    paths.update(ROOT / "aegis-linux/app" / name for name in local.ASSETS)
    for name in ("README.md", ".github/workflows/aegis-linux.yml", "content/demo.json",
                 "content/exemplo-fichas.json", "aegis-linux/app/vendor/LICENSE-lucide",
                 "aegis-linux/aegis.py", "aegis-linux/package.py", "aegis-linux/LEIA-ME.md",
                 "aegis-linux/VALIDACAO.md", "aegis-linux/origem.json", "aegis-linux/perfil-pi2.json",
                 "aegis-linux/tests/browser.py", "aegis-linux/tests/medication.test.cjs",
                 "aegis-linux/tests/verify-interface.cjs"):
        paths.add(ROOT / name)
    for pattern in ("aegis/*.py", "tests/test_*.py", "aegis-linux/tests/test_*.py"):
        paths.update(ROOT.glob(pattern))
    return sorted(paths)


def build():
    output = ROOT / "downloads"
    output.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        bundle = Path(temp) / updates.PACKAGE
        meta = Path(temp) / "update.json"
        with ZipFile(bundle, "w") as archive:
            for path in sources():
                if path.is_symlink():
                    raise ValueError(path)
                entry = ZipInfo(path.relative_to(ROOT).as_posix())
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
        data = bundle.read_bytes()
        info = dict(version=__version__, size=len(data), sha256=sha256(data).hexdigest())
        updates.available(json.dumps(info))
        updates.verify(data, info)
        meta.write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
        bundle.replace(output / bundle.name)
        meta.replace(output / meta.name)
        print(meta.name, info)


if __name__ == "__main__":
    build()
