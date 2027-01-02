#!/bin/bash
set -euo pipefail
# Called from build.sh in a private mount namespace on a disposable Linux builder.
[[ $EUID == 0 && -f "$1" && "$1" == "$PWD"/tmp.*/AEGIS-OS-0.5.0-alpha-Pi1Bplus-armhf.img ]]
root=$(mktemp -d)
loop=$(losetup --find --show --partscan "$1")
cleanup() {
    if mountpoint -q "$root"; then umount -R "$root"; fi
    losetup -d "$loop"
    rmdir "$root"
}
trap cleanup EXIT
udevadm settle
test "$(blkid -s TYPE -o value "${loop}p2")" = ext4
test "$(blkid -s TYPE -o value "${loop}p1")" = vfat
mount "${loop}p2" "$root"
mount "${loop}p1" "$root/boot/firmware"
for file in kernel.img bcm2708-rpi-b-plus.dtb start.elf bootcode.bin; do
    test -s "$root/boot/firmware/$file"
done
grep -q '^aegis:' "$root/etc/passwd"
grep -q '^aegis:[!*]' "$root/etc/shadow"
if grep -E '^sudo:' "$root/etc/group" | grep -qw aegis; then exit 1; fi
# Device nodes and apt bookkeeping exist only during assembly.
mount --bind /dev "$root/dev"
mount -t proc proc "$root/proc"
mount -t tmpfs tmpfs "$root/run"
mount -t tmpfs tmpfs "$root/tmp"
if [ -f "$root/etc/aegis/image-version" ]; then
    # Only the fresh, digest-pinned, never booted release base is used in CI.
    test "$(cat "$root/etc/aegis/image-version")" = 0.4.0
    share="$root/home/aegis/.local/share"
    rm -rf -- "$root/opt/aegis" "$share/aegis-prototipo" "$share/aegis"
    rm -f -- "$share/applications/aegis-prototipo.desktop"
else
cp /etc/resolv.conf "$root/tmp/resolv.conf"
if [[ -e "$root/etc/resolv.conf" || -L "$root/etc/resolv.conf" ]]; then
    mv "$root/etc/resolv.conf" "$root/etc/resolv.conf.aegis"
fi
cp "$root/tmp/resolv.conf" "$root/etc/resolv.conf"
if [ -f "$root/usr/sbin/policy-rc.d" ]; then
    mv "$root/usr/sbin/policy-rc.d" "$root/usr/sbin/policy-rc.d.aegis"
fi
printf '#!/bin/sh\nexit 101\n' > "$root/usr/sbin/policy-rc.d"
chmod 755 "$root/usr/sbin/policy-rc.d"
chroot "$root" /bin/bash -e <<'CHROOT'
export DEBIAN_FRONTEND=noninteractive LC_ALL=C
test "$(dpkg --print-architecture)" = armhf
apt-get -o Acquire::Retries=3 update
apt-get -o Acquire::Retries=3 --no-install-recommends -y install blueman x11-xkb-utils bubblewrap xdg-dbus-proxy
apt-get clean
rm -f /etc/resolv.conf /usr/sbin/policy-rc.d
if [ -e /etc/resolv.conf.aegis ] || [ -L /etc/resolv.conf.aegis ]; then mv /etc/resolv.conf.aegis /etc/resolv.conf; fi
if [ -e /usr/sbin/policy-rc.d.aegis ]; then mv /usr/sbin/policy-rc.d.aegis /usr/sbin/policy-rc.d; fi
CHROOT
fi
install -Dm644 os/files/aegis-safe.conf "$root/etc/X11/aegis-safe.conf"
install -Dm644 os/files/aegis-fbdev.conf "$root/etc/X11/aegis-fbdev.conf"
test -s "$root/usr/lib/xorg/modules/drivers/fbdev_drv.so"
install -Dm644 os/files/aegis-log.service "$root/etc/systemd/system/aegis-log.service"
for helper in watch.py bootlog.py; do
    install -Dm644 "os/files/$helper" "$root/usr/local/lib/aegis/$helper"
