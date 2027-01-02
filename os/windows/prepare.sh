#!/bin/bash
# Create a read-only VM base from the verified image. No loop device, mount or sudo.
set -euo pipefail
cd "$(dirname "$0")/../.."
image=${1:?image.img.xz}
expected=${2:?SHA-256}
[[ $expected =~ ^[0-9a-f]{64}$ && -f $image && ! -L $image ]]
test "$(sha256sum "$image" | cut -d' ' -f1)" = "$expected"
mkdir windows-base
out=$PWD/windows-base
tmp=$(mktemp -d -p "$PWD")
trap 'rm -rf -- "$tmp"' EXIT
xz -dc "$image" > "$tmp/sd.img"

python3 - "$tmp/sd.img" "$out" <<'PY'
import os
from pathlib import Path
import struct
import subprocess
import sys

image, out = map(Path, sys.argv[1:])
with image.open("rb") as f:
    mbr = f.read(512)
if mbr[510:] != b"\x55\xaa":
    raise SystemExit("Missing MBR")
start, count = struct.unpack_from("<II", mbr, 446+8)
if not start or not count or (start+count)*512 > image.stat().st_size:
    raise SystemExit("Invalid boot partition")
root, count = struct.unpack_from("<II", mbr, 462+8)
if not root or not count or (root+count)*512 > image.stat().st_size:
    raise SystemExit("Invalid root partition")
# Check the actual guest, not the package list of the build host.
fs = image.with_suffix(".ext4")
subprocess.run(["dd", "if=" + str(image), "of=" + str(fs), "bs=4M",
                "iflag=skip_bytes,count_bytes", "skip=" + str(root*512),
                "count=" + str(count*512), "conv=sparse", "status=none"], check=True)
inputs = subprocess.check_output(
    ["debugfs", "-R", "ls -p /usr/lib/xorg/modules/input", str(fs)], text=True)
print(inputs)
if "libinput_drv.so" not in inputs:
    raise SystemExit("Guest Xorg input driver missing")
fs.unlink()
fat = str(image) + "@@" + str(512*start)
names = {"kernel.img": "kernel.img", "bcm2708-rpi-b-plus.dtb": "bplus.dtb"}
listing = subprocess.check_output(["mdir", "-b", "-i", fat, "::/"], text=True)
if any(line.rstrip().lower() == "::/initramfs" for line in listing.splitlines()):
    names["initramfs"] = "initramfs"
for src, dest in names.items():
    subprocess.run(["mcopy", "-i", fat, "::/" + src, str(out / dest)], check=True)
# The QEMU SD model requires the next power of two, without changing the partitions.
os.truncate(image, 1 << (image.stat().st_size - 1).bit_length())
PY

pm=$(fdtget -l "$out/bplus.dtb" /soc | grep '@7e100000$' | head -1)
fdtput -t s "$out/bplus.dtb" "/soc/$pm" status disabled
test "$(fdtget "$out/bplus.dtb" "/soc/$pm" status)" = disabled
# Match the Raspberry Pi dwc2 overlay in host mode on the external DTB only.
usb=$(fdtget -t s "$out/bplus.dtb" /__symbols__ usb)
[[ $usb == /soc/*@7e980000 ]]
fdtput -t s "$out/bplus.dtb" "$usb" compatible brcm,bcm2835-usb
fdtput -t s "$out/bplus.dtb" "$usb" dr_mode host
fdtput -t s "$out/bplus.dtb" "$usb" status okay
test "$(fdtget -t s "$out/bplus.dtb" "$usb" dr_mode)" = host
qemu-img convert -f raw -O qcow2 -c "$tmp/sd.img" "$out/base.qcow2"
qemu-img check -f qcow2 "$out/base.qcow2"
qemu-img compare -f raw -F qcow2 "$tmp/sd.img" "$out/base.qcow2"
printf '%s  %s\n' "$expected" "$(basename "$image")" > "$out/origem.txt"
cp os/windows/LEIA-ME.txt "$out/"
(
    cd "$out"
    files=(kernel.img bplus.dtb base.qcow2 origem.txt)
    if [[ -s initramfs ]]; then files+=(initramfs); fi
    sha256sum "${files[@]}" > SHA256SUMS
)
