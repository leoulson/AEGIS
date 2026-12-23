#!/bin/bash
# Regenerate the compact wordmark from the repository's original 1774x887 artwork.
# Requires ImageMagick only on the design workstation.
set -euo pipefail
cd "$(dirname "$0")/.."
src=${1:-docs/assets/aegis-intro-logo.webp}
test "$(identify -format '%wx%h' "$src")" = 1774x887
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
# The shield and letters sit at different heights above the long subtitle.
convert "$src" -crop 344x420+270+222 +repage -channel R -separate +channel -level 9%,86% "$tmp/shield.png"
convert "$src" -crop 872x212+630+268 +repage -colorspace Gray -level 9%,94% "$tmp/letters.png"
for name in brand brand-light; do
    ink='#fff8ed'
    if [ "$name" = brand-light ]; then ink='#183a34'; fi
    convert \( -size 344x420 xc:'#f38b43' "$tmp/shield.png" -alpha off -compose CopyOpacity -composite \) \
            \( -size 27x420 xc:none \) \
            \( -size 872x212 xc:"$ink" "$tmp/letters.png" -alpha off -compose CopyOpacity -composite \) \
            -compose Over -background none -gravity center +append -resize 280x -depth 8 -strip -define png:exclude-chunks=date,time \
            "PNG32:aegis-linux/app/$name.png"
done
