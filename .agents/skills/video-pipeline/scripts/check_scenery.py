#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_scenery.py — bối cảnh KHÔNG lặp nhàm, trong/ngoài nhà ĐÚNG, ban ngày/ban đêm ĐÚNG, nhân vật tương tác ĐỦ PHONG PHÚ

Ba lỗi người dùng hay thấy (luật R15 đề xuất, xem references/RULES-R15-proposal.md):
  1. Bối cảnh lặp: cả đoạn dài ở cùng một phòng/cùng một khung, không đổi góc, không cắt sang nơi khác.
  2. Trong/ngoài nhà sai: kịch bản nói trong nhà mà hình là sân/hiên; hoặc id bible nói "ext" mà asset library là nội thất;
     cảnh ban ngày dùng asset/ánh sáng ban đêm.
  3. Tương tác nhân vật nghèo: ≥ 2 người trong cảnh nhưng chỉ nhìn/gật; không đi lại, không chạm/đưa đồ, không đổi tư thế.

Mã kiểm (E = lỗi, W = cảnh báo; --strict coi W về lặp/tương tác là lỗi khi chạy gate full):
  SC1  E  `scene.setting.int_ext` ≠ `bible.locations[].kind` của địa điểm cảnh
  SC2  E  `bible.kind` ≠ nhãn trong/ngoài của asset library (tags interior/exterior) — id bible nói int mà asset chỉ exterior (hoặc ngược lại)
  SC3  W  `shot.location` ≠ địa điểm cảnh và shot không phải insert/cutaway (cảnh trong nhà bỗng hiện ngoài nhà)
  SC4  E  cảnh `time: day` mà shot dùng ánh sáng dark/red_flash không có `note` cố ý; W: asset chỉ có nhãn đêm, thư viện chưa có biến thể ngày
  SC5  W  một địa điểm chiếm quá nhiều cảnh (> --max-share, mặc định 25 %) hoặc ≥ 3 cảnh liền cùng địa điểm không có cảnh chèn
  SC6  W  một chuỗi shot liền ở cùng địa điểm kéo dài > --max-run giây (mặc định 25) mà không cắt sang nơi khác/insert
  SC7  W  trong chuỗi đó chỉ có ≤ 2 "góc nhìn" khác nhau (size, focus, camera) — nên ≥ 3 góc + 1 insert/macro
  SC8  W  video > 60 s mà < 1 lần đổi địa điểm/30 s (nhịp đổi nơi quá thưa)
  SC9  W  cảnh có ≥ 2 nhân vật mà beat chỉ toàn nhìn/gật/đổi nét mặt (không có move/reach/hand_over/đổi tư thế/đạo cụ đổi state)
  SC10 W  cảnh ≥ 2 người không có beat "quan hệ" (look tới người kia, hand_over, reach tới người kia, move lại gần/xa)
  SC12 W  cảnh ≥ 2 nhân vật mà < 35 % shot có ≥ 2 người cùng khung (toàn cận cảnh một người)
  SC11 W  hai shot liền trong cảnh ≥ 2 người cùng bố cục nhân vật (cùng vị trí L/C/R, không move) — đối thoại thiếu đổi vị trí/qua vai

  python check_scenery.py --project projects/<slug> [--strict] [--json] [--max-run 25] [--max-share 0.35]
Giới hạn: "góc nhìn" chỉ đo bằng size/focus/camera/location (không phân tích ảnh); đánh giá có ĐẸP/hấp dẫn vẫn phải mở ảnh xem.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
from action_scan import evidence  # noqa: E402
from behaviors import expand_shot, load_library  # noqa: E402

LIB_INDEX = ROOT / "library" / "index.json"
PASSIVE = {"gaze", "emotion"}                                   # chỉ nhìn/đổi nét mặt = tương tác nghèo
ACTIVE = {"move", "reach", "give", "posture_kneel", "posture_sit", "posture_lie", "prop_state"}
import os
DEBUG = bool(os.environ.get('SCENERY_DEBUG'))
TIME_LIGHT = {"day": {"day"}, "dusk": {"dusk", "dawn"}, "dawn": {"dawn", "dusk"}, "night": {"night", "dark", "warm"}}
INSERT_KINDS = {"insert", "cutaway", "macro"}


def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def lib_locations() -> dict:
    ix = _load(LIB_INDEX)
    its = ix["items"] if isinstance(ix, dict) and "items" in ix else ix
    return {i["id"]: i for i in its if i.get("kind") == "location"}


def lib_kind(item: dict | None) -> str | None:
    """'int' | 'ext' | None (không rõ/cả hai) theo tags interior/exterior."""
    if not item:
        return None
    t = {str(x).lower() for x in item.get("tags", [])}
    i, e = "interior" in t, "exterior" in t
    return "int" if i and not e else "ext" if e and not i else None


