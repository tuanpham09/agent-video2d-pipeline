#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test look_fx: tắt = không phát gì; bật = có defs/filter/overlay; nguồn lửa theo lib; không hex (R2.5)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import look_fx as L  # noqa: E402


class FakeSt:
    sid = "s1"
    props = {
        "nen_trai": {"x0": 100, "y0": 200, "k": 0.45, "lib": "candle"},
        "den_dau": {"x0": 900, "y0": 400, "k": 0.45, "lib": "oil_lamp"},
        "ban": {"x0": 0, "y0": 0, "k": 1, "lib": "table"},
    }
    prop_state = {"nen_trai": "lit", "den_dau": "lit", "ban": "lit"}
    loc = {"slots": {"window": {"x": 1500, "y": 400}}}


def test_off():
    assert L.resolve_look({}, None) is None
    assert L.resolve_look({}, "flat") is None
    assert L.resolve_look({"look": False}, "cinematic") is None


def test_override():
    lk = L.resolve_look({}, {"preset": "cinematic", "rays": False, "grain": 0.1})
    assert lk["rays"] is False and lk["grain"] == 0.1 and lk["shade"] is True


def test_flames_by_lib():
    fx = L.LookFX(FakeSt(), L.resolve_look({}, "cinematic"))
    keys = [k for k, _, _ in fx.flames()]
    assert keys == ["nen_trai", "den_dau"]          # không theo tên khoá, bàn không có lửa
    gx, gy = fx.light_xy()
    assert abs(gx - ((100 + 60 * .45 + 900 + 80 * .45) / 2)) < 1e-6
    fx.st.prop_state["nen_trai"] = "out"
    assert [k for k, _, _ in fx.flames()] == ["den_dau"]


def test_light_fallback_window():
    st = FakeSt()
    st.prop_state = {}
    assert L.LookFX(st, L.resolve_look({}, "cinematic")).light_xy() == (1500, 400)


def test_markup_and_no_hex():
    fx = L.LookFX(FakeSt(), L.resolve_look({}, "cinematic"))
    out = fx.defs() + fx.overlay() + fx.finish() + fx.wrap_char("a", 500, "<svg/>") + fx.ground_part(500, 900, 1)
    assert "fx-shadeL" in out and "fx-g-den_dau" in out and "fx-vig" in out
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b(?!\w)", re.sub(r'url\(#[^)]*\)|id="[^"]*"|"#[^"]*"', "", out))
    assert "feMorphology" in fx.defs()


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("OK")
