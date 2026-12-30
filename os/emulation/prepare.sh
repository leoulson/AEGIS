#!/bin/bash
# Instrument a disposable copy only, inside a private mount namespace.
set -euo pipefail
out=$1
[[ $EUID = 0 && $out == "$PWD"/lab-?????? && -f "$out/sd.img" ]]
mkdir "$out/boot" "$out/root"
loop=$(losetup --find --show --partscan "$out/sd.img")
cleanup() {
    umount "$out/boot" 2>/dev/null || true
    umount "$out/root" 2>/dev/null || true
    losetup -d "$loop"
}
trap cleanup EXIT
udevadm settle
mount -o ro,nosuid,nodev,noexec "${loop}p1" "$out/boot"
mount -o nosuid,nodev,noexec "${loop}p2" "$out/root"
cp "$out/boot/kernel.img" "$out/kernel.img"
cp "$out/boot/bcm2708-rpi-b-plus.dtb" "$out/bplus.dtb"
if test -s "$out/boot/initramfs"; then cp "$out/boot/initramfs" "$out/initramfs"; fi
ls -l "$out/boot"/{kernel*,initramfs*} || true
root="$out/root"
test "$(cat "$root/etc/aegis/image-version")" = "$2"
install -m 644 os/emulation/probe.py "$root/usr/local/lib/aegis/probe.py"
install -m 755 os/emulation/guest.sh "$root/usr/local/lib/aegis/guest.sh"
cat > "$root/etc/systemd/system/aegis-lab.service" <<EOF
[Unit]
Description=AEGIS temporary offline QEMU acceptance
After=local-fs.target systemd-user-sessions.service
[Service]
Type=simple
User=aegis
Environment=HOME=/home/aegis
WorkingDirectory=/home/aegis
StandardOutput=tty
TTYPath=/dev/ttyAMA0
StandardError=inherit
ExecStart=/usr/local/lib/aegis/guest.sh $2 $3
EOF
ln -s ../aegis-lab.service "$root/etc/systemd/system/multi-user.target.wants/aegis-lab.service"
