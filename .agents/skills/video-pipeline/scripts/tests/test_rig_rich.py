#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test gói rich/noir của build_rig: rig thường không đổi; rich thêm trạng thái; noir đổi mặt; không combinator `>`; không tràn khung."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import build_rig as B  # noqa: E402
from library import load_palette  # noqa: E402

PAL = load_palette(B.DEFAULT_LIBRARY, ["base", "folk-horror-vn"], {})
CAT = json.loads((B.DEFAULT_LIBRARY / "rigs" / "archetypes.json").read_text(encoding="utf-8"))


def mk(**rig):
    return B.Rig({"id": "t", "name": "t", "rig": {"archetype": "adult_f", "outfit": "mourning", **rig}}, PAL, CAT)


def test_plain_rig_has_no_rich():
    s = mk().svg({})
    for bad in ("m-scream", "class=\"bags\"", "lidline", "chin-shade", "[data-stance='crouch']", "hands-up", "terrified"):
        assert bad not in s, bad


def test_tables_disjoint():
    assert not set(B.EMOTIONS) & set(B.EMOTIONS_RICH)
    assert not set(B.POSES) & set(B.POSES_RICH)
    need = {"byl", "byr", "br", "lid", "ps", "es", "shade", "tear", "mouth", "mc", "gx"}
    for n, e in B.EMOTIONS_RICH.items():
        assert need <= set(e), n
        assert e["mouth"] in ("closed", "half", "open", "round") + B.MOUTHS_RICH, n


def test_rich_adds_states_only():
    s = mk(rich=True).svg({})
    for k in ("m-scream", "m-grin", "m-gritted", "m-wobble", "class=\"bags\"", "class=\"sweat\"", "terrified", "hands-up", "[data-stance='crouch']"):
        assert k in s, k
    assert "lidline" not in s and "iris" not in s     # rich không đổi kiểu vẽ
    assert mk(rich=True).noir is False and mk(style="noir").rich is True


def test_noir_look():
    s = mk(style="noir").svg({})
    assert "lidline" in s and "face-shade" in s and "chin-shade" in s and "hair-hi" in s
    assert mk(style="noir").hs > mk().hs
    assert mk(style="noir", archetype="ghost_woman").noir is True
    sh = B.Rig({"id": "s", "name": "s", "rig": {"archetype": "spirit_shadow", "style": "noir"}}, PAL, CAT)
    assert sh.noir is False        # bóng ma giữ kiểu riêng


def test_no_child_combinator():
    import re
    for kw in ({"rich": True}, {"style": "noir"}):
        css = mk(**kw).css()
        assert not re.search(r"[\w\]\)]\s*>\s*[\w.*\[]", css), kw


def test_bounds_ok_for_every_archetype():
    for a in CAT["archetypes"]:
        r = B.Rig({"id": "t", "name": "t", "rig": {"archetype": a, "style": "noir"}}, PAL, CAT)
        assert B.bounds_errors(r) == [], (a, B.bounds_errors(r))
        assert not r.missing, (a, r.missing)


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
    print("OK")
