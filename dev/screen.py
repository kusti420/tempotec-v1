"""Read the current V1 display through the approved short-lived helper."""
from pathlib import Path
import subprocess as sp
import sys
import re
from PIL import Image

def adb(serial,*args):
    return sp.check_output(['adb','-s',serial,*args], timeout=15)

def capture(serial):
    data = adb(serial,'shell','/tmp/v1-display').strip()
    if not re.fullmatch(b'[0-9a-f]{8,614400}',data) or len(data)%8:
        raise ValueError(f'No screen data: {data[:80]!r}')
    pixels = bytearray()
    for i in range(0,len(data),8):
        n = int(data[i:i+4],16)
        if not n or len(pixels)+2*n > 153600:
            raise ValueError('Invalid run')
        pixels.extend(int(data[i+4:i+8],16).to_bytes(2,'little')*n)
    if len(pixels)!=153600:
        raise ValueError('Incomplete screen')
    h = 2166136261
    for byte in pixels[30*480:]:
        h = ((h ^ byte)*16777619)&0xffffffff
    return f'{h:08x}', (
        Image.frombytes('RGB',(240,320),bytes(pixels),'raw','BGR;16'))

if __name__ == '__main__':
    serial, target = sys.argv[1:]
    fingerprint, image = capture(serial)
    print(fingerprint)
    image.save(target)
