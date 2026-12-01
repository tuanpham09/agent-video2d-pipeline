# Bàn giao vận hành: làm video 2D chuẩn production (đọc đầu mỗi session mới)

File này là bản "chạy được ngay" cho agent vừa vào session: thứ tự làm việc, cách dò lỗi bằng ảnh, các bẫy đã gặp, và chuẩn "hay – giữ chân người xem". Luật gốc vẫn là `RULES.md` (thắng mọi thứ ở đây); quy trình giai đoạn là `workflow-v2.md`; tay nghề vẽ là `craft-playbook.md`; kịch bản kịch tính là `script-drama-guide.md`; nền giả 3D là `2.5d-parallax-guide.md`; tìm/tạo đạo cụ-bối cảnh là `asset-discovery-guide.md`.

## 0. Mục tiêu và tiêu chuẩn "đạt"
Video xem hay, giữ chân, **hình khớp tiếng**: mỗi câu kể có thứ để nhìn; nhân vật di chuyển/diễn thật (không đứng im); đồ vật được nhắc phải hiện đúng lúc; bối cảnh đẹp, nhất quán; không lộ mép/lỗi kỹ thuật. Không tuyên bố xong khi chưa **mở ảnh xem** (R10.2) và gate máy sạch (R8.2).

## 1. Mở đầu session (5 phút, không bỏ)
1. Đọc `CLAUDE.md`, `RULES.md` (ghi nhớ số phiên bản luật), `AGENTS.md`, `projects/<slug>/PROJECT.md` (nhật ký gate, Ngoại lệ, "Chưa kiểm" của lần trước).
2. `git status` + `git log --oneline -8`: biết việc đang dở. Việc dở ghi ở `PROJECT.md` mục cuối.
3. Chạy hiện trạng, đọc kết quả, đừng giả định xanh:
   ```bash
   S=.agents/skills/video-pipeline/scripts; P=projects/<slug>
   python $S/library.py check
   python $S/check_rules.py --project $P
   python $S/check_script_logic.py --project $P --strict
   python $S/asset_scan.py --project $P            # đồ vật/bối cảnh mới trong lời kể
   python $S/action_scan.py --project $P           # hành động lời kể → beat đúng người/loại/giờ (action-acting-guide.md)
   python $S/check_shots.py --project $P
   ```
4. Tạo task list (một task mỗi bước dưới); bước cuối luôn là "rà soát khung hình + sửa".

## 2. Vòng làm việc chuẩn cho một video
```
kịch bản (R13, drama) → asset_scan → tạo/khai asset thiếu → bible → rig + pose sheet duyệt
  → TTS (manifest) → shotlist → action_scan (sửa MISSING/WRONGWHO/TIMING) → build_video → frame_audit → MỞ ẢNH XEM → sửa → lặp → check_* → demo 30–40s → người dùng duyệt → full
```
- **Kịch bản:** mỗi cảnh có `setting/cast/staging` (R13) và khối `drama` (hook ≤14 từ, gài–gỡ, tension, causes); `check_script_logic.py --strict` + `check_script_drama.py` sạch; cho agent khác review mù (`script_review.py`).
- **Asset:** chạy `asset_scan.py`; xử lý MISSING/OUTFIT/USE theo `asset-discovery-guide.md` **trước khi** viết shotlist.
- **Shotlist:** mỗi shot có `location, size, camera, focus, characters[], props[], beats[], sfx[]`. Mỗi câu thoại ≥ 1 beat nhìn thấy được (R5.1); shot ≥ 2 nhân vật thì **mỗi người** có hành vi (R11.1); không khung tĩnh > 6 s (R5.2).
- **Dựng thử từng shot:** `preview_shot.py --project $P --shot SH0xx [--shotlist biến_thể.json] --at t1,t2,…` → mở `…/preview/<shot>_contact.jpg`. Biến thể shotlist để thử **không** sửa file thật; chỉ khi ưng mới chép vào `shotlist.json`.
- **Bối cảnh & tương tác (BẮT BUỘC):** `check_scenery.py` + `scenery-and-interaction-guide.md` — không lặp bối cảnh, trong/ngoài & ngày/đêm đúng, nhân vật quay vào nhau/đi lại/chạm đồ; gate xanh chỉ là sàn, phải mở ảnh.
- **Hành động:** chạy `action_scan.py` sau khi có shotlist; mỗi động từ trong lời kể (quỳ, đưa, đi, nhìn, sợ…) phải có beat đúng người, neo `word`, có SFX nếu vật lý (`action-acting-guide.md`). COVERED ≠ đúng — xem ảnh.
- **Rà soát cả video:** `frame_audit.py --project $P` (xem mục 4) rồi `check_shots/check_sync/check_motion`, `hyperframes lint/check`.
- **Render nháp một đoạn:** `build_video.py --project $P --shotlist f.json --shots SH0xx --out /đường/dẫn/video` rồi `render.py --project $P --video-dir /đường/dẫn/video --shots SH0xx` (mp4 ra `output/draft-…mp4`). Mở/gửi người dùng xem; nói rõ chưa xem dạng video nếu chưa xem.
- **Sau mỗi gate:** cập nhật `PROJECT.md` (ngày, lệnh, kết quả, "Ảnh đã XEM: <đường dẫn> — thấy gì, lỗi đã sửa", "Chưa kiểm") rồi commit.

