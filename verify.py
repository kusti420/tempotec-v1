import hashlib
import json
import os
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
assets = {
    "etc/fish/00.jpeg": Path("fish/00.jpeg"),
    "etc/fish/spin.rgb": Path("fish.rgb"),
    "usr/bin/v1-spin": out.parent / "spin.mips",
}
assert Path("fish.rgb").stat().st_size == 29 * 240 * 120 * 3
assets["etc/init.d/S90fish"] = Path("handoff")
boot = "usr/resource/litegui/boot_animation/en"
assert Path("player-fish/config.ini").read_text().splitlines() == ["0.png"] * 6
assert new[f"{boot}/config.ini"] == stock[f"{boot}/config.ini"]
development = os.getenv("V1_DEVELOPMENT") == "1"
if development:
    assets["etc/v1-build-id"] = out / "build-id"
    assert len(bytes.fromhex((out / "build-id").read_text())) == 16
    from dev.patch import BACKGROUND, WRAPPER, PLAYER, USB, transform
    assets[BACKGROUND] = out / "root" / BACKGROUND
    assert new[BACKGROUND][:3] == new["usr/bin/v1-spin"][:3]
    assets["etc/init.d/S89v1dev"] = Path("dev/S89v1dev")
    assert new["etc/init.d/S89v1dev"][:3] == new["usr/bin/v1-spin"][:3]
home = os.getenv("V1_ABYSS_HOME") == "1"
if home:
    assets["usr/bin/abyss-radio"] = out.parent / "rust/mipsel-unknown-linux-gnu/release/abyss-radio"
    assets["usr/bin/abyss-start"] = Path("radio/start")
    sp.run(["sh", "-n", "radio/start"], check=True)
    for name in ("usr/bin/abyss-start","usr/bin/abyss-radio"):
        assert new[name][:3] == new["usr/bin/v1-spin"][:3]
assert set(new) - set(stock) == {
    "usr/bin/v1-keys",
    "etc/init.d/S91v1keys",
    "etc/fish",
    *assets,
}
for name in ["0.png", "config.ini"]:
    assets[f"{boot}/{name}"] = Path("player-fish", name)

assets[splash] = Path("splash")
for name, src in assets.items():
    assert new[name][3] == hashlib.sha256(src.read_bytes()).digest()
    if name.startswith("etc/init.d/"):
        sp.run(["sh", "-n", src], check=True)

assert not set(stock) - set(new)
changed = {k for k in stock if stock[k] != new[k]}
print(len(stock), "stock entries, changed:", len(changed), sorted(changed)[:10])
expected = {gpio, splash, f"{boot}/0.png"}
config = "usr/resource/config.json"
if os.getenv("V1_NO_VOLUME_PROMPT") == "1":
    expected.add(config)
    original = sp.check_output(["7z", "x", "-so", out.parent / "stock.sq", config])
    current = sp.check_output(["7z", "x", "-so", out / "controls.sq", config])
    settings = json.loads(original)
    (volume,) = [item for item in settings if item["type"] == "volume"]
    assert volume["vol_warn_enable"] == 1
    volume["vol_warn_enable"] = 0
    assert json.loads(current) == settings
    assert current == original.replace(b'"vol_warn_enable":1', b'"vol_warn_enable":0')
if home:
    start = "etc/init.d/S92_03_start_music_player"
    expected.add(start)
    before = sp.check_output(["7z","x","-so",out.parent / "stock.sq",start])
    after = sp.check_output(["7z","x","-so",out / "controls.sq",start])
    assert before.count(b"PL01=/usr/bin/hiby_player.sh") == 1
    assert after == before.replace(b"PL01=/usr/bin/hiby_player.sh",b"PL01=/usr/bin/abyss-start")
    sp.run(["sh","-n"],input=after,check=True)
if development:
    assert home == (os.getenv("V1_ABYSS_TRIAL") == "1")
    if home:
        sp.run([sys.executable, "radio/test_home.py"], check=True)
    for name in (PLAYER, WRAPPER, *USB):
        expected.add(name)
        before = sp.check_output(["7z","x","-so",out.parent / "stock.sq",name])
        after = sp.check_output(["7z","x","-so",out / "controls.sq",name])
        assert after == transform(name, before)
        if name == PLAYER:
            assert assets[BACKGROUND].read_bytes() == transform(BACKGROUND, before)
        if name in USB or name == WRAPPER:
            sp.run(["sh","-n"],input=after,check=True)
assert changed == expected
assert all(stock[k][:3] == new[k][:3] for k in stock)
for n in [adc, gpio, "usr/bin/v1-keys", "etc/init.d/S91v1keys"]:
    data = sp.check_output(["7z", "x", "-so", out / "controls.sq", n])
    assert data == (out / "root" / n).read_bytes()
    if n == "usr/bin/v1-keys":
        assert data == (out.parent / "keys.mips").read_bytes()
    elif n == adc:
        assert b"key2_code=163 key2_value=2200" in data
    elif n == gpio:
        original = sp.check_output(["7z", "x", "-so", out.parent / "stock.sq", gpio])
        assert data == original.replace(
            b'gpio="PC28" key_code=165 tag="KEY_PREVIOUSSONG"',
            b'gpio="PC28" key_code=183 tag="KEY_F13"',
        )
        assert b'gpio="PC31" key_code=116' in data
    else:
        sp.run(["sh", "-n"], input=data, check=True)
print("Verified filesystem and button assignments")
