# Doc map — file nào là nguồn sự thật

Đọc file này khi không chắc một thông tin nằm ở đâu, hoặc khi hai tài liệu nói khác nhau.

## Thứ tự đọc

| Bước | File | Trả lời câu hỏi |
| --- | --- | --- |
| 1 | `RULES.md` (gốc repo) | Được làm gì, cấm gì. Có ID để dẫn chiếu. |
| 2 | `.agents/skills/video-pipeline/references/workflow-v2.md` | Làm theo thứ tự nào, checklist gì, cổng nào, pass khi nào. |
| 3 | `.agents/skills/video-pipeline/SKILL.md` | Lệnh nào, giai đoạn nào, chế độ nào. |
| 3b | `.agents/skills/video-pipeline/references/shotlist-guide.md` | Viết shot/beat thế nào, nhân vật cử động bằng thao tác nào, thế nào là đạt chuẩn diễn xuất, lỗi hay gặp. |
| 3c | `.agents/skills/video-pipeline/references/props-and-interaction-guide.md` | Dùng đạo cụ trong shot: danh mục 10 đạo cụ (state/slot), đổi state, tương tác người↔đạo cụ, SFX có/thiếu, ví dụ đã chạy, giới hạn |
| 3d | `.agents/skills/video-pipeline/references/sfx-effects-camera-guide.md` | SFX theo chất liệu/lực, hiệu ứng có/chưa có, cỡ cảnh + chuyển động camera, lỗi góc quay đã gặp (che khuất, ots, focus), chưa nghe/chưa kiểm |
| 3e | `.agents/skills/video-pipeline/references/script-continuity-guide.md` | Viết kịch bản có bối cảnh/hành trình/logic: `setting`, `cast`, `staging`, `connects`, quy trình, mã SL1–SL11, ví dụ than-trung, chưa kiểm |
| 3f | `.agents/skills/video-pipeline/references/script-drama-guide.md` | Kịch bản kịch tính, giữ chân, gài mở–đóng (loops/rules/ledger/rebirth/motives/beat/tension), 5 khung thể loại (cầu cơ, thù + thầy, bùa yêu, trùng sinh trả thù, nhà chồng bóc lột), thiếu gì để làm 2D, mã DR1–DR12, nguồn và phần chưa kiểm |
| 3g | `.agents/skills/video-pipeline/references/script-review-protocol.md` | Review kịch bản độc lập bằng agent khác: gói mù, 3 lens, merge, giới hạn |
| 3h | `.agents/skills/video-pipeline/references/2.5d-parallax-guide.md` | Nền nhiều lớp + nhân vật 2D (giả 3D rẻ): camera `dolly_*`/`truck_*`, `parallax`, toán lớp, giới hạn, cách kiểm |
| 3i | `.agents/skills/video-pipeline/references/asset-discovery-guide.md` | Phát hiện & tạo đạo cụ/bối cảnh/trang phục mới từ lời kể (`asset_scan.py`, `data/asset_lexicon.json`), quy trình đúng chuẩn library |
| 3j | `.agents/skills/video-pipeline/references/production-handoff-guide.md` | **Đọc đầu session mới**: thứ tự làm việc, cách ghi shot nhân vật di chuyển, rà soát khung hình (`frame_audit.py`), bẫy đã gặp, chuẩn hay/giữ chân, mẫu báo cáo |
| 3k | `.agents/skills/video-pipeline/references/action-acting-guide.md` | Hiểu hành động trong lời kể để diễn đúng người/loại/giờ (`action_scan.py`, `data/action_lexicon.json`); COVERED ≠ đúng → phải xem ảnh |
| 3l | `.agents/skills/video-pipeline/references/scenery-and-interaction-guide.md` | **Bắt buộc**: bối cảnh không lặp, trong/ngoài & ngày/đêm đúng, tương tác nhân vật phong phú (`check_scenery.py` SC1–SC12); đề xuất luật `RULES-R15-proposal.md` |
| 3m | `.agents/skills/video-pipeline/references/look-fx-guide.md` | Tuỳ chọn: `look: cinematic` (shade/rim, ánh sáng, bụi, vignette, grain) — mặc định tắt; `look_fx.py` |
| 3n | `.agents/skills/video-pipeline/references/rig-rich-noir-guide.md` | Tuỳ chọn: rig `rich` (24 biểu cảm, 4 miệng, 20 tư thế, 4 dáng thân) + `style: noir` (đầu to, mắt to có ánh, bóng) cho phim ma |
| 3o | `.agents/skills/video-pipeline/references/huong-dan-su-dung-look-va-rig-moi.md` | **Hướng dẫn từng bước**: bật rig noir/rich, dùng biểu cảm/tư thế mới trong shotlist, thử look cinematic, bảng tra theo tình huống |
| 4 | `.agents/skills/video-pipeline/references/2d-animation-doctrine.md` | Kỹ thuật diễn xuất, rig, SFX, checklist HyperFrames. |
| 5 | `library/README.md` | Chuẩn asset dùng chung, cách `use`/`promote`. |
| 6 | `HANDOFF.md` | Việc đang dở, trạng thái thực tế của phiên trước. |

