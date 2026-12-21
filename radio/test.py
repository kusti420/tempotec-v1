"""Generate silent-output codec and station tests for the V1 userspace."""
import os
from pathlib import Path
import subprocess as sp
from tempfile import TemporaryDirectory

work = Path(os.environ["W"]).resolve()
player = work / "rust/mipsel-unknown-linux-gnu/release/abyss-radio"
cmd = ["qemu-mipsel", "-L", str(work/"base"), str(player)]
with TemporaryDirectory(dir=work) as directory:
    root = Path(directory)
    for name in ("Hardstyle", "Hardcore"):
        (root/name).mkdir()
    tracks = ["Hardstyle/a.wav", "Hardstyle/b.flac", "Hardcore/c.mp3", "Hardcore/d.ogg"]
    for track in tracks:
        target = root/track
        sp.run(["ffmpeg","-v","error","-f","lavfi","-i","sine=frequency=523:duration=0.4",
                "-threads","1","-ac","2", str(target)],check=True)
        data = sp.check_output(cmd+["pcm",str(target)])
        assert any(data) and 60000 < len(data) < 90000, (track,len(data))
        if track.endswith(".wav"):
            wav = data
        elif track.endswith(".flac"):
            assert data == wav
    for name in ("Hardstyle", "Hardcore"):
        (root/(name+".m3u")).write_bytes(("#EXTM3U\r\n"+"\r\n".join(
            t for t in tracks if t.startswith(name+"/"))+"\r\n").encode())
    run = cmd+["stations",str(root),"next","end","next","prev","end","prev"]
    assert sp.check_output(run,text=True).splitlines()==[
        "Hardstyle 1/2","Hardcore 1/2","Hardcore 2/2","Hardstyle 1/2",
        "Hardcore 2/2","Hardcore 1/2","Hardstyle 1/2"]
    import struct
    with sp.Popen(cmd+["serve",str(root)],stdin=sp.PIPE,stdout=sp.PIPE) as proc:
        def pull(key):
            proc.stdin.write(key)
            proc.stdin.flush()
            station, song, rate, channels, size = struct.unpack("<5I",proc.stdout.read(20))
            assert (rate, channels)==(44100,2)
            data = proc.stdout.read(size)
            assert size and len(data)==size
            return station,song,data
        station,song,first = pull(b".")
        assert (station,song)==(0,0)
        assert pull(b">")[:2]==(1,0)
        station,song,second = pull(b"<")
        assert (station,song)==(0,0) and first+second==wav[:len(first)+len(second)]
        for _ in range(100):
            station,song,_=pull(b".")
            assert station==0
            if song==1:
                break
        assert song==1
        proc.stdin.write(b"q")
        proc.stdin.flush()
        assert proc.wait(timeout=5)==0
    for invalid in ("Hardstyle/../b.flac","/file.wav","Hardcore/c.mp3",""):
        (root/"Hardstyle.m3u").write_text(invalid)
        if not invalid:
            (root/"Hardcore.m3u").write_text("")
        assert sp.run(run,capture_output=True).returncode!=0
    print("MIPS audio and station transitions passed")
