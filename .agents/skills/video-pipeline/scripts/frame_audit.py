#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""frame_audit.py — rà soát KHUNG HÌNH toàn video đã dựng: nhân vật, đạo cụ, bối cảnh có đủ/đúng/chuyển động thật không (R10.2, R8.3).

Vì sao: gate máy (check_shots/check_sync/hyperframes check) xanh vẫn để lọt: nhân vật đứng yên dù có beat `move`
(tween nhắm nhầm phần tử), đạo cụ bị camera cắt khỏi khung đúng lúc lời kể nhắc tới nó, bối cảnh sai, khung tối/trống, hai shot liền
gần như trùng. Công cụ này làm đúng việc agent phải làm tay: dựng, chụp khung ở các mốc beat, đo, ghép ảnh để MỞ XEM.

Kiểm tự động (không cần mắt):
  F1  tween gsap `attr: {x|y}` phải nhắm phần tử có thuộc tính x/y (svg/rect…); nhắm `<g>` hoặc id không tồn tại = không có tác dụng (lỗi)
  F2  mỗi beat `move`: có tween x thật trên svg của nhân vật, dịch ≥ 40 px (trừ khi đã ở anchor) (lỗi nếu không)
  F3  hình học theo thời gian (viewBox của camera × vị trí nhân vật/đạo cụ): nhân vật nói/được `move|reach|hand_over` phải ≥ 50% trong khung
      tại mốc beat (lỗi); nhân vật/đạo cụ khác < 85% (cảnh báo); đạo cụ được beat nhắc tới phải ≥ 60% trong khung (lỗi);
      đạo cụ khai trong shot nhưng không lúc nào vào khung (cảnh báo)
  F4  lời thoại của shot nhắc đạo cụ có trong library mà shot không dựng đạo cụ đó (cảnh báo), hoặc nhắc đồ vật chưa có asset (asset_scan MISSING)
  F5  khung ảnh: quá tối (độ sáng TB < 22), phẳng (độ lệch chuẩn < 7), shot liền nhau gần như trùng (|Δ| TB < 5)
  F6  nhịp: shot > 6 s, ≥ 3 shot liền cùng cỡ cảnh hoặc cùng camera, một cỡ > 50% tổng thời lượng
