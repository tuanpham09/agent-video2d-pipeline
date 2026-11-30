#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""asset_scan.py — phát hiện đồ vật / bối cảnh MỚI mà lời kể nhắc tới nhưng bible + library chưa có (R2.1, R4.1).

Vì sao: kịch bản drama nhắc tới nhẫn, hợp đồng, phong bì tiền, bệnh viện, công ty… Nếu không ai để ý, shot sẽ thiếu đạo cụ/bối cảnh
đúng lúc người nghe nhắc tới nó (người xem thấy lệch tiếng–hình). Công cụ này quét `script/script.json` (mọi `lines[].text`, `visual`,
`staging`) và so với:
  1. `library/index.json` (kind prop/location, trường `keywords`) — có sẵn trong thư viện;
  2. `script/bible.json` (props/locations, `lib`, `pending`, `project-only`, `aliases`) — đã khai cho project;
  3. `data/asset_lexicon.json` — từ vựng đồ vật/bối cảnh drama thường gặp mà library CHƯA có (kèm gợi ý clone gần nhất);
  4. heuristic loại từ (cái/chiếc/cuốn/tờ/lá/bó/chai… + danh từ) cho đồ vật lạ ngoài từ vựng → "ứng viên", agent quyết.

Trạng thái mỗi mục:
  COVERED      library có + bible đã khai → không làm gì
  USE          library có nhưng bible chưa khai → `library.py use` + khai bible (props/locations)
  MISSING      library CHƯA có (theo lexicon) và bible chưa khai → phải tạo (clone gần nhất, R2.4–R2.7, R10.3) hoặc khai `pending`/`project-only`
  PENDING      bible đã khai `pending` (có lý do) → theo dõi, tạo trước cổng demo/full
  CANDIDATE    heuristic thấy danh từ lạ; agent đọc dòng bằng chứng rồi quyết (thêm vào lexicon / bible, hoặc bỏ qua bằng `asset_scan_ignore`)
Trang phục (váy cưới, áo dài, vest…) được báo riêng là OUTFIT: thêm vào `library/rigs/archetypes.json` (R2.8), không phải đạo cụ.

Dùng:
  python .agents/skills/video-pipeline/scripts/asset_scan.py --project projects/<slug>            # in báo cáo + ghi script/asset_scan.md
  python ... --project projects/<slug> --strict      # thoát 1 nếu còn MISSING chưa khai (dùng làm gate trước C2/shotlist)
  python ... --project projects/<slug> --json        # máy đọc
Bible có thể khai `"asset_scan_ignore": ["từ", ...]` để bỏ qua từ đã xét là thành ngữ/không hiện hình.
Chưa kiểm được: danh từ không đi kèm loại từ và không có trong lexicon/library (vd "chiếc" bị bỏ, "khăn" nằm trong từ ghép khác) —
agent vẫn phải ĐỌC kịch bản tìm đồ vật có hành động (cầm, đưa, ném, giấu, mở) trước khi chốt shotlist.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import OrderedDict
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LEXICON = HERE.parent / "data" / "asset_lexicon.json"
LIB_INDEX = ROOT / "library" / "index.json"

CLASSIFIERS = ("cái", "chiếc", "cuốn", "quyển", "tờ", "lá", "bó", "chai", "lọ", "cây", "bức", "tấm", "bộ", "túi", "chén", "ly",
               "cốc", "cục", "mảnh", "sợi", "hộp", "gói", "xấp", "tập", "bình", "chậu", "thùng")
STOP = {"một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín", "mười", "này", "đó", "kia", "nào", "ấy", "của", "và", "mà", "thì",
        "là", "để", "đã", "rồi", "cũng", "vẫn", "đang", "sẽ", "không", "chưa", "với", "cho", "như", "nên", "nhưng", "khi", "lúc", "ở", "trong",
        "ngoài", "trên", "dưới", "từ", "tới", "đến", "bị", "được", "rất", "quá", "lại", "còn", "chỉ", "cả", "mới", "vừa", "ra", "vào", "lên",
        "xuống", "về", "đi", "nữa", "thôi", "ạ", "à", "nhé", "nhỉ", "đâu", "gì", "sao", "ai", "tôi", "anh", "chị", "em", "ông", "bà", "mẹ", "bố",
        "cô", "chú", "dì", "họ", "mình", "nó", "người", "ta", "chúng", "các", "những", "mỗi", "mọi", "hơn", "nhất", "thật", "đầu", "cuối"}
