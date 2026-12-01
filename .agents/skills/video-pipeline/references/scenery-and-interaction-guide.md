# Bối cảnh không lặp · trong/ngoài đúng · ngày/đêm đúng · nhân vật tương tác phong phú

Người dùng (phiên 2026-11-30) nêu ba lỗi lặp đi lặp lại và yêu cầu coi là **bắt buộc**:
1. **Bối cảnh lặp lại nhàm chán** — cả đoạn dài cùng một phòng, cùng một khung.
2. **Trong/ngoài nhà sai** — kịch bản đang ở trong nhà mà hình vẫn là sân/hiên; cảnh ban ngày mà hình ban đêm.
3. **Nhân vật tương tác quá đơn giản** — đứng im nhìn nhau, mỗi shot một người.

Công cụ: `check_scenery.py` (SC1–SC12, nằm trong `gates.py`). Đề xuất luật R15: [`RULES-R15-proposal.md`](RULES-R15-proposal.md) (chờ duyệt; trong lúc chờ, `AGENTS.md` đã ghi là bắt buộc). Ghi nhớ: **gate xanh là sàn, không phải đích — phải mở ảnh xem** (R10.2).

```bash
python .agents/skills/video-pipeline/scripts/check_scenery.py --project projects/<slug> [--strict]
```

## 1. Trong/ngoài nhà và ngày/đêm (SC1–SC4) — chọn đúng ngay từ bible
- Mỗi cảnh khai `setting.location` + `int_ext` + `time` (R13). `int_ext` phải khớp `bible.locations[].kind`, và `kind` phải khớp asset library (tags `interior`/`exterior`; `library.py list --kind location --tag interior`).
- **Đã đi vào trong nhà thì mọi shot của cảnh là nội thất.** Muốn cho người xem thấy bên ngoài (tiếng động ngoài sân, người đứng ngoài cổng) thì đặt `kind: "insert"|"cutaway"` cho shot đó (SC3) và quay lại nội thất sau; không được âm thầm để shot nhảy ra hiên.
- Đi ra/vào nhà = hai cảnh có `from` (R13.2) hoặc một `move` ra cửa rồi **cắt** sang ngoại cảnh bằng cutaway có cửa mở (đạo cụ `door`). Không trượt nhân vật xuyên tường.
- **Ngày/đêm:** `setting.time` ∈ day|dusk|night|dawn ↔ `light` của shot. Ngày → `light: day`; đêm → `night|dark|warm`; hoàng hôn/bình minh → `dusk|dawn`. `warm` KHÔNG phải ban ngày. 22 bối cảnh sinh bằng code đã có đủ `day/night/dusk/dark/candle_warm/red_flash` nhưng `bible.locations[].light_states` mặc định chỉ khai `warm|dark|red_flash|dawn` → **phải khai thêm `day`/`night` vào `light_states`** (SC4 báo lỗi nếu quên). Asset vẽ tay chưa có `day` (vd `veranda_night`) → thêm biến thể vào asset library (add-only, R2.3: token màu mới trong `library/palettes/*.json`, thêm CSS `data-light='day'`, `reindex`→`check`→`sheet`→xem ảnh) hoặc chọn asset khác. Đã làm mẫu: `house_altar_room` (cửa sổ trời xanh, bỏ trăng, nền sáng).

## 2. Chống lặp bối cảnh (SC5–SC8)
Ngưỡng mặc định: một địa điểm ≤ 25 % số cảnh; không ≥ 3 cảnh liền cùng nơi; chuỗi liền cùng nơi ≤ 25 s mà không đổi nơi/insert; ≥ 3 góc nhìn khác nhau trong chuỗi; video > 60 s đổi nơi ≥ 1 lần/30 s.

Công cụ chống lặp, từ rẻ đến đắt:
1. **Góc/cỡ cảnh/camera**: toàn → trung → cận → macro đạo cụ → qua vai; đổi `focus` (người/vật/góc phòng); `dolly_in/dolly_out`, `parallax`. Đừng cho hai shot liền cùng (size, focus, camera).
2. **Vùng khác của cùng phòng**: bối cảnh 1920×1080 có nhiều neo (`stand L/C/R`, slots): đứng ở L, C, R cho từng shot; khung 9:16 cắt `crop_9x16` đúng vùng.
3. **Insert đạo cụ/chi tiết**: nến cháy, tay chạm khăn, cửa hé, bóng người qua cửa sổ — chèn giữa các cận mặt.
4. **Cảnh chèn nơi khác**: lời kể nhắc "ngoài sân", "bếp", "đường làng", "nghĩa địa" → cutaway sang bối cảnh đó (1–3 s), rồi quay lại. Hồi tưởng/điện thoại là cơ hội đổi nơi tự nhiên.
5. **Cùng phòng, đổi trạng thái**: ánh sáng (`day→dusk→night→red_flash`), đạo cụ (cửa mở, nến tắt, mâm khăn mất), bố cục nhân vật.
6. **Đổi bối cảnh**: tra `library.py list --kind location` (hiện 25: nhà thờ họ, bếp, phòng khách/ngủ, sân, hiên, bờ sông, giếng, chùa, miếu, nghĩa địa, đồng, cây đa…). Chọn bối cảnh khác cho các cảnh không bắt buộc phải ở một phòng. Thiếu → thêm vào `bg_lib/` (`asset-discovery-guide.md` mục 4).

