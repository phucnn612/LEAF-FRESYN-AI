# Từ điển dữ liệu FreshRetailNet-50K và CSV đề xuất

> Khảo sát ngày 11/11/2026. Nguồn: [dataset card chính thức](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), snapshot `08c1fab7f9257bc73679d415d65d644165d351d4`. Kết luận định lượng dưới đây chỉ dựa trên mẫu 50 chuỗi của một cửa hàng; xem [báo cáo chất lượng](Kiem-tra-chat-luong-du-lieu.md). Hợp đồng CSV vẫn là **đề xuất**, chưa phải định dạng POS đã duyệt.

## Trường của nguồn nghiên cứu

| Trường | Kiểu quan sát | Ý nghĩa và giới hạn |
|---|---|---|
| `city_id` | integer | Mã thành phố đã ẩn danh; không phải tên thành phố. |
| `store_id` | integer | Mã cửa hàng nguồn; khóa chuỗi cần kết hợp với `product_id`. |
| `management_group_id` | integer | Mã nhóm quản lý; nội dung nhóm chưa được cung cấp. |
| `first_category_id`, `second_category_id`, `third_category_id` | integer | Ba cấp mã danh mục; không có nhãn danh mục. |
| `product_id` | integer | Mã sản phẩm trong nguồn; không có tên/SKU POS. |
| `dt` | date | Ngày quan sát; train 28/03–25/06/2024 và eval 26/06–02/07/2024 trong mẫu. Múi giờ vận hành chưa được nguồn xác nhận. |
| `sale_amount` | float | Lượng bán ngày đã chuẩn hóa toàn cục; **không phải kg, đơn vị hay tiền**. |
| `hours_sale` | mảng 24 float | Lượng bán từng giờ, chỉ số 0–23; tổng bằng `sale_amount` trong 4.850 dòng mẫu với sai số float tối đa 1,78e-15. |
| `stock_hour6_22_cnt` | integer | Số giờ hết hàng; trên mẫu khớp tổng trạng thái `1` ở chỉ số 6–21, tức `[6,22)`. |
| `hours_stock_status` | mảng 24 giá trị 0/1 | Trên mẫu, `1` biểu thị hết hàng; `0` biểu thị không hết hàng theo nhãn nguồn. Không suy ra tồn kho hoặc mức bán bị mất từ một giờ có cờ `0`. |
| `discount` | float | Theo card, `1` là không giảm giá, `0.9` là giảm 10%; không phải giá bán. |
| `holiday_flag`, `activity_flag` | cờ | Ngày lễ và hoạt động; phạm vi/nguồn lịch chưa được xác minh. |
| `precpt` | số | Lượng mưa; đơn vị và cách gắn với cửa hàng chưa được xác minh. |
| `avg_temperature`, `avg_humidity`, `avg_wind_level` | số | Điều kiện thời tiết trung bình; đơn vị/quy tắc tổng hợp chưa xác minh. |

Nguồn không có giá vốn, giá bán, tồn kho đầu/cuối kỳ, hàng hỏng, tên sản phẩm hay đơn vị bán. Vì vậy chưa thể tính tiền tiết kiệm hay khối lượng thực phẩm cứu được từ bộ dữ liệu này.

## Ánh xạ sang CSV một cửa hàng, phiên bản đề xuất 0.1

| CSV | Nguồn FreshRetailNet | POS thật |
|---|---|---|
| `product_code` | `frn:<store_id>:<product_id>` để giữ danh tính nguồn trong fixture | Mã SKU ổn định do cửa hàng cung cấp; cách đối soát khi đổi mã cần duyệt. |
| `date` | `dt` | Ngày theo lịch cửa hàng; cần chốt múi giờ. |
| `sale_qty` | `sale_amount` | Lượng bán ngày theo đơn vị trong `quantity_unit`. |
| `quantity_unit` | Chuỗi `normalized` bắt buộc trong fixture nghiên cứu | Đơn vị vật lý cụ thể như `kg`/`piece`; chưa xác minh qua POS. |
| `product_name` | Không có; để trống | Tên tùy chọn trong đề xuất CSV, cần chốt với ERD. |
| `hour_sale_00`…`hour_sale_23` | 24 phần tử `hours_sale` | Nếu POS xuất giờ; toàn bộ 24 cột nếu dùng. |
| `hour_stockout_00`…`hour_stockout_23` | 24 phần tử `hours_stock_status` | `1` hết hàng, `0` đã biết không hết hàng, trống chưa biết; chỉ dùng nếu POS có tín hiệu đáng tin. |

Các cột mã danh mục, thời tiết, khuyến mãi và `stock_hour6_22_cnt` chưa nằm trong CSV 0.1. Không tự nhập chúng vào DB bằng cột lạ. CSV chỉ có ngày vẫn hợp lệ, nhưng mô-đun A phải báo thiếu tín hiệu giờ thay vì điền `0`.
