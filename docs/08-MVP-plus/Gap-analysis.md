# MVP+ Gap Analysis

> [Đề xuất — chờ nhóm duyệt]. Phạm vi khảo sát là repo tại `d8f90ec` (16/11/2026), không dựa vào dữ liệu `.env` hoặc database chạy cục bộ. Đọc cùng [mục lục MVP+](README.md). “Có” nghĩa là có mã trong repo, không đồng nghĩa đã nghiệm thu với dữ liệu cửa hàng thật.

## Hiện trạng và bằng chứng

| Khả năng | MVP hiện có | MVP+ cần | Tái sử dụng / thay đổi |
|---|---|---|---|
| Tiếp nhận | Một tệp `.csv`, tối đa 20 MiB, 100.000 dòng và 53 cột; multipart một trường `file` ([router](../../FRESYN-backend/app/routers/datasets.py), [reader](../../FRESYN-backend/app/services/csv_reader.py)) | CSV/XLSX, nhiều file và sheet, preview, trạng thái riêng | Giữ endpoint cũ; thêm quy trình inspect/staging riêng, parser XLSX có giới hạn tài nguyên. |
| Hợp đồng dữ liệu | CSV 0.1 có `product_code/date/sale_qty/quantity_unit`, cột giờ tùy chọn; toàn file phải hợp lệ ([validator](../../FRESYN-ml/src/fresyn_ml/data/validation.py), [đặc tả](../02-Du-lieu/Dac-ta-CSV-dau-vao.md)) | Sales, inventory, purchases, product master có schema và validation theo loại | Giữ validator 0.1; thêm validator cho từng loại, không ép inventory/purchases vào `sales_daily`. |
| Lịch sử | Mỗi upload tạo `dataset` mới chứa toàn bộ snapshot; `product` dùng `(store_id, external_code)` ([import](../../FRESYN-backend/app/services/csv_import.py), [models](../../FRESYN-backend/app/models/entities.py)) | Nhập bổ sung, xử lý trùng/chồng lấn, nguồn gốc dòng | Cần lớp import và fact hợp nhất; không đổi ý nghĩa `dataset` đang phục vụ. |
| Trùng | Có `file_sha256`, nhưng không thấy unique hay kiểm tra hash khi upload; khóa `(dataset, product, date)` chỉ chống trùng trong một snapshot | Idempotency theo batch/file/bản ghi | Cần quy tắc khóa nghiệp vụ trước khi đặt unique. Hash giống chỉ phát hiện file y hệt, không phát hiện cùng giao dịch trong file khác. |
| Lưu file nguồn | `file_storage_key` nullable trong `dataset`, đường upload hiện chỉ ghi hash/metadata, không gán storage key ([import](../../FRESYN-backend/app/services/csv_import.py)) | Re-review mapping, truy vết nguồn | Cần lưu file bất biến có chính sách giữ/xóa, hoặc một bản staging đủ để tái kiểm tra. |
| ML | Backend đọc `sales_daily`/`sales_hourly`, tạo DataFrame `daily`/`hourly`, gọi `run_pipeline`; C dùng phân vị và chi phí ([pipeline service](../../FRESYN-backend/app/services/pipeline.py), [contract](../03-Ky-thuat/Data-Contract-Backend-ML.md)) | Adapter từ fact sales, capability theo dữ liệu có | Dùng lại A/B/C, checkpoint và giao dịch công bố; thêm adapter, điều kiện đủ dữ liệu, kiểm tra sai lệch miền dữ liệu. |
| API và UI | Có upload/status/retry/active/products/stockouts/costs/recommendation; trang upload chỉ chọn một CSV, poll đúng run ([API](../03-Ky-thuat/Backend-va-API.md), [UI](../../FRESYN-frontend/src/pages/UploadPage.tsx)) | Workspace, mapping review, chất lượng, lịch sử, capability | Giữ `src/api/` và màn hiện có; thêm màn/khối theo các trạng thái mới. |
| Quyền truy cập | `STORE_ID` cấu hình một cửa hàng, chưa có đăng nhập ([dependencies](../../FRESYN-backend/app/dependencies.py), [bảo mật](../03-Ky-thuat/Bao-mat.md)) | Cách ly dữ liệu thật theo cửa hàng/người dùng | Demo local dữ liệu mẫu được; trước khi nhận dữ liệu thật trên mạng công khai phải có kiểm soát truy cập. |

## Khác biệt tài liệu và implementation

- [Tổng quan dự án](../01-Tong-quan/Tong-quan-du-an.md) vẫn ghi “Frontend ... chưa có” theo trạng thái 12/11; [mục lục kỹ thuật](../03-Ky-thuat/README.md) và mã hiện đã có frontend. Một số bảng trong [Kiến trúc](../03-Ky-thuat/Kien-truc-he-thong.md) vẫn ghi frontend kế hoạch. Không dùng các dòng cũ đó làm bằng chứng thiếu UI.
- Brief MVP+ nói file hiện phải có “đầy đủ các trường hệ thống yêu cầu”. Chính xác hơn, CSV 0.1 chỉ bắt buộc **bốn cột**; nhóm cột giờ là tùy chọn. Thiếu tín hiệu giờ làm hạn chế phục hồi nhu cầu, không tự làm file sai.
- Brief muốn sales-only không có “đề xuất nhập hàng đầy đủ”. MVP hiện vẫn có thể cho **mức hàng nên có** từ sales, phân vị và chi phí; con số đó không phải lượng phải đặt sau khi trừ tồn/lead time. MVP+ cần đặt tên hai capability riêng, tránh làm mất chức năng cũ hoặc hứa quá mức.
- [Lộ trình mở rộng](../06-Lo-trinh/Giai-doan-mo-rong.md) đặt khảo sát file thật ở Phase 10, tồn kho/lead time ở Phase 12 và nhiều cửa hàng/tài khoản ở Phase 13. MVP+ kéo một phần nhu cầu này lên sớm hơn; cần nhóm chốt lại thứ tự, không tự đánh dấu các phase cũ là xong.
- [QĐ-07 và QĐ-10](../03-Ky-thuat/Quyet-dinh-ky-thuat.md) đã chốt lần lượt “mỗi upload là snapshot đầy đủ” và “ngày mai = ngày sau ngày cuối tệp” cho **MVP**. Đường import bổ sung của MVP+ và snapshot dựng từ fact là đề xuất sửa phạm vi áp dụng hai quyết định đó; API CSV 0.1 vẫn giữ QĐ-07/10. Nhóm cần duyệt cách đặt `as_of`/ngày đích mới trước khi P6.

