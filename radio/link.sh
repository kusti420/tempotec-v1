#!/bin/bash
set -eu
lib=$W/base/lib
args=()
for arg in "$@"; do
 case "$arg" in
  -o|*.o|*.rlib|*.a|*/release/*) args+=("$arg");;
 esac
done
exec ld.lld -m elf32ltsmip -z noexecstack --gc-sections -s -dynamic-linker /lib/ld.so.1 "$W/crt1.o" "$W/crti.o" --start-group "${args[@]}" "$W/nonshared.a" "$lib"/{libc.so.6,libpthread.so.0,libm.so.6,librt.so.1,libgcc_s.so.1,libdl.so.2,libatomic.so.1,ld.so.1} --end-group "$W/crtn.o"
