#!/bin/bash
# Keep the OS base independent from the application and factory recovery payload.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
revision=ef670ac8d460d683c25cebdfededcdf782d7ae92
work=$(mktemp -d)
echo "Área temporária do pi-gen: $work"
git init -q "$work"
git -C "$work" fetch --depth 1 https://github.com/RPi-Distro/pi-gen.git "$revision"
git -C "$work" checkout -q --detach FETCH_HEAD
test "$(git -C "$work" rev-parse HEAD)" = "$revision"
mkdir -p "$work/stage2/99-aegis"
cp os/packages "$work/stage2/99-aegis/00-packages-nr"
cat > "$work/stage2/99-aegis/01-run-chroot.sh" <<'CHROOT'
set -eu
passwd -l aegis
gpasswd -d aegis sudo
gpasswd -d aegis adm
systemctl enable NetworkManager bluetooth
systemctl disable NetworkManager-wait-online.service
systemctl set-default multi-user.target
python3 -c 'import gi; gi.require_version("WebKit2", "4.1"); from gi.repository import WebKit2, Gtk'
CHROOT
# Ubuntu packages the static emulator under a different command name.
if ! command -v qemu-arm >/dev/null && command -v qemu-arm-static >/dev/null; then
    sed -i 's/^qemu-arm:/qemu-arm-static:/' "$work/depends"
fi
# Ubuntu 24.04 may predate the trixie alias in debootstrap.
if [ ! -e /usr/share/debootstrap/scripts/trixie ]; then
    mkdir -p "$work/bootstrap"
    cp -a /usr/share/debootstrap/. "$work/bootstrap/"
    ln -s sid "$work/bootstrap/scripts/trixie"
    export DEBOOTSTRAP_DIR="$work/bootstrap"
fi
cat > "$work/config" <<'CONFIG'
IMG_NAME=aegis-base
RELEASE=trixie
STAGE_LIST="stage0 stage1 stage2"
TARGET_HOSTNAME=aegis
ENABLE_CLOUD_INIT=0
ENABLE_SSH=0
FIRST_USER_NAME=aegis
FIRST_USER_PASS=$(openssl rand -hex 32)
PASSWORDLESS_SUDO=0
DISABLE_FIRST_BOOT_USER_RENAME=1
LOCALE_DEFAULT=pt_BR.UTF-8
KEYBOARD_KEYMAP=br
KEYBOARD_LAYOUT=Portuguese
TIMEZONE_DEFAULT=America/Sao_Paulo
WPA_COUNTRY=BR
DEPLOY_COMPRESSION=none
CONFIG
cd "$work"
if ! sudo --preserve-env=DEBOOTSTRAP_DIR ./build.sh; then
    sudo find work -name debootstrap.log -exec tail -30 {} \;
    exit 1
fi
images=(deploy/*.img)
test "${#images[@]}" -eq 1
mkdir -p "$root/.base"
sudo install -m 0644 -o "$(id -u)" -g "$(id -g)" "${images[0]}" "$root/.base/armhf.img"