# cụm sau loại từ KHÔNG phải đồ vật (thành ngữ/đếm)
IDIOM = {"lúc", "lần", "bước", "chút", "ít", "nhiều", "thời", "giờ", "phút", "giây", "ngày", "đêm", "năm", "tháng", "tuần", "việc", "chuyện",
         "tiếng", "câu", "lời", "điều", "thứ", "kiểu", "loại", "cách", "cảm", "nỗi", "niềm", "hơi", "cơn", "luồng", "làn", "ánh", "mùi", "vị",
         "tên", "nhịp", "nhìn", "giọng", "màu", "vết", "đứa", "thằng", "vai", "viền", "dáng", "bóng", "tay", "chân", "mặt", "đầu", "lưng", "nước", "cổ", "nụ", "nét", "vẻ", "tuổi", "số", "phần", "bên", "góc", "hướng", "chỗ"}


def norm(s: str) -> str:
    return unicodedata.normalize("NFC", s).lower()


def rx_term(term: str) -> re.Pattern:
    return re.compile(rf"(?<![\wÀ-ỹ]){re.escape(norm(term))}(?![\wÀ-ỹ])", re.I)


def load_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def corpus(script: dict) -> list[dict]:
    """Danh sách đoạn văn: {where, scene, text}. where = id dòng hoặc 'S01.visual'."""
    out = []
    for sc in script.get("scenes", []):
        sid = sc.get("id", "?")
        for ln in sc.get("lines", []):
            out.append({"where": ln.get("id", sid), "scene": sid, "text": ln.get("text", "")})
        if sc.get("visual"):
            out.append({"where": f"{sid}.visual", "scene": sid, "text": sc["visual"]})
        for st in sc.get("staging", []) or []:
            if st.get("note"):
                out.append({"where": f"{sid}.staging", "scene": sid, "text": st["note"]})
    return out


def find_all(rx: re.Pattern, paras: list[dict], exclude: tuple = ()):
    hits = []
    for p in paras:
        m = rx.search(norm(p["text"]))
        if m and not any(norm(x) in norm(p["text"]) for x in exclude):
            t = p["text"]
            s = max(0, m.start() - 25)
            hits.append((p["where"], p["scene"], "…" + t[s:m.end() + 35].replace("\n", " ") + "…"))
    return hits


def bible_index(bible: dict):
    props = {p["id"]: p for p in bible.get("props", [])}
    locs = {l["id"]: l for l in bible.get("locations", [])}
    names: dict[str, str] = {}  # từ/alias → id khai trong bible
    for kind, coll in (("prop", props), ("location", locs)):
        for i, e in coll.items():
            names[norm(i)] = i
            for a in e.get("aliases", []) + e.get("terms", []):
                names[norm(a)] = i
    return props, locs, names


