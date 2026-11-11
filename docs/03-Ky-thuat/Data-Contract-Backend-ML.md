# Data Contract Backend–ML — đề xuất 0.1

> Cần nhóm duyệt cùng [CSV 0.1](../02-Du-lieu/Dac-ta-CSV-dau-vao.md) và [ERD](Thiet-ke-ERD-PostgreSQL.md) trước migration/CRUD. Hiện chỉ có hàm kiểm tra bảng trong `fresyn_ml.data`; backend chưa gọi thư viện này.

## Biên giới xử lý

1. Backend nhận tệp và kiểm tra an toàn: giới hạn byte/hàng/cột, UTF-8, CSV đọc được. Không chuyển dữ liệu người dùng trực tiếp thành câu SQL.
2. Backend đọc mọi cột dưới dạng chuỗi, giữ ô trống. Gọi `validate_csv(frame)`; danh sách lỗi gồm `row` (dòng CSV, header = 1), `column`, `code`. Nếu có lỗi, cả tệp bị từ chối; không ghi một phần. Đây là hướng đề xuất của [QĐ-11](Quyet-dinh-ky-thuat.md#qđ-11-quy-tắc-kiểm-tra-dữ-liệu-viết-một-lần-trong-fresyn_ml-backend-áp-dụng), chưa phê duyệt.
3. Sau khi hợp lệ, adapter chuyển `date` thành `date`, lượng bán sang số thập phân hữu hạn, `hour_stockout` trống sang `None`, 0/1 sang boolean. Adapter lưu theo phiên bản hợp đồng, không coi `normalized` là đơn vị vật lý. Chưa triển khai adapter/DB ở Phase 1.
4. ML nhận bảng cho đúng một dataset/run và một cửa hàng, giữ khóa `(product_code, date)`; tập giờ nếu có gồm `(product_code, date, hour 0..23)`. Mô-đun A chỉ dùng cờ hết hàng trong khung giờ bán (chỉ số giờ 6 đến 21 với dữ liệu nghiên cứu; với POS thật khung này cần chốt), vì cờ ngoài khung có nhiều khả năng nghĩa là đóng cửa. Mô-đun A và B chỉ dùng lịch sử sẵn có trước ngày dự báo; train và eval tách theo thời gian. Quy tắc cắt tương lai cần test riêng ở Phase 2.

## Bảng làm việc và trạng thái thiếu

| Bảng | Cột tối thiểu | Kiểu/giới hạn | Thiếu |
|---|---|---|---|
| `daily` | `product_code`, `date`, `sale_qty`, `quantity_unit` | chuỗi, ngày, số ≥ 0, chuỗi | Không chấp nhận ở lớp CSV. |
| `hourly` | `product_code`, `date`, `hour`, `sale_qty`, `is_stockout` | giờ 0–23; `is_stockout: bool?` | Có thể không có cả bảng giờ; `is_stockout=None` nghĩa là chưa biết. |
| Kết quả A (đề xuất) | `product_code`, `date`, `observed_qty`, `recovered_qty`, `is_censored`, `method`, `warnings` | `recovered_qty ≥ observed_qty` khi có; `is_censored: bool?` | `recovered_qty=None` nếu không phục hồi được; không đổi thành 0. |
| Kết quả B (đề xuất) | `product_code`, `forecast_origin_date`, `target_date`, `quantile_level`, `value`, `method`, `warnings` | ngày đích sau ngày gốc; `0 < quantile_level < 1`; `value ≥ 0` | Không có phân vị khi sản phẩm không đủ điều kiện; cảnh báo. |
| Kết quả C (đề xuất) | `product_code`, `target_date`, `cost_over`, `cost_under`, `alpha`, `recommended_qty`, `warnings` | hai chi phí dương, `alpha=cost_under/(cost_under+cost_over)`, lượng ≥ 0 | Không có gợi ý nếu thiếu phân vị/chi phí hợp lệ. |

**Hiệu năng:** `validate_csv` hiện chạy 45 giây cho 73.000 dòng đủ cột giờ (đo ngày 11/11/2026 trên một máy). Backend chỉ nên gọi đồng bộ sau khi hàm được viết lại theo phép tính cột và giới hạn số lỗi trả về.

Không bắt buộc ML xử lý được ngày chỉ có `sale_qty` mà thiếu giờ/status: import vẫn hợp lệ, mô-đun A báo `missing_hourly_sales` hoặc `missing_stockout_signal`. Các mã cảnh báo chính thức, dtype trong thư viện, độ chính xác/làm tròn, cách lưu phân vị và phương pháp fallback cần duyệt trước khi gắn API. Chi phí chỉ có ý nghĩa nếu cùng đơn vị với số lượng; fixture `normalized` **không dùng để tuyên bố tiền tiết kiệm**.

## Tác động đến ERD cần quyết định

| Mục trong ERD | Bằng chứng mới / bất đồng | Quyết định cần nhóm chốt |
|---|---|---|
| `dataset_product.name NOT NULL` | FreshRetailNet không có tên; CSV 0.1 cho `product_name` tùy chọn. | Cho phép `NULL`, tên thay thế rõ nguồn, hoặc bắt buộc tên trong CSV POS. |
| `dataset_product.unit NULL` | CSV đề xuất bắt buộc `quantity_unit` để tránh trộn normalized với kg/cái. | Có chuyển thành `NOT NULL` và ràng buộc một đơn vị/SKU/bản chụp không? |
| `sales_daily.stockout_hours` | Nguồn đếm giờ `[6,22)`; POS chưa xác minh. | Có lưu `stockout_window_start/end` hoặc version quy ước để không hiểu nhầm 0–24? |
| `sales_hourly.is_stockout` | Nguồn có 0/1 đủ 24; CSV POS có thể bỏ trống. | Giữ tri-state; phân biệt thiếu dòng giờ và `NULL` cờ. |
| `sales_hourly.sale_qty NOT NULL` | CSV có thể có cờ hết hàng mà thiếu bán giờ. | Cho phép `NULL`, tách bảng tín hiệu, hoặc yêu cầu cả nhóm dữ liệu giờ. |
| `sales_daily.sale_qty numeric(20,6)` | Nguồn chuẩn hóa là float; ví dụ có sai số nhị phân. | Quy tắc làm tròn và ngưỡng đối soát tổng giờ/ngày trước khi ghi. |
| `product.external_code` | Fixture dùng mã ghép `frn:store:product`; POS có thể tái sử dụng mã. | Quy tắc nhận diện, đối soát khi đổi đơn vị và cách giữ chi phí. |
| `pipeline_run`/`forecast_quantile` | Cần giữ mốc thời gian huấn luyện/suy luận và split train/eval. | Metadata tối thiểu, ngày gốc, version dữ liệu và quy tắc chặn leakage. |

**Cổng quyết định:** Backend + ML cùng xem CSV, bảng làm việc, lỗi/cảnh báo và các điểm trên; nhóm duyệt ERD mới chuyển Phase 05 database implementation. Không xem tài liệu này là phê duyệt schema.