## 3. Cách ghi shot cho nhân vật chuyển động đồng bộ
Ví dụ đã chạy (cảnh đi ra mở cửa): nhân vật đi từ L tới R, chạm tay nắm, cửa hé→nửa→mở.
```json
{"id":"SH_X","line_ids":["S01_L07"],"span":[0,4.2],"kind":"action","size":"wide","camera":"dolly_in","parallax":"on","focus":"prop:door",
 "location":"loc_gian_tho","light":"warm",
 "characters":[{"id":"host","at":"L","stance":"stand","emotion":"focused","gaze":"right","pose":"idle"}],
 "props":[{"id":"door","state":"closed","at":"stand:R","dx":90,"grip":{"a":[0.76,0.56]}}],
 "beats":[
  {"line_id":"S01_L07","t":0.3,"move":{"char":"host","to":"R","dur":1.6},"physical":true,"do":"đi bộ ra phía cửa"},
  {"line_id":"S01_L07","t":2.0,"reach":{"char":"host","to":{"prop":"door"},"dur":0.5,"hold":2.0},"physical":true,"do":"đưa tay chạm tay nắm"},
  {"line_id":"S01_L07","t":2.5,"set":{"host":{"emotion":"afraid"},"prop:door":"crack"},"do":"cửa hé"},
  {"line_id":"S01_L07","t":2.8,"set":{"prop:door":"half"}},{"line_id":"S01_L07","t":3.1,"set":{"prop:door":"open"}}],
 "sfx":[{"cue":"foley.step","src":"sfx/ambience/foley/foley-wood-touch.wav","t":0.5}]}
```
Quy tắc đã kiểm bằng ảnh:
- **Chuyển vị trí chỉ bằng `move`** (R11.3), `to` là `L|C|R` của bối cảnh (`house_altar_room`: L=960, C=1180, R=1460 trên trục 1920; y=930). Đi 1,2–2 s; thêm SFX bước chân (`foley-wood-touch`) mỗi ~0,4 s (chưa có sample bước chân thật — nói rõ là tạm).
- **`reach` tới đạo cụ:** dùng `grip` của đạo cụ trong shot (`a=[u,v]` toạ độ chuẩn hoá trong svg đạo cụ) để tay chạm đúng chỗ (tay nắm, mặt bàn). Tay ra ngoài tầm → `build_video` ném `trượt đích N px` (không im lặng); sửa bằng đưa đạo cụ/nhân vật lại gần hoặc đổi grip. **Quá gần cũng trượt** (khớp tay không gập được): thử vài `dx` 20–150 px.
- **Không thể vươn xuống sàn** (đạo cụ đặt sàn như `mam_tre`): `reach` trượt ~100 px. Thay bằng: nhân vật `stance: kneel`, `view: tq-l|tq-r`, `gaze: down` cạnh đạo cụ (SH003 đã sửa theo cách này), hoặc đặt đạo cụ lên mặt bàn/slot.
- **Đạo cụ có chuyển động** (cửa, nắp): chuỗi state trung gian, cách nhau 0,25–0,3 s, kèm SFX (kẽo kẹt/`foley-wood-slide`, chạm `foley-wood-touch`).
- Mỗi shot **bắt buộc** ≥ 1 `line_ids` thật; shot không lời mượn một dòng kề bên + `span` (generator chưa hỗ trợ shot không dòng).
- Cỡ cảnh: `wide` zoom 1.0 **không** truck/pan được (viewBox kẹp ở mép) → dùng `dolly_in/out` hoặc `medium`; phải thấy cả hai đầu đường đi (nhân vật + cửa) trong khung — `frame_audit` F3 bắt khi cắt mất.
- Cả hai nhân vật phải ở trong khung khi tương tác; đừng để camera `focus` vào một người trong lúc người kia hành động.

