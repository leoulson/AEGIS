#!/bin/bash
# This file wraps a pi-gen image. Writes only to a fresh image under the build directory.
set -euo pipefail
cd "$(dirname "$0")/.."
name=AEGIS-OS-0.5.0-alpha-Pi1Bplus-armhf
test "$(python3 aegis-linux/aegis.py --version)" = 0.5.0-alpha
python3 - <<'PY'
import json, zipfile
from pathlib import Path
from aegis import updates, __version__
root = Path("downloads")
info = json.loads((root/"update.json").read_bytes())
assert info["version"] == __version__
updates.verify((root/updates.PACKAGE).read_bytes(), info)
with zipfile.ZipFile(root/updates.PACKAGE) as z:
    for member in z.namelist():
        if z.read(member) != Path(member).read_bytes():
            raise SystemExit("Pacote desatualizado: " + member)
PY
if [[ ! -f .base/armhf.img ]]; then bash os/base.sh; fi
tmp=$(mktemp -d -p "$PWD")
trap 'rm -rf -- "$tmp"' EXIT
mkdir -p dist
cp --sparse=always --reflink=auto .base/armhf.img "$tmp/$name.img"
sudo env AEGIS_ARM_TEST="${AEGIS_ARM_TEST:-0}" unshare --mount --propagation private bash os/overlay.sh "$tmp/$name.img"
xz -T2 -3 --check=crc64 "$tmp/$name.img"
xz -t "$tmp/$name.img.xz"
mv "$tmp/$name.img.xz" dist/
cd dist
sha256sum "$name.img.xz" > "$name.img.xz.sha256"
sha256sum -c "$name.img.xz.sha256"