Ra (trong --out, mặc định <project>/video_audit/):
  frame_audit.md / .json — báo cáo; sheets/<shot>_contact.jpg — ảnh ghép mỗi shot (nhãn mốc giây); frames/<shot>/*.png — khung lẻ.
Sau khi chạy agent PHẢI mở từng contact sheet xem và ghi "Ảnh đã XEM: <đường dẫn> — thấy gì, lỗi đã sửa" (R10.7).

Dùng:
  python .agents/skills/video-pipeline/scripts/frame_audit.py --project projects/<slug>                  # toàn bộ shotlist
  python ... --project projects/<slug> --shots SH001,SH008 | --scenes S01,S02 | --until SH010
  python ... --project projects/<slug> --shotlist /đường/dẫn/shotlist_thu.json --out /tmp/audit          # biến thể, không sửa project
  python ... --project projects/<slug> --static                                                          # chỉ F1–F4,F6 (không chụp ảnh, nhanh)
  python ... --project projects/<slug> --max-frames 4                                                    # khung tối đa mỗi shot (mặc định 5)
Mã thoát: 0 = không lỗi (cảnh báo vẫn in), 1 = có lỗi.
Chưa kiểm được: chuyển động giữa các khung (chỉ khung tĩnh tại mốc), âm thanh, khẩu hình thật, nhân vật nằm đúng "sàn" (mắt phải xem).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

HYPERFRAMES = "hyperframes@0.9.82"
MERGE_GAP = 0.25
AFTER_PHYSICAL = 0.35
MAX_STILL = 6.0
DARK_MEAN, FLAT_STD, DUP_DIFF = 22.0, 7.0, 5.0
MIN_MOVE_PX = 40.0


# --------------------------------------------------------------------------- hình học từ composition HTML

def ease_power1_inout(p: float) -> float:
    p = min(1.0, max(0.0, p))
    return 2 * p * p if p < 0.5 else 1 - 2 * (1 - p) ** 2


class Geo:
    """Đọc compositions/<shot>.html (file sinh tự động): viewBox theo thời gian, hộp svg nhân vật/đạo cụ, tween x/y."""

    def __init__(self, html: str, sid: str):
        self.html, self.sid = html, sid
        self.tags = {m.group(2): m.group(1) for m in re.finditer(r"<(\w+)\b[^>]*?\bid=\"([^\"]+)\"", html)}
        self.vb = None
        m = re.search(r'tl\.fromTo\("#[^"]*-stage",\s*\{attr:\s*\{viewBox:\s*"([^"]+)"\}\},\s*\{attr:\s*\{viewBox:\s*"([^"]+)"\},\s*duration:\s*([\d.]+)', html)
        if m:
            self.vb = ([float(v) for v in m.group(1).split()], [float(v) for v in m.group(2).split()], float(m.group(3)))
        self.boxes: dict[str, dict] = {}
        for m in re.finditer(r'<svg\s+id="([^"]+-pos)"\s+x="([-\d.]+)"\s+y="([-\d.]+)"\s+width="([-\d.]+)"\s+height="([-\d.]+)"([^>]*)>', html):
            lib = re.search(r'data-lib-id="[^"]*?-p\d+-([^"]+)"', m.group(6))
            self.boxes[m.group(1)] = {"x": float(m.group(2)), "y": float(m.group(3)), "w": float(m.group(4)), "h": float(m.group(5)),
                                      "lib": lib.group(1) if lib else None}
        self.tw: dict[str, list] = {}  # id → [(t, dur, attr, target)]
        for m in re.finditer(r'tl\.to\("#([^"]+)",\s*\{attr:\s*\{(x|y):\s*("?[^,}]+"?)\}\s*,\s*duration:\s*([\d.]+)[^}]*\},\s*([\d.]+)\)', html):
            self.tw.setdefault(m.group(1), []).append((float(m.group(5)), float(m.group(4)), m.group(2), m.group(3).strip('"')))

    def viewbox(self, t: float) -> list[float]:
        if not self.vb:
            return [0, 0, 1920, 1080]
        a, b, d = self.vb
        u = min(1.0, max(0.0, t / d)) if d else 1.0
        return [a[i] + (b[i] - a[i]) * u for i in range(4)]

    def box_at(self, bid: str, t: float) -> dict | None:
        b = self.boxes.get(bid)
        if not b:
            return None
        x = b["x"]
        for t0, d, attr, tgt in sorted(self.tw.get(bid, [])):
            if attr != "x" or tgt.startswith(("+", "-")) or "=" in tgt:
                continue
            tx = float(tgt)
            x = tx if t >= t0 + d else (x + (tx - x) * ease_power1_inout((t - t0) / d) if t > t0 else x)
            if t < t0 + d:
                break
        return {**b, "x": x}


def visible_fraction(box: dict, vb: list[float], core: bool) -> float:
    x0, y0, x1, y1 = box["x"], box["y"], box["x"] + box["w"], box["y"] + box["h"]
    if core:  # đầu+thân nhân vật: bỏ lề rig (rig 520×600, người ở giữa)
        x0, x1 = box["x"] + 0.25 * box["w"], box["x"] + 0.75 * box["w"]
        y0, y1 = box["y"] + 0.05 * box["h"], box["y"] + 0.70 * box["h"]  # đầu→hông: cỡ trung/cận cắt chân là bình thường
    ix = max(0.0, min(x1, vb[0] + vb[2]) - max(x0, vb[0]))
    iy = max(0.0, min(y1, vb[1] + vb[3]) - max(y0, vb[1]))
    area = (x1 - x0) * (y1 - y0)
    return (ix * iy) / area if area > 0 else 0.0


# --------------------------------------------------------------------------- dữ liệu shot

def collect(proj: Path, shotlist: Path | None, wanted: list[str] | None, until: str | None, scenes: list[str] | None):
    import build_video as bv
    from behaviors import expand_shot
    from timing_lib import beat_time

    ctx = bv.Ctx(proj, shotlist)
    out = []
    for shot in ctx.shotlist["shots"]:
        if wanted and shot["id"] not in wanted:
            continue
        if scenes and not any(str(l).startswith(tuple(scenes)) for l in shot.get("line_ids", [])):
            continue
        a0, a1 = bv.shot_window(shot, ctx)
        ex = expand_shot(shot, ctx.lines, a0)
        marks = [(0.1, "đầu shot")]
        beats = []
        for b in ex.get("beats", []):
            t = beat_time(b, ctx.lines, a0)
            beats.append((t, b))
            marks.append((t, (b.get("do") or "beat")[:40]))
            if b.get("physical"):
                marks.append((t + AFTER_PHYSICAL, "sau: " + (b.get("do") or "")[:34]))
        marks.append((max(0.1, a1 - a0 - 0.1), "cuối shot"))
        out.append({"id": shot["id"], "shot": ex, "raw": shot, "dur": a1 - a0, "marks": marks, "beats": beats,
                    "lines": [ctx.lines[i] for i in shot.get("line_ids", []) if i in ctx.lines]})
        if until and shot["id"] == until:
            break
    return ctx, out


def pick_marks(marks, dur, limit):
    cleaned = sorted((round(min(max(t, 0.05), max(0.05, dur - 0.05)), 2), lb) for t, lb in marks)
    res = []
    for t, lb in cleaned:
        if res and t - res[-1][0] < MERGE_GAP:
            continue
        res.append((t, lb))
    while len(res) > limit:
        drop = next((i for i, (_, lb) in enumerate(res) if lb.startswith("sau:")), len(res) // 2)
        res.pop(drop)
    return res


def scene_text_hits(text: str):
    """Đạo cụ library + từ vựng thiếu được nhắc trong text (dùng lại asset_scan)."""
    import asset_scan as A
    lib = A.load_json(A.LIB_INDEX)["items"]
    lex = A.load_json(A.LEXICON)["items"]
    n = A.norm(text)
    lib_hits, missing = set(), set()
    for e in lib:
        if e["kind"] != "prop":
            continue
        for kw in {A.norm(k) for k in e.get("keywords", [])} | {A.norm(e["id"].replace("_", " "))}:
            if len(kw) > 3 and A.rx_term(kw).search(n):
                lib_hits.add(e["id"])
    for lid, e in lex.items():
        if e["kind"] != "prop" or "outfit" in e.get("tags", []):
            continue
        if any(A.rx_term(t).search(n) for t in e["terms"] if len(t) > 3) and not any(x in n for x in map(A.norm, e.get("exclude", []))):
            missing.add(lid)
    return lib_hits, missing


# --------------------------------------------------------------------------- kiểm

def audit_shot(sd: dict, geo: Geo, comp_dir: Path, bible: dict) -> list[tuple[str, str, str]]:
    """[(mức, mã, thông điệp)] — mức: LỖI | CẢNH BÁO."""
    sid, shot = sd["id"], sd["shot"]
    F: list[tuple[str, str, str]] = []
    # F1
    for tid, segs in geo.tw.items():
        tag = geo.tags.get(tid)
        if tag is None:
            F.append(("LỖI", "F1", f"{sid}: tween x/y nhắm id '{tid}' không tồn tại trong composition"))
        elif tag not in ("svg", "rect", "image", "foreignObject", "use"):
            F.append(("LỖI", "F1", f"{sid}: tween attr x/y nhắm <{tag} id={tid}> — phần tử này không có thuộc tính x/y nên KHÔNG di chuyển (lỗi kiểu `move` cũ)"))
    chars = {c["id"]: c for c in shot.get("characters", [])}
    cbox = {cid: f"{sid}-{cid}-pos" for cid in chars}
    # F2
    for t, b in sd["beats"]:
        mv = b.get("move")
        if not isinstance(mv, dict):
            continue
        cid = mv.get("char")
        bid = cbox.get(cid)
        segs = [s for s in geo.tw.get(bid, []) if s[2] == "x"] if bid else []
        if not segs:
            F.append(("LỖI", "F2", f"{sid}: beat move {cid}→{mv.get('to')} (t={t:.2f}) không sinh tween x trên svg nhân vật — nhân vật sẽ đứng yên"))
            continue
        x0 = geo.boxes[bid]["x"] if bid in geo.boxes else 0
        end = max(segs, key=lambda s: s[0])
        try:
            dx = abs(float(end[3]) - x0)
        except ValueError:
            dx = MIN_MOVE_PX
        if dx < MIN_MOVE_PX and len(segs) == 1:
            F.append(("CẢNH BÁO", "F2", f"{sid}: move {cid} chỉ dịch {dx:.0f}px — gần như đứng yên (đã ở anchor?)"))
    # F3
    on_cam = {l.get("speaker") for l in sd["lines"]}
    acting = {b.get(k, {}).get("char") for _, b in sd["beats"] for k in ("move", "reach") if isinstance(b.get(k), dict)}
    acting |= {x for _, b in sd["beats"] if isinstance(b.get("hand_over"), dict) for x in (b["hand_over"].get("from"), b["hand_over"].get("to"))}
    referenced_props: dict[str, str] = {}
    for _, b in sd["beats"]:
        for k in (b.get("set") or {}):
            if str(k).startswith("prop:"):
                referenced_props[k[5:]] = "set"
        for src in (b.get("reach"), b.get("hand_over")):
            if isinstance(src, dict):
                to = src.get("to") if isinstance(src.get("to"), dict) else {}
                p = src.get("prop") or to.get("prop")
                if p:
                    referenced_props[p] = "reach/hand_over"
    prop_libs = {b["lib"] for b in geo.boxes.values() if b.get("lib")}
    libof = {p["id"]: p.get("lib", p["id"]) for p in bible.get("props", [])}
    prop_keys = {p.get("key") or p["id"]: libof.get(p["id"], p["id"]) for p in shot.get("props", [])}
    seen_prop = {k: 0.0 for k in prop_keys}
    for t, lb in pick_marks(sd["marks"], sd["dur"], 99):
        vb = geo.viewbox(t)
        for cid, bid in cbox.items():
            bx = geo.box_at(bid, t)
            if not bx:
                continue
            f = visible_fraction(bx, vb, core=True)
            must = cid in acting or (cid in on_cam and len(chars) <= 2)
            if f < 0.5 and must:
                F.append(("LỖI", "F3", f"{sid}@{t:.2f}s ({lb}): nhân vật {cid} chỉ {f:.0%} trong khung (đang hành động/nói) — sửa camera/focus"))
            elif f < 0.85:
                F.append(("CẢNH BÁO", "F3", f"{sid}@{t:.2f}s ({lb}): nhân vật {cid} bị cắt, còn {f:.0%} trong khung"))
        for bid, bx0 in geo.boxes.items():
            if bid in cbox.values() or not bx0.get("lib"):
                continue
            f = visible_fraction(bx0, vb, core=False)
            for k in list(seen_prop):
                if prop_keys.get(k) == bx0["lib"] or k == bx0["lib"] or bx0["lib"].endswith(k):
                    seen_prop[k] = max(seen_prop[k], f)
    # đạo cụ được beat nhắc phải vào khung tại mốc beat
    for t, b in sd["beats"]:
        names = [k[5:] for k in (b.get("set") or {}) if str(k).startswith("prop:")]
        for src in (b.get("reach"), b.get("hand_over")):
            if isinstance(src, dict):
                to = src.get("to") if isinstance(src.get("to"), dict) else {}
                if src.get("prop") or to.get("prop"):
                    names.append(src.get("prop") or to.get("prop"))
        for name in names:
            lib = prop_keys.get(name, name)
            cand = [bx for bx in geo.boxes.values() if bx.get("lib") and (bx["lib"] == lib or lib.endswith(bx["lib"]) or bx["lib"].endswith(lib))]
            if not cand:
                continue
            f = max(visible_fraction(c, geo.viewbox(t), core=False) for c in cand)
            if f < 0.6:
                F.append(("LỖI", "F3", f"{sid}@{t:.2f}s: đạo cụ '{name}' được beat nhắc tới nhưng chỉ {f:.0%} trong khung — camera cắt mất"))
    for k, f in seen_prop.items():
        if f < 0.2:
            F.append(("CẢNH BÁO", "F3", f"{sid}: đạo cụ '{k}' khai trong shot nhưng không lúc nào vào khung (≥20%)"))
    # F4
    text = " ".join(l.get("text", "") for l in sd["lines"])
    lib_hits, missing = scene_text_hits(text)
    have = prop_libs | set(prop_keys.values())
    for h in sorted(lib_hits - have):
        if sd["raw"].get("kind") in ("cutaway", "insert", "establishing", "action", None, "dialogue", "reaction", "macro"):
            F.append(("CẢNH BÁO", "F4", f"{sid}: lời nhắc tới đạo cụ `{h}` (library) nhưng shot không dựng nó — người xem nghe mà không thấy"))
    for m in sorted(missing):
        F.append(("CẢNH BÁO", "F4", f"{sid}: lời nhắc tới `{m}` chưa có asset (asset_scan MISSING) — tạo/khai pending trước khi chốt"))
    # bối cảnh
    loc = shot.get("location")
    if loc and bible.get("locations") and loc not in {l["id"] for l in bible["locations"]}:
        F.append(("LỖI", "F4", f"{sid}: location '{loc}' không có trong bible"))
    if sd["dur"] > MAX_STILL:
        F.append(("CẢNH BÁO", "F6", f"{sid}: dài {sd['dur']:.1f}s > {MAX_STILL}s — dễ thành khung tĩnh"))
    return F


def image_checks(frames: dict[str, list[tuple[float, Path]]]):
    from PIL import Image, ImageStat
    F, first = [], {}
    for sid, items in frames.items():
        for t, p in items:
            im = Image.open(p).convert("L")
            st = ImageStat.Stat(im)
            mean, std = st.mean[0], st.stddev[0]
            if mean < DARK_MEAN:
                F.append(("CẢNH BÁO", "F5", f"{sid}@{t:.2f}s: khung rất tối (độ sáng TB {mean:.0f}) — cố ý? ({p.name})"))
            if std < FLAT_STD:
                F.append(("LỖI", "F5", f"{sid}@{t:.2f}s: khung gần như phẳng (độ lệch chuẩn {std:.1f}) — nền/rig không hiện? ({p.name})"))
        if items:
            first[sid] = Image.open(items[0][1]).convert("L").resize((64, 36))
    ids = list(first)
    for a, b in zip(ids, ids[1:]):
        pa, pb = list(first[a].getdata()), list(first[b].getdata())
        diff = sum(abs(x - y) for x, y in zip(pa, pb)) / len(pa)
        if diff < DUP_DIFF:
            F.append(("CẢNH BÁO", "F5", f"{a}→{b}: hai shot liền nhau gần như trùng khung đầu (|Δ|={diff:.1f}) — đổi cỡ cảnh/góc/bố cục"))
    return F


def pacing(rows):
    F = []
    sizes = [r["size"] for r in rows]
    cams = [r["camera"] for r in rows]
    for name, seq in (("cỡ cảnh", sizes), ("camera", cams)):
        run = 1
        for i in range(1, len(seq)):
            run = run + 1 if seq[i] == seq[i - 1] else 1
            if run == 3:
                F.append(("CẢNH BÁO", "F6", f"3 shot liền cùng {name} '{seq[i]}' (kết thúc ở {rows[i]['id']})"))
    tot = sum(r["dur"] for r in rows) or 1
    by = Counter()
    for r in rows:
        by[r["size"]] += r["dur"]
    for s, d in by.items():
        if d / tot > 0.5 and len(rows) >= 6:
            F.append(("CẢNH BÁO", "F6", f"cỡ cảnh '{s}' chiếm {d / tot:.0%} thời lượng (>50%) — đa dạng ống kính hơn"))
    return F


def contact_sheet(items: list[tuple[float, str, Path]], dst: Path):
    from PIL import Image, ImageDraw
    cols = 3 if len(items) > 2 else len(items)
    rows = math.ceil(len(items) / cols)
    W, H, bar = 640, 360, 22
    sheet = Image.new("RGB", (cols * W, rows * (H + bar)), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    for i, (t, lb, p) in enumerate(items):
        x, y = (i % cols) * W, (i // cols) * (H + bar)
        sheet.paste(Image.open(p).convert("RGB").resize((W, H)), (x, y + bar))
        d.text((x + 6, y + 5), f"{i + 1}. {t:g}s", fill=(255, 255, 255))
    dst.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dst, quality=85)


# --------------------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", type=Path, required=True)
    ap.add_argument("--shotlist", type=Path)
    ap.add_argument("--shots")
    ap.add_argument("--scenes")
    ap.add_argument("--until")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--max-frames", type=int, default=5)
    ap.add_argument("--static", action="store_true", help="không chụp ảnh (nhanh)")
    args = ap.parse_args()

    proj = args.project.resolve()
    out = (args.out or proj / "video_audit").resolve()
    shotlist = args.shotlist.resolve() if args.shotlist else None
    wanted = [s.strip() for s in args.shots.split(",")] if args.shots else None
    scenes = [s.strip() for s in args.scenes.split(",")] if args.scenes else None

    ctx, sds = collect(proj, shotlist, wanted, args.until, scenes)
    if not sds:
        print("LỖI: không có shot nào khớp", file=sys.stderr)
        return 1
    bible = json.loads((proj / "script" / "bible.json").read_text(encoding="utf-8"))

    build_dir = out / "build"
    cmd = [sys.executable, str(HERE / "build_video.py"), "--project", str(proj), "--out", str(build_dir),
           "--shots", ",".join(s["id"] for s in sds)]
    if shotlist:
        cmd += ["--shotlist", str(shotlist)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print((r.stdout + r.stderr).strip()[-1800:], file=sys.stderr)
        print("✗ build_video lỗi — sửa shotlist/bible/library rồi chạy lại (đây chính là kết quả kiểm: video không dựng được)", file=sys.stderr)
        return 1

    index = (build_dir / "index.html").read_text(encoding="utf-8")
    starts = {m.group(1): float(m.group(2)) for m in re.finditer(r'data-composition-id="(SH[^"]+)"[^>]*?data-start="([\d.]+)"', index)}

    findings: list[tuple[str, str, str]] = []
    rows = []
    for sd in sds:
        html = (build_dir / "compositions" / f"{sd['id']}.html").read_text(encoding="utf-8")
        geo = Geo(html, sd["id"])
        findings += audit_shot(sd, geo, build_dir, bible)
        sh = sd["shot"]
        rows.append({"id": sd["id"], "start": starts.get(sd["id"], 0.0), "dur": sd["dur"], "size": sh.get("size", "?"),
                     "camera": sh.get("camera", "static"), "parallax": sh.get("parallax", "off"),
                     "chars": [c["id"] for c in sh.get("characters", [])], "props": [p["id"] for p in sh.get("props", [])],
                     "location": sh.get("location"), "marks": pick_marks(sd["marks"], sd["dur"], args.max_frames)})
    findings += pacing(rows)

    sheets = []
    if not args.static:
        times = [(r["start"] + t) for r in rows for t, _ in r["marks"]]
        env = dict(os.environ, TEMP="/tmp", TMP="/tmp") if os.name != "nt" else dict(os.environ)
        snap = subprocess.run(["npx", "-y", HYPERFRAMES, "snapshot", "--at", ",".join(f"{t:.3f}" for t in times)],
                              cwd=build_dir, env=env, capture_output=True, text=True, encoding="utf-8")
        text = snap.stdout + snap.stderr
        m = re.search(r"(\S+/snapshots/[0-9a-f-]+)/contact-sheet", text)
        if snap.returncode not in (0, 2) or not m:
            print(text.strip()[-1500:], file=sys.stderr)
            print("✗ hyperframes snapshot không ra ảnh", file=sys.stderr)
            return 1
        snap_dir = Path(m.group(1))
        pngs = sorted(snap_dir.glob("frame-*.png"))
        k = 0
        frames: dict[str, list[tuple[float, Path]]] = {}
        for r in rows:
            fdir = out / "frames" / r["id"]
            shutil.rmtree(fdir, ignore_errors=True)
            fdir.mkdir(parents=True, exist_ok=True)
            items = []
            for t, lb in r["marks"]:
                if k >= len(pngs):
                    break
                dst = fdir / f"{k:03d}_at_{t:g}s.png"
                shutil.copy2(pngs[k], dst)
                items.append((t, lb, dst))
                k += 1
            frames[r["id"]] = [(t, p) for t, _, p in items]
            dst = out / "sheets" / f"{r['id']}_contact.jpg"
            if items:
                contact_sheet(items, dst)
                sheets.append(str(dst))
            r["sheet"] = str(dst)
        findings += image_checks(frames)

    errs = [f for f in findings if f[0] == "LỖI"]
    warns = [f for f in findings if f[0] != "LỖI"]
    L = [f"# frame_audit — {proj.name}", "", f"{len(rows)} shot, {sum(r['dur'] for r in rows):.1f}s · {len(errs)} lỗi · {len(warns)} cảnh báo", "",
         "| shot | bắt đầu | dài | cỡ | camera | parallax | nhân vật | đạo cụ | bối cảnh |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['id']} | {r['start']:.1f} | {r['dur']:.1f} | {r['size']} | {r['camera']} | {r['parallax']} | {', '.join(r['chars'])} | {', '.join(r['props'])} | {r['location'] or ''} |")
    L += ["", "## Lỗi"] + ([f"- [{c}] {m}" for _, c, m in errs] or ["- (không)"])
    L += ["", "## Cảnh báo"] + ([f"- [{c}] {m}" for _, c, m in warns] or ["- (không)"])
    if sheets:
        L += ["", "## Ảnh ghép — MỞ XEM từng tấm (R10.2)"] + [f"- {s}" for s in sheets]
        L += ["", "Checklist mắt cho mỗi tấm: nhân vật đủ + chân chạm sàn; mặt có mắt/miệng; đạo cụ lời kể nhắc tới có hiện; bối cảnh đúng địa điểm;",
              "tay chạm đúng vật khi `reach`; nhân vật đổi vị trí giữa các mốc khi có `move`; không có mép/khối lạ khi camera chạy; ánh sáng đúng cảm xúc."]
    L += ["", "Chưa kiểm: chuyển động liên tục giữa khung, âm thanh, khẩu hình (chỉ khung tĩnh tại mốc beat)."]
    out.mkdir(parents=True, exist_ok=True)
    (out / "frame_audit.md").write_text("\n".join(L), encoding="utf-8")
    (out / "frame_audit.json").write_text(json.dumps({"shots": rows, "findings": [{"level": a, "code": b, "msg": c} for a, b, c in findings]},
                                                     ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("\n".join(L))
    print(f"\nBÁO CÁO: {out / 'frame_audit.md'}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