## 4. Rà soát khung hình (bắt buộc trước khi báo xong)
```bash
python $S/frame_audit.py --project $P                 # dựng + chụp mốc beat + đo + ghép ảnh (≈20 s cho 13 shot)
python $S/frame_audit.py --project $P --shots SH003,SH008 --max-frames 6
python $S/frame_audit.py --project $P --static        # chỉ kiểm số, không chụp
python $S/frame_audit.py --project $P --shotlist thu.json --out /tmp/audit   # thử biến thể
```
Kết quả: `video_audit/frame_audit.md` + `sheets/<shot>_contact.jpg`. **Mở từng contact sheet** (Read ảnh) và đi theo checklist:
1. Đủ nhân vật của shot; chân chạm sàn; mặt có mắt/miệng/biểu cảm đúng lời.
2. Đạo cụ lời kể nhắc **có hiện** và đúng trạng thái; vật được cầm nằm trong tay.
3. Bối cảnh đúng địa điểm kịch bản; không mép/khối lạ khi camera chạy; ánh sáng hợp cảm xúc.
4. Nhân vật **thật sự đổi chỗ** giữa các mốc khi có `move`; tay chạm đúng vật khi `reach`.
5. Hai shot liền không trùng khung; đủ đổi cỡ cảnh/góc.
Mã kiểm tự động: F1 tween nhắm phần tử vô tác dụng (`attr x/y` trên `<g>`) · F2 `move` không sinh tween · F3 nhân vật/đạo cụ ngoài khung · F4 lời nhắc vật chưa dựng/chưa có asset · F5 khung tối/phẳng/trùng · F6 nhịp (shot dài, 3 shot liền cùng cỡ, một cỡ > 50%). **Lỗi (exit 1) phải sửa; cảnh báo phải đọc và quyết** (khung tối cố ý được ghi lại là cố ý).
Sửa → chạy lại → xem lại ảnh (ít nhất một vòng, R10.2). Lỗi sửa thuộc **generator/library** thì sửa tại nguồn + thêm test (R10.6, R2.3), không vá riêng một video.