## Nguồn sự thật theo loại dữ liệu

| Dữ liệu | Nguồn duy nhất | Cấm |
| --- | --- | --- |
| Thời lượng, `data-start`, `data-duration` | `projects/<slug>/audio/manifest.json` | sửa tay số trong manifest (R1.2) |
| Lời thoại, giọng, cảm xúc | `script/script.json` + `audio/voice_map.json` | sửa file wav (R1.3) |
| Nhân vật, bối cảnh, đạo cụ, `emotion_vocab` | `script/bible.json` | khai trùng lặp trong shotlist/HTML (R1.4) |
| Shot, beat, SFX cue | `script/shotlist.json` | viết tay HTML cho từng shot (R1.6) |
| Tên cue SFX → file, gain, độ dài cắt | `sfx/cues.json` | hard-code đường dẫn rải rác trong shotlist v2 |
| Kế hoạch chuyển động đã tính (thao tác tường minh từ beat: move/reach/hand_over/set/look/react) | `projects/<slug>/video_demo/motion_plan.json` (version 2; `build_video.py` xuất cạnh `index.html`, `check_motion.py` đọc) | sửa tay file plan (R1.3) |
| Asset dùng chung (rig/prop/bg/palette) | `library/index.json` + `library/*` | sửa bản copy trong project (R2.3) |
| Phiên bản asset đã khoá của project | `projects/<slug>/assets/LIBRARY.lock.json` | nâng cấp ngầm (R2.10) |
| Trạng thái project, ngoại lệ luật | `projects/<slug>/PROJECT.md` | ghi trạng thái chỉ trong chat (R8.1) |
| Nguồn & quyền nội dung | `source/qa.md`, `source/permission.md` | giữ cốt truyện nguồn khi chưa có phép (R7.1–R7.2) |

## Khi hai tài liệu mâu thuẫn

1. `RULES.md` thắng tất cả.
2. `workflow-v2.md` thắng `SKILL.md` và doctrine về **thứ tự, cổng, tiêu chí pass**.
3. Doctrine thắng `SKILL.md` về **kỹ thuật hình** (nhưng không được trái `RULES.md`).
4. `PROJECT.md` chỉ ghi trạng thái và ngoại lệ; không được nới luật (R0.5).
5. Nếu mâu thuẫn không giải được bằng 4 điều trên: **dừng, báo, hỏi** (R0.4). Không tự chọn bên có lợi.

## Sửa gì thì sửa ở đâu

| Muốn đổi | Sửa tại | Không sửa |
| --- | --- | --- |
| Luật | `RULES.md` — **chỉ người dùng** (R0.3) | agent, skill, project |
| Thứ tự / cổng / checklist | `workflow-v2.md` | `SKILL.md` (chỉ cập nhật bảng lệnh) |
| Lệnh, tham số CLI | `SKILL.md` + script tương ứng | tài liệu marketplace |
| Cách diễn xuất, rig, SFX | `2d-animation-doctrine.md` + `build_video.py` | HTML sinh tự động |
| Cỡ cảnh, camera, gesture, walk cycle | `build_video.py` (`SIZE_FRAMING`, `CAMERA_MOTION`, `WALK_CYCLE`) + `build_rig.py` | khai lại số trong shotlist/HTML |
| Chuẩn asset | `library/README.md` + `library.py` | `library/**/*.svg` (trừ khi sửa nguồn `bg_lib/`) |
| Trạng thái một video | `projects/<slug>/PROJECT.md` | `HANDOFF.md` (chỉ ghi việc chung) |

## Chống trôi tài liệu

`test/test_docs_consistency.py` chặn ba loại lỗi đã từng xảy ra:

1. `SKILL.md` không trỏ về `RULES.md` / `workflow-v2.md` / demo gate.
2. Doctrine chứa lại mẫu animation cũ đã bị thay.
3. Tài liệu dẫn một skill không tồn tại trong `.agents/skills/` (trừ allowlist skill cài ở cấp máy).

Chạy `python -m pytest test/test_docs_consistency.py -q` sau mỗi lần sửa tài liệu.