def scan(proj: Path) -> dict:
    script = load_json(proj / "script" / "script.json")
    bible = load_json(proj / "script" / "bible.json")
    lex = load_json(LEXICON)["items"]
    lib = load_json(LIB_INDEX)["items"]
    paras = corpus(script)
    props, locs, names = bible_index(bible)
    ignore = {norm(x) for x in bible.get("asset_scan_ignore", [])}
    lib_by_id = {e["id"]: e for e in lib}
    declared_libs = {e.get("lib") for e in list(props.values()) + list(locs.values()) if e.get("lib")}

    res: "OrderedDict[str, dict]" = OrderedDict()
    known_terms: set[str] = set()

    # 1) library có sẵn
    for e in lib:
        if e["kind"] not in ("prop", "location"):
            continue
        kws = {norm(k) for k in e.get("keywords", [])} | {norm(e["id"].replace("_", " "))}
        known_terms |= kws
        hits = []
        for kw in sorted(kws, key=len, reverse=True):
            if kw in ignore:
                continue
            hits += find_all(rx_term(kw), paras)
        if not hits:
            continue
        uniq = list(OrderedDict(((h[0], h[1]), h) for h in hits).values())
        status = "COVERED" if e["id"] in declared_libs else "USE"
        res[f"lib:{e['id']}"] = {"id": e["id"], "kind": e["kind"], "status": status, "mentions": len(uniq),
                                 "scenes": sorted({h[1] for h in uniq}), "evidence": [f"{h[0]}: {h[2]}" for h in uniq[:3]],
                                 "action": ("" if status == "COVERED" else
                                            f"library.py use --project {proj.name} {e['id']}; khai bible.{e['kind']}s (id, lib, states" + (", locations" if e["kind"] == "prop" else ", light_states, kind, connects") + ")")}

    # 2) lexicon: thứ library CHƯA có
    for lid, e in lex.items():
        terms = {norm(t) for t in e["terms"]}
        known_terms |= terms
        hits = []
        for t in sorted(terms, key=len, reverse=True):
            if t in ignore:
                continue
            hits += find_all(rx_term(t), paras, tuple(e.get("exclude", [])))
        if not hits:
            continue
        uniq = list(OrderedDict(((h[0], h[1]), h) for h in hits).values())
        declared = names.get(norm(lid)) or next((names[t] for t in terms if t in names), None)
        entry = props.get(declared) or locs.get(declared) if declared else None
        if entry and (entry.get("lib") or entry.get("project-only") or entry.get("scope") == "project-only"):
            status = "COVERED"
        elif entry and entry.get("pending"):
            status = "PENDING"
        else:
            status = "MISSING"
        if e["kind"] == "prop" and e.get("clone") == "" and "outfit" in e.get("tags", []):
            status = "OUTFIT" if status == "MISSING" else status
        clone = e.get("clone") or ""
        act = ""
        if status == "MISSING":
            act = (f"tạo mới `{lid}` ({e['hint']}): copy library/{'props' if e['kind']=='prop' else 'locations'}/{clone}.svg làm mẫu, "
                   f"states gợi ý {e.get('states') or ''}; thêm vào library + index.json (R2.4–R2.7) rồi `library.py check/sheet`, MỞ ẢNH; "
                   f"hoặc khai bible `pending` + lý do. Xem asset-discovery-guide.md" if e["kind"] == "prop" else
                   f"bối cảnh mới `{lid}` ({e['hint']}): thêm hàm vào scripts/bg_lib/ (clone `{clone}`) → build_bg.py → import_bg.py → library.py check/sheet; "
                   f"hoặc dùng `{clone}` tạm và khai bible `pending` + lý do. Xem asset-discovery-guide.md")
        elif status == "OUTFIT":
            act = "trang phục: thêm outfit vào library/rigs/archetypes.json (R2.8) rồi build_rig.py + duyệt pose sheet (R3.7)"
        res[f"lex:{lid}"] = {"id": lid, "kind": e["kind"], "status": status, "mentions": len(uniq),
                             "scenes": sorted({h[1] for h in uniq}), "evidence": [f"{h[0]}: {h[2]}" for h in uniq[:3]], "clone": clone,
                             "action": act}

    # 3) heuristic loại từ → ứng viên lạ
    cls = "|".join(CLASSIFIERS)
    pat = re.compile(rf"(?<![\wÀ-ỹ])({cls})\s+([a-zà-ỹ]+)(?:\s+([a-zà-ỹ]+))?", re.I)
    cands: dict[str, dict] = {}
    for p in paras:
        if p["where"].endswith(".visual") or p["where"].endswith(".staging"):
            continue  # chỉ lời kể/thoại: điều người nghe nhắc tới
        txt = norm(p["text"])
        for m in pat.finditer(txt):
            w1, w2 = m.group(2), m.group(3)
            if w1 in STOP or w1 in IDIOM:
                continue
            phrase = f"{m.group(1)} {w1}"
            if w2 and w2 not in STOP and w2 not in IDIOM:
                phrase += f" {w2}"
            key = phrase.split(" ", 1)[1]
            if key in ignore or w1 in ignore or any(rx_term(k).search(key) for k in known_terms if k):
                continue
            c = cands.setdefault(key, {"id": key, "kind": "prop?", "status": "CANDIDATE", "mentions": 0, "scenes": set(), "evidence": []})
            c["mentions"] += 1
            c["scenes"].add(p["scene"])
            if len(c["evidence"]) < 2:
                c["evidence"].append(f"{p['where']}: …{p['text'][max(0, m.start() - 20):m.end() + 30]}…")
    for k, c in sorted(cands.items(), key=lambda kv: -kv[1]["mentions"]):
        c["scenes"] = sorted(c["scenes"])
        c["action"] = "đọc bằng chứng: nếu là vật nhìn thấy/được cầm → thêm vào lexicon (data/asset_lexicon.json) + bible; thành ngữ → bible.asset_scan_ignore"
        res[f"cand:{k}"] = c

    # 4) bối cảnh khai pending trong bible
    for lid, e in locs.items():
        if e.get("pending"):
            res.setdefault(f"pend:{lid}", {"id": lid, "kind": "location", "status": "PENDING", "mentions": 0, "scenes": [],
                                           "evidence": [f"bible: pending — {e['pending']}"], "action": "tạo trước cổng demo/full (check_rules --phase full báo)"})
    for pid, e in props.items():
        if e.get("pending"):
            res.setdefault(f"pend:{pid}", {"id": pid, "kind": "prop", "status": "PENDING", "mentions": 0, "scenes": [],
                                           "evidence": [f"bible: pending — {e['pending']}"], "action": "tạo trước cổng demo/full"})
    return {"project": proj.name, "items": list(res.values())}


