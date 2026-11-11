# Data Contract Backend–ML 0.1

Nhóm FRESYN duyệt hợp đồng cho MVP ngày 11/11/2026. Hàm kiểm tra bảng đã có trong `fresyn_ml.data`. Tích hợp upload và nghiệm thu lược đồ thuộc các bước triển khai tiếp theo. [Đặc tả CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md) · [ERD PostgreSQL](Thiet-ke-ERD-PostgreSQL.md).

## Biên giới xử lý

1. Backend giới hạn kích thước, số dòng và số cột, kiểm tra UTF-8 rồi đọc tệp theo CSV 0.1. Giữ các trường dưới dạng chuỗi, bảo toàn ô trống và số 0 đầu mã.
2. Nhóm dữ liệu/ML sở hữu `validate_csv(frame)` và các mã lỗi nội dung. Backend trả `422/csv_invalid`, tổng số lỗi và tối đa 100 chi tiết `{row, column, code}`. Chỉ ghi bản chụp khi cả tệp hợp lệ. Lịch sử ngắn hoặc thiếu tín hiệu phục hồi là cảnh báo trong lượt chạy.
3. Adapter chuyển ngày sang ngày lịch cửa hàng, lượng bán sang số thập phân và cờ hết hàng sang boolean có thể thiếu. Mô-đun A dùng cờ trong giờ bán. Đối với mẫu FreshRetailNet của cửa hàng 18, lấy giờ 06 đến hết 21. Với POS thật, xác minh khung giờ và cách ghi cờ trước khi dùng để phục hồi. Khi khung giờ hay tín hiệu chưa xác định, giữ trạng thái chưa biết.
4. Một lần xử lý nhận đúng một cửa hàng, một bản chụp và một mã lượt. ML giữ tách biệt train/eval theo thời gian và dùng dữ liệu sẵn có ở mốc dự báo.

## Bảng làm việc và trạng thái thiếu

| Bảng | Cột tối thiểu | Kiểu/giới hạn | Thiếu |
|---|---|---|---|
| `daily` | `product_code`, `date`, `sale_qty`, `quantity_unit` | chuỗi, ngày, số ≥ 0, chuỗi | Không chấp nhận ở lớp CSV. |
| `hourly` | `product_code`, `date`, `hour`, `sale_qty`, `is_stockout` | giờ 0–23; `is_stockout: bool?` | Có thể không có cả bảng giờ hoặc thiếu lượng bán khi chỉ có cờ giờ; `is_stockout=None` nghĩa là chưa biết. |
| Kết quả A (đề xuất) | `product_code`, `date`, `observed_qty`, `recovered_qty`, `is_censored`, `method`, `warnings` | `recovered_qty ≥ observed_qty` khi có; `is_censored: bool?` | `recovered_qty=None` nếu không phục hồi được; không đổi thành 0. |
| Kết quả B (đề xuất) | `product_code`, `forecast_origin_date`, `target_date`, `quantile_level`, `value`, `method`, `warnings` | ngày đích sau ngày gốc; `0 < quantile_level < 1`; `value ≥ 0` | Không có phân vị khi sản phẩm không đủ điều kiện; cảnh báo. |
| Kết quả C (đề xuất) | `product_code`, `target_date`, `cost_over`, `cost_under`, `alpha`, `recommended_qty`, `warnings` | hai chi phí dương, `alpha=cost_under/(cost_under+cost_over)`, lượng ≥ 0 | Không có gợi ý nếu thiếu phân vị/chi phí hợp lệ. |

Ngày có doanh số nhưng thiếu tín hiệu cần để phục hồi được ghi cảnh báo theo mặt hàng (ví dụ `missing_hourly_sales`, `missing_stockout_signal`). Mức hàng nên có ở đầu ra C ứng với ngày liền sau ngày cuối tệp. Hai chi phí và các giá trị phân vị phải cùng đơn vị bán. Dùng `normalized` riêng cho kịch bản nghiên cứu.

## Nhận diện và lưu số lượng

- Nhận diện sản phẩm theo `(store_id, external_code)`. Mỗi bản chụp lưu tên tùy chọn và đơn vị bắt buộc của chính lần tải đó. Khi thiếu tên, hiển thị mã. Khi mã đổi đơn vị hoặc có dấu hiệu được dùng cho mặt hàng khác, đối soát trước khi kế thừa chi phí.
- Giữ đủ ba trạng thái của cờ hết hàng. Nếu nguồn chỉ có cờ giờ, lượng bán giờ tương ứng phải có thể để trống. Chỉ tính tổng giờ hết hàng cho khung giờ đã xác định và phân biệt số 0 với thiếu tín hiệu.
- Đối soát tổng bán của 24 giờ với lượng bán ngày bằng số thập phân từ tệp, chênh lệch tuyệt đối tối đa `0.000001`. Lưu từng lượng vào `numeric(20,6)` bằng cách làm tròn gần nhất đến sáu chữ số thập phân, trường hợp đúng giữa hai mức làm tròn lên. Báo lỗi nếu kết quả vượt phạm vi kiểu lưu.
- Khi đọc lại, mỗi lượng đã làm tròn có thể lệch tối đa `0.0000005`. Với đủ 24 giờ, biên chênh lệch sau lưu là `0.000001 + (24 + 1) × 0.0000005 = 0.0000135`. Ví dụ 24 giờ đều bán `0.1000005`, ngày bán `2.400012`: tệp đối soát đúng trước lưu. Sau lưu, tổng giờ là `2.400024`, chênh ngày `0.000012`, vẫn đạt. Dùng ví dụ này để nghiệm thu trước migration.

## Bản chụp và kết quả đang dùng

Mỗi CSV chứa toàn bộ lịch sử. Chạy lại tạo mã lượt mới, giữ lịch sử lượt lỗi. Mỗi cửa hàng chỉ có một lượt đang xử lý tại một thời điểm. Sau khi ghi thành công toàn bộ kết quả, chuyển đồng thời bản chụp và lượt đang phục vụ trong một giao dịch. Khi xử lý thất bại, tiếp tục phục vụ cặp bản chụp/lượt thành công trước đó. Lưu phân vị theo lượt, mã sản phẩm, phương pháp, ngày gốc và ngày đích để đổi chi phí có thể tính lại mức hàng từ chính lượt đang hiển thị.

## Nghiệm thu tích hợp

- Dữ liệu/ML và Backend đo lại hai bảng 73.000 dòng đủ 48 cột giờ (hợp lệ và sai hàng loạt), ghi thời gian đối chiếu giới hạn chờ của API, kiểm tra tổng lỗi và mức trần 100 chi tiết trước khi gọi đồng bộ.
- Backend và ML đối chiếu ERD với các cột rỗng, ví dụ làm tròn và ca tải tệp → xử lý → xem dự báo → đổi chi phí → tải bộ mới lỗi → xem kết quả thành công trước. Dùng kết quả rà soát để duyệt tập bảng cần cho demo và backtest trước khi viết migration.
