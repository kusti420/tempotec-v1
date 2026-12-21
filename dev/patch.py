"""V1.2 development profile. Keep the vendor USB service and its opt-out."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

PLAYER = "usr/bin/hiby_player"
USB = ("usr/bin/usb_storage_init.sh", "usr/bin/usb_dev_mass_storage.sh")
GUARD = b'[ ! -d /sys/kernel/config/usb_gadget/adb_demo ] || exit 0\n'


BACKGROUND = "usr/lib/hiby_player"
WRAPPER = PLAYER + ".sh"
SELECT = b"""if [ -d /sys/kernel/config/usb_gadget/adb_demo ]; then
    /usr/lib/hiby_player
else
    /usr/bin/hiby_player
fi
"""


def transform(name, data):
    if name == WRAPPER:
        launch = b"\n/usr/bin/hiby_player\n"
        if data.count(launch) != 1:
            raise ValueError("Unexpected launch script")
        return data.replace(launch, b"\n" + SELECT)
    if name == BACKGROUND:
        image = bytearray(transform(PLAYER, data))
        # GUI dispatch only. The system service still gets the physical events.
        events = unpack_from("<4I", data, 0x3fb380)
        if events != (0x1003, 0x464380, 0x1004, 0x464480):
            raise ValueError("Unexpected USB event handlers")
        for address in events[1::2]:
            pos = address - 0x400000
            # Return the original handled status (jr ra / move v0, zero).
            image[pos:pos+8] = bytes.fromhex("0800e003 25100000")
        return bytes(image)
    if name == PLAYER:
        if sha256(data).hexdigest() != "920ec0fab1d965ee6abf92b6fd38eec6a7de088f8a8185a8045752db34cb3c80":
            raise ValueError("Unexpected HiBy binary")
        # Settings getter jump table. Only developer mode reads as enabled.
        table = unpack_from("<144I", data, 0x3f3500)
        if table[123] != 0x42a640 or table.count(0x42a640) != 1:
            raise ValueError("Unexpected settings dispatch")
        offset = 0x2a644
        if data[offset:offset+4] != bytes.fromhex("8007428c"):
            raise ValueError("Unexpected getter delay slot")
        return data[:offset] + bytes.fromhex("01000224") + data[offset+4:]
    if name not in USB or not data.startswith(b"#!/bin/sh\n"):
        raise ValueError(name)
    return data[:10] + GUARD + data[10:]


if __name__ == "__main__":
    target = Path(BACKGROUND)
    with target.open("xb") as f:
        f.write(transform(BACKGROUND, Path(PLAYER).read_bytes()))
    target.chmod(0o755)
    for name in (PLAYER, WRAPPER, *USB):
        path = Path(name)
        path.write_bytes(transform(name, path.read_bytes()))