ORDER = ["MISSING", "OUTFIT", "USE", "PENDING", "CANDIDATE", "COVERED"]


def report_md(r: dict) -> str:
    by = {s: [i for i in r["items"] if i["status"] == s] for s in ORDER}
    L = [f"# asset_scan — {r['project']}", "",
         "Tóm tắt: " + ", ".join(f"{s} {len(by[s])}" for s in ORDER), ""]
    titles = {"MISSING": "THIẾU — phải tạo hoặc khai pending", "OUTFIT": "Trang phục cần outfit mới", "USE": "Có trong library, chưa khai vào bible",
              "PENDING": "Đã khai pending", "CANDIDATE": "Ứng viên lạ (agent quyết)", "COVERED": "Đã phủ"}
    for s in ORDER:
        if not by[s]:
            continue
        L += [f"## {titles[s]}", ""]
        for i in by[s]:
            L.append(f"- **{i['id']}** ({i['kind']}) — {i['mentions']} lần, cảnh {', '.join(i['scenes']) or '-'}")
            for ev in i["evidence"]:
                L.append(f"  - {ev}")
            if i.get("action"):
                L.append(f"  - → {i['action']}")
        L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", type=Path, required=True)
    ap.add_argument("--strict", action="store_true", help="thoát 1 nếu còn MISSING/OUTFIT chưa khai")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-write", action="store_true", help="không ghi script/asset_scan.md")
    args = ap.parse_args()
    proj = args.project.resolve()
    r = scan(proj)
    md = report_md(r)
    if not args.no_write:
        (proj / "script" / "asset_scan.md").write_text(md, encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, indent=1) if args.json else md)
    bad = [i for i in r["items"] if i["status"] in ("MISSING", "OUTFIT")]
    if args.strict and bad:
        print(f"✗ asset_scan --strict: {len(bad)} mục chưa có asset/chưa khai pending: " + ", ".join(i["id"] for i in bad), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