done
install -Dm644 os/files/login "$root/etc/profile.d/aegis.sh"
install -Dm644 os/files/autologin.conf "$root/etc/systemd/system/getty@tty1.service.d/90-aegis.conf"
install -Dm644 os/files/clock.rules "$root/etc/polkit-1/rules.d/48-aegis-clock.rules"
install -Dm644 os/files/openbox.xml "$root/etc/aegis/openbox.xml"
install -Dm644 os/files/issue "$root/etc/issue"
install -Dm755 os/files/console "$root/usr/local/lib/aegis/console"
install -Dm755 os/files/session "$root/usr/local/lib/aegis/session"
echo 0.5.0-alpha > "$root/etc/aegis/image-version"
mkdir -p "$root/opt/aegis"
# Include only project runtime data from the checked ZIP, never the checkout or .git.
unzip -q downloads/AEGIS-Linux-atualizado.zip 'aegis/*' 'aegis-linux/*' 'content/*' -d "$root/opt/aegis"
chroot "$root" /bin/bash -e <<'CHROOT'
for binary in xrandr startx openbox xset xsetroot setxkbmap blueman-manager python3 nmcli bluetoothctl amixer brightnessctl; do
    command -v "$binary"
done
test -x /usr/local/lib/aegis/session
test -x /usr/local/lib/aegis/console
systemctl enable getty@tty1.service aegis-log.service
# The local library can start before DHCP. Leave networking and nmcli available.
systemctl mask NetworkManager-wait-online.service systemd-networkd-wait-online.service
cd /opt/aegis
runuser -u aegis -- env HOME=/home/aegis AEGIS_VIEW=native DISPLAY=:0 /usr/bin/python3 aegis-linux/aegis.py --install
runuser -u aegis -- env HOME=/home/aegis AEGIS_VIEW=native DISPLAY=:0 /usr/bin/python3 /home/aegis/.local/share/aegis-prototipo/aegis.py --check
runuser -u aegis -- env HOME=/home/aegis /usr/bin/python3 - <<'PY'
from aegis import library, study
db = library.DB_DEFAULT
assert library.prepare(db, bundled=library.BUNDLED) == 153
assert len(study.read(db, "cards")) == 150
assert library.search(db, "bronquiolite apneia")[0]["id"] == "pediatria.bronquiolite"
print("ARM · SQLite OK")
PY
runuser -u aegis -- env HOME=/home/aegis /usr/bin/python3 /home/aegis/.local/share/aegis-prototipo/aegis.py --verify-library
CHROOT
if [[ "${AEGIS_ARM_TEST:-0}" == 1 ]]; then
    mkdir -p "$root/tmp/.X11-unix"
    mount --bind /tmp/.X11-unix "$root/tmp/.X11-unix"
    timeout 180 chroot "$root" runuser -u aegis -- env QEMU_CPU=arm1176 HOME=/home/aegis DISPLAY=:15 \
        AEGIS_VIEW=auto GDK_BACKEND=x11 GSETTINGS_BACKEND=memory NO_AT_BRIDGE=1 \
        GDK_GL=disable GDK_RENDERING=image /usr/bin/python3 - < os/test_installed.py
    for cpu in arm1176 cortex-a7; do
        timeout 210 chroot "$root" runuser -u aegis -- env QEMU_CPU="$cpu" HOME=/home/aegis DISPLAY=:15 \
            AEGIS_VIEW=auto GDK_BACKEND=x11 GSETTINGS_BACKEND=memory NO_AT_BRIDGE=1 \
            /usr/bin/python3 /opt/aegis/aegis-linux/tests/native_gtk.py
    done
fi
sync
umount -R "$root"
e2fsck -fn "${loop}p2"
fsck.fat -n "${loop}p1"
