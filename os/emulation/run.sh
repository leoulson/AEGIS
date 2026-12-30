#!/bin/bash
# Ubuntu disposable runner. Accept only the pinned release or this job's build.
set -euo pipefail
cd "$(dirname "$0")/../.."
image=${1:?missing compressed image}
version=${2:?missing version}
count=${3:?missing number of documents}
case "$version:$count" in
    0.4.7:83) expected=e6fcddca37c2c389eb6d51c978f3307fdc32e366e3168eb3b7002410a85c4201 ;;
    0.4.8:103) expected=$(cut -d' ' -f1 "$image.sha256") ;;
    *) exit 2 ;;
esac
test "$(sha256sum "$image" | cut -d' ' -f1)" = "$expected"
out=$(mktemp -d -p "$PWD" lab-XXXXXX)
reports="$PWD/reports"
mkdir "$reports"
trap 'rm -rf -- "$out"' EXIT
echo "$version $expected" > "$reports/image.txt"
qemu-system-arm --version | tee "$reports/qemu.txt"
qemu-system-arm -machine help > "$reports/boards.txt"
machine=raspi1ap
grep -q '^raspi1ap ' "$reports/boards.txt" || machine=raspi0
echo "Board $machine, DTB bcm2708-rpi-b-plus.dtb" >> "$reports/qemu.txt"
xz -dc "$image" > "$out/sd.img"
# QEMU's SD controller requires a power-of-two image size.
python3 - "$out/sd.img" <<'PY'
import os,sys
path=sys.argv[1]
os.truncate(path,1 << (os.stat(path).st_size-1).bit_length())
PY
sudo unshare --mount --propagation private bash os/emulation/prepare.sh "$out" "$version" "$count"
cd "$out"
# The emulated BCM2835 has no ASB power controller. Keep this change
# confined to the external device tree, never the one on the microSD.
pm=$(fdtget -l bplus.dtb /soc | grep '@7e100000$' | head -1)
echo "Virtual machine only: disable /soc/$pm" >> "$reports/qemu.txt"
sudo fdtput -t s bplus.dtb "/soc/$pm" status disabled
opts=()
if [[ -s initramfs ]]; then opts=(-initrd initramfs); fi
# The guest receives no host network, host disks, shared folders or credentials.
timeout -k 5 610 qemu-system-arm -M "$machine" -accel tcg -m 512M \
    -kernel kernel.img -dtb bplus.dtb "${opts[@]}" \
    -append 'earlycon=pl011,0x20201000 console=tty1 console=ttyAMA0,115200 root=/dev/mmcblk0p2 rootfstype=ext4 rootwait rw loglevel=7 panic=1 oops=panic systemd.show_status=yes systemd.mask=serial-getty@ttyAMA0.service' \
    -drive file=sd.img,if=sd,format=raw,snapshot=on -nic none -display none \
    -no-reboot -monitor unix:monitor.sock,server=on,wait=off -serial stdio </dev/null > "$reports/serial.log" 2>&1 &
pid=$!
for i in $(seq 1 300); do
    kill -0 "$pid" 2>/dev/null || break
    grep -aqE 'AEGIS-LAB FINISHED|AEGIS-PROBE FAIL|Kernel panic|Internal error:' "$reports/serial.log" && break
    if [[ ! -e "$reports/panel.ppm" ]] && grep -aqF 'AEGIS-LAB FRAME' "$reports/serial.log"; then
        # Take a screenshot without acknowledging an unseen panel.
        python3 - <<'SCREEN'
import socket, time
with socket.socket(socket.AF_UNIX) as monitor:
    monitor.settimeout(5)
    monitor.connect("monitor.sock")
    monitor.recv(4096)
    monitor.sendall(b"screendump panel.ppm\n")
    time.sleep(2)
SCREEN
        if [[ -s panel.ppm ]]; then mv panel.ppm "$reports/"; fi
    fi
    if (( i % 15 == 0 )); then tail -c 900 "$reports/serial.log"; fi
    if (( i == 45 )) && ! grep -aqE "systemd|AEGIS-LAB" "$reports/serial.log"; then break; fi
    sleep 2
done
kill "$pid" 2>/dev/null || true
wait "$pid" || true
tail -c 3800 "$reports/serial.log"
grep -aF 'AEGIS-PROBE PASS' "$reports/serial.log"
grep -aF 'AEGIS-LAB FINISHED' "$reports/serial.log"
if [[ $version == 0.4.8 ]]; then
    grep -aF ' PAINT ' "$reports/serial.log"
    test -s "$reports/panel.ppm"
    /usr/bin/python3 - "$reports" <<'SCREEN'
from pathlib import Path
from sys import argv
from PIL import Image
folder = Path(argv[1])
with Image.open(folder / "panel.ppm") as screen:
    if screen.width < 640 or screen.height < 400 or screen.getcolors(64) is not None:
        raise SystemExit("Unexpected frame dimensions or blank panel")
    screen.save(folder / "panel.png")
SCREEN
fi
