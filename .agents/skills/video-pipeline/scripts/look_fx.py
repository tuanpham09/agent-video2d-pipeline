#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""look_fx.py — "look" điện ảnh cho generator (chiều sâu, ánh sáng, không khí) — chỉ thêm, mặc định TẮT.

Bật bằng `look` trong shotlist (gốc: áp cho mọi shot; hoặc `shot.look` ghi đè):
    "look": "cinematic"                       # bộ mặc định
    "look": {"preset": "cinematic", "rays": false, "grain": 0.05, "light": {"x": 700, "y": 700}}
    "look": "flat" | false                    # tắt (mặc định = bản cũ, không đổi một byte)

Thành phần (mỗi cái bật/tắt/chỉnh được; mọi màu là token var(--pal-*), R2.5):
  shade   đổ bóng viền (cel) bên xa nguồn sáng + ánh sáng viền (rim) bên gần nguồn sáng trên NHÂN VẬT (filter SVG, theo vị trí nhân vật so với nguồn sáng)
  ground  bóng chạm đất dưới chân nhân vật (radialGradient)
  rays    tia sáng xiên từ cửa sổ (screen), lắc nhẹ
  dust    hạt bụi trôi trong vùng tia sáng
  glow    quầng sáng (radialGradient) quanh nến đang cháy, nhấp nháy
  vignette viền tối + tối dần lên trần
  grain   hạt phim (feTurbulence) đổi seed ~12 fps
  depth   làm mờ nhẹ lớp xa (layer-far) để tách chiều sâu
