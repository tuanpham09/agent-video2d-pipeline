#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""action_scan.py — hiểu kỹ HÀNH ĐỘNG trong lời kể để diễn đúng người, đúng việc, đúng lúc (R5.1, R6.1, R11, R12.2)

Vì sao: asset_scan chỉ biết "có cái gương". Người xem còn cần thấy "mẹ QUỲ xuống", "bà ĐƯA khăn cho tôi",
"tôi QUAY LẠI nhìn sau lưng" — đúng nhân vật, đúng thời điểm từ được nói, có tiếng động. Công cụ này:
  1. Quét từng câu thoại tìm động từ hành động (data/action_lexicon.json: quỳ/ngồi/ngã/đi/chạy/cầm/mở/đưa/nhìn/sợ/chỉ…).
  2. Bỏ qua phủ định ("không mở"), đánh dấu câu nói chung/giả định/lời thoại (GENERIC — chỉ nhắc, không bắt lỗi).
  3. Đoán CHỦ THỂ (ai làm): tên/quan hệ nhân vật đứng trước động từ ("mẹ tôi đếm" → me, "tôi quay lại" → người kể).
  4. Tìm shot phủ câu đó, bung macro, rồi tìm BEAT cùng loại (stance/move/reach/hand_over/look/emotion/pose/đạo cụ đổi state)
     của đúng nhân vật, và đo độ lệch giờ giữa beat và từ động từ (dùng mốc từ thật trong manifest nếu có).
  5. Đối chiếu `scene.staging` (đã có sẵn who/do/after) với beat thật.

Trạng thái mỗi hành động:
  COVERED   có beat đúng loại, đúng người, lệch giờ ≤ --tol (mặc định 1.0 s)
  TIMING    có beat nhưng lệch giờ > tol so với lúc từ được nói → sửa neo `word`
  WRONGWHO  chỉ có nhân vật khác diễn, chủ thể được nhắc không làm gì → thêm beat cho chủ thể
  MISSING   shot phủ câu nhưng không có beat nào diễn hành động → thêm beat (gợi ý macro)
  NOSFX     (vật lý) có beat nhưng không SFX trong ±0,3 s (R6.1)
  NOSHOT    chưa có shot phủ câu (chưa dựng; chỉ đếm)
  GENERIC   câu chung/giả định/lời thoại — đọc, quyết định nếu cần diễn
  STAGING   mục `staging` của scene không có beat tương ứng

  python action_scan.py --project projects/<slug>              # in + ghi script/action_scan.md
  python action_scan.py --project projects/<slug> --strict     # exit 1 nếu còn MISSING/WRONGWHO/STAGING
  python action_scan.py --project projects/<slug> --shots SH003,SH008 --json
Giới hạn (nói rõ): chủ thể đoán bằng heuristic (đại từ/quan hệ gần nhất); câu ẩn chủ ngữ gán cho người kể.
Công cụ KHÔNG hiểu ngữ nghĩa sâu: agent vẫn phải đọc dòng bằng chứng và xem ảnh (frame_audit) để biết diễn có ĐÚNG.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from behaviors import expand_shot, load_library  # noqa: E402
from timing_lib import beat_time, word_spans  # noqa: E402

LEXICON = HERE.parent / "data" / "action_lexicon.json"
TOK = re.compile(r"[\w'’]+", re.UNICODE)


