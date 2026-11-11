# Báo cáo rà soát Phase 03

**Phase 03 đã có đủ tài liệu và dữ liệu mẫu để Backend và ML bắt đầu rà soát schema ở Phase 04.** Các tài liệu hiện vẫn là đề xuất chờ nhóm duyệt. Theo [lộ trình backend](docs/06-Lo-trinh/Lo-trinh-backend.md), việc **duyệt schema là kết quả của Phase 04**; sau đó mới bắt đầu Phase 05 để triển khai database.

## 1. Những gì đã hoàn thành

- Khảo sát một tập con FreshRetailNet-50K có thể tái lập: **50 chuỗi sản phẩm của một cửa hàng**, gồm 4.500 dòng train và 350 dòng eval.
- Có [Data Dictionary](docs/02-Du-lieu/Tu-dien-du-lieu.md), [CSV Contract 0.1](docs/02-Du-lieu/Dac-ta-CSV-dau-vao.md), [báo cáo chất lượng](docs/02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md) và [Data Contract Backend–ML](docs/03-Ky-thuat/Data-Contract-Backend-ML.md).
- Có script khảo sát, bộ ánh xạ dữ liệu nguồn, hàm kiểm tra CSV và fixture gồm **180 dòng của hai sản phẩm**. Tài liệu ghi nhận 6 test ML đã qua trong lần kiểm tra trước; không chạy lại test trong lần rà soát này.
- Có [ERD PostgreSQL đề xuất](docs/03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md) và danh sách các điểm cần sửa hoặc quyết định trước migration.

## 2. Vấn đề còn tồn tại và bằng chứng

| Vấn đề | Bằng chứng và ý nghĩa |
|---|---|
| **Mẫu chưa đại diện cho POS thật** | Cả 4.850 dòng thuộc một cửa hàng trong dataset nghiên cứu. Mẫu không có dòng thiếu, trùng khóa hay đứt ngày; điều này không chứng minh dữ liệu các cửa hàng khác cũng sạch. |
| **Chưa xác nhận quy ước hết hàng của POS** | Trong mẫu, tổng cờ `1` từ giờ 06 đến hết giờ 21 khớp `stock_hour6_22_cnt` ở **4.850/4.850 dòng**. Nếu tính thêm giờ 22, chỉ 2.654/4.850 dòng khớp. Đây là bằng chứng cho snapshot và mẫu đã khảo sát. |
| **Đơn vị kinh doanh chưa có** | Lượng bán FreshRetailNet đã chuẩn hóa; dataset không cung cấp kg/cái, giá vốn hay giá bán. Không thể suy ra tiền tiết kiệm hoặc khối lượng thực phẩm từ fixture. |
| **Tên sản phẩm và dữ liệu giờ chưa khớp ERD** | Nguồn không có tên sản phẩm; CSV cho phép thiếu tên nhưng ERD yêu cầu `dataset_product.name NOT NULL`. CSV cũng cho phép có cờ hết hàng mà thiếu lượng bán giờ, trong khi ERD yêu cầu `sales_hourly.sale_qty NOT NULL`. |
| **Độ chính xác số chưa được chốt** | Tổng bán theo giờ và theo ngày chênh tối đa khoảng `1,78e-15` trong mẫu do biểu diễn số. CSV cho sai lệch tối đa `0,000001`; ERD đề xuất `numeric(20,6)`, nhưng chưa quy định cách làm tròn trước khi lưu. |
| **Vòng đời dữ liệu và kết quả chưa chốt** | ERD đề xuất bộ dữ liệu active và lượt chạy `succeeded`, nhưng chưa quyết định đầy đủ retry, chạy đồng thời và lượt kết quả nào được phục vụ. Dataset không trả lời được các câu hỏi vận hành này. |

Bằng chứng chi tiết và cách chọn mẫu nằm trong [báo cáo chất lượng dữ liệu](docs/02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md). Chưa có mẫu CSV POS thật để xác nhận các giả định vận hành.

## 3. Quyết định Backend và ML cần thống nhất

Các phương án in đậm là **đề xuất cho MVP**, chưa phải quyết định đã được duyệt.

