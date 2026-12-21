"""Loopback tests under MIPS emulation, using a private scratch card."""
from pathlib import Path
import tempfile, os, subprocess as sp, socket
from contextlib import contextmanager

w=Path(os.environ['W']).resolve()
cmd=['qemu-mipsel','-L',str(w/'base'),str(w/'rust/mipsel-unknown-linux-gnu/release/abyss-radio')]

@contextmanager
def serve(mode,root):
    proc=sp.Popen(cmd+[mode,str(root)],stdout=sp.PIPE)
    try:
        assert proc.stdout.readline().startswith(b'ready')
        yield
    finally:
        proc.terminate()
        proc.wait(timeout=4)

def request(route,method="GET"):
    with socket.create_connection(('127.0.0.1',17831),timeout=4) as s:
        s.sendall(f'{method} /{route} HTTP/1.0\r\n\r\n'.encode())
        f=s.makefile('rb')
        header=f.readline()
        while f.readline() not in (b'',b'\r\n'):
            pass
        payload=f.read(160044)
        return header,payload

with tempfile.TemporaryDirectory(dir=w) as d:
    root=Path(d)
    folder=root/'Music/GABB.EE'
    for i,name in enumerate(('Hardstyle','Hardcore','Deutscher Krach','Mix')):
        (folder/name).mkdir(parents=True)
        file=folder/name/'test.flac'
        sp.run(['ffmpeg','-v','error','-f','lavfi','-i',f'sine=frequency={330+i*100}:duration=0.4',
                '-threads','1','-ac','2',str(file)],check=True)
        (folder/(name+'.m3u')).write_text(name+'/test.flac\n')
    path=root/'radio.txt'
    path.write_text('existing')
    assert sp.run(cmd+['local',d],timeout=5).returncode!=0 and path.read_text()=='existing'
    path.unlink()
    with serve('local-muted',root):
        assert len(path.read_text().splitlines())==4
        assert request('bad')[0].startswith(b'HTTP/1.0 404')
        assert request('0.wav','HEAD')[1]==b''
        data=request('0.wav')[1]
        assert len(data)==160044 and data[:4]==b'RIFF' and not any(data[44:])
    with serve('local',root):
        packets=[request(f'{i}.wav')[1] for i in [0,1,2,3,0]]
        assert all(len(p)==160044 and p[:4]==b'RIFF' and any(p[44:]) for p in packets)
        assert len(set(packets[:4]))==4
print('MIPS local radio passed: existing list, mute, HTTP, EOF, four stations and retune')
