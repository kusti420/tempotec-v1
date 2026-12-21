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
    # Constant alternating extrema exercise both signs and the largest gain
    # product. Long enough to sweep every horizontal touch coordinate.
    import wave
    with wave.open(str(root/tracks[0]),"wb") as w:
        w.setparams((2,2,44100,0,"NONE",""))
        w.writeframes(struct.pack("<hh",-32768,32767)*44100*30)
    with sp.Popen(cmd+["session",str(root)],stdin=sp.PIPE,stdout=sp.PIPE) as proc:
        def send(s):
            proc.stdin.write((s+"\n").encode())
            proc.stdin.flush()
        def frame():
            send("frame")
            raw=proc.stdout.read(240*320*3)
            assert len(raw)==240*320*3
            return raw
        def block():
            send("audio")
            station,song,rate,ch,size=struct.unpack("<5I",proc.stdout.read(20))
            data=proc.stdout.read(size)
            assert len(data)==size
            return station,song,data
        idle=frame()
        assert block()==(0,0,b"")
        send("120,170")
        levels=set()
        for x in range(240):
            send(f"{x},300")
            level=(x*200+119)//239
            levels.add(level)
            station,song,data=block()
            assert (station,song)==(0,0)
            assert struct.unpack_from("<hh",data)==(
                -(32768*level*level//40000),32767*level*level//40000)
        assert levels==set(range(201))
        send("+")
        assert struct.unpack_from("<hh",block()[2])==(-32768,32767)
        send("0,280")
        send("-")
        assert not any(block()[2])
        send("play")
        assert frame()==idle
        send("list")
        stations=frame()
        assert stations!=idle
        send("8,110")
        other=frame()
        assert other!=idle and other!=stations
        send("hold-")
        assert frame()==idle
        send("hold+")
        assert frame()==other
        send("play")
        for action,want in [("next",0),("prev",1),("hold+",0),("hold-",1),
                            ("200,180",0),("0,180",1)]:
            send(action)
            assert block()[0]==want
        send("quit")
        assert proc.wait(timeout=5)==0
    print("MIPS screen, mute, pause, station controls and all slider coordinates passed")
    for invalid in ("Hardstyle/../b.flac","/file.wav","Hardcore/c.mp3",""):
        (root/"Hardstyle.m3u").write_text(invalid)
        if not invalid:
            (root/"Hardcore.m3u").write_text("")
        assert sp.run(run,capture_output=True).returncode!=0
    print("MIPS audio and station transitions passed")