| Quyết định | Phương án và đánh đổi | Đề xuất MVP và ảnh hưởng ERD |
|---|---|---|
| **1. Tên sản phẩm có bắt buộc không?** | **A. Cho phép thiếu tên:** nhập được dữ liệu nghiên cứu; giao diện phải có cách hiển thị thay thế. B. Bắt buộc tên: dễ hiển thị, nhưng phải bổ sung tên giả hoặc từ chối nguồn không có tên. | **Chọn A**; hiển thị mã sản phẩm khi thiếu tên, không lưu mã đó như tên thật. **ERD:** đổi `dataset_product.name` thành `NULL`. |
| **2. Nhận diện sản phẩm qua các lần tải thế nào?** | **A. Dùng `(store_id, external_code)` ổn định:** đơn giản, giữ được chi phí; phụ thuộc POS không tái sử dụng mã. B. Xem mỗi lần tải là sản phẩm mới: tránh ghép nhầm, nhưng mất liên kết chi phí và lịch sử. | **Chọn A**, nhưng chặn hoặc yêu cầu đối soát khi cùng mã đổi ý nghĩa hoặc đơn vị; không tự chuyển chi phí. **ERD:** giữ khóa duy nhất của `product`, chốt quy tắc đối soát với `dataset_product` và `cost_setting`. Cần thêm xác nhận từ phía sản phẩm/cửa hàng. |
| **3. Đơn vị lượng bán được quản lý thế nào?** | **A. Bắt buộc đơn vị cho từng sản phẩm trong bộ dữ liệu:** rõ nghĩa và khớp CSV 0.1; cần xử lý khi đơn vị thay đổi giữa các lần tải. B. Cho phép thiếu đơn vị: dễ nhận tệp hơn, nhưng khó dùng chi phí và so sánh kết quả. | **Chọn A**; lưu `normalized` cho dữ liệu nghiên cứu và đơn vị thực tế do POS cung cấp. Không quy đổi tự động; chỉ dùng chi phí khi đơn vị phù hợp. **ERD:** cân nhắc `dataset_product.unit NOT NULL` và quy tắc kiểm tra thay đổi đơn vị qua dataset. |
| **4. Nhận tệp thiếu bán giờ hoặc tín hiệu hết hàng không?** | **A. Nhận dữ liệu ngày hợp lệ, cảnh báo khả năng xử lý:** nhập được nhiều nguồn; mô-đun A có thể không phục hồi được. B. Bắt buộc đủ dữ liệu giờ và hết hàng: đầu vào mô hình rõ hơn, nhưng nhiều POS có thể không đáp ứng. | **Chọn A**; giữ ba trạng thái hết hàng: có, không, chưa biết. Nếu CSV có cờ hết hàng nhưng thiếu bán giờ, cần biểu diễn được trường hợp đó. **ERD:** giữ `is_stockout NULL`; cân nhắc `sales_hourly.sale_qty NULL` hoặc tách bảng tín hiệu. Không biến thiếu thành `0`. |
| **5. Số giờ hết hàng và thời gian được hiểu thế nào?** | **A. Giữ cờ giờ và tính tổng theo khoảng đã ghi rõ:** tránh hiểu nhầm `[6,22)` là cả ngày; cần lưu hoặc quản lý quy ước nguồn. B. Chỉ lưu một tổng ngày: dễ đọc, nhưng mất thông tin khoảng giờ và khó so sánh. | **Chọn A**; lưu ngày theo lịch cửa hàng, giờ 0–23 và timezone IANA; làm rõ giờ mở cửa, ngày đổi giờ và khoảng tính trước khi hỗ trợ POS. **ERD:** `store.timezone`, `sales_hourly` và cách lưu hoặc suy ra `sales_daily.stockout_hours` cần được chốt. |
| **6. Làm tròn và đối soát lượng bán ra sao?** | **A. Quy định độ chính xác và làm tròn thống nhất trước khi ghi:** phù hợp `numeric`; cần xử lý trường hợp tổng các giờ sau làm tròn khác ngày. B. Giữ số float: thuận tiện cho ML, nhưng khó bảo đảm đối soát chính xác trong database. | **Ưu tiên A**, giữ đề xuất `numeric(20,6)` sau khi ML xác nhận đủ chính xác; chốt quy tắc nhập quá 6 chữ số thập phân và so sánh tổng giờ/ngày trước **và sau** chuyển đổi. **ERD:** kiểu số, ràng buộc và quy tắc ghi cho `sales_daily`/`sales_hourly`. |
| **7. Mỗi CSV là toàn bộ lịch sử hay phần bổ sung?** | **A. Mỗi tệp là một bản chụp đầy đủ:** đơn giản, dễ tái lập từng lượt; cửa hàng phải xuất đủ lịch sử mỗi lần. B. Tệp bổ sung: thuận tiện cho cập nhật nhỏ, nhưng cần xử lý trùng, sửa lịch sử và ghép dữ liệu. | **Chọn A cho MVP** theo QĐ-07 đang đề xuất; giữ dataset cũ đến khi lượt xử lý bộ mới thành công. Cần xác nhận cách xuất dữ liệu với cửa hàng. **ERD:** `dataset`, `is_active`, khóa dữ liệu theo dataset và giao dịch chuyển active. |
| **8. Retry và chọn kết quả hiển thị thế nào?** | **A. Retry tạo run mới:** dễ truy vết từng lần; cần lưu thêm lượt và chọn rõ run phục vụ. B. Dùng lại run cũ: ít bản ghi hơn, nhưng khó theo dõi lịch sử lỗi và retry. | **Chọn A**; chỉ xuất bản kết quả thành công, chốt một run active cho dataset và quy tắc đồng thời trong giao dịch. **ERD:** `pipeline_run`, `run_product` và khả năng bổ sung tham chiếu `active_run_id`. |
| **9. Lưu dự báo và mốc thời gian ML thế nào?** | **A. Lưu phân vị theo sản phẩm, ngày đích, phương pháp và mốc dự báo:** đổi chi phí mà không chạy lại mô hình; cần chốt lưới phân vị và metadata. B. Chỉ lưu lượng nhập cuối cùng: ít dữ liệu hơn, nhưng khó thay đổi chi phí và kiểm tra lại kết quả. | **Chọn A**; lưu `forecast_origin_date`, phiên bản dữ liệu/mã/cấu hình và phương pháp. ML cần chốt lưới, cutoff và fallback; test chống dùng dữ liệu tương lai ở Phase 2. **ERD:** `forecast_quantile`, khóa của bảng và metadata trong `pipeline_run`. |
| **10. Ai kiểm tra dữ liệu CSV?** | **A. Backend kiểm tra tệp, ML cung cấp hàm kiểm tra nội dung dùng chung:** một bộ quy tắc; backend phụ thuộc gói ML. B. Mỗi bên tự kiểm tra: độc lập triển khai, nhưng dễ lệch quy tắc. | **Chọn A** theo QĐ-11 đang đề xuất. Phân biệt lỗi khiến tệp bị từ chối với cảnh báo dữ liệu chưa đủ cho mô hình. **ERD:** ảnh hưởng gián tiếp đến dữ liệu được phép ghi; cần chốt nơi lưu cảnh báo, hiện đề xuất ở `run_product.warnings`. |

