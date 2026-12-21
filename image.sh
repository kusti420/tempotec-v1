#!/bin/bash
set -euo pipefail
cd "$OUT"
unsquashfs -processors 1 -no-progress -d root "$W/stock.sq"
cd root
install -m755 "$W/keys.mips" usr/bin/v1-keys
printf '%s\n' '#!/bin/sh' 'if [ "$1" = start ]; then' '    /usr/bin/v1-keys || echo "V1 hold controls unavailable, using direct keys" >&2' 'fi' 'exit 0' > etc/init.d/S91v1keys
chmod 755 etc/init.d/S91v1keys
cd ..
mksquashfs root controls.sq -noappend -processors 1 -comp lzo -b 131072 -no-progress -exit-on-error
