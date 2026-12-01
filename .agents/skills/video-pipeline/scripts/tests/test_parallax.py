#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test layer_js (2.5D): đầu shot là phép đồng nhất; mọi lớp luôn phủ kín khung nhìn suốt shot; parallax off không sinh gì."""
import re
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_video as B  # noqa: E402

W, H = B.W, B.H


def stub(v0, v1, parallax="on", strength=1.0):
    return SimpleNamespace(parallax=parallax, shot={"parallax_strength": strength}, light_ids=["a", "b"], far_overscan=1.0,
                           camera=lambda: (" ".join(map(str, v0)), " ".join(map(str, v1))))


def parse(lines):
    res = {}
    for ln in lines:
        layer = re.search(r"layer-(\w+)", ln).group(1)
        nums = [float(x) for x in re.findall(r"(?:x|y|scale): (-?[\d.]+)", ln)]
        res[layer] = nums  # x0,y0,s0,x1,y1,s1
    return res


def covers(n, v0, v1):
    for u in (0, .25, .5, .75, 1):
        tx, ty, k = (n[i] + (n[i + 3] - n[i]) * u for i in range(3))
        vx, vy, vw, vh = (v0[i] + (v1[i] - v0[i]) * u for i in range(4))
        if tx > vx + 1 or ty > vy + 1 or tx + k * W < vx + vw - 1 or ty + k * H < vy + vh - 1:
            return False
    return True


def main():
    ok = True
    cases = {
        "truck_r": ((0, 0, 1920, 1080), (160, 0, 1920, 1080)),
        "dolly_in": ((0, 0, 1920, 1080), (120, 67.5, 1680, 945)),
        "dolly_out": ((120, 67.5, 1680, 945), (0, 0, 1920, 1080)),
        "tĩnh": ((200, 100, 1600, 900), (200, 100, 1600, 900)),
    }
    for name, (v0, v1) in cases.items():
        n = parse(B.Stage.layer_js(stub(v0, v1), 4.0))
        c = set(n) == {"far", "near"} and all(covers(n[k], v0, v1) for k in n)
        ok &= c
        print(("ok   " if c else "FAIL ") + f"{name}: lớp xa/gần phủ kín khung nhìn")
    off = B.Stage.layer_js(stub(*cases["truck_r"], parallax="off"), 4.0)
    ok &= off == []
    print(("ok   " if off == [] else "FAIL ") + "parallax off không sinh lệnh")
    print("OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
