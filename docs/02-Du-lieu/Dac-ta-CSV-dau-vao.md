# Đặc tả CSV đầu vào — đề xuất 0.1

> **Chờ Backend, ML và nhóm duyệt trước khi triển khai upload.** Đây là dạng bảng dùng chung để thử nghiệm, không khẳng định POS của cửa hàng đã xuất được. Tham khảo [từ điển](Tu-dien-du-lieu.md) và [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md).

Một tệp đại diện cho **một cửa hàng**, một hàng cho một mã sản phẩm và một ngày. Dòng đầu là header; tên cột phân biệt chữ hoa/thường, không có cột ngoài danh sách. Tệp UTF-8, CSV có dấu phẩy; giới hạn kích thước, mã hóa, khả năng parse và số hàng/cột do backend kiểm tra ở Phase 7. Hàm `fresyn_ml.data.validate_csv` nhận `DataFrame` đã đọc với `dtype=str, keep_default_na=False`, trả lỗi `{row, column, code}`; `row=1` là header.

| Cột | Bắt buộc | Quy tắc |
|---|---|---|
| `product_code` | Có | Chuỗi không rỗng sau trim; mã ổn định trong cửa hàng, không tự đổi kiểu số. |
| `date` | Có | Ngày ISO `YYYY-MM-DD` hợp lệ theo lịch; chưa cho timestamp. |
| `sale_qty` | Có | Số thập phân hữu hạn, không âm, không ghi dấu ngăn nghìn; lượng bán quan sát. |
| `quantity_unit` | Có | Chuỗi không rỗng; một mã sản phẩm chỉ dùng một đơn vị trong một tệp. `normalized` chỉ dành cho dữ liệu nghiên cứu; không chuyển thành kg/cái. |
| `product_name` | Không | Tên hiển thị, có thể trống. |
| `hour_sale_00`…`hour_sale_23` | Cả nhóm hoặc không có | Nếu có một cột, phải có đủ 24; từng giá trị hữu hạn, không âm. Tổng 24 giờ bằng `sale_qty` trong sai số tuyệt đối ≤ 0,000001. |
| `hour_stockout_00`…`hour_stockout_23` | Cả nhóm hoặc không có | Nếu có một cột, phải có đủ 24; từng ô `1`, `0` hoặc trống (chưa biết). Không suy ra `0` từ doanh số dương hoặc từ ô trống. |

Khóa `(product_code, date)` phải duy nhất. Không yêu cầu các ngày liên tục ở lớp kiểm tra CSV; khoảng trống lịch sử là vấn đề đủ dữ liệu của mô hình và phải phát cảnh báo. Không cho phép hai đơn vị khác nhau trên cùng mã trong một tệp. Cờ hết hàng có thể có mà không có lượng bán theo giờ, nhưng khả năng phục hồi nhu cầu cần đánh giá riêng.

Ví dụ tối thiểu hợp lệ:

```csv
product_code,date,sale_qty,quantity_unit,product_name
SKU-01,2024-06-01,2.5,kg,Cà chua
```

Ví dụ sai: hai hàng cùng `SKU-01,2024-06-01` → `duplicate_product_date`; `sale_qty=-2` → `invalid_quantity`; `date=2024-02-30` → `invalid_date`. Tệp mẫu có dữ liệu giờ nằm tại [`FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv`](../../FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv), lấy từ tập train đã chuẩn hóa, không phải POS.

**Mã lỗi hiện có:** `missing_column`, `unsupported_column`, `missing_hour_column`, `empty_table`, `required`, `inconsistent_unit`, `invalid_date`, `duplicate_product_date`, `invalid_quantity`, `hourly_sum_mismatch`, `invalid_stockout`. Backend dự kiến trả `422/csv_invalid` cùng danh sách này khi contract được duyệt; chưa có endpoint upload.

**Cần nhóm chốt:** tên và đơn vị SKU POS, cách xử lý giờ mở/đóng cửa và ngày đổi giờ, ngưỡng làm tròn, tên sản phẩm có bắt buộc không, có hỗ trợ đổi đơn vị và nhiều lần upload cùng mã không. Quy tắc hiện tại chỉ xác nhận dữ liệu trong **một tệp**, không thay thế đối soát lịch sử qua các tệp.

**Lệch đã biết giữa đặc tả và mã** (đo ngày 11/11/2026, xem [Rà soát hợp đồng dữ liệu](Ra-soat-hop-dong-du-lieu.md#4-phép-đo-bổ-sung-của-người-rà-soát)):

- Đặc tả nói không ghi dấu ngăn nghìn, nhưng `validate_csv` nhận `1_000`. Mã cũng nhận `1e3` và `+2`, là các dạng chưa được đặc tả. Cần chốt cho phép hay không rồi sửa mã hoặc đặc tả cho khớp.
- Hàm chạy 45 giây cho 73.000 dòng đủ cột giờ, và trả 73.000 lỗi cho tệp sai ở mọi dòng. Cần viết lại theo phép tính cột và giới hạn số lỗi trả về trước khi backend gọi đồng bộ.

**Tệp xuất từ Excel Việt Nam có thể bị từ chối.** Excel cài định dạng Việt Nam thường xuất dấu `;` làm dấu phân cách, `2,5` làm số thập phân và `01/06/2024` làm ngày. Cả ba đều bị từ chối theo đặc tả 0.1. Tệp có BOM ở đầu thì đọc bình thường. Chưa có tệp xuất từ POS thật để kiểm tra.
