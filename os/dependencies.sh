#!/bin/bash
# Use a dedicated Ubuntu 24.04 build machine. Never run this on the Raspberry Pi.
set -euo pipefail
apt_options=(-o Acquire::Retries=2 -o Acquire::http::Timeout=25 -o Acquire::https::Timeout=25)
sudo apt-get "${apt_options[@]}" update
sudo apt-get "${apt_options[@]}" install -y --no-install-recommends coreutils quilt parted qemu-user-static binfmt-support \
 debootstrap zerofree zip dosfstools e2fsprogs libcap2-bin grep rsync xz-utils file git curl bc \
 gpg pigz xxd arch-test bmap-tools kmod wget openssl util-linux fdisk
sudo update-binfmts --enable qemu-arm
sudo modprobe loop
