# Hướng dẫn sử dụng: look "cinematic" + rig "rich"/"noir" (từng bước)

Hai tính năng này **mặc định tắt**. Bật khi muốn hình đẹp và diễn xuất rõ hơn cho phim ma. Làm theo thứ tự dưới đây.

## A. Làm nhân vật đẹp hơn, nhiều cảm xúc hơn (rig `noir` / `rich`)

1. **Chọn mức bật** trong `projects/<slug>/script/bible.json`, ở khối `rig` của từng nhân vật:
   - Chỉ cần thêm biểu cảm/tư thế, giữ nét vẽ cũ: `"rich": true`
   - Muốn nét vẽ mới (đầu to, mắt to có ánh, bóng) và đủ biểu cảm/tư thế: `"style": "noir"`
   ```json
   {"id": "me", "rig": {"archetype": "adult_f", "outfit": "mourning", "style": "noir"}}
   ```
   Nhân vật bóng ma (`spirit_shadow`) không áp noir. Đổi màu mắt: `"iris": "iris_cold"` (token trong palette).
2. **Khai biểu cảm sẽ dùng** trong `emotion_vocab` của bible (nếu bible có khai danh sách này). Giá trị hợp lệ: 11 cảm xúc cũ, 7 cảm xúc drama và 24 cảm xúc rich (xem guide `rig-rich-noir-guide.md`).
3. **Dựng rig + pose sheet**:
   ```bash
   python .agents/skills/video-pipeline/scripts/build_rig.py --bible projects/<slug>/script/bible.json --out projects/<slug>/assets/rig --script projects/<slug>/script/script.json
   ```
   Phải báo 0 tổ hợp tràn khung. Sheet ở `assets/rig/sheets/<id>.png` (có thêm mục RICH).
4. **Mở ảnh xem** pose sheet và `lineup.png` (R10.2), đưa người dùng duyệt (R3.7). Sheet rất dài: cắt từng đoạn để xem rõ.
5. **Dùng trong shotlist** bằng `set` của beat (giống mọi trạng thái khác):
   ```json
   {"line_id": "S03_L05", "word": 12, "do": "mẹ hoảng sợ",
    "set": {"me": {"emotion": "terrified", "pose": "hands-up"}}}
   {"line_id": "S03_L05", "word": 16, "do": "co rúm khóc",
    "set": {"me": {"stance": "crouch", "emotion": "sobbing", "pose": "hands-head"}}}
   ```
   Chạy `check_shots.py`: lỗi E13 nghĩa là nhân vật đó chưa bật rich/noir hoặc gõ sai tên trạng thái.
6. **Xem shot**: `preview_shot.py --project projects/<slug> --shot SH0xx`, mở ảnh ghép xem.

**Tra nhanh theo tình huống**
| Cần diễn | Biểu cảm | Tư thế / dáng |
| --- | --- | --- |
| Sợ hãi tăng dần | `afraid` → `terrified` → `scream` | `hands-mouth` → `hands-up` → `cover-head` |
| Ma ám, rợn | `eerie_smile`, `creepy_smile`, `possessed`, `blank` | `idle`, `arms-wide` |
| Đau buồn | `weeping` → `sobbing` | `hands-head`, `hug-self`, `crouch` |
| Hồi hộp | `tense`, `nervous` | `cross-arms`, `clutch-chest-l/r` |
| Mệt, nhục, tội lỗi | `exhausted`, `hopeless`, `guilty` | `slump`, kèm `gaze: down` |
| Vẫy / gọi | `calm`, `eerie_smile` | `wave-a`↔`wave-b`, `beckon-a`↔`beckon-b` (đổi qua lại bằng beat) |

## B. Làm hình ảnh có chiều sâu và ánh sáng (look `cinematic`)

1. **Thử trên một biến thể** trước, không sửa shotlist gốc: copy `shotlist.json` ra file khác, thêm `"look": "cinematic"` ở gốc, rồi:
   ```bash
   python .agents/skills/video-pipeline/scripts/preview_shot.py --project projects/<slug> --shot SH006 --shotlist <file biến thể>.json
   ```
2. **Mở ảnh ghép xem**. Bản thử trên SH001/004/006/008/010 cho thấy: nến và đèn dầu có quầng, nhân vật có bóng và viền sáng, có vignette, bụi, hạt phim.
3. **Chỉnh nếu cần**: `"look": {"preset": "cinematic", "rays": false, "grain": 0.04, "light": {"x": 700, "y": 700}}`. Tắt riêng một shot: `"look": "flat"` trong shot đó. Preset nhẹ: `"soft"`.
4. **Đạo cụ phát sáng mới** (đèn lồng, v.v.): thêm một dòng vào bảng `FLAME` trong `scripts/look_fx.py` (loại đạo cụ → điểm lửa trong viewBox của đạo cụ).
5. Khi ưng ý, đưa `"look"` vào gốc `shotlist.json` của dự án. **Chưa kiểm**: chi phí render MP4 khi bật look — render nháp một đoạn ngắn trước.

## C. Kiểm trước khi báo xong
```bash
python .agents/skills/video-pipeline/scripts/tests/test_rig_rich.py
python .agents/skills/video-pipeline/scripts/tests/test_look_fx.py
python .agents/skills/video-pipeline/scripts/library.py check
python .agents/skills/video-pipeline/scripts/library.py cast-verify
python .agents/skills/video-pipeline/scripts/check_shots.py --project projects/<slug>
```
Gate xanh chỉ là sàn: **mở ảnh xem** và ghi "Ảnh đã XEM" / "Chưa kiểm" vào `PROJECT.md`.

Chi tiết kỹ thuật: [`rig-rich-noir-guide.md`](rig-rich-noir-guide.md), [`look-fx-guide.md`](look-fx-guide.md).
