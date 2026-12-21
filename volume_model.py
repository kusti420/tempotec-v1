"""Offline interpolation only. Never write these arrays into the player."""

import itertools
import json
import sys
from pathlib import Path


def midpoint(a, b):
    # Round toward the quieter endpoint.
    assert a >= b
    return (a + b + 1) // 2


def model(path):
    tables = json.loads(path.read_text())["VOLUMES"]
    hw, sw = ({g["Name"]: g["Values"] for g in t["Gains"]} for t in tables)
    software = sw["HDB"]
    for gain, hardware in hw.items():
        assert len(hardware) == len(software) == 101
        stock = list(zip(hardware, software))
        levels = [stock[0]]
        for (h0, s0), (h1, s1) in itertools.pairwise(stock):
            levels.extend([(midpoint(h0, h1), -midpoint(-s0, -s1)), (h1, s1)])
        assert levels[::2] == stock
        assert len(set(levels)) == 201
        assert all(a >= b and c < d for (a, c), (b, d) in itertools.pairwise(levels))
        print(gain, "201 distinct control pairs including mute, peak", levels[-1])


if __name__ == "__main__":
    model(Path(sys.argv[1]))
