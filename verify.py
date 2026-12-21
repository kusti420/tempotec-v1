import hashlib
import subprocess as sp
import sys
from pathlib import Path

out = Path(sys.argv[1])


def contents(path):
    r = {}
    lines = sp.check_output(["7z", "l", "-slt", path]).decode().split("Path = ")[2:]
    with sp.Popen(["7z", "x", "-so", "-mmt=1", path], stdout=sp.PIPE) as p:
        for row in lines:
            name = row.splitlines()[0]
            fields = dict(
                line.split(" = ", 1) for line in row.splitlines()[1:] if " = " in line
            )
            size = int(fields["Size"] or 0)
            data = p.stdout.read(size)
            assert len(data) == size and name not in r
            r[name] = (
                fields["Mode"],
                fields["User ID"],
                fields["Group ID"],
                hashlib.sha256(data).digest(),
            )
        assert not p.stdout.read() and p.wait() == 0
    return r


stock = contents(out.parent / "stock.sq")
new = contents(out / "controls.sq")
adc = "module_driver/keyboard_adc.sh"
gpio = "module_driver/keyboard_gpio_add.sh"
splash = "etc/init.d/S11jpeg_display_shell"
assets = {f"etc/fish/{i:02}.jpeg": Path(f"fish/{i:02}.jpeg") for i in range(29)}
assets["etc/init.d/S90fish"] = Path("handoff")
boot = "usr/resource/litegui/boot_animation/en"
frames = [f"{i}.png" for i in range(6)]
sequence = Path("player-fish/config.ini").read_text().splitlines()
assert sequence == frames
assert new[f"{boot}/0.png"][3] != stock[f"{boot}/0.png"][3], "Stock player logo remains"
for frame in frames[1:]:
    assets[f"{boot}/{frame}"] = Path("player-fish", frame)
assert set(new) - set(stock) == {
    "usr/bin/v1-keys",
    "etc/init.d/S91v1keys",
    "etc/fish",
    *assets,
}
for name in ["0.png", "config.ini"]:
    assets[f"{boot}/{name}"] = Path("player-fish", name)
assert len({new[f"{boot}/{frame}"][3] for frame in frames}) == 6
assets[splash] = Path("splash")
for name, src in assets.items():
    assert new[name][3] == hashlib.sha256(src.read_bytes()).digest()
    if name.startswith("etc/init.d/"):
        sp.run(["sh", "-n", src], check=True)

assert not set(stock) - set(new)
changed = {k for k in stock if stock[k] != new[k]}
print(len(stock), "stock entries, changed:", len(changed), sorted(changed)[:10])
# Reverse both assignments relative to the field-tested build.
# Physical orientation still requires testing on the player.
assert changed == {splash, f"{boot}/0.png", f"{boot}/config.ini"}
assert all(stock[k][:3] == new[k][:3] for k in stock)
for n in [adc, gpio, "usr/bin/v1-keys", "etc/init.d/S91v1keys"]:
    data = sp.check_output(["7z", "x", "-so", out / "controls.sq", n])
    assert data == (out / "root" / n).read_bytes()
    if n == "usr/bin/v1-keys":
        assert data == (out.parent / "keys.mips").read_bytes()
    elif n == adc:
        assert b"key2_code=163 key2_value=2200" in data
    elif n == gpio:
        assert b'gpio="PC28" key_code=165 tag="KEY_PREVIOUSSONG"' in data
    else:
        sp.run(["sh", "-n"], input=data, check=True)
print("Verified filesystem and button assignments")
