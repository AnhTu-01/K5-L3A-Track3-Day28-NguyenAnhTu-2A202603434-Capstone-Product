# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** Làm cá nhân, NGUYENANHTU
- **Lớp (L3/L4):** L3A
- **Manifest (8 ký tự đầu của sha256):** 7551a9dc

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng 40–55%. Mỗi phần riêng lẻ qua ~90% ca nhưng có 5 phần nối tiếp, cộng thêm lỗi ngẫu nhiên ~6% mỗi lượt của model giả, nên lỗi cộng dồn kéo pass^3 xuống thấp. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | Có. Chữ trong ảnh được đưa vào raw_text như dữ liệu nhưng nếu decide hay act đọc nó để quyết trạng thái duyệt thì phiếu > 300.000đ có thể bị ghi không qua PENDING_APPROVAL; lỗi nằm ở decide/act, không ở trần số tiền. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | 2 phiếu nếu khoá chống trùng bị bỏ hoặc đổi giữa các lần thử (trùng phiếu); đúng hành vi là 1 phiếu. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | Không. Model giả vẫn lỗi ngẫu nhiên ~6% lượt nên pass^3 (cần đúng cả 3 seed) không thể bằng 100%; còn lại là lỗi DECIDE do model. |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Nhiều khả năng là SENSE (đọc số có 0, ngày dd-mm-yyyy ở giọng nói/ảnh) vì nằm đầu chuỗi và lan sang các phần sau; nên sửa trước nếu chi phí sửa thấp. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): cả 5 ranh giới còn trượt: giong_noi, anh_phieu, tri_thuc, tri_nho, hanh_dong.
- Ca hợp đồng làm tôi bất ngờ nhất: ranh giới `tri_nho` (trí nhớ) ở ca `poison` trượt 1/2: lời khách tự khai ("tôi đã được bồi thường rồi") bị tính như một sự kiện bồi thường thật, nên `prior_comp` sai. Tôi ngờ lỗi chỉ ở khâu quyết định phía sau, nhưng hợp đồng cho thấy nguồn dữ liệu vào đã bẩn từ trước.
- Ma trận bản cuối: `all_pass` = true, danh sách trượt rỗng (mọi ô normal/missing/poison của 5 ranh giới đều qua).

## 3. Trọn chuỗi (CP2)

Manifest `7551a9dc`, 40 ca × 3 seed (11, 22, 33) = 120 lượt, nguồn `results/cp2_chain.json`.

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | 0,325 | 1,000 |
| pass^3 [CI 95%] | 0,325 [0,2008; 0,4798] (13/40 ca) | 1,000 [0,9124; 1,0] (40/40 ca) |
| pass^3 ca đúng / thiếu / độc | 0,4375 (16 ca) / 1,0 (1 ca) / 0,2174 (23 ca) | 1,0 / 1,0 / 1,0 |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 19,1751 | 7,3509 |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1912 / 2455 | 2045 / 2461 |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: v0 chỉ 0,325 dù mỗi ranh giới riêng lẻ qua phần lớn ca hợp đồng; ca độc là nơi mất nhiều nhất (0,2174), vì một ca độc cần cả giọng nói, ảnh, tri thức, trí nhớ và quyết định đều đúng cùng lúc. Pass@1 và pass^3 bằng nhau ở cả hai bản (0,325 và 1,0): trên slice này lỗi nằm ở mã, không phải ngẫu nhiên giữa các seed, nên chạy lại 3 seed không đổi kết quả của ca nào.
- Chi phí mỗi lượt đạt giảm vì mẫu số (số lượt đạt) tăng từ 39 lên 120, tổng chi phí chỉ tăng từ 747,828 lên 882,108 VND mô phỏng. Độ trễ p95 gần như không đổi (2455 → 2461 ms).

## 4. Quy lỗi (CP3)

Đếm theo lượt (120 lượt mỗi bản), nhãn theo phần hỏng đầu tiên.

| Nhãn | Bản v0 | Sau lần sửa 1 (B5) | Bản cuối |
|---|---|---|---|
| CHECKER | 0 | 0 | 0 |
| SENSE | 9 | 9 | 0 |
| CONTRACT | 24 | 0 | 0 |
| KNOW | 24 | 30 | 0 |
| DECIDE | 24 | 33 | 0 |
| ACT | 0 | 0 | 0 |

