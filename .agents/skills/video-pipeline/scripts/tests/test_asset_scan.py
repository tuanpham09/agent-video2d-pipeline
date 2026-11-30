#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test asset_scan: đồ vật/bối cảnh lời kể nhắc tới phải được phân loại đúng COVERED/USE/MISSING/PENDING/CANDIDATE."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import asset_scan as A  # noqa: E402


def mk(lines, bible_props=(), bible_locs=(), visual="", extra=None):
    d = Path(tempfile.mkdtemp())
    (d / "script").mkdir()
    sc = {"id": "S1", "visual": visual, "lines": [{"id": f"S1_L{i+1:02d}", "speaker": "host", "text": t} for i, t in enumerate(lines)]}
    (d / "script" / "script.json").write_text(json.dumps({"scenes": [sc]}, ensure_ascii=False), encoding="utf-8")
    b = {"props": list(bible_props), "locations": list(bible_locs)}
    b.update(extra or {})
    (d / "script" / "bible.json").write_text(json.dumps(b, ensure_ascii=False), encoding="utf-8")
    return d


def st(r, key):
    return next((i["status"] for i in r["items"] if i["id"] == key), None)


def main():
    ok = True

    def chk(name, got, want):
        nonlocal ok
        good = got == want
        ok &= good
        print(("ok   " if good else "FAIL ") + f"{name}: {got!r}" + ("" if good else f" (muốn {want!r})"))

    r = A.scan(mk(["Chị đưa tay thắp nến.", "Anh rút nhẫn cưới ra đặt lên hợp đồng.", "Cô ấy chạy tới bệnh viện."],
                  bible_props=[{"id": "nen", "lib": "candle"}]))
    chk("nến có trong library + đã khai", st(r, "candle"), "COVERED")
    chk("nhẫn cưới thiếu", st(r, "nhan_cuoi"), "MISSING")
    chk("hợp đồng thiếu", st(r, "hop_dong"), "MISSING")
    chk("bệnh viện (bối cảnh) thiếu", st(r, "benh_vien"), "MISSING")

    r = A.scan(mk(["Chị thắp nến."]))
    chk("library có nhưng bible chưa khai → USE", st(r, "candle"), "USE")

    r = A.scan(mk(["Anh rút nhẫn cưới."], bible_props=[{"id": "nhan_cuoi", "pending": "chưa vẽ, tạo trước demo"}]))
    chk("khai pending", st(r, "nhan_cuoi"), "PENDING")
    r = A.scan(mk(["Anh rút nhẫn cưới."], bible_props=[{"id": "nhan_cuoi", "lib": "ring_v1"}]))
    chk("khai lib", st(r, "nhan_cuoi"), "COVERED")

    r = A.scan(mk(["Chúng tôi qua nhà hàng xóm."]))
    chk("'nhà hàng xóm' không bị tính là nhà hàng", st(r, "nha_hang"), None)

    r = A.scan(mk(["Bà lấy chiếc hộp gỗ nhỏ ra."]))
    chk("loại từ + danh từ lạ → CANDIDATE", st(r, "hộp gỗ"), "CANDIDATE")
    r = A.scan(mk(["Bà lấy chiếc hộp gỗ nhỏ ra."], extra={"asset_scan_ignore": ["hộp gỗ", "hộp"]}))
    chk("asset_scan_ignore bỏ qua", st(r, "hộp gỗ"), None)

    r = A.scan(mk(["Cô mặc váy cưới."]))
    chk("trang phục là OUTFIT", st(r, "vay_cuoi"), "OUTFIT")

    print("OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
