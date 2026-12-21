"""Offline checks. No system USB calls or real hardware access."""
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from patch import transform, PLAYER, USB, GUARD

base = Path(sys.argv[1])
player = (base / PLAYER).read_bytes()
result = transform(PLAYER, player)
assert result[0x2a644:0x2a648] == b'\x01\x00\x02\x24'
assert result[:0x2a644] == player[:0x2a644] and result[0x2a648:] == player[0x2a648:]
try:
    transform(PLAYER, result)
except ValueError:
    pass
else:
    raise AssertionError("accepted altered player")

with tempfile.TemporaryDirectory() as tmp:
    directory = Path(tmp)
    startup = Path(__file__).with_name("S89v1dev").read_text()
    startup = startup.replace("/etc/init.d/adb/S440adb", "echo adb")
    startup = startup.replace("/usr/data/", tmp+"/").replace("/sys/kernel/config/", tmp+"/")

    def run(script, action="start"):
        return sp.check_output(["sh", "-s", "--", action], input=script, text=True).strip()

    assert run(startup, "stop") == ""
    assert run(startup) == "adb start"
    disabled = directory / "disableadb"
    disabled.touch()
    assert run(startup) == ""
    disabled.unlink()
    gadget = directory / "usb_gadget"
    gadget.mkdir()
    assert run(startup) == ""
    for name in USB:
        original = (base/name).read_bytes()
        modified = transform(name, original)
        assert modified.replace(GUARD, b"", 1) == original
        # Run only the inserted guard with a sentinel replacing the vendor body.
        probe = modified[10:10+len(GUARD)].decode().replace("/sys/kernel/config/", tmp+"/") + "echo storage"
        assert run(probe) == "storage"
        owner = gadget / "adb_demo"
        owner.mkdir()
        assert run(probe) == ""
        owner.rmdir()
print("Developer getter, wrong base rejection, USB ownership and opt-out passed")

from patch import BACKGROUND, WRAPPER, SELECT
background = transform(BACKGROUND, player)
assert background != result
expected = bytearray(result)
for offset in (0x64380, 0x64480):
    expected[offset:offset+8] = bytes.fromhex("0800e003 25100000")
assert background == expected
assert transform(WRAPPER, (base/WRAPPER).read_bytes()).count(SELECT) == 1
with tempfile.TemporaryDirectory() as tmp:
    script = SELECT.decode().replace('/sys/kernel/config/usb_gadget', tmp)
    script = script.replace('/usr/bin/hiby_player','echo normal').replace('/usr/lib/hiby_player','echo background')
    gadget = Path(tmp)/"adb_demo"
    for state in ("normal", "background", "normal"):
        if state == "background":
            gadget.mkdir()
        elif gadget.exists():
            gadget.rmdir()
        assert sp.check_output(["sh"],input=script,text=True).strip() == state
print("USB GUI dispatch and boot selection passed")