def lib_night_only(item: dict | None) -> bool:
    t = {str(x).lower() for x in (item or {}).get("tags", [])}
    day = {"day", "ngày", "ban ngày", "daylight"}
    return bool(t & {"night", "đêm", "ban đêm"}) and not (t & day)


def shot_windows(shots: list[dict], lines: dict) -> dict:
    out = {}
    for sh in shots:
        lids = [l for l in sh.get("line_ids", []) if l in lines]
        if not lids:
            continue
        span = sh.get("span")
        a0 = lines[lids[0]]["start"] + (float(span[0]) if span else 0.0)
        if span:
            a1 = lines[lids[0]]["start"] + float(span[1])
        else:
            a1 = lines[lids[-1]]["start"] + lines[lids[-1]]["duration"]
        out[sh["id"]] = (a0, a1)
    return out


def scan(proj: Path, max_run: float = 25.0, max_share: float = 0.25) -> dict:
    script = _load(proj / "script" / "script.json")
    bible = _load(proj / "script" / "bible.json")
    shots = _load(proj / "script" / "shotlist.json")
    shots = shots.get("shots", shots)
    mp = proj / "audio" / "manifest.json"
    lines = {}
    if mp.exists():
        for sc in _load(mp).get("scenes", []):
            for ln in sc.get("lines", []):
                lines[ln["id"]] = ln
    libloc = lib_locations()
    blocs = {l["id"]: l for l in bible.get("locations", [])}
    prop_ids = {p["id"] for p in bible.get("props", [])}
    scene_of = {ln["id"]: sc for sc in script["scenes"] for ln in sc["lines"]}
    scenes = {sc["id"]: sc for sc in script["scenes"]}
    win = shot_windows(shots, lines)
    blib = load_library()
    issues: list[dict] = []

    def add(code, sev, where, msg, fix):
        issues.append({"code": code, "sev": sev, "where": where, "msg": msg, "fix": fix})

    # ── SC1/SC2/SC4a: kịch bản ↔ bible ↔ library ─────────────────────────────
    for sc in script["scenes"]:
        st = sc.get("setting") or {}
        loc = blocs.get(st.get("location"))
        if loc and st.get("int_ext") and loc.get("kind") and st["int_ext"] != loc["kind"]:
            add("SC1", "E", sc["id"], f"scene nói `{st['int_ext']}` nhưng địa điểm {loc['id']} là `{loc['kind']}`",
                "đổi location sang nơi cùng loại hoặc sửa setting.int_ext; nếu thật sự đi ra/vào thì tách thành 2 cảnh có `from`")
    for lid, loc in blocs.items():
        item = libloc.get(loc.get("lib"))
        k = lib_kind(item)
        if k and loc.get("kind") and k != loc["kind"]:
            add("SC2", "E", lid, f"bible `{loc['kind']}` nhưng asset library `{loc['lib']}` là {'nội thất' if k == 'int' else 'ngoại cảnh'} (tags)",
                "chọn asset đúng loại (library.py list --kind location --tag interior|exterior) hoặc sửa kind")
    # ── theo cảnh: ánh sáng/thời gian + shot lạc nơi ─────────────────────────
    by_scene: dict[str, list[dict]] = {}
    for sh in shots:
        lids = sh.get("line_ids", [])
        sc = scene_of.get(lids[0]) if lids else None
        if sc:
            by_scene.setdefault(sc["id"], []).append(sh)
    for sid, shs in by_scene.items():
        st = scenes[sid].get("setting") or {}
        sloc, tm = st.get("location"), st.get("time")
        for sh in shs:
            if sh.get("location") != sloc and sh.get("kind") not in INSERT_KINDS and st.get("frame") not in ("cutaway",):
                a = blocs.get(sh.get("location"), {}).get("kind")
                b = blocs.get(sloc, {}).get("kind")
                add("SC3", "W", sh["id"], f"shot ở {sh.get('location')} ({a}) khác địa điểm cảnh {sloc} ({b}) mà không phải insert/cutaway",
                    "đặt `kind: insert|cutaway` nếu cố ý (cảnh chèn), hoặc dùng đúng địa điểm; trong nhà thì đừng hiện sân/hiên")
            if tm == "day" and sh.get("light") not in ("day", None) and not sh.get("note") and "day" in set((libloc.get((blocs.get(sh.get("location")) or {}).get("lib")) or {}).get("light_states", [])):
                add("SC4", "E", sh["id"], f"cảnh `day` nhưng shot dùng ánh sáng `{sh['light']}` (asset có `day`)", "đặt `light: day` hoặc thêm `note` giải thích (cảnh rèm kín/hầm)")

    for sc in script["scenes"]:
        st = sc.get("setting") or {}
        loc = blocs.get(st.get("location")) or {}
        need = TIME_LIGHT.get(st.get("time"))
        item = libloc.get(loc.get("lib"))
        if not need or not loc or not item:
            continue
        lib_states = set(item.get("light_states", []))
        bible_states = set(loc.get("light_states") or [])
        if not (lib_states & need):
            add("SC4", "W", sc["id"], f"cảnh `{st['time']}` nhưng asset `{loc['lib']}` không có ánh sáng {sorted(need)} (chỉ {sorted(lib_states)})",
                "thêm biến thể ánh sáng vào asset library (add-only, R2.3) hoặc chọn asset có biến thể đó; không giả bằng `warm`")
        elif not (bible_states & need):
            add("SC4", "E", sc["id"], f"cảnh `{st['time']}`: library `{loc['lib']}` CÓ {sorted(lib_states & need)} nhưng bible.light_states của {loc['id']} chưa khai",
                f"thêm {sorted(lib_states & need)[0]} vào light_states của {loc['id']} và dùng `light` đó trong shot")

    # ── SC5: lặp địa điểm giữa các cảnh ──────────────────────────────────────
    seq = [(sc["id"], (sc.get("setting") or {}).get("location")) for sc in script["scenes"]]
    cnt = Counter(l for _, l in seq if l)
    for l, n in cnt.items():
        if len(seq) >= 6 and n / len(seq) > max_share:
            add("SC5", "W", l, f"{n}/{len(seq)} cảnh ({n * 100 // len(seq)} %) cùng một địa điểm", "đổi bối cảnh cho một số cảnh (library còn "
                f"{len(libloc)} bối cảnh), hoặc cho cảnh chèn sang nơi khác; cùng phòng thì đổi giờ/ánh sáng/góc/đạo cụ")
    run = 1
    for i in range(1, len(seq)):
        run = run + 1 if seq[i][1] == seq[i - 1][1] else 1
        if run >= 3:
            add("SC5", "W", seq[i][0], f"≥ 3 cảnh liền ({seq[i - 2][0]}…{seq[i][0]}) cùng địa điểm {seq[i][1]}", "chen cảnh sang nơi khác/hồi tưởng, hoặc đổi nơi")

    # ── SC6/SC7/SC8: lặp trong shot liền ─────────────────────────────────────
    ordered = [sh for sh in shots if sh["id"] in win]
    ordered.sort(key=lambda s: win[s["id"]][0])
    runs, cur = [], []
    for sh in ordered:
        if cur and sh.get("location") == cur[-1].get("location") and sh.get("kind") not in INSERT_KINDS:
            cur.append(sh)
        elif sh.get("kind") in INSERT_KINDS and cur:
            cur.append(sh)  # insert cùng địa điểm vẫn tính là cùng chuỗi nhưng là một góc mới
        else:
            if cur:
                runs.append(cur)
            cur = [sh]
    if cur:
        runs.append(cur)
    for r in runs:
        if DEBUG:
            print('RUN', [x['id'] for x in r], round(win[r[-1]['id']][1] - win[r[0]['id']][0], 1), len({(x.get('size'), x.get('focus'), x.get('camera')) for x in r}), file=sys.stderr)
        dur = win[r[-1]["id"]][1] - win[r[0]["id"]][0]
        views = {(s.get("size"), s.get("focus"), s.get("camera")) for s in r}
        if dur > max_run:
            add("SC6", "W", f"{r[0]['id']}…{r[-1]['id']}", f"{len(r)} shot / {dur:.0f} s liền ở {r[0].get('location')} (> {max_run:.0f} s)",
                "cắt sang insert/macro đạo cụ, cảnh nơi khác (cutaway), hoặc đổi chỗ đứng bằng `move` để đổi khung")
            if len(views) <= 2:
                add("SC7", "W", f"{r[0]['id']}…{r[-1]['id']}", f"chỉ {len(views)} góc nhìn khác nhau (size/focus/camera) trong {dur:.0f} s",
                    "thêm ≥ 3 góc: toàn → trung → cận → macro đạo cụ → qua vai; đổi `focus` sang vật/người khác")
    total = (win[ordered[-1]["id"]][1] - win[ordered[0]["id"]][0]) if ordered else 0
    changes = sum(1 for a, b in zip(ordered, ordered[1:]) if a.get("location") != b.get("location"))
    if total > 60 and changes < total / 30:
        add("SC8", "W", "video", f"{changes} lần đổi địa điểm trong {total:.0f} s (< 1 lần/30 s)", "thêm cảnh chèn/đổi nơi; xem scene-structure trong guide")

    # ── SC9/SC10/SC11: tương tác nhân vật ────────────────────────────────────
    for sid, shs in by_scene.items():
        cast = [c["id"] for c in (scenes[sid].get("cast") or []) if c.get("presence", "here") != "remote"]
        chars = {c["id"] for sh in shs for c in sh.get("characters", [])}
        multi = sum(1 for sh in shs if len(sh.get("characters", [])) >= 2)
        if len(chars) >= 2 and len(shs) >= 4 and multi / len(shs) < 0.35:
            add("SC12", "W", sid, f"{len(chars)} nhân vật nhưng chỉ {multi}/{len(shs)} shot có ≥ 2 người cùng khung — người xem không thấy họ ở cạnh nhau",
                "xen shot hai người (qua vai, hai người cùng khung, người nghe phản ứng ở rìa khung) giữa các cận cảnh một người")
        if len(chars) < 2:
            continue
        cats, relational = Counter(), 0
        prev_layout = None
        for sh in sorted(shs, key=lambda s: win.get(s["id"], (0, 0))[0]):
            if sh["id"] not in win:
                continue
            ex = expand_shot(sh, lines, win[sh["id"]][0], blib) if any("macro" in b for b in sh.get("beats", [])) else sh
            ev = evidence(ex, lines, win[sh["id"]][0], prop_ids)
            for e in ev:
                if e["src"] != "ban đầu":
                    cats[e["cat"]] += 1
            for b in ex.get("beats", []):
                if "hand_over" in b:
                    relational += 1
                for key in ("look", "reach"):
                    tgt = (b.get(key) or {}).get("target") or (b.get(key) or {}).get("to")
                    if tgt in chars:
                        relational += 1
                mv = b.get("move") or {}
                if mv:
                    relational += 1
                for cid, stt in (b.get("set") or {}).items():
                    if isinstance(stt, dict) and stt.get("gaze") in ("left", "right") and cid in chars:
                        relational += 0  # hướng nhìn thôi chưa chắc là nhìn người kia
            layout = tuple(sorted((c["id"], c.get("at")) for c in sh.get("characters", [])))
            moved = any("move" in b for b in ex.get("beats", []))
            if len(layout) >= 2 and prev_layout == layout and not moved and sh.get("kind") not in INSERT_KINDS:
                add("SC11", "W", sh["id"], "cùng bố cục nhân vật với shot trước, không có `move` (đứng yên đối diện nhau)",
                    "đổi vị trí (`move`), thêm shot qua vai/cận mặt luân phiên, hoặc cho một người đi lại/làm việc với đạo cụ")
            if len(layout) >= 2:
                prev_layout = layout
        if not (set(cats) & ACTIVE):
            add("SC9", "W", sid, f"cảnh {len(chars)} người chỉ có hành vi {sorted(set(cats) or {'(không có)'})} — không đi lại/chạm/đưa đồ/đổi tư thế",
                "thêm ít nhất 2 loại: move, reach/hand_over, đổi stance, đạo cụ đổi state; xem scenery-and-interaction-guide.md mục 4")
        if relational == 0:
            add("SC10", "W", sid, "không có beat quan hệ giữa các nhân vật (hand_over / reach / move lại gần/xa)",
                "thêm một hành động hướng về người kia: đưa vật, nắm tay, bước lại gần, lùi ra, che chắn")
    stats = Counter(i["code"] for i in issues)
    return {"project": proj.name, "scenes": len(script["scenes"]), "shots": len(shots), "locations_used": dict(cnt),
            "stats": dict(stats), "issues": issues, "library_locations": sorted(libloc)}


