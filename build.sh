#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 1 || ! -f $1 ]]; then
    echo "Usage: ./build.sh /path/to/stock/v1.upt" >&2
    exit 2
fi
if [[ ${V1_DEVELOPMENT:-0} == 1 && ${V1_ABYSS_HOME:-0} == 1 ]]; then
    echo "Development requires the HiBy launcher" >&2
    exit 2
fi
if [[ ${V1_ABYSS_TRIAL:-0} == 1 ]]; then
    [[ ${V1_DEVELOPMENT:-0} == 1 ]] || { echo "Trial requires a development build ID" >&2; exit 2; }
    export V1_ABYSS_HOME=1
fi
export STOCK
STOCK=$(realpath "$1")
cd "$(dirname "$0")"
export SRC=$PWD
export LC_ALL=C
unset PYTHONOPTIMIZE
for tool in clang ld.lld llvm-objcopy qemu-mipsel fakeroot unsquashfs mksquashfs curl bsdtar xorriso 7z python3 sha256sum; do
    command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
mkdir -p work
export W
W=$(mktemp -d "$PWD/work/build.XXXXXXXX")
export OUT="$W/output"
mkdir "$OUT"
python3 package.py "$OUT" prepare
unsquashfs -processors 1 -no-progress -d "$W/base" "$W/stock.sq" lib
bash headers.sh
bash compile.sh
if [[ ${V1_ABYSS_HOME:-0} == 1 ]]; then bash radio/cross.sh --locked; fi
fakeroot bash "$SRC/image.sh"
python3 verify.py "$OUT"
python3 package.py "$OUT" pack