# ───────────────────────── nạp dữ liệu ─────────────────────────
def _load(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def build_aliases(bible: dict, lex: dict, narrator: str) -> dict[str, str]:
    """cụm từ (thường) → id nhân vật. Từ tên bible + kinship mặc định (lọc theo id có thật) + bible.action_aliases."""
    ids = {c["id"] for c in bible.get("characters", [])}
    al: dict[str, str] = {}
    for c in bible.get("characters", []):
        name = re.sub(r"\(.*?\)", "", c.get("name", "")).strip().lower()
        name = re.sub(r"^(người|ông|bà|chú|cô|dì|anh|chị)\s+", lambda m: m.group(0) if m.group(1) in ("ông", "bà", "chú") else "", name).strip()
        if name:
            al[name] = c["id"]
            parts = name.split()
            if len(parts) > 1:
                al[parts[-1]] = c["id"]          # "đỗ văn lâm" → "lâm"
                al[" ".join(parts[-2:])] = c["id"]
    for k, vs in lex.get("kinship_alias", {}).items():
        for v in vs:
            if v in ids and k not in al:
                al[k] = v
    for k, v in (bible.get("action_aliases") or {}).items():
        al[k.lower()] = v
    al["tôi"] = narrator
    return al


def load_project(proj: Path) -> dict:
    script = _load(proj / "script" / "script.json")
    bible = _load(proj / "script" / "bible.json")
    shotlist = _load(proj / "script" / "shotlist.json")
    mp = proj / "audio" / "manifest.json"
    manifest = _load(mp) if mp.exists() else {"scenes": []}
    lines = {}
    for sc in manifest.get("scenes", []):
        for ln in sc.get("lines", []):
            lines[ln["id"]] = ln
    return {"script": script, "bible": bible, "shots": shotlist.get("shots", shotlist), "lines": lines}


# ───────────────────────── phát hiện động từ ─────────────────────────
def _compile(lex: dict) -> dict[str, re.Pattern]:
    out = {}
    for aid, a in lex["actions"].items():
        out[aid] = re.compile(r"(?<![\w])(?:" + a["re"] + r")(?![\w])", re.IGNORECASE)
    return out


def _tok_index_at(text: str, char_pos: int) -> int:
    n = 0
    for m in TOK.finditer(text):
        if m.start() <= char_pos < m.end() or m.start() > char_pos:
            return n
        n += 1
    return n


def find_actions(text: str, lex: dict, pats: dict) -> list[dict]:
    neg = tuple(lex.get("negation", []))
    hits = []
    low = text.lower()
    for aid, rx in pats.items():
        for m in rx.finditer(low):
            idx = _tok_index_at(low, m.start())
            toks = [t.lower() for t in TOK.findall(low)]
            before = toks[max(0, idx - 2):idx]
            if any(b in neg for b in before):
                continue
            hits.append({"action": aid, "word": m.group(0), "tok": idx, "pos": m.start()})
    hits.sort(key=lambda h: (h["pos"], -len(h["word"])))
    # bỏ trùng vị trí (giữ cụm dài nhất); gộp động từ liền nhau cùng loại
    out, last_end = [], -1
    for h in hits:
        if h["pos"] < last_end:
            continue
        out.append(h)
        last_end = h["pos"] + len(h["word"])
    return out


def is_generic(text: str, speaker: str, narrator_ids: set, lex: dict) -> str | None:
    low = " " + text.lower() + " "
    if speaker not in narrator_ids:
        return "lời thoại nhân vật (nói về hành động, chưa chắc diễn)"
    for mk in lex.get("generic_markers", []):
        if mk in low:
            return f"câu chung/giả định ('{mk.strip()}')"
    return None


def guess_subject(text: str, tok: int, aliases: dict, narrator: str) -> tuple[str | None, str]:
    toks = [t.lower() for t in TOK.findall(text)]
    # nhìn ngược tối đa 7 từ trước động từ, ưu tiên cụm dài (2 từ) rồi 1 từ
    for i in range(tok - 1, max(-1, tok - 8), -1):
        for ln in (2, 1):
            if i - ln + 1 < 0:
                continue
            ph = " ".join(toks[i - ln + 1:i + 1])
            if ph in aliases:
                if ph == "tôi" and i - 1 >= 0 and toks[i - 1] in aliases:
                    continue        # "mẹ tôi" → mẹ
                return aliases[ph], f"'{ph}'"
    # chủ thể ở sau động từ trong câu ngắn ("Bố gọi tôi") hoặc ẩn → người kể
    return None, "ẩn chủ ngữ"


# ───────────────────────── evidence từ shot ─────────────────────────
STANCE_CAT = {"kneel": "posture_kneel", "sit": "posture_sit", "lie": "posture_lie", "fall": "posture_lie",
              "faint": "posture_lie", "stand": "posture_stand"}
MACRO_CATS = {"quy_xuong": ["posture_kneel"], "quy_lay": ["posture_kneel"], "cau_xin": ["posture_kneel"],
              "dung_day": ["posture_stand"], "ngat": ["posture_lie", "emotion"], "soc_roi_ngat": ["posture_lie", "emotion"],
              "om_dau": ["gesture", "emotion"], "chap_tay": ["gesture"], "chi_tay": ["gesture"], "ha_tay": ["gesture"],
              "vai_chao": ["gesture"], "giat_minh": ["emotion"], "so_hai": ["emotion"], "lo_lang": ["emotion"],
              "nhin_sang": ["gaze"], "nhin_nguoi_xem": ["gaze"], "nghe_gat": ["gesture"]}


def evidence(shot: dict, lines: dict, abs0: float, prop_ids: set) -> list[dict]:
    """Danh sách {cat, char, t(giây tuyệt đối), physical, src}. Tư thế ban đầu (ngồi/quỳ/đứng/nằm) tính là đã diễn;
    gaze/pose ban đầu KHÔNG tính (nhìn/chỉ phải có beat đúng lúc)."""
    ev: list[dict] = []
    for c in shot.get("characters", []):
        cid = c["id"]
        if c.get("stance") in STANCE_CAT:
            ev.append({"cat": STANCE_CAT[c["stance"]], "char": cid, "t": abs0, "physical": False, "src": "ban đầu"})
    for b in shot.get("beats", []):
        try:
            t = abs0 + beat_time(b, lines, abs0)
        except Exception:
            continue
        phys = bool(b.get("physical"))
        src = f"beat {b.get('from_macro') or 'set'}"

        def add(cat, ch):
            ev.append({"cat": cat, "char": ch, "t": t, "physical": phys, "src": src})
        for cid, st in (b.get("set") or {}).items():
            if cid in prop_ids and isinstance(st, dict):
                add("prop_state", None)
                continue
            if not isinstance(st, dict):
                continue
            if st.get("stance") in STANCE_CAT:
                add(STANCE_CAT[st["stance"]], cid)
            if "gaze" in st or "view" in st:
                add("gaze", cid)
            if "emotion" in st:
                add("emotion", cid)
            if st.get("pose") and st["pose"] != "idle":
                add("gesture", cid)
                if str(st["pose"]).startswith("reach"):
                    add("reach", cid)
        if "move" in b:
            add("move", (b["move"] or {}).get("char"))
        if "look" in b:
            add("gaze", (b["look"] or {}).get("char"))
        if "reach" in b:
            add("reach", (b["reach"] or {}).get("char"))
        if "react" in b:
            r = b["react"] or {}
            add("emotion", r.get("char"))
            add("gesture", r.get("char"))
        if "hand_over" in b:
            h = b["hand_over"] or {}
            for who in (h.get("from"), h.get("to")):
                add("give", who)
                add("reach", who)
    return ev


def sfx_near(shot: dict, t: float, tol: float = 0.3) -> bool:
    # sfx.t là giây TRONG shot (như beat t); dùng cùng hệ với evidence nên đã cộng abs0 khi gọi
    return any(abs(float(f.get("t", 1e9)) - t) <= tol for f in shot.get("sfx", []))


# ───────────────────────── quét chính ─────────────────────────
def scan(proj: Path, only_shots: set | None = None, tol: float = 1.0) -> dict:
    d = load_project(proj)
    lex = _load(LEXICON)
    pats = _compile(lex)
    script, bible, shots, lines = d["script"], d["bible"], d["shots"], d["lines"]
    narrator = (bible.get("narrator") or next((c["id"] for c in bible.get("characters", []) if c["id"] == "host"), None)
                or bible["characters"][0]["id"])
    narrator_ids = {narrator}
    aliases = build_aliases(bible, lex, narrator)
    prop_ids = {p["id"] for p in bible.get("props", [])}
    blib = load_library()

    line_shots: dict[str, list[dict]] = {}
    shot_ctx: dict[str, tuple[dict, float]] = {}
    for sh in shots:
        if only_shots and sh["id"] not in only_shots:
            continue
        lids = sh.get("line_ids", [])
        if not lids or lids[0] not in lines:
            continue
        span = sh.get("span")
        abs0 = lines[lids[0]]["start"] + (float(span[0]) if span else 0.0)
        try:
            ex = expand_shot(sh, lines, abs0, blib)
        except Exception as e:  # noqa: BLE001
            ex = sh
            print(f"! {sh['id']}: không bung được macro ({e})", file=sys.stderr)
        shot_ctx[sh["id"]] = (ex, abs0)
        for l in lids:
            line_shots.setdefault(l, []).append(ex)

    items, stats = [], {}
    scene_of = {}
    for sc in script["scenes"]:
        for ln in sc["lines"]:
            scene_of[ln["id"]] = sc["id"]
            acts = find_actions(ln["text"], lex, pats)
            if not acts:
                continue
            gen = is_generic(ln["text"], ln.get("speaker", ""), narrator_ids, lex)
            mline = lines.get(ln["id"])
            spans = word_spans(ln["text"], mline["start"], mline["duration"], mline.get("words")) if mline else []
            for a in acts:
                spec = lex["actions"][a["action"]]
                subj, why = guess_subject(ln["text"], a["tok"], aliases, narrator)
                subj_eff = subj or narrator
                vt = spans[a["tok"]]["start"] if mline and a["tok"] < len(spans) else None
                it = {"scene": sc["id"], "line": ln["id"], "action": a["action"], "verb": a["word"],
                      "subject": subj_eff, "subject_basis": why, "t": None if vt is None else round(vt, 2),
                      "macro": spec.get("macro", ""), "hint": spec.get("hint", ""), "text": ln["text"]}
                cand = line_shots.get(ln["id"], [])
                if not cand:
                    it["status"] = "GENERIC" if gen else "NOSHOT"
                    it["note"] = gen or "chưa có shot phủ câu này"
                    items.append(it)
                    continue
                best = None
                for sh in cand:
                    abs0 = shot_ctx[sh["id"]][1]
                    ev = [e for e in evidence(sh, lines, abs0, prop_ids) if e["cat"] in spec["cats"]]
                    mine = [e for e in ev if e["char"] in (subj_eff, None)] if subj else ev
                    if subj and subj_eff not in {c["id"] for c in sh.get("characters", [])} and subj_eff != narrator:
                        it_note = f"{subj_eff} không có mặt trong {sh['id']}"
                    else:
                        it_note = ""
                    if mine:
                        e = min(mine, key=lambda x: abs(x["t"] - vt) if vt is not None else 0)
                        dt = None if vt is None else round(e["t"] - vt, 2)
                        status = "COVERED" if (dt is None or abs(dt) <= tol or e["src"] == "ban đầu") else "TIMING"
                        if status == "COVERED" and spec.get("physical") and e["src"] != "ban đầu":
                            sfx_ok = any(abs((abs0 + float(f.get("t", 1e9))) - e["t"]) <= 0.3 for f in sh.get("sfx", []))
                            if not sfx_ok:
                                status = "NOSFX"
                        cur = {"status": status, "shot": sh["id"], "dt": dt, "evidence": e["src"]}
                    elif ev:
                        cur = {"status": "WRONGWHO", "shot": sh["id"], "others": sorted({str(e["char"]) for e in ev})}
                    else:
                        cur = {"status": "MISSING", "shot": sh["id"], "note": it_note}
                    rank = {"COVERED": 0, "NOSFX": 1, "TIMING": 2, "WRONGWHO": 3, "MISSING": 4}
                    if best is None or rank[cur["status"]] < rank[best["status"]]:
                        best = cur
                it.update(best)
                if gen and it["status"] in ("MISSING", "WRONGWHO", "TIMING"):
                    it["note"] = gen
                    it["status"] = "GENERIC"
                items.append(it)

    # staging khai sẵn trong script
    staging_gaps = []
    for sc in script["scenes"]:
        ids = [l["id"] for l in sc["lines"]]
        for st in sc.get("staging", []) or []:
            after = st.get("after")
            if after not in ids:
                continue
            nxt = ids[ids.index(after) + 1] if ids.index(after) + 1 < len(ids) else None
            cands = line_shots.get(after, []) + (line_shots.get(nxt, []) if nxt else [])
            if not cands:
                continue
            cats = lex["staging_do_cats"].get(st.get("do"), [])
            who = st.get("who")
            ok = False
            for sh in cands:
                abs0 = shot_ctx[sh["id"]][1]
                for e in evidence(sh, lines, abs0, prop_ids):
                    if e["cat"] in cats and e["char"] in (who, None):
                        ok = True
            if not ok:
                staging_gaps.append({"scene": sc["id"], "after": after, "who": who, "do": st.get("do"),
                                     "note": st.get("note", ""), "shots": sorted({s["id"] for s in cands}), "status": "STAGING"})
    for it in items:
        stats[it["status"]] = stats.get(it["status"], 0) + 1
    stats["STAGING"] = len(staging_gaps)
    return {"project": proj.name, "tol": tol, "stats": stats, "items": items, "staging": staging_gaps,
            "narrator": narrator, "aliases": aliases}


# ───────────────────────── báo cáo ─────────────────────────
ORDER = ["MISSING", "WRONGWHO", "TIMING", "NOSFX", "STAGING", "GENERIC", "COVERED", "NOSHOT"]
EXPLAIN = {
    "MISSING": "shot phủ câu nhưng KHÔNG có beat diễn hành động → thêm beat (xem gợi ý macro)",
    "WRONGWHO": "có người khác diễn, chủ thể được nhắc đứng im → thêm beat cho chủ thể",
    "TIMING": "có beat nhưng lệch giờ so với lúc từ được nói → neo `word`/chỉnh `t`",
    "NOSFX": "vật lý nhưng không SFX ±0,3 s (R6.1)",
    "STAGING": "`scene.staging` khai hành động nhưng shot không có beat tương ứng",
    "GENERIC": "câu chung/giả định/lời thoại — đọc rồi quyết định có cần diễn",
    "COVERED": "ổn",
    "NOSHOT": "chưa dựng shot cho câu này",
}


def render_md(r: dict, show_ok: bool = False) -> str:
    out = [f"# action_scan — {r['project']}", "",
           "Quét động từ hành động trong lời kể → so với beat trong shotlist (đúng người, đúng loại, đúng lúc).",
           f"Người kể = `{r['narrator']}`; ngưỡng lệch giờ {r['tol']} s.", "",
           "Tóm tắt: " + ", ".join(f"{k} {r['stats'].get(k, 0)}" for k in ORDER if r['stats'].get(k, 0)), ""]
    for st in ORDER:
        if st == "STAGING":
            rows = r["staging"]
        else:
            rows = [i for i in r["items"] if i["status"] == st]
        if not rows or (st in ("COVERED", "NOSHOT") and not show_ok):
            continue
        out += [f"## {st} ({len(rows)}) — {EXPLAIN[st]}", ""]
        for i in rows:
            if st == "STAGING":
                out.append(f"- {i['scene']} sau `{i['after']}`: **{i['who']}** `{i['do']}` — {i['note']} · shot {', '.join(i['shots'])}")
                continue
            bit = f"- `{i['line']}` ({i.get('shot', '-')}) **{i['subject']}** ← '{i['verb']}' [{i['subject_basis']}]"
            if i.get("t") is not None:
                bit += f" @{i['t']}s"
            if st == "TIMING":
                bit += f" · beat lệch {i['dt']:+} s"
            if st == "WRONGWHO":
                bit += f" · đang diễn: {', '.join(i.get('others', []))}"
            if st in ("MISSING", "WRONGWHO", "TIMING", "NOSFX"):
                bit += f" · gợi ý: {i['macro']} — {i['hint']}"
            if i.get("note"):
                bit += f" · {i['note']}"
            out += [bit, f"  > {i['text'][:140]}"]
        out.append("")
    out += ["Chưa kiểm được: chủ thể đoán bằng heuristic; không hiểu ngữ nghĩa sâu (đại từ xa, câu ẩn chủ ngữ gán cho người kể);",
            "không đánh giá diễn có ĐẸP/đúng hướng — mở frame_audit contact sheet để xem."]
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--project", required=True)
    ap.add_argument("--shots", help="chỉ các shot, phân cách bằng dấu phẩy")
    ap.add_argument("--tol", type=float, default=1.0)
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--all", action="store_true", help="in cả COVERED/NOSHOT")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    r = scan(proj, set(a.shots.split(",")) if a.shots else None, a.tol)
    md = render_md(r, a.all)
    if not a.no_write:
        (proj / "script" / "action_scan.md").write_text(md + "\n", encoding="utf-8")
    if a.json:
        print(json.dumps({k: r[k] for k in ("project", "stats", "items", "staging")}, ensure_ascii=False, indent=1))
    else:
        print(md)
    bad = r["stats"].get("MISSING", 0) + r["stats"].get("WRONGWHO", 0) + r["stats"].get("STAGING", 0)
    return 1 if (a.strict and bad) else 0


if __name__ == "__main__":
    sys.exit(main())
