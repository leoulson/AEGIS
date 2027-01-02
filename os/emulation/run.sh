#!/bin/bash
# Ubuntu disposable runner. Accept only the pinned release or this job's build.
set -euo pipefail
cd "$(dirname "$0")/../.."
root=$PWD
image=${1:?missing compressed image}
version=${2:?missing version}
count=${3:?missing number of documents}
mode=${4:-standard}
case "$version:$count:$mode" in
    0.4.7:83:standard) expected=e6fcddca37c2c389eb6d51c978f3307fdc32e366e3168eb3b7002410a85c4201 ;;
    0.4.8:103:standard) expected=0324c98b5d3be645b21857c2cde4d39ad8ead4539251a802ddcc2610bf3af01d ;;
    0.4.9:123:standard) expected=f2143bdf58d4e8acb82848b4a02ca7a3997a226172b6d99c29de736505b95d56 ;;
    0.5.0-alpha:153:standard|0.5.0-alpha:153:full|0.5.0-alpha:153:power|0.5.0-alpha:153:soak) expected=$(cut -d' ' -f1 "$image.sha256") ;;
    *) exit 2 ;;
esac
test "$(sha256sum "$image" | cut -d' ' -f1)" = "$expected"
reports="$PWD/reports"
mkdir "$reports"
out=$(mktemp -d -p "$PWD" lab-XXXXXX)
pid=
cleanup() {
    local rc=$?
    trap - EXIT
    if [[ -n $pid ]]; then
        kill "$pid" 2>/dev/null || true
        wait "$pid" || true
    fi
    rm -rf -- "$out"
    if [[ $version == 0.5.0-alpha && -f "$reports/serial.log" ]]; then
        python3 "$root/os/emulation/report.py" "$reports" "$mode"
        cat "$reports/report.md"
        if [[ -n ${GITHUB_STEP_SUMMARY:-} ]]; then cat "$reports/report.md" >> "$GITHUB_STEP_SUMMARY"; fi
        if [[ $rc = 0 ]]; then grep -q '"success": true' "$reports/report.json"; fi
    fi
    exit "$rc"
}
trap cleanup EXIT
echo "$version $expected" > "$reports/image.txt"
qemu-system-arm --version | tee "$reports/qemu.txt"
qemu-system-arm -machine help > "$reports/boards.txt"
machine=raspi1ap
grep -q '^raspi1ap ' "$reports/boards.txt" || machine=raspi0
echo "Board $machine, DTB bcm2708-rpi-b-plus.dtb" >> "$reports/qemu.txt"
if [[ $mode == full ]]; then bash os/emulation/media.sh "$out"; fi
xz -dc "$image" > "$out/sd.img"
# QEMU's SD controller requires a power-of-two image size.
python3 - "$out/sd.img" <<'PY'
import os,sys
path=sys.argv[1]
os.truncate(path,1 << (os.stat(path).st_size-1).bit_length())
PY
sudo unshare --mount --propagation private bash os/emulation/prepare.sh "$out" "$version" "$count" "$mode"
cd "$out"
# The emulated BCM2835 has no ASB power controller. Keep this change
# confined to the external device tree, never the one on the microSD.
pm=$(fdtget -l bplus.dtb /soc | grep '@7e100000$' | head -1)
echo "Virtual machine only: disable /soc/$pm" >> "$reports/qemu.txt"
sudo fdtput -t s bplus.dtb "/soc/$pm" status disabled
opts=()
case ${AEGIS_MEMORY:-512} in
    256) memory_limit=mem=256M ;;
    512) memory_limit= ;;
    *) exit 2 ;;
esac
echo "guest_limit=${AEGIS_MEMORY:-512}" >> "$reports/qemu.txt"
if [[ -s initramfs ]]; then opts=(-initrd initramfs); fi

capture() {
    local stem=$1
    python3 - "$stem" <<'SCREEN'
import socket, sys, time
with socket.socket(socket.AF_UNIX) as monitor:
    monitor.settimeout(5)
    monitor.connect("monitor.sock")
    monitor.recv(4096)
    monitor.sendall(f"screendump {sys.argv[1]}.ppm\n".encode("ascii"))
    time.sleep(1)
SCREEN
    if [[ -s "$stem.ppm" ]]; then
        /usr/bin/python3 - "$stem.ppm" "$reports/$stem.png" <<'SCREEN'
from sys import argv
from PIL import Image
with Image.open(argv[1]) as frame:
    if frame.width < 640 or frame.height < 400 or frame.getcolors(64) is not None:
        raise SystemExit("Unexpected frame dimensions or blank panel")
    frame.save(argv[2])
SCREEN
    fi
}

boot_guest() {
    # Only the disposable sd.img may receive writes. Keep it for the forced reboot.
    local serial=$1 snapshot=on i
    if [[ $mode == power ]]; then snapshot=off; fi
    rm -f monitor.sock
    qemu-system-arm -M "$machine" -accel tcg -m 512M \
        -kernel kernel.img -dtb bplus.dtb "${opts[@]}" \
        -append "$memory_limit earlycon=pl011,0x20201000 console=tty1 console=ttyAMA0,115200 root=/dev/mmcblk0p2 rootfstype=ext4 rootwait rw loglevel=7 panic=1 oops=panic systemd.show_status=yes systemd.mask=serial-getty@ttyAMA0.service" \
        -drive "file=sd.img,if=sd,format=raw,snapshot=$snapshot" -nic none -display none \
        -no-reboot -monitor unix:monitor.sock,server=on,wait=off -serial stdio </dev/null > "$serial" 2>&1 &
    pid=$!
    local attempts=620
    if [[ $mode == soak ]]; then attempts=8150; fi
    for i in $(seq 1 "$attempts"); do
        kill -0 "$pid" 2>/dev/null || break
        if grep -aqF 'AEGIS-LAB CUT' "$serial" && [[ $mode == power ]]; then
            kill -KILL "$pid"
            break
        fi
        if grep -aqE 'AEGIS-LAB FINISHED|AEGIS-LAB RECOVERED|AEGIS-LAB FAIL|AEGIS-PROBE FAIL|Kernel panic|Internal error:' "$serial"; then break; fi
        if [[ ! -e "$reports/panel.png" ]] && grep -aqF 'AEGIS-LAB FRAME' "$serial"; then capture panel; fi
        if [[ ! -e "$reports/exam.png" ]] && grep -aqF 'AEGIS-LAB EXAM' "$serial"; then capture exam; fi
        if (( i % 60 == 0 )); then tail -c 900 "$serial"; fi
        if (( i == 60 )) && ! grep -aqE "systemd|AEGIS-LAB" "$serial"; then break; fi
        sleep 2
    done
    kill "$pid" 2>/dev/null || true
    wait "$pid" || true
    pid=
    tail -c 3800 "$serial"
}

log="$reports/serial.log"
boot_guest "$log"
grep -aF 'AEGIS-PROBE PASS' "$log"
if [[ $version != 0.4.7 ]]; then
    grep -aF ' PAINT ' "$log"
    test -s "$reports/panel.png"
fi
if [[ $version == 0.5.0-alpha ]]; then
    grep -aF ' READY ' "$log"
    grep -aF 'KEYBOARD PASS' "$log"
    grep -aF 'EXAM GRADED 5' "$log"
    test -s "$reports/exam.png"
fi
if [[ $mode == power ]]; then
    grep -aF 'AEGIS-LAB CUT' "$log"
    boot_guest "$reports/recovery.log"
    grep -aF 'AEGIS-LAB RECOVERED' "$reports/recovery.log"
else
    grep -aF 'AEGIS-LAB FINISHED' "$log"
fi
