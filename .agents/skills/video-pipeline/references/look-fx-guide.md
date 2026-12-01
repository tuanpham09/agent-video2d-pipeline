# look-fx — "look" điện ảnh (hướng 1: nâng chất lượng vector trong pipeline)

Mặc định TẮT (không đổi một byte so với bản cũ). Bật trong `shotlist.json`:

```json
"look": "cinematic"                                   // gốc: mọi shot
"look": {"preset": "cinematic", "rays": false, "grain": 0.05, "light": {"x": 700, "y": 700}}
"look": "flat"                                        // trong shot: tắt riêng shot đó
```

Thành phần (module `scripts/look_fx.py`, mọi màu là token `var(--pal-*)`, R2.5): shade/rim trên nhân vật, bóng chạm đất, tia sáng cửa sổ, bụi, quầng sáng nến/đèn dầu, vignette, hạt phim, làm mờ lớp xa.

Nguồn sáng: `look.light` → trung bình các đạo cụ có lửa đang `lit`/`burning` → slot `window` của địa điểm. Đạo cụ có lửa khai trong `FLAME` (lib → điểm lửa trong viewBox): hiện `candle`, `oil_lamp`. Thêm đạo cụ phát sáng mới = thêm một dòng vào `FLAME`.

Xem thử một shot: `preview_shot.py --project projects/<slug> --shot SH0xx --shotlist <biến thể có "look">` rồi **mở ảnh xem** (R10.2).

Giới hạn thật: shade là filter dựa trên viền, không phải mô hình 3D; đổi tư thế/quay mặt không đổi hướng sáng; nhân vật vẫn phẳng/cứng (giới hạn của vector rig — muốn hơn nữa cần nhập asset vẽ tay, hướng 2); chưa đo chi phí render MP4 (filter + grain có thể chậm).
Kiểm: `scripts/tests/test_look_fx.py`.
