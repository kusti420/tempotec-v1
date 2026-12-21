#!/bin/bash
set -eu
: "${W:?Point W at a completed V1 build directory}"
export W=$(realpath "$W")
cd "$(dirname "$0")"
export CARGO_TARGET_DIR="$W/rust"
export CARGO_TARGET_MIPSEL_UNKNOWN_LINUX_GNU_LINKER="$PWD/link.sh"
export CARGO_TARGET_MIPSEL_UNKNOWN_LINUX_GNU_RUSTFLAGS="-C relocation-model=static -C target-cpu=mips32r2"
RUSTC_BOOTSTRAP=1 cargo +1.91.1 build -j2 -Zbuild-std=std,panic_abort --target mipsel-unknown-linux-gnu --release "$@"
