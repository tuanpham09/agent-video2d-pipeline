# Đề xuất luật R15 (CHỜ NGƯỜI DÙNG DUYỆT, R0.3: agent không tự sửa RULES.md)

Nguồn: chỉ thị của người dùng phiên 2026-11-30 — bối cảnh lặp nhàm chán, trong/ngoài nhà bị sai, nhân vật tương tác quá đơn giản; "nó sẽ là luật bắt buộc". Trong lúc chờ duyệt, `AGENTS.md` đã ghi mục "Bối cảnh & tương tác — BẮT BUỘC" (như cách làm với R10) và `gates.py` chạy `check_scenery.py`.

Nếu duyệt: thêm vào `RULES.md` (nâng phiên bản luật; ghi *Ngoại lệ* trong `PROJECT.md` theo R0.2) và thêm dòng R15 vào bảng "Luật → công cụ kiểm". Nếu R14 chưa được duyệt, đánh số lại cho liền.

## R15. Bối cảnh & tương tác — bắt buộc khi dựng shotlist/video

Chi tiết: [`scenery-and-interaction-guide.md`](.agents/skills/video-pipeline/references/scenery-and-interaction-guide.md).

- **R15.1** Trong/ngoài đúng: `setting.int_ext` = `bible.locations[].kind` = nhãn asset library; trong cảnh nội thất không shot nào hiện ngoại cảnh, trừ shot đánh dấu `kind: insert|cutaway` (SC1–SC3).
- **R15.2** Ngày/đêm đúng: `setting.time` khớp `light` của shot (day→`day`, night→`night|dark|warm`, dusk/dawn→`dusk|dawn`); asset không có ánh sáng phù hợp thì thêm biến thể vào library hoặc đổi asset, không giả bằng `warm`; `bible.locations[].light_states` khai đủ ánh sáng dùng (SC4).
- **R15.3** Không lặp bối cảnh: một địa điểm ≤ 25 % số cảnh (quá thì ghi lý do và đổi giờ/ánh sáng/góc/đạo cụ); không ≥ 3 cảnh liền cùng nơi; chuỗi shot liền cùng nơi ≤ 25 s mà không đổi nơi/insert, có ≥ 3 góc nhìn; video > 60 s đổi nơi ≥ 1 lần/30 s (SC5–SC8).
- **R15.4** Tương tác phong phú: cảnh ≥ 2 nhân vật có blocking (ai ở đâu, quay vào nhau), ≥ 35 % shot có ≥ 2 người cùng khung, ít nhất một hành vi chủ động (move/reach/hand_over/đổi tư thế/đổi state đạo cụ) và một beat quan hệ; không hai shot liền cùng bố cục đứng yên (SC9–SC12).
- **R15.5** `check_scenery.py` không lỗi E trước cổng demo/full; cảnh báo W chỉ được giữ khi có lý do ghi trong `PROJECT.md`; và phải **mở ảnh xem** các shot đổi bối cảnh/tương tác (R10.2).

Bảng kiểm: R15.1–R15.5 → `check_scenery.py` (SC1–SC12) + người duyệt bằng mắt.
