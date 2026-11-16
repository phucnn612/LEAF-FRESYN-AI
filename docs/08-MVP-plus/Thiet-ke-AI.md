# Thiết kế AI hỗ trợ hiểu và ánh xạ dữ liệu MVP+

> [Đề xuất — chưa tích hợp LLM]. Mục tiêu là giúp người dùng hiểu file và xác nhận mapping; AI không tạo doanh số, tồn kho, giá, ngày hay giao dịch không có trong nguồn. Mọi fact cần bằng chứng file/sheet/dòng và mapping đã xác nhận. Đọc [hợp đồng chức năng](Yeu-cau-chuc-nang.md) và [Data Contract Backend–ML 0.1](../03-Ky-thuat/Data-Contract-Backend-ML.md).

## Phân công cách xử lý

| Bước | Cách làm mặc định | Khi nào cần con người / LLM |
|---|---|---|
| Nhận diện định dạng, sheet, header, loại ô | Parser có giới hạn; CSV giữ chuỗi gốc, Excel đọc giá trị/cache và metadata, không chạy macro/công thức | File hỏng hoặc ô công thức không có giá trị đáng tin → từ chối/cảnh báo, không hỏi LLM để đoán số. |
| Phân loại sales/inventory/purchases/products | Quy tắc từ nhóm cột và mẫu giá trị: mã/ngày/giá trị/tồn/chứng từ | Nhiều loại cùng có tín hiệu tương đương → `needs_confirmation`. LLM tùy chọn chỉ đưa gợi ý giải thích. |
| Ánh xạ cột | Từ điển alias theo loại nguồn + kiểu dữ liệu + ràng buộc trường bắt buộc. Ví dụ trong sales: `SL bán` → `quantity_sold` nếu giá trị hợp lệ | `SL xuất`, `Đơn giá`, `Số lượng` có thể là bán, nhập, tồn hoặc giá → không auto-confirm nếu thiếu ngữ cảnh. |
| Chuẩn hóa | Chỉ biến đổi có quy tắc đã duyệt: trim, parse ngày theo locale được xác nhận, số thập phân, timezone, đơn vị đã có hệ số hợp lệ | LLM không viết trực tiếp số chuẩn hóa, không đoán đơn vị hoặc nhập 0 cho ô trống. |
| Định danh sản phẩm | Ưu tiên mã ổn định `(store, source, code)` và alias đã duyệt | Tên giống nhau chỉ gợi ý ghép; người dùng quyết định, lưu actor/time/version. |
| Validation/deduplication | Hàm xác định, có test, chạy lại cho cùng input cho cùng kết quả; DB enforce unique/idempotency | Conflict cần người duyệt quy tắc thay thế, không để mô hình tự xóa/ghi đè. |

## Workflow human in the loop

1. Inspect file/sheet, chỉ đọc metadata và mẫu có giới hạn. Lưu hash nguồn; không thay nội dung gốc.
2. Rule engine tạo `source_type`, mapping từng cột, `confidence` và `evidence` (alias, kiểu, pattern, ví dụ dòng). Điểm tin cậy là **mức chắc chắn của mapping**, không phải xác suất dự báo hay bảo đảm dữ liệu đúng.
3. `auto_suggested` chỉ hiển thị; `needs_confirmation` khi có từ hai trường khả dĩ, thiếu khóa nhận dạng, ngày/đơn vị mơ hồ hoặc bằng chứng xung đột. Không có đường từ đề xuất tới import nếu chưa được xác nhận.
4. Người dùng sửa loại file, cột đích, cột bỏ qua, định dạng ngày và alias/đơn vị nếu có quy tắc; frontend hiển thị dữ liệu nguồn cạnh kết quả dự kiến. Backend lưu mapping version, actor và thời điểm.
5. Validation chạy trên toàn phần dữ liệu được chọn, trả lỗi theo file/sheet/dòng/cột. Mapping, source hash hoặc fact version đổi → kết quả validation cũ hết hiệu lực. Nếu chạy nền, frontend hỏi `GET /validations/{id}` tới trạng thái cuối.
6. **Sau validation**, người dùng xem tổng valid/warning/duplicate/conflict và chấp nhận từng warning cần duyệt; conflict chỉ có hành động đã được nhóm chốt. Backend lưu `approval_id`, actor/time, validation version và lý do. Critical hoặc conflict chưa giải quyết không được approve/commit. `commit` chỉ dùng validation và approval hiện hành cùng khóa idempotency.
7. Khi import xong, báo số inserted/duplicate/conflict/rejected và nơi xem lại nguồn/mapping. Lưu event cho quyết định quan trọng, không chỉ ghi log text. Không dùng confidence của mapping làm phép đo chất lượng dự báo.

