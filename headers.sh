#!/usr/bin/env bash
set -euo pipefail
cd "$W"
mkdir cross
fetch() {
    local file=$1 digest=$2
    curl -fsSL "https://deb.debian.org/debian/pool/main/c/cross-toolchain-base-mipsen/$file" -o "$file"
    printf '%s  %s\n' "$digest" "$file" | sha256sum -c -
    bsdtar xOf "$file" 'data.tar.*' | bsdtar -C cross -xf -
}
fetch libc6-dev-mipsel-cross_2.31-11cross1_all.deb ab08d215142472a433f349b6e541d632fd8221d6d1f6d7ac43f230ed89ab6061
fetch linux-libc-dev-mipsel-cross_5.10.28-1cross1_all.deb 787e0e83e2c40ae0d28db8b920a1ea0ac2ebd628a65054f5c375980835a86e9e
