"""Rehearse the V1.2 update flow. The installed helper has no OK action."""
from pathlib import Path
import tempfile
import subprocess as sp
import time
import sys
import re
from screen import adb, capture

here = Path(__file__).resolve().parent
screens = {key: value for key, value in re.findall(
    r'\{"([a-z]+)", 0x([0-9a-f]{8}),', (here/'menu.h').read_text())}
path = ['home','settings','system','scroll','second','third','fourth','firmware','sdcard','cancel']
helper = '/tmp/v1-display'


def navigate(serial, folder, stop_at_prompt=False):
    def observe(allowed):
        deadline = time.monotonic()+5
        while True:
            state, frame = capture(serial)
            if state in allowed or time.monotonic() >= deadline:
                frame.save(folder/(state+'.png'))
                if state not in allowed:
                    raise RuntimeError('Unexpected screen '+state)
                return allowed[state]
            time.sleep(.15)

    def perform(name):
        print(name, flush=True)
        output = adb(serial,'shell',helper,name)
        if output.splitlines()[-1:] != [b'result 0']:
            raise RuntimeError(output)

    state = observe({screens[k]:k for k in ('home','settings','system')})
    while state != 'cancel':
        perform(state)
        successors = path[path.index(state)+1:path.index(state)+2]
        if state == 'system':
            successors = path[3:8]  # HiBy remembers list position.
        state = observe({screens[k]:k for k in successors})
    if stop_at_prompt:
        print("Stopped at confirmation.")
        return
    for action, next_screen in [('cancel','back'),('back','leave'),('leave','exit'),('exit','settings')]:
        perform(action)
        observe({screens[next_screen]:next_screen})
    print('Confirmation reached, cancelled and returned home.')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('serial')
    parser.add_argument('--stop-at-prompt', action='store_true')
    options = parser.parse_args()
    serial = options.serial
    sp.run([here/'diagnose',serial],check=True)
    folder = Path(tempfile.mkdtemp(dir=here.parent/'work',prefix='navigation.'))
    print(folder)
    adb(serial,'push',str(here.parent/'work/v1-stage/display'),helper)
    try:
        navigate(serial,folder,options.stop_at_prompt)
    finally:
        adb(serial,'shell','rm',helper)
