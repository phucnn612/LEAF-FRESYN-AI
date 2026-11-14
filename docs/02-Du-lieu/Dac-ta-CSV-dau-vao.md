# Đặc tả CSV đầu vào 0.1

Nhóm FRESYN duyệt hợp đồng này cho MVP ngày 11/11/2026. Mỗi lần tải là **bản chụp đầy đủ lịch sử của một cửa hàng**. Một dòng biểu diễn một mã hàng trong một ngày. Có thể dùng [tệp mẫu tối thiểu](Mau-CSV-0.1.csv) để chuẩn bị tệp. Các cột nghiên cứu được giải thích trong [từ điển dữ liệu](Tu-dien-du-lieu.md).

## Cấu trúc tệp

Lưu UTF-8 (chấp nhận BOM ở đầu tệp), dùng dấu phẩy ngăn cột, dấu chấm thập phân và ngày ISO. Dòng đầu là tiêu đề. Tên cột phân biệt chữ hoa/thường. Tệp chỉ chứa các cột dưới đây.

| Cột | Bắt buộc | Quy tắc |
|---|---|---|
| `product_code` | Có | Chuỗi khác rỗng, tối đa 1.024 byte UTF-8 sau khi bỏ khoảng trắng ở hai đầu. Giữ cả số 0 đầu mã. |
| `date` | Có | Ngày hợp lệ theo lịch cửa hàng, định dạng `YYYY-MM-DD`, nằm trong 730 ngày tính ngược từ ngày hợp lệ mới nhất của tệp (ngày mới nhất là ngày thứ nhất). |
| `sale_qty` | Có | Lượng bán ngày, theo quy tắc số lượng bên dưới. |
| `quantity_unit` | Có | Đơn vị bán khác rỗng trên từng dòng, nhất quán cho mỗi mã trong tệp. Dùng `normalized` riêng cho dữ liệu nghiên cứu. |
| `product_name` | Không | Có thể bỏ cột hoặc để trống. Giao diện hiển thị mã khi thiếu tên. |
| `hour_sale_00`…`hour_sale_23` | Tùy chọn, đủ cả 24 cột nếu dùng | Số lượng mỗi giờ. Trước làm tròn, tổng 24 giờ lệch `sale_qty` tối đa `0.000001`. |
| `hour_stockout_00`…`hour_stockout_23` | Tùy chọn, đủ cả 24 cột nếu dùng | `1` hết hàng, `0` biết là còn hàng, ô trống là chưa biết. |

Khóa `(product_code, date)` duy nhất trong tệp. Hai nhóm cột giờ độc lập. Tệp chỉ có số bán ngày vẫn hợp lệ. Khi thiếu tín hiệu hoặc lịch sử, ML ghi cảnh báo theo mặt hàng. Quy tắc nhận diện qua nhiều lần tải, khung giờ bán và cách lưu số nằm trong [hợp đồng Backend–ML](../03-Ky-thuat/Data-Contract-Backend-ML.md).

## Số lượng và ngày

Số lượng ngày và giờ dùng chữ số ASCII, có thể thêm phần thập phân sau dấu chấm, dạng `[0-9]+(\.[0-9]+)?`. Chấp nhận `0`, `2`, `2.5`. Báo `invalid_quantity` cho số âm, `1_000`, `1e3`, `+2` và `"2,5"`. Đọc số thập phân từ chuỗi nguồn trước khi đối soát và làm tròn để lưu.

Ví dụ `date=01/06/2024` trả `invalid_date`. Dòng có ngày cũ hơn cửa sổ 730 ngày báo `date_out_of_range`; giới hạn này ngăn bảng đặc trưng của mô-đun B phình theo khoảng ngày (thêm ngày 13/11/2026). Hướng dẫn người dùng xác nhận ngày trong phần mềm nguồn rồi xuất lại theo ISO, chẳng hạn ngày 1 tháng 6 thành `2024-06-01`. Với tệp phân cách bằng dấu chấm phẩy, hướng dẫn xuất lại theo tệp mẫu. Khả năng xuất theo hợp đồng của POS thực tế được xác minh ở [khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).

## Kiểm tra và nghiệm thu

Backend kiểm tra an toàn tệp, giữ chuỗi và ô trống rồi dùng bộ quy tắc do nhóm dữ liệu/ML sở hữu trong `fresyn_ml.data.validate_csv`. Nếu dùng `pd.read_csv`, đặt `dtype=str, keep_default_na=False`; reader BE-06 dùng thư viện CSV chuẩn rồi tạo DataFrame chuỗi có cùng cách bảo toàn dữ liệu. Khi nội dung sai, từ chối cả tệp qua `422/csv_invalid`. Phản hồi có tổng số lỗi và tối đa 100 chi tiết gồm `row`, `column`, `code`. Dòng tiêu đề là dòng 1. Ví dụ hai dòng trùng khóa báo `duplicate_product_date`, còn ngày `2024-02-30` báo `invalid_date`.

Các mã lỗi đang dùng gồm `missing_column`, `unsupported_column`, `missing_hour_column`, `empty_table`, `required`, `product_code_too_long`, `inconsistent_unit`, `invalid_date`, `date_out_of_range`, `duplicate_product_date`, `invalid_quantity`, `hourly_sum_mismatch`, `invalid_stockout`. Tệp [mẫu nghiên cứu 180 dòng](../../FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv) có cả hai nhóm cột giờ.

Bổ sung được người phụ trách Backend–ML đồng ý ngày 12/11/2026: giới hạn mã
tính theo **byte UTF-8 sau trim**, không theo số ký tự. Ví dụ 256 emoji `🍎`
(1.024 byte) hợp lệ, 257 emoji (1.028 byte) báo `product_code_too_long`.
Validator dùng chung từ chối cả tệp trước bước ghi; Backend trả
`422/csv_invalid` với dòng/cột/mã lỗi, không cắt mã, băm mã hay trả lại giá trị
đầu vào. Giới hạn giúp tránh lỗi kích thước khóa chỉ mục PostgreSQL; không đổi
kiểu cột hoặc migration hiện có.

Sau khi validator chấp nhận nội dung, adapter Backend kiểm tra phạm vi lưu
PostgreSQL sau làm tròn. Mã `quantity_out_of_range` thuộc bước này, không phải
mã do validator ML trả về; xem [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md#nhận-diện-và-lưu-số-lượng).

Hàm trả `{"total_errors": n, "details": [...]}`, với `details` gồm tối đa 100 lỗi đầu, xếp theo dòng. Từ ngày 12/11/2026, hàm từ chối `1_000`, `1e3`, `+2`. Kết quả đo lại hai ca 73.000 dòng đủ cột giờ nằm ở [rà soát hợp đồng dữ liệu, mục 4](Ra-soat-hop-dong-du-lieu.md#4-phép-đo-bổ-sung-của-người-rà-soát).