def render(r: dict) -> str:
    out = [f"# check_scenery — {r['project']}", "",
           f"{r['scenes']} cảnh, {r['shots']} shot; địa điểm dùng: " + ", ".join(f"{k}×{v}" for k, v in r["locations_used"].items()),
           "Tóm tắt: " + (", ".join(f"{k} {v}" for k, v in sorted(r["stats"].items())) or "sạch"), ""]
    for sev, title in (("E", "LỖI"), ("W", "CẢNH BÁO")):
        rows = [i for i in r["issues"] if i["sev"] == sev]
        if rows:
            out += [f"## {title} ({len(rows)})", ""]
            for i in rows:
                out.append(f"- [{i['code']}] {i['where']}: {i['msg']}\n  → {i['fix']}")
            out.append("")
    out += ["Chưa kiểm được: đẹp/hấp dẫn của khung (mở ảnh xem — frame_audit); 'góc nhìn' chỉ đo bằng size/focus/camera/location."]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--project", required=True)
    ap.add_argument("--strict", action="store_true", help="cảnh báo cũng làm thoát 1")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-run", type=float, default=25.0)
    ap.add_argument("--max-share", type=float, default=0.25)
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    r = scan(proj, a.max_run, a.max_share)
    if not a.no_write:
        (proj / "script" / "scenery_check.md").write_text(render(r) + "\n", encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1) if a.json else render(r))
    errs = sum(1 for i in r["issues"] if i["sev"] == "E")
    return 1 if errs or (a.strict and r["issues"]) else 0


if __name__ == "__main__":
    sys.exit(main())
