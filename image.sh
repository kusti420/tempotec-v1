#!/bin/bash
set -euo pipefail
cd "$OUT"
unsquashfs -processors 1 -no-progress -d root "$W/stock.sq"
cd root
if [[ ${V1_DEVELOPMENT:-0} == 1 ]]; then
    python3 -c "import secrets; print(secrets.token_hex(16))" > "$OUT/build-id"
    install -m644 "$OUT/build-id" etc/v1-build-id
    install -m755 "$SRC/dev/S89v1dev" etc/init.d/S89v1dev
    python3 "$SRC/dev/patch.py"
fi
if [[ ${V1_ABYSS_HOME:-0} == 1 ]]; then
    install -m755 "$W/rust/mipsel-unknown-linux-gnu/release/abyss-radio" usr/bin/abyss-radio
    install -m755 "$SRC/radio/start" usr/bin/abyss-start
    sed -i "s|^PL01=/usr/bin/hiby_player.sh$|PL01=/usr/bin/abyss-start|" etc/init.d/S92_03_start_music_player
fi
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
