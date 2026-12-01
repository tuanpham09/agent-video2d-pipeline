#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test check_scenery: lặp bối cảnh, trong/ngoài sai, ngày/đêm sai, tương tác nghèo phải bị bắt; cảnh tốt phải sạch."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import check_scenery as C  # noqa: E402


def mk(scenes, locs, shots, line_dur=4.0):
    d = Path(tempfile.mkdtemp())
    (d / "script").mkdir()
    (d / "audio").mkdir()
    sc_json, man, t = [], [], 0.0
    for sc in scenes:
        lines = []
        mlines = []
        for i in range(sc.get("n", 3)):
            lid = f"{sc['id']}_L{i + 1}"
            lines.append({"id": lid, "speaker": "a", "text": "x y z"})
            mlines.append({"id": lid, "text": "x y z", "start": t, "duration": line_dur})
            t += line_dur
        sc_json.append({"id": sc["id"], "setting": sc["setting"], "cast": sc.get("cast", []), "lines": lines})
        man.append({"id": sc["id"], "lines": mlines})
    (d / "script" / "script.json").write_text(json.dumps({"scenes": sc_json}), encoding="utf-8")
    (d / "audio" / "manifest.json").write_text(json.dumps({"scenes": man}), encoding="utf-8")
    (d / "script" / "bible.json").write_text(json.dumps({"locations": locs, "props": [{"id": "tray"}],
                                                          "characters": [{"id": "a"}, {"id": "b"}]}), encoding="utf-8")
    (d / "script" / "shotlist.json").write_text(json.dumps({"shots": shots}), encoding="utf-8")
    return d


def codes(r):
    return sorted({i["code"] for i in r["issues"]})


LI = {"id": "li", "lib": "house_altar_room", "kind": "int", "light_states": ["warm", "dark", "day"]}
LE = {"id": "le", "lib": "village_yard_night", "kind": "ext", "light_states": ["warm", "dark"]}


def S(i, loc, tm="night", ie="int"):
    return {"id": f"S{i}", "setting": {"location": loc, "int_ext": ie, "time": tm, "frame": "present"}}


def shot(i, sc, loc, **kw):
    d = {"id": f"SH{i}", "line_ids": [f"{sc}_L1"], "location": loc, "light": "warm", "size": "medium", "camera": "static",
         "characters": [{"id": "a", "at": "L"}, {"id": "b", "at": "R"}], "beats": [{"line_id": f"{sc}_L1", "t": 0.5, "do": "x"}]}
    d.update(kw)
    return d