Nguồn sáng: `look.light` {x,y} → nếu không có: trung bình các nến `lit` trong shot → slot `window` của địa điểm → không hướng.
Giới hạn: shade là filter dựa trên viền (không phải mô hình 3D); đổi tư thế/quay mặt không đổi hướng sáng; phải MỞ ẢNH xem.
"""
from __future__ import annotations

import random

W, H = 1920, 1080
# điểm lửa (x, y trong viewBox của đạo cụ) — chỉ đạo cụ có nguồn lửa; thêm mục mới khi có đạo cụ phát sáng khác
FLAME = {"candle": (60, 92), "oil_lamp": (80, 176)}
LIT_STATES = {"lit", "burning"}
PRESETS = {
    "cinematic": {"shade": True, "ground": True, "rays": True, "dust": True, "glow": True, "vignette": True, "grain": 0.06, "depth": 2.0},
    "soft": {"shade": True, "ground": True, "rays": False, "dust": False, "glow": True, "vignette": True, "grain": 0.0, "depth": 0.0},
}


def resolve_look(shot: dict, root_look) -> dict | None:
    v = shot.get("look", root_look)
    if not v or v == "flat":
        return None
    if isinstance(v, str):
        v = {"preset": v}
    base = dict(PRESETS.get(v.get("preset", "cinematic"), PRESETS["cinematic"]))
    base.update({k: val for k, val in v.items() if k != "preset"})
    return base


def _num(x) -> str:
    return f"{x:.1f}".rstrip("0").rstrip(".")


class LookFX:
    def __init__(self, st, look: dict):
        self.st, self.look = st, look
        self.sid = st.sid
        self.rng = random.Random(f"{st.sid}-look")
        self.js: list[str] = []

    # ── nguồn sáng ───────────────────────────────────────────────
    def light_xy(self) -> tuple[float, float] | None:
        lg = self.look.get("light")
        if lg:
            return float(lg["x"]), float(lg.get("y", 700))
        pts = [(gx, gy) for _, gx, gy in self.flames()]
        if pts:
            return sum(a for a, _ in pts) / len(pts), sum(b for _, b in pts) / len(pts)
        w = self.st.loc.get("slots", {}).get("window")
        return (w["x"], w["y"]) if w else None

    def flames(self) -> list[tuple[str, float, float]]:
        out = []
        for key, p in self.st.props.items():
            fl = FLAME.get(p.get("lib"))
            if fl and self.st.prop_state.get(key) in LIT_STATES:
                out.append((key, p["x0"] + fl[0] * p["k"], p["y0"] + fl[1] * p["k"]))
        return out

    # ── defs (filter, gradient) ──────────────────────────────────
    def defs(self) -> str:
        i = self.sid
        out = [f'<linearGradient id="{i}-fx-ray" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="var(--pal-light_cold)" stop-opacity=".55"/>'
               f'<stop offset="1" stop-color="var(--pal-light_cold)" stop-opacity="0"/></linearGradient>',
               f'<radialGradient id="{i}-fx-glow"><stop offset="0" stop-color="var(--pal-light_dawn)" stop-opacity=".62"/>'
               f'<stop offset=".35" stop-color="var(--pal-light_dawn)" stop-opacity=".22"/><stop offset="1" stop-color="var(--pal-light_dawn)" stop-opacity="0"/></radialGradient>',
               f'<radialGradient id="{i}-fx-ground"><stop offset="0" stop-color="var(--pal-shadow)" stop-opacity=".62"/>'
               f'<stop offset="1" stop-color="var(--pal-shadow)" stop-opacity="0"/></radialGradient>',
               f'<radialGradient id="{i}-fx-vig" cx=".5" cy=".5" r=".72"><stop offset=".55" stop-color="var(--pal-shadow)" stop-opacity="0"/>'
               f'<stop offset="1" stop-color="var(--pal-shadow)" stop-opacity=".62"/></radialGradient>',
               f'<linearGradient id="{i}-fx-top" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--pal-shadow)" stop-opacity=".5"/>'
               f'<stop offset="1" stop-color="var(--pal-shadow)" stop-opacity="0"/></linearGradient>']
        for side in ("L", "R"):      # L = nguồn sáng ở bên trái nhân vật
            sx = -1 if side == "L" else 1
            out.append(
                f'<filter id="{i}-fx-shade{side}" x="-15%" y="-8%" width="130%" height="116%" color-interpolation-filters="sRGB">'
                # thu viền ngoài (nét đen dày ~6 px) vào trong để dải sáng/tối nằm TRÊN màu vải/da, không làm nhoè nét viền
                f'<feMorphology in="SourceAlpha" operator="erode" radius="5" result="inner"/>'
                f'<feOffset in="inner" dx="{10 * sx}" dy="-9" result="toL"/>'
                f'<feComposite in="inner" in2="toL" operator="out" result="shadeBand"/>'
                f'<feGaussianBlur in="shadeBand" stdDeviation="2.2" result="shadeBlur"/>'
                f'<feFlood style="flood-color:var(--pal-shadow)" flood-opacity=".30" result="shadeCol"/>'
                f'<feComposite in="shadeCol" in2="shadeBlur" operator="in" result="shadeFill"/>'
                f'<feComposite in="shadeFill" in2="inner" operator="in" result="shade"/>'
                f'<feOffset in="inner" dx="{-5 * sx}" dy="4" result="away"/>'
                f'<feComposite in="inner" in2="away" operator="out" result="rimBand"/>'
                f'<feGaussianBlur in="rimBand" stdDeviation="1.3" result="rimBlur"/>'
                f'<feFlood style="flood-color:var(--pal-light_dawn)" flood-opacity=".42" result="rimCol"/>'
                f'<feComposite in="rimCol" in2="rimBlur" operator="in" result="rimFill"/>'
                f'<feComposite in="rimFill" in2="inner" operator="in" result="rim"/>'
                f'<feMerge><feMergeNode in="SourceGraphic"/><feMergeNode in="shade"/><feMergeNode in="rim"/></feMerge></filter>')
        out.append(f'<filter id="{i}-fx-grain" x="0" y="0" width="100%" height="100%"><feTurbulence id="{i}-fx-grain-t" type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="1" result="n"/>'
                   f'<feColorMatrix in="n" type="matrix" values="0 0 0 0 .5  0 0 0 0 .5  0 0 0 0 .5  0 0 0 1.6 -.55"/></filter>')
        return "<defs>" + "".join(out) + "</defs>"

    # ── nhân vật ────────────────────────────────────────────────
    def wrap_char(self, cid: str, x: float, svg: str) -> str:
        if not self.look.get("shade"):
            return svg
        lg = self.light_xy()
        side = "L" if (lg is None or lg[0] <= x) else "R"
        return f'<g filter="url(#{self.sid}-fx-shade{side})">{svg}</g>'

    def ground_part(self, x: float, y: float, s: float) -> str:
        if not self.look.get("ground"):
            return ""
        return (f'<ellipse cx="{_num(x)}" cy="{_num(y + 6)}" rx="{_num(86 * s)}" ry="{_num(17 * s)}" fill="url(#{self.sid}-fx-ground)"/>')

    # ── lớp phủ trước nhân vật ─────────────────────────────────
    def overlay(self) -> str:
        i, lk, out = self.sid, self.look, []
        lg = self.light_xy()
        win = self.st.loc.get("slots", {}).get("window")
        if lk.get("rays") and win:
            wx, wy = win["x"], win["y"]
            for k, (off, wd) in enumerate(((-90, 46), (0, 62), (95, 40))):
                x0, y0 = wx + off, wy - 270
                out.append(f'<polygon id="{i}-fx-ray{k}" points="{_num(x0)},{_num(y0)} {_num(x0 + wd)},{_num(y0)} {_num(x0 - 560 + wd * 2.2)},{_num(y0 + 900)} {_num(x0 - 640)},{_num(y0 + 900)}" '
                           f'fill="url(#{i}-fx-ray)" opacity=".14" style="mix-blend-mode:screen"/>')
                self.js.append(f'tl.to("#{i}-fx-ray{k}", {{opacity: {0.09 + 0.03 * k:.2f}, duration: {2.6 + 0.7 * k:.1f}, ease: "sine.inOut", yoyo: true, repeat: -1}}, 0);')
        if lk.get("dust") and (win or lg):
            cx, cy = (win["x"] - 260, win["y"] + 120) if win else lg
            for k in range(16):
                r = self.rng
                px, py = cx + r.uniform(-330, 260), cy + r.uniform(-260, 300)
                rad = r.uniform(1.2, 3.2)
                out.append(f'<circle id="{i}-fx-d{k}" cx="{_num(px)}" cy="{_num(py)}" r="{_num(rad)}" fill="var(--pal-light_cold)" opacity="{r.uniform(.25, .65):.2f}"/>')
                self.js.append(f'tl.to("#{i}-fx-d{k}", {{x: {r.uniform(-28, 28):.1f}, y: {r.uniform(-40, 10):.1f}, duration: {r.uniform(3.5, 6):.1f}, ease: "sine.inOut", yoyo: true, repeat: -1}}, 0);')
        if lk.get("glow"):
            for key, gx, gy in self.flames():
                k = self.st.props[key]["k"]
                gid = f"{i}-fx-g-{key}"
                out.append(f'<circle id="{gid}" cx="{_num(gx)}" cy="{_num(gy)}" r="{_num(250 * k / 0.45 * 0.62)}" fill="url(#{i}-fx-glow)" style="mix-blend-mode:screen"/>')
                self.js.append(f'tl.to("#{gid}", {{opacity: {self.rng.uniform(.72, .86):.2f}, duration: {self.rng.uniform(.28, .5):.2f}, ease: "sine.inOut", yoyo: true, repeat: -1}}, 0);')
        return "".join(out)

    # ── lớp phủ cuối cùng (viền tối, hạt phim) ────────────────
    def finish(self) -> str:
        i, lk, out = self.sid, self.look, []
        m = 420
        if lk.get("vignette"):
            out.append(f'<rect x="{-m}" y="{-m}" width="{W + 2 * m}" height="{H + 2 * m}" fill="url(#{i}-fx-vig)"/>')
            out.append(f'<rect x="{-m}" y="{-m}" width="{W + 2 * m}" height="{int((H + 2 * m) * 0.5)}" fill="url(#{i}-fx-top)"/>')
        g = float(lk.get("grain") or 0)
        if g > 0:
            out.append(f'<rect x="{-m}" y="{-m}" width="{W + 2 * m}" height="{H + 2 * m}" filter="url(#{i}-fx-grain)" opacity="{g}" style="mix-blend-mode:overlay"/>')
        return "".join(out)

    def grain_js(self, dur: float) -> list[str]:
        if float(self.look.get("grain") or 0) <= 0:
            return []
        n = int(dur / 0.083) + 1
        return [f'tl.set("#{self.sid}-fx-grain-t", {{attr: {{seed: {k % 97 + 1}}}}}, {k * 0.083:.3f});' for k in range(n)]

    def depth_css(self, light_id: str) -> str:
        b = float(self.look.get("depth") or 0)
        return f"#{light_id} .layer-far{{filter:blur({b}px)}}" if b > 0 else ""
