import os
import subprocess as sp
import sys
from hashlib import md5, sha256
from pathlib import Path

out = Path(sys.argv[1])
if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")
stock = Path(os.environ["STOCK"])
expected = "9f929a92319a05a81bbd16cbf0fb8a886a9bb2def192f5a6786b6ea7032fa05d"
if sha256(stock.read_bytes()).hexdigest() != expected:
    sys.exit(
        "Unsupported input. Supply the original Variations V1.2 update listed in BUILD.md."
    )


def readiso(f):
    files = sp.check_output(["bsdtar", "tf", f]).decode().splitlines()
    assert len(files) == len(set(files))
    return {
        p: sp.check_output(["bsdtar", "xOf", f, p])
        for p in files
        if p not in [".", "ota_v0"]
    }


def parts(name, data):
    prev = md5(data).hexdigest()
    base = "ota_v0/"
    manifest = base + "ota_md5_" + name + "." + prev
    chunks = {}
    sums = []
    for i, offset in enumerate(range(0, len(data), 524288)):
        part = data[offset : offset + 524288]
        chunks[f"{base}{name}.{i:04d}.{prev}"] = part
        prev = md5(part).hexdigest()
        sums.append(prev + "\n")
    chunks[manifest] = "".join(sums).encode()
    return chunks


def verify(d):
    assert d["ota_config.in"] == b"current_version=0\n"
    info = d["ota_v0/ota_update.in"]
    for name in ["rootfs.squashfs", "xImage"]:
        data = b"".join(d[p] for p in sorted(d) if p.startswith("ota_v0/" + name + "."))
        header = (
            f"img_name={name}\nimg_size={len(data)}\nimg_md5={md5(data).hexdigest()}\n"
        )
        assert header.encode() in info
        for p, v in parts(name, data).items():
            assert d[p] == v, p


d = readiso(stock)
verify(d)
if sys.argv[2] == "prepare":
    root = b"".join(d[p] for p in sorted(d) if p.startswith("ota_v0/rootfs.squashfs."))
    (out.parent / "stock.sq").write_bytes(root)
    sys.exit(0)
assert sys.argv[2] == "pack"
old = (out.parent / "stock.sq").read_bytes()
new = (out / "controls.sq").read_bytes()
assert len(new) < 0x3280000 - 0x580000
for p, v in parts("rootfs.squashfs", old).items():
    assert d.pop(p) == v
d.update(parts("rootfs.squashfs", new))
info = "ota_v0/ota_update.in"
d[info] = (
    d[info]
    .replace(str(len(old)).encode(), str(len(new)).encode())
    .replace(md5(old).hexdigest().encode(), md5(new).hexdigest().encode())
)
verify(d)
iso = out / "iso"
(iso / "ota_v0").mkdir(parents=True)
for p, v in d.items():
    (iso / p).write_bytes(v)
target = out / "v1.upt"
sp.run(
    [
        "xorriso",
        "-as",
        "mkisofs",
        "-quiet",
        "-R",
        "-J",
        "-V",
        "CDROM",
        "-uid",
        "0",
        "-gid",
        "0",
        "-o",
        target,
        iso,
    ],
    check=True,
)
actual = readiso(target)
assert actual == d
verify(actual)
print(target, sha256(target.read_bytes()).hexdigest())
