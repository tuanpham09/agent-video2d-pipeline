# Phát hiện & tạo đạo cụ / bối cảnh mới từ lời kể

Mục đích: khi kịch bản nhắc tới một đồ vật hoặc nơi chốn mà library/bible chưa có (nhẫn, hợp đồng, phong bì, bệnh viện, công ty…), agent **tự phát hiện, tự tạo đúng chuẩn, tự xem ảnh, rồi mới dựng shot** — không để người nghe nghe thấy "cái gương" mà màn hình không có gương. Luật liên quan: R2.1–R2.7, R4.1, R10.3–R10.4, R13.1/R13.4.

## 1. Khi nào chạy
- Sau khi chốt `script.json` (trước shotlist) và **mỗi khi sửa lời kể**.
- Trước cổng demo và cổng full.
- Khi người dùng đưa truyện mới (chế độ A/B/C), ngay sau bước bible.

```bash
python .agents/skills/video-pipeline/scripts/asset_scan.py --project projects/<slug>            # in + ghi script/asset_scan.md
python .agents/skills/video-pipeline/scripts/asset_scan.py --project projects/<slug> --strict   # exit 1 nếu còn MISSING/OUTFIT chưa khai
```

## 2. Đọc báo cáo
| Trạng thái | Nghĩa | Việc phải làm |
|---|---|---|
| `COVERED` | library có, bible đã khai | không |
| `USE` | library có, bible chưa khai | `library.py use --project <slug> <id>` + khai `bible.props`/`locations` (id, `lib`, states) |
| `MISSING` | library chưa có (theo `data/asset_lexicon.json`) | **tạo mới** (mục 3) hoặc khai `pending` + lý do |
| `OUTFIT` | trang phục (váy cưới, áo dài, vest…) | thêm outfit vào `library/rigs/archetypes.json` (R2.8) → `build_rig.py` → duyệt pose sheet (R3.7) |
| `PENDING` | bible đã khai `pending` | tạo trước cổng demo/full (`check_rules --phase full` báo) |
| `CANDIDATE` | heuristic thấy danh từ lạ sau loại từ (cái/chiếc/tờ/lá…) | đọc dòng bằng chứng: vật nhìn thấy/được cầm → thêm vào lexicon + bible; thành ngữ → `bible.asset_scan_ignore` |

Mỗi mục có dòng **bằng chứng** (id dòng + đoạn trích): luôn đọc nó — "tiền" trong "tiền kiếp" hay "kéo" trong "kéo dài" không phải đồ vật. Công cụ chỉ gợi ý; quyết định là của agent.

**Không phát hiện được (agent tự đọc):** danh từ không đi kèm loại từ và không có trong lexicon/library; vật chỉ xuất hiện qua hành động ("cô giấu nó dưới gối"). Đọc kịch bản một lượt tìm **động từ + đồ vật** (cầm, đưa, ném, giấu, mở, đốt, xé, đổ) — mỗi vật như vậy phải nhìn thấy được trong shot.

## 3. Tạo đạo cụ mới (quy trình đã làm với `door`)
1. **Tra trước** (R2.1): `library.py list --kind prop --tag <tag>`; `library.py suggest --text "<câu>"`. Có vật gần đúng thì dùng, đổi `states`.
2. **Chọn mẫu để clone** (R10.3): cột `clone` trong lexicon (vd nhẫn→`smartphone`, hợp đồng→`bamboo_tray`). Mở file mẫu `library/props/<mẫu>.svg` và mục của nó trong `library/index.json`.
3. **Vẽ** `library/props/<id>.svg` đúng chuẩn R2.5–R2.6:
   - một SVG tự chứa, viewBox riêng; gốc toạ độ = **giữa-đáy**; không `<text>/<script>`/ảnh ngoài;
   - màu chỉ `var(--pal-<token>)` (token có trong `library/palettes/*.json`: `wood`, `wood_dark`, `wood_black`, `ink`, `brass`, `shadow`, `light_cold`…; cần màu mới → thêm token);
   - trạng thái bằng `data-state` trên nhóm `.prop-<id>`; mỗi state là một nhóm `.st-<tên>`, ẩn/hiện bằng CSS;
   - **không dùng combinator `>`** (HyperFrames), glow bằng `radialGradient`;
   - `id` nội bộ có tiền tố riêng (`<id>-…`).
   - Vật chuyển động (cửa mở, nắp mở): **vẽ nhiều state trung gian** (`closed → crack → half → open`) rồi đổi state theo beat cách nhau 0,25–0,3 s; generator chưa tween bộ phận.
