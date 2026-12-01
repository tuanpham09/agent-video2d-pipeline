#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test frame_audit: bắt đúng lỗi move-không-di-chuyển (tween nhắm <g>), nhân vật/đạo cụ bị camera cắt, và không báo oan bản đúng."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import frame_audit as FA  # noqa: E402

VB = 'tl.fromTo("#S-stage", {attr: {viewBox: "0 0 1920 1080"}}, {attr: {viewBox: "0 0 1920 1080"}, duration: 4.0, ease: "none"}, 0);'


def html(char_tag="svg", vb=VB, door_x=1500):
    return (vb + f'<svg id="S-host-pos" x="700.0" y="350.0" width="520.0" height="600.0" viewBox="0 0 520 600"><g id="S-host" class="rig"></g></svg>'
            f'<svg id="S-p1-pos" x="{door_x}" y="400" width="234" height="504" viewBox="0 0 260 560" data-lib-id="S-p1-door"></svg>'
            + ('tl.to("#S-host-pos", {attr: {x: 1200.0}, duration: 1.60, ease: "power1.inOut"}, 0.30);' if char_tag == "svg" else
               'tl.to("#S-host", {attr: {x: 1200.0}, duration: 1.60, ease: "power1.inOut"}, 0.30);'))


def sd(beats, props=None):
    shot = {"id": "S", "characters": [{"id": "host"}], "props": props or [{"id": "door", "key": "door"}], "size": "wide"}
    return {"id": "S", "shot": shot, "raw": {"kind": "action"}, "dur": 4.0, "lines": [{"speaker": "host", "text": "Chị đi ra."}],
            "beats": [(t, b) for t, b in beats], "marks": [(0.1, "đầu"), (2.0, "beat"), (3.9, "cuối")]}


def codes(F):
    return {c for _, c, _ in F}


def levels(F, code):
    return {l for l, c, _ in F if c == code}


def main():
    ok = True

    def chk(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("ok   " if cond else "FAIL ") + name)

    bible = {"props": [{"id": "door", "lib": "door"}], "locations": []}
    mv = [(0.3, {"move": {"char": "host", "to": "R", "dur": 1.6}})]
    F = FA.audit_shot(sd(mv), FA.Geo(html("svg"), "S"), Path("."), bible)
    chk("bản đúng (tween trên svg): không lỗi F1/F2", not (levels(F, "F1") | levels(F, "F2")) & {"LỖI"})
    F = FA.audit_shot(sd(mv), FA.Geo(html("g"), "S"), Path("."), bible)
    chk("tween attr x nhắm <g> → F1 LỖI", "LỖI" in levels(F, "F1"))
    nomove = html("svg").replace('tl.to("#S-host-pos", {attr: {x: 1200.0}, duration: 1.60, ease: "power1.inOut"}, 0.30);', "")
    F = FA.audit_shot(sd(mv), FA.Geo(nomove, "S"), Path("."), bible)
    chk("beat move không có tween → F2 LỖI", "LỖI" in levels(F, "F2"))
    cut = VB.replace('"0 0 1920 1080"}, duration', '"0 0 1200 675"}, duration')
    beats = [(2.0, {"set": {"prop:door": "open"}})]
    F = FA.audit_shot(sd(beats), FA.Geo(html("svg", vb=cut), "S"), Path("."), bible)
    chk("camera cắt đạo cụ được beat nhắc → F3 LỖI", "LỖI" in levels(F, "F3"))
    F = FA.audit_shot(sd(beats), FA.Geo(html("svg"), "S"), Path("."), bible)
    chk("đạo cụ trong khung → không lỗi F3", "LỖI" not in levels(F, "F3"))
    g = FA.Geo(html("svg"), "S")
    chk("vị trí nhân vật nội suy: đầu 700, cuối 1200", abs(g.box_at("S-host-pos", 0.0)["x"] - 700) < 1 and abs(g.box_at("S-host-pos", 3.9)["x"] - 1200) < 1)
    rows = [{"id": f"S{i}", "size": "wide", "camera": "static", "dur": 3.0} for i in range(7)]
    chk("3 shot liền cùng cỡ → F6", "F6" in codes(FA.pacing(rows)))
    print("OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
