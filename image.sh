#!/bin/bash
set -euo pipefail
cd "$OUT"
unsquashfs -processors 1 -no-progress -d root "$W/stock.sq"
cd root
if [[ ${V1_NO_VOLUME_PROMPT:-0} == 1 ]]; then
    sed -i 's/"vol_warn_enable":1/"vol_warn_enable":0/' usr/resource/config.json
fi
sed -i 's/gpio="PC28" key_code=165 tag="KEY_PREVIOUSSONG"/gpio="PC28" key_code=183 tag="KEY_F13"/' module_driver/keyboard_gpio_add.sh
boot=usr/resource/litegui/boot_animation/en
for name in 0.png config.ini; do
    cat "$SRC/player-fish/$name" > "$boot/$name"
done
install -d -m755 etc/fish
install -m644 "$SRC/fish/00.jpeg" etc/fish/
install -m644 "$SRC/fish.rgb" etc/fish/spin.rgb
install -m755 "$W/spin.mips" usr/bin/v1-spin
install -m755 "$SRC/splash" etc/init.d/S11jpeg_display_shell
install -m755 "$SRC/handoff" etc/init.d/S90fish
install -m755 "$W/keys.mips" usr/bin/v1-keys
printf '%s\n' '#!/bin/sh' 'if [ "$1" = start ]; then' '    /usr/bin/v1-keys || echo "V1 hold controls unavailable, using direct keys" >&2' 'fi' 'exit 0' > etc/init.d/S91v1keys
chmod 755 etc/init.d/S91v1keys
cd ..
mksquashfs root controls.sq -noappend -processors 1 -comp lzo -b 131072 -no-progress -exit-on-error