4. **Đăng ký** trong `library/index.json`: `id, kind, file, size, anchor, states, default_state, tags, scene_s, palettes, keywords` (từ tiếng Việt để `asset_scan` nhận ra lần sau), `sfx`. Chỉ **thêm**, không đổi/xoá mục cũ (R2.3).
5. **Kiểm**: `library.py reindex` → `library.py check` (0 lỗi) → `library.py sheet`. Render từng state ra PNG và **mở xem** (script mẫu: ghép 4 state vào một HTML, chụp bằng Playwright). Lỗi hay gặp: token màu thiếu → đen; state chồng nhau; cánh cửa lệch bản lề.
6. **Dùng**: `library.py use --project <slug> <id>`; khai `bible.props` (`id, lib, states, locations`); đặt vào shot bằng `props: [{"id","state","at":"stand:R","dx":…}]`.
7. **Thử ghép** vào bối cảnh thật cạnh nhân vật (R10.4) bằng `preview_shot.py` → xem ảnh. Ghi lý do tạo mới ("không có sẵn cái nào dùng được") vào `PROJECT.md`.
8. Cập nhật `data/asset_lexicon.json`: bỏ mục khỏi lexicon thiếu (đã có `keywords` trong index thì `asset_scan` tự nhận). Thêm test nếu cần.

Chưa thể làm trọn ngay → khai `"pending": "<lý do>"` trong bible và **dùng vật gần nhất** trong shot tạm; `check_rules --phase full` sẽ không cho qua cổng full cho tới khi tạo xong.

## 4. Tạo bối cảnh mới
- Tra `library.py list --kind location`; 22 cảnh sinh bằng code nằm ở `scripts/bg_lib/`.
- Thiếu → thêm hàm vào `bg_lib/` (clone cảnh gần nhất: cột `clone` trong lexicon) → `build_bg.py` → `import_bg.py` → `library.py check` + `sheet` → **xem ảnh đủ 4 ánh sáng** `warm/dark/red_flash/dawn` và ba lớp `layer-far/mid/near` (R4.2). Không sửa tay `library/locations/<id>.svg`.
- Mỗi bối cảnh có `stand` (L/C/R), `slots`, `scene_s`, `crop_9x16`. Lớp `near` là vignette/dải bóng phủ toàn khung — đừng đặt chi tiết quan trọng vào đó (parallax phóng nó lên).
- Khai `bible.locations` (id, `lib`, `kind` interior/exterior, `connects`, `light_states`) rồi `check_script_logic.py --strict` (R13).

## 5. Trang phục & nhân vật mới
Theo `craft-playbook.md` và R2.8: `archetype + outfit` hoặc `extends`; `build_rig.py` (0 tổ hợp tràn khung); mở `assets/rig/sheets/<id>.png`; người dùng duyệt (R3.7). Cảm xúc mới đi vào `EMOTIONS` của `build_rig.py` rồi `library.py cast-verify` (xem ảnh nếu mẫu vàng đổi).

## 6. Danh sách kiểm sau khi tạo
- [ ] `asset_scan.py --strict` sạch
- [ ] `library.py check` 0 lỗi; sheet đã xem
- [ ] đạo cụ/bối cảnh có trong shot **đúng lúc lời kể nhắc** (R5.1); không chỉ khai trong bible
- [ ] `frame_audit.py` không báo F3/F4 cho đạo cụ đó; đã mở contact sheet xem
- [ ] `PROJECT.md` ghi lý do tạo + "Ảnh đã XEM"