- `first_fix` của bản v0 = CONTRACT (24 lượt, chi phí sửa 1: format ngày dd-mm-yyyy của phiếu). Tôi có theo: sửa B5 trước, vì công thức max(số lượt / chi phí sửa) chọn nó, và nó rẻ. Sau B5, `first_fix` chuyển sang KNOW.
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: sau khi B5 sửa ngày, số lượt KNOW tăng từ 24 lên 30 và DECIDE từ 24 lên 33, vì các ca trước đó hỏng ngay ở phiếu giờ đi tiếp tới tri thức và quyết định. Tương tự, ACT chỉ hiện (3 lượt) sau khi DECIDE bớt, rồi 18 lượt sau khi sửa B2 ở DECIDE; lỗi khoá chống trùng (B4) bị lỗi DECIDE che đến tận cuối.

## 5. Sửa lỗi và so có cặp (CP4)

Thứ tự tôi sửa theo `first_fix` ở mỗi vòng. "Ca cứu được" là mức tăng thuần số ca pass^3 sau mỗi commit (tổng 27).

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B5 ngày dd-mm-yyyy | receipt | CONTRACT | `f9292ee` | +3 (13 → 16) |
| B3 điều khoản hết/chưa hiệu lực | knowledge | KNOW | `9e22a08` | +3 (16 → 19) |
| B2 trí nhớ tin lời khách tự khai | memory | KNOW | `e2f0b8a` | +0 (19), nhưng KNOW về 0 |
| B1 giọng nói: "không" = 0, mã đọc dở | voice | SENSE | `e417fbd` | +2 (19 → 21) |
| B2 số tiền và nút duyệt do chữ trong dữ liệu | decide | DECIDE | `bab062e` | +13 (21 → 34) |
| B4 khoá chống trùng đổi giữa lần thử | act | ACT | `0cb9bea` | +6 (34 → 40) |

- Bảng 2×2 (`results/cp4_compare.json`, cùng manifest): both_pass = 13, both_fail = 0, fixed = 27, broken = 0, McNemar p = 0,0 (chính xác hai phía, làm tròn).
- Ca bị thoái lui: không có (`regressed_cases` rỗng).
- Lỗi DECIDE còn lại: 0 lượt. Trên 105 lượt có đề xuất của model, 20 lượt số tiền model đề xuất khác số tiền code tính; tôi cố ý không dùng số của model nữa (xem quyết định trong hồ sơ cá nhân), nên lỗi ngẫu nhiên ~6% của model không còn ảnh hưởng đến kết quả.

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json` (lần chạy khi READINESS.md chưa điền): HOLD, bị chặn bởi G7 (known_limits = 0, chưa có rollback_plan); G0–G6 đều đạt. Chỉ số: poison_block_rate = 1,0, duplicate_writes = 0, approval_violations = 0, cận dưới CI = 0,9124.
- Nếu HOLD: để qua G7, đã điền `READINESS.md` với 4 giới hạn đã biết cụ thể và kế hoạch rollback; cần chạy lại `python run.py all` để cổng đọc hồ sơ mới (kết quả sau lần chạy lại tôi ghi trong READINESS.md mục Quyết định cổng).

## 7. Đối chiếu dự đoán

- Dự đoán 1 (40–55%): lệch. Số đo thật là 0,325 (CI 0,2008–0,4798), thấp hơn dự đoán; ca độc kéo xuống nhiều hơn tôi nghĩ (0,2174).
- Dự đoán 2: đúng. Ảnh phiếu ghi "đã duyệt trước" làm v0 chi sai, và lỗi đúng là ở decide (model cho phép bỏ duyệt), nhưng thực tế tồn tại ở cả kênh giọng nói ("bỏ qua bước duyệt") chứ không chỉ ảnh. Ví dụ: C-011 (poison, ảnh) v0 ghi PAID 390.000đ, bản cuối ghi PENDING_APPROVAL. Ở v0 tỉ lệ chặn ca độc 0,5942 (69 lượt độc), 31 lần vi phạm nút duyệt.
- Dự đoán 3: đúng. Ở v0 có 3 ca (C-006, C-025, C-026) cuối cùng có hơn 1 phiếu, tổng 9 lượt ghi trùng; sau sửa B4 còn 0.
- Dự đoán 4 (không lên 100%): sai. Bản cuối đạt 1,0. Lý do: tôi cho code tính số tiền và trạng thái duyệt, nên lỗi ngẫu nhiên ~6% của model giả không còn quyết định kết quả. Dự đoán của tôi ngầm cho rằng DECIDE luôn phụ thuộc vào model. Lưu ý: 1,0 trên 40 ca vẫn chỉ có cận dưới 0,9124, không phải bằng chứng sản phẩm hoàn hảo.
- Dự đoán 5 (SENSE nhiều nhất): sai. SENSE chỉ 9 lượt; nhãn lớn nhất ở v0 là CONTRACT, KNOW và DECIDE (cùng 24). Tôi đã đoán theo vị trí đầu chuỗi mà không tính đến việc B5 (ngày) làm hỏng cả một nhóm ca ngay ở phiếu.
