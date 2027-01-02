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
mode=${4:-standard}
if [[ $2 == 0.5.0-alpha ]]; then
    # Only the disposable guest launches GTK with a keyboard observer.
    session="$root/usr/local/lib/aegis/session"
    grep -Fxq '/usr/bin/python3 "$app" --kiosk' "$session"
    sed -i 's|^/usr/bin/python3 "$app" --kiosk$|/usr/bin/python3 -I -B /usr/local/lib/aegis/keyboard.py "$app" --kiosk|' "$session"
    install -m 644 os/emulation/keyboard.py "$root/usr/local/lib/aegis/keyboard.py"
    if [[ $mode == soak ]]; then
        install -m 644 os/emulation/soak.py "$root/usr/local/lib/aegis/soak.py"
    fi
    if [[ $mode == full ]]; then
        install -m 644 os/emulation/upgrade.py "$root/usr/local/lib/aegis/upgrade.py"
        install -d "$root/usr/local/share/aegis-lab"
        install -m 644 "$out/media/"{previous.zip,test.pem,update.json,update.sig,AEGIS-Linux-atualizado.zip} "$root/usr/local/share/aegis-lab"
    fi
fi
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
ExecStart=/usr/local/lib/aegis/guest.sh $2 $3 $mode
EOF
ln -s ../aegis-lab.service "$root/etc/systemd/system/multi-user.target.wants/aegis-lab.service"
