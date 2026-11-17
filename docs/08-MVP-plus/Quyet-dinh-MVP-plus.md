# Nhật ký quyết định MVP+

> **Trạng thái:** các quyết định phạm vi do Nguyễn Ngọc Phúc chốt ngày 17/11/2026, cho phép bắt đầu **P1**. Chúng chưa thay thế hợp đồng CSV 0.1, migration `0001` hay API `/api/v1/datasets`. Mục "Mặc định tạm" là phương án được áp dụng khi viết P1–P2 và vẫn cần nhóm xác nhận trước khi khóa schema ở P2. Mã MP và DR xem ở [Gap analysis](Gap-analysis.md#quyết-định-cần-nhóm-phê-duyệt) và [Resolution Tracking](Resolution-tracking.md).

## Đã chốt

| ID | Quyết định | Hệ quả cho thiết kế | Finding liên quan |
|---|---|---|---|
| QM-01 | Làm theo lộ trình P1–P7. Hạn dự thi chưa gấp nên không cắt thành lát mỏng. | Mỗi phase vẫn có cổng kiểm chứng; luồng CSV 0.1 giữ regression. | DR-11 |
| QM-02 | P1 dùng **fixture giả lập** thay cho file POS thật. | Hạt dữ liệu, ID và tên cột trong fixture là **giả định của nhóm**. Thuyết minh và demo phải ghi rõ "dữ liệu mô phỏng". Khi có file thật, chạy lại P1 trên file đó trước khi tuyên bố hỗ trợ POS cụ thể. | DR-12 (vẫn Unresolved với dữ liệu thật) |
| QM-03 (MP-01) | Chạy **local, một cửa hàng**, giữ `STORE_ID`; không nhận dữ liệu cửa hàng thật trên mạng công khai. | Không làm đăng nhập trước P3. Mọi bảng mới vẫn có `store_id` và FK ghép để thêm auth sau (Phase 13). | DR-04 |
| QM-04 (MP-02) | Hỗ trợ hai hạt sales: **tổng theo ngày** (`sales_daily`) và **dòng giao dịch có ID** (`sales_transaction`). | Giao dịch được gộp thành tổng ngày theo ngày kinh doanh của cửa hàng. Tổng ngày và giao dịch cùng phủ `(store, product, business_date, unit)` là `overlap_conflict`, không cộng. Cần quy tắc huỷ/hoàn trả (mục dưới). | DR-01, DR-03 |
| QM-05 (MP-03) | Dữ liệu chồng lấn bị **chặn**; người dùng chọn "giữ bản đang có" hoặc "thay bằng bản mới". | Thay thế tạo version mới của fact, bản cũ giữ để truy vết; snapshot đã công bố không đổi. Không bao giờ tự cộng hoặc tự ghi đè. | DR-01, DR-09 |
| QM-06 (MP-02/09) | Snapshot ML mới chỉ tạo khi **người dùng bấm**. | Cutoff là ngày cuối mà mọi SKU thuộc phạm vi đều có tổng ngày active; ngày mới chỉ có một phần SKU không đẩy cutoff lên và được báo `incomplete_cutoff`. Nút bị khóa kèm lý do `unresolved_conflict` khi còn chồng lấn chưa quyết trong phạm vi. Target date = cutoff + 1 ngày. Active run cũ phục vụ tới khi run mới thành công. | DR-02 |
| QM-07 (MP-06) | **Hoãn "lượng phải đặt"** sang [Phase 12](../06-Lo-trinh/Giai-doan-mo-rong.md#phase-12-quyết-định-nhiều-kỳ). | `purchase_quantity` luôn `unavailable`. Tồn kho và phiếu nhập chỉ dùng để hiển thị và cảnh báo rủi ro. | DR-07 |
| QM-08 (MP-07) | Dùng **LLM ngay từ P4** để gợi ý loại dữ liệu và mapping cột, nhà cung cấp **OpenAI API**. | Chỉ gửi tên sheet, tên cột, kiểu ô và tối đa vài giá trị mẫu đã ẩn; không gửi cả file. Output kiểm theo schema, chỉ là ứng viên; người dùng luôn xác nhận. Tắt được bằng cấu hình; lỗi, timeout hoặc thiếu key thì dùng rule. Key nằm trong `.env`, không vào repo hay log. Rule-based vẫn là đường mặc định và được đo trước để so sánh. | DR-12 |
| QM-09 (DR-07) | Sửa nhãn MVP hiện tại ngay, tách khỏi MVP+: tiêu đề, bản in và tên file "Mức hàng nên có"; CSV xuất thêm `quantity_kind=target_stock_level` và ghi chú chưa trừ tồn, chưa làm tròn. | Giữ nguyên trường `recommended_qty` của API 0.1. Làm trên nhánh riêng từ `main`. | DR-07 |

## Mặc định tạm, cần nhóm xác nhận trước khi khóa P2

| ID | Mặc định | Lý do | Ảnh hưởng nếu đổi |
|---|---|---|---|
| QT-01 | Giao dịch `Đã hủy` không tính. Dòng `Trả hàng` được lưu như event nhưng **không trừ** vào tổng ngày, và tạo cảnh báo `return_lines_excluded`. | Mục tiêu là nhu cầu; hàng trả không phải nhu cầu âm của ngày trả. | Nếu trừ, phải nối dòng trả với hóa đơn gốc và đổi ground truth fixture F03. |
| QT-02 | Thời điểm giao dịch không có múi giờ được hiểu theo `store.timezone` (`Asia/Ho_Chi_Minh`); ngày kinh doanh là ngày địa phương. | Khớp `store` hiện có. | Cửa hàng mở qua nửa đêm cần giờ chốt ngày riêng. |
| QT-03 (MP-04) | Không gộp sản phẩm theo tên; alias chỉ tạo khi người dùng duyệt; không tự đổi đơn vị. Actor là người dùng local duy nhất. | Theo ERD MVP. | Có nhiều người dùng thì cần quyền duyệt (Phase 13). |
| QT-04 (MP-05) | Mỗi sheet nhập trọn hoặc không nhập; lô có thể `partial_success`. Không nhập một phần trong sheet. | Đơn giản và kiểm chứng được. | All-or-nothing toàn lô cần giao dịch dài hơn. |
| QT-05 (MP-08) | Lưu file nguồn bất biến trong Docker volume local, metadata và lineage trong PostgreSQL; không xóa tự động trong demo. | Demo local, không có dữ liệu thật. | Triển khai thật cần retention, backup, mã hóa. |
| QT-06 (MP-09) | Ngưỡng XLSX chưa có số; đo trên fixture và máy demo ở P2/P3. Trước khi đo, giữ trần của CSV 0.1 (20 MiB, 100.000 dòng mỗi sheet). | Chưa có số đo. | Ngưỡng thấp hơn có thể chặn file thật lớn. |
| QT-07 | Ngày dạng chuỗi chỉ được parse khi người dùng xác nhận định dạng (`dd/mm/yyyy` mặc định đề xuất cho tiếng Việt); ngày serial Excel đọc theo date system của workbook. | Tránh đoán `01/02`. | — |

## Tiêu chí demo P1

P1 đạt khi có:

1. Bộ fixture giả lập theo [đặc tả fixture P1](Fixture-P1.md), sinh lại được bằng script và có ground truth máy đọc được.
2. Mỗi tình huống trong [ma trận 15 ca](Yeu-cau-chuc-nang.md#ma-trận-nghiệm-thu-bắt-buộc) được ít nhất một fixture phủ, hoặc ghi rõ ca nào chỉ cần thao tác trên fixture có sẵn (ví dụ tải lại cùng file).
3. Nhóm đọc ground truth và đồng ý với kết quả kỳ vọng, đặc biệt phần tổng ngày từ giao dịch (QT-01) và ca chồng lấn (QM-05).
4. Ghi được những gì fixture **không** chứng minh: tên cột, grain và ID của POS thật.

Sau P1, P2 chốt schema vật lý, API và state machine dựa trên quyết định ở trên.
