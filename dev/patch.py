"""V1.2 development profile. Keep the vendor USB service and its opt-out."""
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

PLAYER = "usr/bin/hiby_player"
USB = ("usr/bin/usb_storage_init.sh", "usr/bin/usb_dev_mass_storage.sh")
GUARD = b'[ ! -d /sys/kernel/config/usb_gadget/adb_demo ] || exit 0\n'


def transform(name, data):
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
    for name in (PLAYER, *USB):
        path = Path(name)
        path.write_bytes(transform(name, path.read_bytes()))
