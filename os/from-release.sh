#!/bin/bash
# Isolated CI work directory only. Never mount a user-supplied image as root.
set -euo pipefail
cd "$(dirname "$0")/.."
test ! -e .base
mkdir -p .base
# Preserve the published base URL and its pinned digest.
curl -fL --retry 3 -o .base/source.xz https://github.com/leoulson/AEGIS/releases/download/v0.4.0/AEGIS-OS-0.4.0-RPi2-armhf.img.xz
echo '66c86d571cce118b43114d77ce52722b84e12fc67d56a54acf936b5b41a4f91b  .base/source.xz' | sha256sum -c -
xz -dc .base/source.xz > .base/armhf.img
