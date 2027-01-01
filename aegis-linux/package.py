"""Build the Linux archive and its update metadata together, from a clean checkout."""
from hashlib import sha256
import json
import argparse
import subprocess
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
    for name in ("README.md", "aegis-linux/NOVIDADES.txt", ".github/workflows/aegis-linux.yml", "content/demo.json",
                 "content/exemplo-fichas.json", "aegis-linux/app/vendor/LICENSE-lucide",
                 "aegis-linux/aegis.py", "aegis-linux/package.py", "aegis-linux/LEIA-ME.md",
                 "aegis-linux/VALIDACAO.md", "aegis-linux/origem.json", "aegis-linux/perfil-pi1-b-plus.json",
                 "aegis-linux/tests/settings_gtk.py", "aegis-linux/tests/native_gtk.py", "aegis-linux/tests/study_gtk.py", "aegis-linux/tests/gtk.py", "aegis-linux/tests/browser.py", "aegis-linux/tests/medication.test.cjs",
                 "aegis-linux/tests/verify-interface.cjs"):
        paths.add(ROOT / name)
    for pattern in ("aegis/*.py", "tests/test_*.py", "aegis-linux/tests/test_*.py"):
        paths.update(ROOT.glob(pattern))
    return sorted(paths)


def build(sign_key=None, public_key=None):
    if public_key and not sign_key:
        raise ValueError("Informe também --sign-key.")
    if sign_key and Path(sign_key).resolve().is_relative_to(ROOT.resolve()):
        raise ValueError("Guarde a chave privada fora da árvore do projeto.")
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
        preview = Path(temp) / "preview.json"
        preview.write_text(json.dumps({"package": info, "notes": updates.package_notes(data)},
                                      ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        preview_sig = Path(temp) / "preview.sig"
        signature = Path(temp) / "update.sig"
        if sign_key:
            subprocess.run(["/usr/bin/openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(sign_key),
                            "-in", str(meta), "-out", str(signature)], check=True, timeout=60)
            if public_key:
                key = Path(public_key).read_bytes()
            else:
                key = subprocess.run(["/usr/bin/openssl", "pkey", "-in", str(sign_key), "-pubout"],
                                     stdout=subprocess.PIPE, check=True, timeout=60).stdout
            # Use the same algorithm and exact bytes that the client verifies.
            updates.verify_signature(meta.read_bytes(), signature.read_bytes(), key=key)
            subprocess.run(["/usr/bin/openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(sign_key),
                            "-in", str(preview), "-out", str(preview_sig)], check=True, timeout=60)
            updates.verify_signature(preview.read_bytes(), preview_sig.read_bytes(), key=key)
        if not sign_key and any((output / n).exists() for n in ("update.sig", "preview.sig")):
            raise ValueError("Já há uma assinatura. Assine novamente ou retire a assinatura anterior.")
        bundle.replace(output / bundle.name)
        if sign_key:
            signature.replace(output / signature.name)
            preview_sig.replace(output / preview_sig.name)
        preview.replace(output / preview.name)
        meta.replace(output / meta.name)
        print(meta.name, info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sign-key", type=Path, help="Chave privada externa Ed25519 para assinar update.json")
    parser.add_argument("--public-key", type=Path, help="Verifica a assinatura antes de publicar os arquivos")
    args = parser.parse_args()
    build(args.sign_key, args.public_key)