## Quy tắc confidence và đánh giá

Đề xuất ba mức `high/medium/low` kèm `reason_codes`, thay vì hiển thị một phần trăm khó hiệu chuẩn. `high`: alias và loại nguồn rõ, kiểu/giá trị phù hợp, không có ứng viên cạnh tranh. `medium`: vài bằng chứng phù hợp nhưng thiếu ngữ cảnh. `low`: mơ hồ, mâu thuẫn hoặc thiếu trường bắt buộc. **Cả ba mức vẫn cần người dùng xác nhận trước import** ở MVP+. Tập fixture đánh giá phải gồm file mẫu thật đã ẩn thông tin, sheet nhiều loại, tiếng Việt viết tắt, số 0 đầu mã, ngày hai cách hiểu, đơn vị, cột gần nghĩa và lỗi. Đo precision/recall phân loại, độ đúng top-1 mapping theo cột, số trường mơ hồ được phát hiện, tỉ lệ false auto-suggestion và thời gian người dùng sửa; review ca sai trước khi mở rộng từ điển.

**Cổng bằng chứng P1/P4:** hiện repo chưa có fixture POS/XLSX thật và nhãn đúng do người dùng nguồn xác nhận. Trước khi gọi mapping “đạt”, tạo bộ ví dụ Việt/Anh theo từng loại nguồn với ground truth, gồm cột `SL xuất`, `Đơn giá`, ngày đa nghĩa, mã có số 0 đầu và nhiều sheet. Chia fixture để chỉnh rule và fixture giữ riêng để đánh giá. Tiêu chí cần nhóm duyệt: ngưỡng precision/top-1, tỷ lệ bỏ sót ca mơ hồ và số thao tác sửa của người dùng. Khi chưa có bằng chứng, trạng thái finding DR-12 vẫn **Unresolved**; không dùng số confidence tự tạo để tự động chấp nhận mapping.

## LLM tùy chọn, không phải điều kiện để demo

Chỉ xem xét sau khi đo rule-based trên fixture mà vẫn có nhóm cột không giải được (MP-07). Đầu vào tối thiểu: tên sheet, tên cột, kiểu dữ liệu và vài giá trị đã được ẩn thông tin; không gửi cả file, mã khách hàng, giá vốn hay thông tin cá nhân nếu không cần. Backend kiểm tra output theo schema, chỉ nhận **ứng viên** `{source_type, target_field, explanation, evidence}`; không nhận lệnh SQL, phép biến đổi số tùy ý hoặc thao tác ghi. Nếu output không hợp lệ, timeout hoặc model không sẵn: dùng kết quả rule-based và yêu cầu người dùng chọn. Ghi model/version, cấu hình, phần metadata đã gửi và quyết định cuối mà không lưu dư dữ liệu nhạy cảm. Chưa chọn provider hoặc lưu API key.

## Tích hợp forecasting hiện tại

Mapping/normalization đưa sales hợp lệ về `daily` và `hourly` của [pipeline ML](../03-Ky-thuat/Pipeline-hoc-may.md). A chỉ phục hồi khi tín hiệu hết hàng/khung bán đáng tin; B dự báo trên lịch sử cửa hàng, có fallback hoặc `unavailable`; C dùng chi phí đã lưu và phân vị. Inventory/purchases là tín hiệu capability và các phân tích mới, **không tự đưa vào feature của B** trước khi có bằng chứng thời gian và backtest tránh leakage. FreshRetailNet-50K chỉ là dữ liệu nghiên cứu; lượng `normalized` không tương đương kg, đơn hàng hay tiền của cửa hàng thật.

Với import bổ sung, pipeline MVP lấy một ngày origin chung. Adapter chỉ gửi snapshot có cutoff đã đóng và độ phủ các SKU được xác nhận theo [kiến trúc dữ liệu](Kien-truc-du-lieu.md#cutoff-và-tính-đầy-đủ-của-snapshot-ml). Nếu file mới chỉ có ngày sau cùng cho một số SKU, giữ kết quả đang công bố, báo thiếu dữ liệu; không thêm số 0, không loại SKU để ép dự báo. Quy tắc ngày đóng và cách chọn tập SKU còn cần nhóm xác nhận.

Trước khi dùng kết quả cho quyết định, so backtest theo thời gian trên dữ liệu đã chuẩn hóa, kiểm tra ngày chốt, độ phủ sản phẩm, đơn vị và phân phối sai số. Nếu không đủ dữ liệu, API trả `limited/unavailable` và giải thích. Không thể suy luận “độ tin cậy của mapping cao” thành “dự báo chính xác”.
