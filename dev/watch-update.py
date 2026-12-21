"""Observe one updater reboot without sending any input."""
from pathlib import Path
import subprocess as sp
import sys
import time
import re

serial, marker = sys.argv[1:]
expected = Path(marker).read_text().strip()
if not re.fullmatch('[0-9a-f]{32}', expected):
    raise SystemExit('Invalid build ID')


def connected():
    for path in Path('/sys/bus/usb/devices').glob('*/serial'):
        try:
            if path.read_text().strip() == serial:
                return True
        except OSError:
            continue
    return False


def read(*args):
    return sp.check_output(['adb', '-s', serial, 'shell', *args], timeout=10).decode()


deadline = time.monotonic() + 180
for present in (True, False, True):
    while connected() != present:
        if time.monotonic() >= deadline:
            raise SystemExit('USB transition timed out')
        time.sleep(.2)
    print('USB present', present, flush=True)

while time.monotonic() < deadline:
    result = sp.run([Path(__file__).with_name('diagnose'), serial])
    if result.returncode:
        if result.returncode == 97:
            raise SystemExit(97)
        time.sleep(2)
        continue
    actual = read('cat', '/etc/v1-build-id').strip()
    if actual != expected:
        raise SystemExit('Unexpected build: ' + actual)
    processes = read('ps')
    if all(p in processes for p in ('/usr/lib/hiby_player','/usr/bin/v1-keys','adbd')) and (
            '/dev/mmcblk0p1 /usr/data/mnt/sd_0 exfat rw,' in read('cat','/proc/mounts')):
        print('Verified', actual, 'HiBy, keys, ADB and first exFAT card')
        break
    time.sleep(2)
else:
    raise SystemExit('Startup checks timed out')
