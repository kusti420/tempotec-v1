#!/bin/bash
set -eu
S=$W/cross/usr/mipsel-linux-gnu
for o in crt1 crti crtn; do llvm-objcopy --remove-section=.note.GNU-stack "$S/lib/$o.o" "$W/$o.o"; done
llvm-objcopy --remove-section=.note.GNU-stack "$S/lib/libc_nonshared.a" "$W/nonshared.a"
clang -Wall -Werror -DTEST keys.c -o "$W/test"
"$W/test"
for mode in test keys spin; do
 source=keys.c
 if [[ $mode == spin ]]; then source=spin.c; fi
 flag=
 if [[ $mode == test ]]; then flag=-DTEST; fi
 clang --target=mipsel-linux-gnu -march=mips32r2 -mabi=32 -mhard-float -fPIC -O2 -Wall -Werror --sysroot="$S" $flag -c "$source" -o "$W/$mode.o"
 ld.lld -z noexecstack -m elf32ltsmip -dynamic-linker /lib/ld.so.1 "$W/crt1.o" "$W/crti.o" "$W/$mode.o" "$W/base/lib/libc.so.6" "$W/base/lib/ld.so.1" "$W/nonshared.a" "$W/crtn.o" -o "$W/$mode.mips"
done
qemu-mipsel -L "$W/base" "$W/test.mips"
qemu-mipsel -L "$W/base" "$W/spin.mips" --test
