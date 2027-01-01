#!/bin/bash
# Assemble test-only installation media. The private key never enters the VM.
set -euo pipefail
out=$1
mkdir -p "$out/media"
base=2123faea70fecba320e75a64583d597faec92dfa
if [[ -n ${AEGIS_PREVIOUS:-} ]]; then
    cp "$AEGIS_PREVIOUS" "$out/media/previous.zip"
else
    curl -fsSL --retry 2 --max-time 90 "https://raw.githubusercontent.com/leoulson/AEGIS/$base/downloads/AEGIS-Linux-atualizado.zip" -o "$out/media/previous.zip"
fi
cp downloads/{update.json,AEGIS-Linux-atualizado.zip} "$out/media/"
cd "$out/media"
echo '8a8f32c5feda871f3a74a329de0733f58bb6245edc21a0fb7b0ac92727dffa77  previous.zip' | sha256sum -c -
openssl genpkey -algorithm ED25519 -out ../test.key
openssl pkey -in ../test.key -pubout -out test.pem
openssl pkeyutl -sign -rawin -inkey ../test.key -in update.json -out update.sig
rm ../test.key
