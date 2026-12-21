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
assert set(new) - set(stock) == {"usr/bin/v1-keys", "etc/init.d/S91v1keys"}
assert not set(stock) - set(new)
changed = {k for k in stock if stock[k] != new[k]}
print(len(stock), "stock entries, changed:", len(changed), sorted(changed)[:10])
# Reverse both assignments relative to the field-tested build.
# Physical orientation still requires testing on the player.
assert not changed, "All original files including both key maps must match V1.2"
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
