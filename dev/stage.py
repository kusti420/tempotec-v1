"""Stage a verified V1 update through the host's authorized ADB client."""
import hashlib
from pathlib import Path
import subprocess as sp
import sys
import fcntl

base = Path(__file__).resolve().parents[1] / 'work/v1-stage'
card = '/usr/data/mnt/sd_0/'
serial, expected, previous = sys.argv[1:]
lock = (base/'lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)


def adb(*args):
    return sp.check_output(['adb', '-s', serial, *args], timeout=120)


def check_card():
    mounts = adb('shell', 'cat', '/proc/mounts').decode()
    if '/dev/mmcblk0p1 ' + card.rstrip('/') + ' exfat rw,' not in mounts:
        raise SystemExit('Expected writable first exFAT card')


def read(name):
    copy = base/'readback'
    copy.unlink(missing_ok=True)
    adb('pull', card+name, str(copy))
    data = copy.read_bytes()
    print(name, hashlib.sha256(data).hexdigest(), flush=True)
    return data


def checksum(data):
    return (hashlib.md5(data).hexdigest()+'  output/v1/images/v1.upt\n').encode()


def verify(name, data):
    if read(name) != data:
        raise SystemExit('Readback mismatch for '+name)


sp.run([base.parents[1]/'dev/diagnose', serial], check=True)
check_card()
image = (base/'v1.upt').read_bytes()
if hashlib.sha256(image).hexdigest() != expected:
    raise SystemExit('Unexpected local build')
files = {'v1.upt': image, 'v1_md5.txt': checksum(image)}
if (base/'v1_md5.txt').read_bytes() != files['v1_md5.txt']:
    raise SystemExit('Local checksum mismatch')
old = read('v1.upt')
if hashlib.sha256(old).hexdigest() != previous:
    raise SystemExit('Unexpected previous update')
verify('v1_md5.txt', checksum(old))
for name in files:
    adb('push', str(base/name), card+'.'+name+'.pending')
adb('shell', 'sync')
for name, data in files.items():
    verify('.'+name+'.pending', data)
for name, data in files.items():
    check_card()
    pending = '.'+name+'.pending'
    verify(pending, data)
    adb('shell', 'mv', card+pending, card+name)
    adb('shell', 'sync')
    verify(name, data)
for name, data in files.items():
    verify(name, data)
print('Update and checksum verified. No flash or reboot requested.')