## 5. Bẫy đã gặp (đừng lặp lại)
| Triệu chứng | Nguyên nhân | Cách đúng |
|---|---|---|
| Nhân vật `move` mà đứng yên; gật/giật mình không chạy | tween `attr x/y` nhắm `<g>` (không có x/y) | svg lồng của nhân vật có id `<shot>-<char>-pos`; mọi tween vị trí nhắm id đó (đã sửa trong `build_video.py`; F1/F2 bắt tái phát) |
| Lộ khối sáng/mép khi camera trượt | lớp `near` là vignette toàn khung | phóng lớp near/far đủ phủ khung (đã sửa; `test_parallax.py`) |
| `reach` báo `trượt đích` | quá tầm / quá gần / vật dưới sàn | mục 3 |
| `check_*` xanh nhưng hình sai | gate không nhìn ảnh | `frame_audit` + mở ảnh |
| Shot `macro` thấy thân người cụt đầu, không thấy hành động | khung cận cắt nhân vật | F3 cảnh báo; đổi `size: medium`, `focus` nhân vật |
| Màu đen/mặt đen sau sửa rig | token màu thiếu / shade quá nặng | render sheet, xem ảnh, `library.py cast-verify` |
| Beat không đúng thời điểm | số giây đoán | neo theo từ (`word`) khi có `words` trong manifest (R12.2) |
| `build_video` lỗi vì không có audio | chưa TTS | video nháp dựng không giọng, vẫn dùng được để kiểm hình; TTS chạy trên máy có model |
| Mất ngữ cảnh giữa session | không ghi PROJECT.md | ghi sau **mỗi** gate, kèm "Chưa kiểm" |

## 6. Chuẩn "hay & giữ chân" (nhìn thấy được, kiểm được)
- **3 giây đầu** là câu hook gây câu hỏi (≤ 14 từ, không chào hỏi); hình đầu tiên đã có chuyển động.
- **Nhịp:** trung bình 3–5 s/shot (R5.2); đổi cỡ cảnh luân phiên toàn → trung → cận → macro; cận cảnh dành cho đỉnh cảm xúc; shot phản ứng người nghe sau câu nặng; mỗi ≥ 20 dòng phải có biến cố (DR7).
- **Gài–gỡ:** vật/luật/lời hứa nêu sớm (≤ 6 dòng đầu) và trả đúng lúc cao trào (`script-drama-guide.md`). Cảnh trả thù/vạch mặt phải có đạo cụ chứng cứ **nhìn thấy** (hợp đồng, ghi âm, ảnh…).
- **Tiếng:** hoà âm 4 tầng (R6.2); SFX khớp hình ±0,15 s; stinger đúng khoảnh khắc cao trào; im lặng trước cú sốc.
- **Hình:** ánh sáng đổi theo cảm xúc (`warm → dark → red_flash`); camera chạy có mục đích (dolly_in dồn cảm xúc, pull_out cô lập); nền nhiều lớp (`parallax`) cho cảnh quan trọng, không lạm dụng.
- **Cảm xúc nhân vật:** dùng từ vựng drama mới (`contempt, smug, crying, humiliated, resolute, pleading, furious`) đúng đỉnh kịch tính; đổi biểu cảm theo từng nhịp lời, không giữ một mặt suốt shot.
- **Hạn chế còn lại cần nói thật:** chưa có sample bước chân/cửa thật; chưa tween bộ phận đạo cụ; chưa vươn xuống sàn; chưa shot không lời; không có 3D thật (2.5D chỉ ngang/zoom).

## 7. Mẫu báo cáo cuối (R10.7, R8.3)
```
Kết quả: <một-hai câu>.
Lệnh: check_rules 0 lỗi · check_shots 0 lỗi · check_sync OK · hyperframes check ok:true · frame_audit 0 lỗi (N cảnh báo đã xử lý/giải thích)
Ảnh đã XEM: video_audit/sheets/SH003_contact.jpg — thấy mẹ quỳ cạnh mâm khăn nhìn xuống; lỗi đã sửa: tay nhấc khăn không hiện → đổi sang quỳ nhìn đếm.
Chưa kiểm: <chuyển động dạng video, TTS thật, … >
```

## 8. Mở rộng công cụ khi thiếu tính năng (R10.6)
Thiếu hành vi (vd vươn xuống sàn, tween bộ phận, shot không lời) → mở rộng `build_video.py`/`behaviors.json`, thêm test trong `scripts/tests/`, ghi vào `PROJECT.md` và PR; **không** sửa HTML sinh ra hay viết generator riêng. Nâng luật phải do người dùng duyệt (R0.3): viết đề xuất `references/RULES-R*-proposal.md`.
