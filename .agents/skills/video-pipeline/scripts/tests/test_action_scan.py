#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test action_scan: động từ trong lời kể phải ra đúng trạng thái COVERED/MISSING/WRONGWHO/TIMING/GENERIC/NOSFX/NOSHOT."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import action_scan as A  # noqa: E402

TEXT = "Mẹ tôi quỳ xuống bên mâm khăn."          # quỳ = token 3 (0-based: Mẹ0 tôi1 quỳ2)


def mk(text, beats, chars=("me", "host"), speaker="host", sfx=(), initial=None):
    d = Path(tempfile.mkdtemp())
    (d / "script").mkdir()
    (d / "audio").mkdir()
    (d / "script" / "script.json").write_text(json.dumps({"scenes": [{"id": "S1", "lines": [
        {"id": "L1", "speaker": speaker, "text": text}]}]}, ensure_ascii=False), encoding="utf-8")
    (d / "script" / "bible.json").write_text(json.dumps({"characters": [
        {"id": "host", "name": "Lâm (Người kể)"}, {"id": "me", "name": "Người Mẹ"}], "props": [{"id": "cua"}]}), encoding="utf-8")
    ntok = len(text.split())
    (d / "audio" / "manifest.json").write_text(json.dumps({"scenes": [{"id": "S1", "lines": [
        {"id": "L1", "text": text, "start": 10.0, "duration": float(ntok)}]}]}), encoding="utf-8")
    shot = {"id": "SH1", "line_ids": ["L1"], "characters": [{"id": c, "stance": (initial or {}).get(c, "stand")} for c in chars],
            "beats": [dict(b, line_id="L1", do="x") for b in beats], "sfx": list(sfx)}
    (d / "script" / "shotlist.json").write_text(json.dumps({"shots": [shot]}), encoding="utf-8")
    return d


def top(r):
    return [i["status"] for i in r["items"] if i["action"] == "quy"][0]


def main():
    ok = True

    def chk(name, got, want):
        nonlocal ok
        good = got == want
        ok &= good
        print(("ok   " if good else "FAIL ") + f"{name}: {got!r}" + ("" if good else f" (muốn {want!r})"))

    kneel = {"t": 2.0, "set": {"me": {"stance": "kneel"}}, "physical": True}
    sfx = [{"cue": "k", "src": "x", "t": 2.05}]
    chk("quỳ đúng người, đúng giờ, có SFX", top(A.scan(mk(TEXT, [kneel], sfx=sfx))), "COVERED")
    chk("quỳ nhưng không SFX → NOSFX", top(A.scan(mk(TEXT, [kneel]))), "NOSFX")
    chk("không có beat → MISSING", top(A.scan(mk(TEXT, [{"t": 1.0, "set": {"me": {"emotion": "sad"}}}]))), "MISSING")
    chk("người khác quỳ → WRONGWHO", top(A.scan(mk(TEXT, [{"t": 2.0, "set": {"host": {"stance": "kneel"}}, "physical": True}], sfx=sfx))), "WRONGWHO")
    chk("lệch giờ 3 s → TIMING", top(A.scan(mk(TEXT, [dict(kneel, t=5.0)], sfx=[{"cue": "k", "src": "x", "t": 5.0}]))), "TIMING")
    chk("tư thế ban đầu quỳ → COVERED", top(A.scan(mk(TEXT, [], initial={"me": "kneel"}))), "COVERED")
    chk("phủ định 'không quỳ' bị bỏ", [i for i in A.scan(mk("Mẹ không quỳ xuống.", []))["items"] if i["action"] == "quy"], [])
    chk("câu giả định → GENERIC", top(A.scan(mk("Nếu mẹ quỳ xuống thì sao.", []))), "GENERIC")
    chk("lời thoại nhân vật → GENERIC", top(A.scan(mk("Mẹ quỳ xuống đi.", [], speaker="me"))), "GENERIC")
    r = A.scan(mk(TEXT, [kneel], sfx=sfx))
    chk("chủ thể 'mẹ tôi' = me", [i["subject"] for i in r["items"] if i["action"] == "quy"][0], "me")
    chk("reach-pose tính là reach", [i["status"] for i in A.scan(mk("Mẹ chạm vào khăn.", [{"t": 1.0, "set": {"me": {"pose": "reach-l"}}, "physical": True}], sfx=[{"cue": "k", "src": "x", "t": 1.0}]))["items"] if i["action"] == "cam_nam"], ["COVERED"])
    print("OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