def main():
    ok = True

    def chk(name, got, want):
        nonlocal ok
        good = got == want
        ok &= good
        print(("ok   " if good else "FAIL ") + f"{name}: {got!r}" + ("" if good else f" (muốn {want!r})"))

    # SC1: scene nói ext, địa điểm int
    chk("SC1 int/ext lệch", "SC1" in codes(C.scan(mk([S(1, "li", ie="ext")], [LI], []))), True)
    # SC2: bible nói ext nhưng asset library là nội thất
    bad = dict(LI, kind="ext")
    chk("SC2 kind lệch asset", "SC2" in codes(C.scan(mk([S(1, "li", ie="ext")], [bad], []))), True)
    # SC3: shot lạc ra ngoài nhà
    r = C.scan(mk([S(1, "li")], [LI, LE], [shot(1, "S1", "le")]))
    chk("SC3 shot lạc nơi", "SC3" in codes(r), True)
    chk("SC3 insert hợp lệ", "SC3" in codes(C.scan(mk([S(1, "li")], [LI, LE], [shot(1, "S1", "le", kind="insert")]))), False)
    # SC4: ngày mà bible thiếu day / shot dùng dark
    nodayb = dict(LI, light_states=["warm", "dark"])
    chk("SC4 bible thiếu day", "SC4" in codes(C.scan(mk([S(1, "li", tm="day")], [nodayb], []))), True)
    chk("SC4 shot ngày dùng dark", "SC4" in codes(C.scan(mk([S(1, "li", tm="day")], [LI], [shot(1, "S1", "li", light="dark")]))), True)
    chk("SC4 đúng day thì sạch", "SC4" in codes(C.scan(mk([S(1, "li", tm="day")], [LI], [shot(1, "S1", "li", light="day")]))), False)
    # SC5: 4/6 cảnh cùng nơi, 3 cảnh liền
    r = C.scan(mk([S(i, "li") for i in range(1, 5)] + [S(5, "le", ie="ext"), S(6, "le", ie="ext")], [LI, LE], []))
    chk("SC5 lặp địa điểm", "SC5" in codes(r), True)
    # SC6/SC7: chuỗi dài cùng nơi, ít góc
    long = [shot(i, "S1", "li") for i in range(1, 4)]
    for i, sh in enumerate(long):
        sh["line_ids"] = [f"S1_L{i + 1}"]
        sh["beats"][0]["line_id"] = f"S1_L{i + 1}"
    r = C.scan(mk([S(1, "li")], [LI], long, line_dur=12.0), max_run=25)
    chk("SC6 chuỗi dài", "SC6" in codes(r), True)
    chk("SC7 ít góc", "SC7" in codes(r), True)
    varied = [shot(1, "S1", "li", size="wide"), shot(2, "S1", "li", size="close", focus="a"), shot(3, "S1", "li", size="medium", camera="push_in", kind="insert")]
    for i, sh in enumerate(varied):
        sh["line_ids"] = [f"S1_L{i + 1}"]
        sh["beats"][0]["line_id"] = f"S1_L{i + 1}"
    chk("SC7 đủ góc thì không báo SC7", "SC7" in codes(C.scan(mk([S(1, "li")], [LI], varied, line_dur=12.0), max_run=25)), False)
    # SC9/SC10/SC11: hai người chỉ nhìn/gật, đứng yên cùng bố cục
    poor = [shot(1, "S1", "li", beats=[{"line_id": "S1_L1", "t": 0.5, "do": "x", "set": {"a": {"gaze": "right"}}}]),
            shot(2, "S1", "li", beats=[{"line_id": "S1_L1", "t": 0.5, "do": "x", "set": {"b": {"emotion": "sad"}}}])]
    poor[1]["line_ids"] = ["S1_L2"]
    poor[1]["beats"][0]["line_id"] = "S1_L2"
    r = C.scan(mk([S(1, "li")], [LI], poor))
    chk("SC9 tương tác nghèo", "SC9" in codes(r), True)
    chk("SC10 không có beat quan hệ", "SC10" in codes(r), True)
    chk("SC11 đứng yên cùng bố cục", "SC11" in codes(r), True)
    rich = [shot(1, "S1", "li", beats=[{"line_id": "S1_L1", "t": 0.5, "do": "x", "move": {"char": "a", "to": "C", "dur": 1.0}, "physical": True}]),
            shot(2, "S1", "li", characters=[{"id": "a", "at": "C"}, {"id": "b", "at": "R"}],
                 beats=[{"line_id": "S1_L2", "t": 0.5, "do": "x", "hand_over": {"prop": "tray", "from": "a", "to": "b", "dur": 1.0}, "physical": True}])]
    rich[1]["line_ids"] = ["S1_L2"]
    r = C.scan(mk([S(1, "li")], [LI], rich))
    chk("tương tác giàu: không SC9/10/11", [c for c in codes(r) if c in ("SC9", "SC10", "SC11")], [])
    solo = [shot(i, "S1", "li", characters=[{"id": "a", "at": "L"}]) for i in range(1, 5)]
    for i, sh in enumerate(solo):
        sh["line_ids"] = [f"S1_L{i + 1}"]
        sh["beats"][0]["line_id"] = f"S1_L{i + 1}"
    solo[2]["characters"] = [{"id": "b", "at": "R"}]
    chk("SC12 toàn shot một người", "SC12" in codes(C.scan(mk([dict(S(1, "li"), n=4)], [LI], solo))), True)
    print("OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
