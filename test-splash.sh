#!/bin/bash
# Exercise the exact init scripts with temporary paths and a mock display.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p work
export mock
mock=$(mktemp -d "$PWD/work/display.XXXXXXXX")
mkdir "$mock/run" "$mock/bin"
ln -s "$PWD/fish" "$mock/fish"
export PATH="$mock/bin:$PATH"
cat > "$mock/bin/cmd_jpeg_display" <<'STUB'
#!/bin/sh
echo "${1##*/}" >> "$mock/frames"
[ "${FAIL:-0}" = 0 ]
STUB
chmod +x "$mock/bin/cmd_jpeg_display"
for src in splash handoff; do
    sh -n "$src"
    sed -e "s|/usr/bin/v1-spin|$mock/bin/v1-spin|g" -e "s|/run/|$mock/run/|g" -e "s|/dev/fb0|$mock/fb|g" \
        -e "s|/etc/fish|$mock/fish|g" \
        -e "s|/sys/class/backlight/backlight_pwm0/brightness|$mock/light|g" \
        "$src" > "$mock/$src"
done
# Keep the worker attached to the test process.
sed -i 's/^show_fish &$/show_fish/' "$mock/splash"
cat > "$mock/bin/v1-spin" <<'STUB'
#!/bin/sh
sleep 0.1
echo spin >> "$mock/frames"
STUB
chmod +x "$mock/bin/v1-spin"
touch "$mock/fb"
timeout 6 sh "$mock/splash" start &
worker=$!
for i in {1..400}; do
    grep -q '^00.jpeg$' "$mock/frames" 2>/dev/null && break
    sleep .01
done
sh "$mock/handoff" start
cp "$mock/frames" "$mock/stopped"
wait "$worker"
cmp "$mock/stopped" "$mock/frames"
diff <(printf '00.jpeg\nspin\n') "$mock/frames"
test "$(cat "$mock/light")" = 60
mv "$mock/run/v1-stop" "$mock/stop"
: > "$mock/frames"
FAIL=1 timeout 2 sh "$mock/splash" start
diff <(printf '00.jpeg\nlogo.jpeg\nspin\n') "$mock/frames"
mv "$mock/fb" "$mock/late"
timeout 2 sh "$mock/splash" start &
worker=$!
sh "$mock/handoff" start
wait "$worker"
diff <(printf '00.jpeg\nlogo.jpeg\nspin\n') "$mock/frames"
echo "Frame order, brightness, handoff, fallback and absent display passed"