Hai nội dung cần thêm ý kiến **Sản phẩm/cửa hàng** bên cạnh Backend và ML là tính ổn định của mã SKU, cũng như khả năng xuất đầy đủ lịch sử và tín hiệu hết hàng từ POS.

## 4. Checklist bắt đầu Phase 04

Phase 04 là giai đoạn **thảo luận và hoàn thiện schema**, vì vậy không cần đòi schema đã được phê duyệt trước khi bắt đầu.

- [x] Có kết quả khảo sát, giới hạn mẫu và nguồn dữ liệu để đối chiếu.
- [x] Có CSV Contract, Data Contract và ERD ở dạng đề xuất.
- [x] Có danh sách khác biệt cụ thể giữa CSV Contract và ERD.
- [ ] Backend và ML cùng rà soát các đề xuất; ghi người chịu trách nhiệm và các vấn đề cần hỏi Sản phẩm/cửa hàng.
- [ ] Kiểm tra lại các giả định cần dữ liệu POS thật; mục nào chưa xác minh được phải ghi rõ là giả định của MVP.
- [ ] Trong Phase 04, cập nhật thống nhất CSV Contract, Data Contract, các quyết định kỹ thuật và ERD theo kết quả thảo luận.
- [ ] **Để kết thúc Phase 04 và bắt đầu Phase 05:** nhóm phê duyệt schema và contract, đồng thời xử lý các vấn đề còn mở có ảnh hưởng tới migration.

Tại thời điểm rà soát, repo sạch trên nhánh `feat/data-contract-exploration`; lần rà soát chỉ đọc và phân tích.
