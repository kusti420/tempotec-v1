"""Recognize known kernel startup failures even if HiBy is still running."""
import sys
from pathlib import Path


def check(log):
    if 'sahd_init' not in log:
        raise ValueError('Missing audio startup evidence')
    for line in log.splitlines():
        if any(s in line for s in ('sahd_open: malloc', 'system_main_thr: page allocation failure',
                                   'Out of memory: Kill process', 'Kernel panic')):
            raise ValueError(line)


if __name__ == '__main__':
    check(Path(sys.argv[1]).read_text(errors='replace'))
