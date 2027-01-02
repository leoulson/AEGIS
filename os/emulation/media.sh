#!/bin/bash
# Assemble test-only installation media. The private key never enters the VM.
set -euo pipefail
out=$1
mkdir -p "$out/media"
base=107ca75bb51c3a30a08b7c5e109b0e1d804687fe
if [[ -n ${AEGIS_PREVIOUS:-} ]]; then
    cp "$AEGIS_PREVIOUS" "$out/media/previous.zip"
else
    curl -fsSL --retry 2 --max-time 90 "https://raw.githubusercontent.com/leoulson/AEGIS/$base/downloads/AEGIS-Linux-atualizado.zip" -o "$out/media/previous.zip"
fi
cp downloads/{update.json,AEGIS-Linux-atualizado.zip} "$out/media/"
cd "$out/media"
echo 'f8532c20c6af5d120a5c58bbc9243674445ae5835808e5e0233b485db9dd6099  previous.zip' | sha256sum -c -
openssl genpkey -algorithm ED25519 -out ../test.key
openssl pkey -in ../test.key -pubout -out test.pem
openssl pkeyutl -sign -rawin -inkey ../test.key -in update.json -out update.sig
rm ../test.key
