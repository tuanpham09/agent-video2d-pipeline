# Rig "rich" + style "noir" — nhiều biểu cảm/tư thế hơn, nhân vật đẹp hơn cho phim ma

Chỉ thêm, mặc định TẮT: rig không khai gì thì SVG/CSS/`.rig.json` giữ nguyên từng byte (đã so 22 file rig của dự án mẫu). Cài đặt trong `bible.characters[].rig` (hoặc `rig_params`):

```json
"rig": {"archetype": "adult_f", "outfit": "mourning", "rich": true}                 // giữ kiểu vẽ cũ, thêm trạng thái mới
"rig": {"archetype": "adult_f", "outfit": "mourning", "style": "noir"}              // kiểu vẽ mới (đã kèm rich)
"rig": {"archetype": "adult_f", "style": "noir", "iris": "iris_cold"}               // đổi màu mống mắt (token)
```
Nhân vật `shadow` (spirit_shadow) giữ kiểu riêng, không áp noir.

## Style noir (so với kiểu cũ)
Đầu to hơn 20 %, mắt to có mống + hai điểm sáng + mi cong, mày dời lên, bóng dưới cằm/má/trán, bóng cổ, nếp áo, vệt sáng tóc, mũi nhỏ. Mắt nhắm hiện nét mí. Token mới trong `library/palettes/base.json`: `iris iris_cold eye_shine blush sweat bag_shadow skin_shade teeth tongue hair_shine`.

## Gói rich
- **24 biểu cảm** (`EMOTIONS_RICH`): `terrified scream startled nervous tense creepy_smile eerie_smile malice possessed blank dazed hopeless exhausted sleepy weeping sobbing hysterical disgust teeth_bared pain guilty awe deadpan bashful`. Thêm biến mặt: giọt mồ hôi `--sweat`, quầng thâm `--bags`, má hồng `--blush`.
- **4 hình miệng**: `scream grin gritted wobble` (dùng qua biểu cảm hoặc `mouth`).
- **20 tư thế tay** (`POSES_RICH`): `reach-r point-r point-up-l point-up-r arms-wide hands-hips cross-arms hug-self hands-mouth clutch-chest-l clutch-chest-r hands-head hands-up shrug wave-a wave-b beckon-a beckon-b reach-down-l reach-down-r`. `wave-a/b` và `beckon-a/b` đổi qua lại bằng beat để thành chuyển động.
- **4 dáng thân**: `crouch` (co rúm), `slump` (ngồi rũ), `lean` (nghiêng trái), `lean-r` (nghiêng phải).

Dùng trong shotlist như mọi trạng thái: `"set": {"me": {"emotion": "terrified", "pose": "hands-up"}}`. `check_shots` E13 lấy danh sách hợp lệ từ `<id>.rig.json`, nên nhân vật chưa bật rich mà dùng trạng thái mới sẽ bị báo lỗi.

## Gợi ý diễn xuất
Sợ: `afraid` → `terrified` (+ `hands-up` / `hands-mouth`) → `scream` (+ `cover-head`). Ma/ám: `eerie_smile`, `creepy_smile`, `possessed`, `blank`. Đau buồn: `weeping` → `sobbing` (+ `hands-head`, `crouch`). Hồi hộp: `tense`, `nervous` (mồ hôi). Mệt/nhục: `exhausted`, `hopeless`, `guilty` (+ `gaze: down`).

## Giới hạn đã thấy khi xem ảnh
`crouch` dùng chung dáng váy trải của quỳ/ngồi, nghiêng về bên phải người xem (có thể đè lên người đứng cạnh); `point-up-*` tay nằm sau đầu nên đọc như "giơ tay"; `reach-down-*` chưa chạm sàn; `possessed` ánh mắt tối do lớp bóng phủ cả mắt; mới xem ở cỡ pose sheet + một shot (SH008 bản sao), chưa xem ở 9:16, chưa render MP4.

Kiểm: `scripts/tests/test_rig_rich.py`. Dựng pose sheet: `build_rig.py --bible … --out …` (sheet có thêm mục RICH khi rig bật rich/noir).
