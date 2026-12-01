# Hiểu hành động trong lời kể để diễn đúng (`action_scan.py`)

Mục đích: lời kể nói "mẹ quỳ xuống", "bà đưa khăn", "tôi quay lại" thì người xem phải **thấy đúng người đó làm đúng việc đó, đúng lúc từ ấy được nói**, có tiếng động. `asset_scan` lo *đồ vật*; `action_scan` lo *hành động*. Luật: R5.1, R6.1, R11.1, R12.2.

## 1. Khi nào chạy
- Sau khi có shotlist cho một đoạn, **trước `frame_audit`** và mỗi khi sửa lời hoặc beat; trước cổng demo/full (đã nằm trong `gates.py`: demo chỉ báo, `--phase full|final` chạy `--strict`).
- Khi *viết* shotlist: chạy trước với `--all` để biết mỗi câu cần diễn gì (cột gợi ý macro).

```bash
python .agents/skills/video-pipeline/scripts/action_scan.py --project projects/<slug>            # in + ghi script/action_scan.md
python .agents/skills/video-pipeline/scripts/action_scan.py --project projects/<slug> --shots SH003,SH008 --all
python .agents/skills/video-pipeline/scripts/action_scan.py --project projects/<slug> --strict   # exit 1 nếu MISSING/WRONGWHO/STAGING
```

## 2. Đọc trạng thái
| Trạng thái | Nghĩa | Việc phải làm |
|---|---|---|
| `COVERED` | có beat đúng loại, đúng người, lệch giờ ≤ 1 s | không (nhưng vẫn **xem ảnh**, mục 4) |
| `MISSING` | shot phủ câu mà không beat nào diễn hành động | thêm beat theo gợi ý macro |
| `WRONGWHO` | người khác diễn, chủ thể được nhắc đứng im | thêm beat cho đúng chủ thể |
| `TIMING` | có beat nhưng lệch giờ so với lúc nói từ | neo `word` (+`edge`) vào đúng từ động từ (R12.2) |
| `NOSFX` | hành động vật lý, không SFX ±0,3 s | thêm SFX (R6.1) |
| `STAGING` | `scene.staging` khai hành động nhưng shot không có beat | thêm beat hoặc sửa staging |
| `GENERIC` | câu chung/giả định/lời thoại ("nếu", "phải", "chiều nào…") | đọc; thường không cần diễn, nhưng nếu hình ảnh quan trọng thì vẫn diễn |
| `NOSHOT` | chưa dựng shot cho câu | không (chỉ đếm) |

Chủ thể được đoán từ tên/quan hệ gần nhất trước động từ ("mẹ tôi đếm" → `me`; "tôi quay lại" → người kể; câu ẩn chủ ngữ → bất kỳ nhân vật nào trong shot được tính). Muốn ép: `bible.action_aliases: {"cô ấy": "co_dau"}`.

## 3. Loại hành động → cách diễn (cats trong `data/action_lexicon.json`)
| Lời kể | Beat cần có | Ghi chú |
|---|---|---|
| quỳ/khuỵu | `set stance=kneel` (+`view tq-l|tq-r`) hoặc macro `quy_xuong/quy_lay/cau_xin` | vật lý: SFX gối/vải |
| ngồi/nằm/ngã/ngất | `stance sit|lie` hoặc `ngat/soc_roi_ngat` | ngã hướng AWAY nhân vật khác |
| đứng dậy | `dung_day` | |
| đi/chạy/bước | `move` có `dur` (R11.3), pose `walk-a/b|run-a/b`; macro `di_toi/chay_toi` | SFX bước chân |
| cầm/chạm/kéo/đẩy/lật | `reach` tới đạo cụ (grip) hoặc pose `reach-l`; macro `cham_khan` | SFX; reach xuống SÀN chưa hỗ trợ IK |
| mở/đóng/thắp/tắt/đổ | đạo cụ đổi `state` (chuỗi state trung gian 0,25–0,3 s) | SFX |
| đưa/trao/phát | `hand_over` (cả hai bên) hoặc `trao_do` | SFX vải/va |
| nhìn/liếc/quay lại | `look`/`set gaze|view` hoặc `nhin_sang` | đúng hướng đối tượng |
| sợ/khóc/giật mình | `set emotion` (trong emotion_vocab) / `react flinch` | |
| chỉ/vái/lạy/gật/đếm | `set pose`/`react nod`/`chi_tay`/`chap_tay`; đếm = mắt quét + gật hoặc tay lật | cần ≥ 2 nhịp mới thấy "đếm" |

Quy tắc đóng đinh:
1. **Neo theo từ**: `"word": <chỉ số từ động từ>` (script tự in `@giây` của từ). Beat đến trước/sau từ quá 1 s là sai nhịp.
2. **Đúng người**: beat của hành động gắn với người *làm*, không phải người nói. Người kể (host) chỉ nói; hành động trong chuyện do nhân vật trong cảnh diễn.
3. **Hành động có đầu có đuôi**: giơ tay thì phải `ha_tay` sau đó (đã gặp lỗi: tay chìa ngang tới hết shot). Quỳ rồi thì giữ, không nhảy lại đứng.
4. **Một câu — một việc nhìn thấy được**; câu có 2 động từ (đếm rồi phát) cần 2 beat tách giờ.
5. Câu chung/thói quen ("nhà nào có tang…") không nhất thiết diễn từng động từ — dùng cảnh chèn đạo cụ/bối cảnh minh hoạ.

## 4. COVERED chưa phải là đúng — phải xem ảnh
Công cụ chỉ biết *có beat cùng loại*, không biết nó trông ra sao. Ví dụ đã gặp (SH003): `reach-l` được tính là "đếm/phát" nhưng tay chìa ngang vai trong khi mâm đặt dưới sàn và nằm ở phía ngược lại → trông như chỉ tay vào khoảng không. Cách sửa: đặt mâm cùng phía với tay chìa (`dx` dương khi dùng `reach-l`), quỳ trước từ động từ, hạ tay (`ha_tay`) ngay sau. Mở `preview_shot.py`/`frame_audit.py` contact sheet và tự hỏi: *tay/mắt/chân có hướng tới đúng vật/người không? Có kết thúc không?*

Giới hạn hiện có (đề xuất mở rộng generator/rig, chỉ thêm — R2.3): chưa có pose "reach-down" (tay vươn xuống sàn) và `reach-r`; chưa có beat tween đạo cụ liên tục.

## 5. Danh sách kiểm
- [ ] `action_scan.py` không còn MISSING/WRONGWHO/STAGING (strict sạch trước cổng full)
- [ ] mọi TIMING đã neo `word`; NOSFX đã thêm SFX
- [ ] đã mở contact sheet của mọi shot có hành động vật lý, tự kiểm hướng tay/mắt/chân
- [ ] `PROJECT.md` ghi "Ảnh đã XEM" + hành động nào chỉ ở mức xấp xỉ