Ghi lý do vào `PROJECT.md` khi một địa điểm vẫn vượt ngưỡng (vd kịch bản chủ yếu diễn ra trong một ngôi nhà): khi đó bắt buộc đổi giờ/ánh sáng/góc/đạo cụ giữa các cảnh.

## 3. Mỗi cảnh một "bố cục sân khấu" (blocking) rõ ràng
Trước khi viết shotlist cho cảnh ≥ 2 người, ghi (trong `scene.staging` hoặc `note`): ai ở đâu (L/C/R), ai đối diện ai (`view tq-l/tq-r` quay vào nhau — không đứng song song nhìn thẳng camera), ai di chuyển, ai giữ đạo cụ. Hai người cạnh nhau cùng quay thẳng camera (đã gặp ở SH004) là lỗi.

## 4. Tương tác nhân vật phong phú (SC9–SC12)
Mức sàn (máy kiểm): cảnh ≥ 2 người có ít nhất một hành vi **chủ động** (move / reach / hand_over / đổi stance / đạo cụ đổi state), ít nhất một beat **quan hệ** (đưa, chạm, bước lại gần/xa, nhìn người kia), không hai shot liền cùng bố cục đứng yên, và ≥ 35 % shot trong cảnh có ≥ 2 người cùng khung.

Bộ công cụ (macro `library/behaviors/`, beat generator):
| Ý đồ | Cách diễn |
|---|---|
| Đối thoại thay vì đứng im | shot/đảo shot luân phiên: cận người nói ↔ qua vai/hai người; người nghe phản ứng ở rìa khung (`nghe_gat`, gaze, nét mặt đổi) |
| Quyền lực/áp bức | một người tiến lại (`move`), người kia lùi/cúi; cỡ `low angle` bằng `dolly_in`; đạo cụ làm trung gian (chỉ tay, ném, đẩy) |
| Cầu xin/khuất phục | `quy_xuong`, `cau_xin`, nắm vạt áo, người kia quay đi (gaze đổi hướng) |
| Trao đổi vật | `hand_over` (cả hai bên), SFX vải/va; người nhận kiểm tra vật (`look` xuống đạo cụ) |
| Căng thẳng im lặng | ai đó cầm/đặt đạo cụ (cốc, khăn), người kia nhìn theo; cắt macro tay/đồ vật |
| Sợ hãi | `so_hai`, `giat_minh`, lùi (`move` ra xa người kia), che chắn (người thứ ba bước ra trước) |
| Đồng hành | `move` song song/đi trước-sau, một người dừng lại, người kia quay lại |
Mỗi lượt thoại dài > 4 s: ít nhất một beat diễn của **người nghe** ngoài gật (đổi mắt, bước nhẹ, siết tay, quay đi).
Trục hai người (R11.4): giữ bên trái/phải trừ khi có `move` rõ ràng; muốn đổi phía thì cho họ đi qua nhau.

## 5. Quy trình bắt buộc khi viết/sửa shotlist
1. `check_scenery.py` (tìm nơi lặp, ngày/đêm sai, cảnh nghèo) **trước** khi chốt shotlist một đoạn.
2. Lập bảng cảnh: địa điểm / int-ext / giờ / ánh sáng / ≥ 3 góc / 1 insert / blocking hai người.
3. Dựng → `preview_shot.py` / `frame_audit.py` → **mở ảnh**: nền có đúng trong/ngoài? có đúng giờ? hai người có quay vào nhau? khung có khác shot trước?
4. `PROJECT.md` ghi "Ảnh đã XEM" + lỗi bối cảnh/tương tác đã sửa.

## 6. Danh sách kiểm
- [ ] SC1–SC4 sạch (không lỗi E); SC5–SC12 sạch hoặc có lý do trong `PROJECT.md`
- [ ] mọi `light` khớp `time`; `light_states` bible khai đủ `day`/`night` khi dùng
- [ ] không shot nào ở ngoại cảnh trong cảnh nội thất trừ insert/cutaway đánh dấu
- [ ] mọi cảnh ≥ 2 người có blocking, `move`/`hand_over`/chạm đồ, shot hai người xen kẽ
- [ ] đã mở ảnh của các shot đổi bối cảnh/tương tác