## Rủi ro và điều chưa biết

1. Không có mẫu xuất POS/Excel thật trong repo; chưa biết hạt dữ liệu (giao dịch, dòng hóa đơn hay tổng theo ngày), timezone, mã ổn định, trường ID hay cách ghi hoàn trả/huỷ. Thiết kế khóa trùng chỉ là giả thuyết cho đến khi có mẫu.
2. Không được cộng hai dòng tổng sales cùng `(store, product, date)` khi không chứng minh được chúng là các giao dịch khác nhau. Cũng không được hiểu một ô tồn kho là giao dịch nhập.
3. Không có nguồn kiểm chứng tồn còn bán được, lead time, quy cách đặt và hạn dùng. Chưa thể biến kết quả C thành lượng đặt thực tế hoặc cam kết hiệu quả giảm lãng phí.
4. XLSX có thể chứa công thức, external links, sheet ẩn, ô cực lớn hoặc định dạng ngày mơ hồ. Preview phải hiển thị giá trị đọc được và nguồn; không thực thi công thức/macro, không tự tính lại workbook.
5. Chạy ML trên từng upload nhỏ sẽ tốn tài nguyên và khiến “ngày mai” không rõ khi file đến muộn. Cần mốc chốt dữ liệu và policy build snapshot; kết quả cũ phải còn phục vụ cho tới khi kết quả mới hợp lệ.
6. FreshRetailNet-50K dùng lượng chuẩn hóa và dữ liệu nghiên cứu; không thể suy ra đơn vị thật, doanh thu hay độ chính xác ở cửa hàng mới từ đó.

## Quyết định cần nhóm phê duyệt

| ID | Đề xuất để bắt đầu | Cần nhóm xác nhận trước P2/P3 |
|---|---|---|
| MP-01 | MVP+ vẫn demo **một cửa hàng**; gắn `store_id` vào mọi nguồn/fact. | Có nhận dữ liệu thật hoặc chạy công khai không? Nếu có, chọn xác thực/phân quyền trước ingest. |
| MP-02 | Ưu tiên dữ liệu **tổng sales theo ngày** và inventory snapshot; transaction-level chỉ khi có ID đáng tin. Ngày mới chỉ được dùng cho ML khi độ phủ SKU/ngày đóng được xác nhận. | Xin mẫu file thực tế, định nghĩa bán/hoàn trả/huỷ, timezone, ID giao dịch, ngày đóng và tập SKU thuộc snapshot. |
| MP-03 | File trùng byte chỉ báo trùng nguồn; dữ liệu chồng lấn không rõ nguồn → chặn, không tự cộng/ghi đè. Retry cùng key/payload trả cùng kết quả. | Chính sách chọn nguồn authoritative, sửa quá khứ, reprocess cùng file khác mapping, quyền phê duyệt và thời gian giữ bản cũ. |
| MP-04 | Không tự gộp theo tên; chỉ nối bằng mã đã xác nhận; không tự đổi đơn vị. | Ai duyệt alias sản phẩm và bảng chuyển đổi đơn vị hợp lệ? |
| MP-05 | Import mặc định **all-or-nothing theo sheet đã xác nhận**; batch có thể `partial_success`, sheet phụ thuộc product master/alias phải chờ. | Có cần all-or-nothing toàn batch hoặc nhập một phần trong sheet không? Ai duyệt conflict giữa các sheet? |
| MP-06 | Giữ “mức hàng nên có” của MVP riêng với “lượng phải đặt”. | Khi nào có tồn dùng được, lead time, lịch giao, quy cách và điều kiện đánh giá quyết định nhiều kỳ? |
| MP-07 | Rule/schema trước; LLM chỉ thử nghiệm khi có ca thực tế chưa giải được, gửi metadata/mẫu tối thiểu. | Có dùng LLM không, nhà cung cấp nào, giới hạn dữ liệu gửi đi và đánh giá chất lượng? |
| MP-08 | Lưu nguồn bất biến trong storage local có volume cho demo; giữ metadata/lineage trong PostgreSQL. | Thời hạn lưu/xóa, sao lưu, mã hóa và storage khi triển khai thật. |
| MP-09 | Giới hạn tổng file/sheet/dòng/ô của batch; chưa tự tạo ML snapshot từ ngày mới chỉ có một số SKU. | Ngưỡng tải/thời gian chờ trên máy demo, trigger ML, cutoff/ngày đóng, độ phủ/freshness và target date. |

Đến khi các quyết định ảnh hưởng hợp đồng được chốt, tài liệu sau là **phương án đề xuất**, không phải quyền triển khai migration hoặc API.
