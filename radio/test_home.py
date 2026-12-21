"""Check the real MIPS home state machine and a sandboxed startup handoff."""
import os
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

work = Path(os.environ["W"]).resolve()
player = work / "rust/mipsel-unknown-linux-gnu/release/abyss-radio"
cmd = ["qemu-mipsel", "-L", str(work / "base"), str(player)]
with TemporaryDirectory(dir=work) as directory:
    root = Path(directory)
    def frame(*events):
        return sp.check_output(cmd+["home-screen", str(root), *events])
    home = frame()
    missing = frame("110,180")
    assert len(home) == len(missing) == 230400 and missing != home
    assert frame("play") == frame("120,50") == frame("239,141") == b""
    for station in ["Hardstyle", "Hardcore"]:
        (root / (station+".m3u")).write_text(station+"/Demo - Example.flac\n")
    radio = frame("120,142")
    assert radio not in (home, missing, b"")
    assert frame("120,142","next") != radio
    assert frame("120,142","next","prev") == radio
    assert frame("120,142","110,220","20,20") == radio
    assert frame("120,142","20,20") == home
    assert frame("120,142","20,20","play") == b""
    for name,data in {"home":home,"missing":missing,"radio":radio,
                      "list":frame("120,142","110,220")}.items():
        (work/(name+".ppm")).write_bytes(b"P6\n240 320\n255\n"+data)

    script = Path("radio/start").read_text().replace("/usr/bin/", "./").replace("/run/", "./")
    script = script.replace("/etc/v1-build-id", "./build-id").replace("/usr/data/", "./")
    def stub(name, text):
        p=root/name
        p.write_text("#!/bin/sh\n"+text+"\n")
        p.chmod(0o755)
    stub("hiby_player.sh","echo stock")
    for result in [0,1,127]:
        stub("abyss-radio",f'echo "$1"; exit {result}')
        assert sp.check_output(["sh"],input=script,cwd=root,text=True)=="stock\n"
        assert (root/"abyss.log").read_text()==f"home\nlauncher exit {result}\n"
    (root/"build-id").write_text("a"*32+"\n")
    for launched in (True, False):
        (root/"abyss.log").write_text("")
        assert sp.check_output(["sh"],input=script,cwd=root,text=True)=="stock\n"
        assert bool((root/"abyss.log").read_text()) == launched
    (root/"build-id").unlink()
    (root/"v1-drawing").mkdir()
    (root/"abyss.log").write_text("")
    assert sp.check_output(["sh"],input=script,cwd=root,text=True)=="stock\n"
    assert not (root/"abyss.log").read_text()
print("MIPS home, missing card, navigation, fallback and fish ownership passed")
