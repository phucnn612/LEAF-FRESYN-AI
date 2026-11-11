# Rà soát hợp đồng dữ liệu (Phase 03 của lộ trình backend)

Tài liệu này ghi kết quả rà soát đợt khảo sát dữ liệu và hợp đồng CSV, gồm bằng chứng đã có, các quyết định Backend và ML cần thống nhất, và những phản biện rút ra khi đối chiếu với mã. Nó thay thế báo cáo rà soát riêng từng nằm ở gốc kho.

> **Trạng thái:** đề xuất để nhóm duyệt, ghi ngày 11/11/2026. Hợp đồng CSV 0.1, Data Contract và ERD đều chưa được duyệt. Mọi con số về dữ liệu nghiên cứu đến từ một mẫu **50 chuỗi của một cửa hàng** (ID 18). Các phép đo do người rà soát chạy trên máy cá nhân được ghi riêng ở mục 4.

**Cách gọi phase.** Lộ trình backend và lộ trình chung đánh số phase khác nhau, nên tài liệu này dùng tiền tố: **BE-03** là "Data exploration" của [lộ trình backend](../06-Lo-trinh/Lo-trinh-backend.md), **Phase 3** là mô-đun C của [lộ trình chung](../06-Lo-trinh/Lo-trinh-tong-the.md). Công việc của BE-03 tương ứng Phase 1 của lộ trình chung.

## 1. Đã làm xong

- Khảo sát một tập con FreshRetailNet-50K tái lập được: **50 chuỗi sản phẩm của một cửa hàng**, gồm 4.500 dòng train và 350 dòng eval.
- Có [Từ điển dữ liệu](Tu-dien-du-lieu.md), [Đặc tả CSV 0.1](Dac-ta-CSV-dau-vao.md), [Kiểm tra chất lượng](Kiem-tra-chat-luong-du-lieu.md) và [Data Contract Backend–ML](../03-Ky-thuat/Data-Contract-Backend-ML.md).
- Có script khảo sát, bộ ánh xạ dữ liệu nguồn, hàm `validate_csv` và tệp mẫu gồm 180 dòng của hai sản phẩm.
- Có [ERD PostgreSQL đề xuất](../03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md) và danh sách điểm lệch giữa ERD và CSV.
- **6 bài kiểm thử của `fresyn_ml` qua.** Bản báo cáo gốc ghi bài kiểm thử đã qua ở lần trước mà không chạy lại. Ngày 11/11/2026 người rà soát chạy lại ở máy cá nhân (Python 3.14.7, Windows): 6 bài qua. CI của `FRESYN-ml` trên `main` cũng xanh.

## 2. Vấn đề còn tồn tại và bằng chứng

| Vấn đề | Bằng chứng và ý nghĩa |
|---|---|
| **Mẫu chưa đại diện cho POS thật** | Cả 4.850 dòng thuộc một cửa hàng trong dữ liệu nghiên cứu. Mẫu không có dòng thiếu, trùng khóa hay đứt ngày; điều này không chứng minh cửa hàng khác cũng sạch. |
| **Chưa xác nhận quy ước hết hàng của POS** | Trong mẫu, tổng cờ `1` từ giờ 06 đến hết giờ 21 khớp `stock_hour6_22_cnt` ở **4.850/4.850 dòng**. Tính thêm giờ 22 thì chỉ 2.654/4.850 dòng khớp. Bằng chứng cho snapshot và mẫu đã khảo sát. |
| **Đơn vị kinh doanh chưa có** | Lượng bán FreshRetailNet đã chuẩn hóa; dữ liệu không có kg hay cái, giá vốn, giá bán. Không suy ra tiền tiết kiệm hay khối lượng thực phẩm. |
| **Tên sản phẩm và dữ liệu giờ chưa khớp ERD** | Nguồn không có tên sản phẩm; CSV cho phép thiếu tên nhưng ERD yêu cầu `dataset_product.name NOT NULL`. CSV cho phép có cờ hết hàng mà thiếu lượng bán giờ, trong khi ERD yêu cầu `sales_hourly.sale_qty NOT NULL`. |
| **Độ chính xác số chưa chốt** | Tổng bán theo giờ và theo ngày chênh tối đa khoảng `1,78e-15` do biểu diễn số. CSV cho sai lệch tối đa `0,000001`; ERD đề xuất `numeric(20,6)` nhưng chưa quy định cách làm tròn trước khi lưu. |
| **Vòng đời dữ liệu và kết quả chưa chốt** | ERD đề xuất bộ dữ liệu active và lượt chạy `succeeded`, nhưng chưa quyết định đầy đủ retry, chạy đồng thời và lượt nào được phục vụ. |

## 3. Mười quyết định Backend và ML cần thống nhất

Phương án in đậm là **đề xuất cho MVP**, chưa được duyệt. Cột cuối nêu liên hệ với các quyết định đã ghi ở [Quyết định kỹ thuật](../03-Ky-thuat/Quyet-dinh-ky-thuat.md).

| # | Quyết định | Phương án và đánh đổi | Đề xuất MVP và ảnh hưởng ERD | Liên hệ |
|---|---|---|---|---|
| 1 | Tên sản phẩm có bắt buộc không? | **A. Cho phép thiếu tên:** nhập được dữ liệu nghiên cứu, giao diện cần cách hiển thị thay thế. B. Bắt buộc tên: dễ hiển thị nhưng phải bổ sung tên giả hoặc từ chối nguồn không có tên. | **Chọn A**; hiển thị mã sản phẩm khi thiếu tên, không lưu mã đó như tên thật. ERD: đổi `dataset_product.name` thành `NULL`. | |
| 2 | Nhận diện sản phẩm qua các lần tải thế nào? | **A. Dùng `(store_id, external_code)` ổn định:** đơn giản, giữ được chi phí; phụ thuộc POS không tái sử dụng mã. B. Mỗi lần tải là sản phẩm mới: tránh ghép nhầm nhưng mất liên kết chi phí và lịch sử. | **Chọn A**, nhưng chặn hoặc yêu cầu đối soát khi cùng mã đổi ý nghĩa hoặc đơn vị; không tự chuyển chi phí. ERD: giữ khóa duy nhất của `product`, chốt quy tắc đối soát. Cần xác nhận từ phía sản phẩm và cửa hàng. | |
| 3 | Đơn vị lượng bán quản lý thế nào? | **A. Bắt buộc đơn vị cho từng sản phẩm:** rõ nghĩa, khớp CSV 0.1; cần xử lý khi đơn vị đổi giữa các lần tải. B. Cho phép thiếu đơn vị: dễ nhận tệp hơn nhưng khó dùng chi phí và so sánh. | **Chọn A**; lưu `normalized` cho dữ liệu nghiên cứu và đơn vị thực tế do POS cung cấp. Không quy đổi tự động. ERD: cân nhắc `dataset_product.unit NOT NULL`. Xem phản biện ở mục 5. | |
| 4 | Nhận tệp thiếu bán giờ hoặc tín hiệu hết hàng không? | **A. Nhận dữ liệu ngày hợp lệ, cảnh báo khả năng xử lý:** nhập được nhiều nguồn; mô-đun A có thể không phục hồi được. B. Bắt buộc đủ dữ liệu giờ và hết hàng: đầu vào rõ hơn nhưng nhiều POS không đáp ứng. | **Chọn A**; giữ ba trạng thái hết hàng: có, không, chưa biết. ERD: giữ `is_stockout NULL`; cân nhắc `sales_hourly.sale_qty NULL` hoặc tách bảng tín hiệu. Không biến thiếu thành `0`. | Sửa [Mô-đun A, mục 7](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md#7-khi-không-đủ-dữ-liệu) |
| 5 | Số giờ hết hàng và thời gian hiểu thế nào? | **A. Giữ cờ giờ và tính tổng theo khoảng đã ghi rõ:** tránh hiểu `[6,22)` là cả ngày. B. Chỉ lưu một tổng ngày: dễ đọc nhưng mất thông tin khoảng giờ. | **Chọn A**; lưu ngày theo lịch cửa hàng, giờ 0 đến 23 và múi giờ IANA; làm rõ giờ mở cửa, ngày đổi giờ và khoảng tính trước khi hỗ trợ POS. ERD: `store.timezone`, `sales_hourly`, cách lưu hoặc suy `sales_daily.stockout_hours`. Xem phản biện 1 ở mục 5. | |
| 6 | Làm tròn và đối soát lượng bán ra sao? | **A. Quy định độ chính xác và làm tròn thống nhất trước khi ghi:** phù hợp `numeric`; cần xử lý khi tổng các giờ sau làm tròn khác ngày. B. Giữ số float: tiện cho ML nhưng khó đối soát chính xác trong cơ sở dữ liệu. | **Ưu tiên A**, giữ `numeric(20,6)` sau khi ML xác nhận đủ chính xác; chốt quy tắc nhập quá 6 chữ số thập phân và so sánh tổng giờ và ngày trước **và sau** chuyển đổi. | |
| 7 | Mỗi CSV là toàn bộ lịch sử hay phần bổ sung? | **A. Mỗi tệp là một bản chụp đầy đủ:** đơn giản, dễ tái lập; cửa hàng phải xuất đủ lịch sử mỗi lần. B. Tệp bổ sung: tiện cho cập nhật nhỏ nhưng cần xử lý trùng, sửa lịch sử và ghép dữ liệu. | **Chọn A cho MVP**; giữ bộ dữ liệu cũ đến khi lượt xử lý bộ mới thành công. Cần xác nhận cách xuất dữ liệu với cửa hàng. | QĐ-07 |
| 8 | Retry và chọn kết quả hiển thị thế nào? | **A. Retry tạo lượt mới:** dễ truy vết; cần lưu thêm lượt và chọn rõ lượt phục vụ. B. Dùng lại lượt cũ: ít bản ghi nhưng khó theo dõi lỗi và retry. | **Chọn A**; chỉ xuất bản kết quả thành công, chốt một lượt active cho mỗi bộ dữ liệu và quy tắc đồng thời trong giao dịch. ERD: `pipeline_run`, `run_product`, có thể thêm `active_run_id`. | |
| 9 | Lưu dự báo và mốc thời gian ML thế nào? | **A. Lưu phân vị theo sản phẩm, ngày đích, phương pháp, mốc dự báo:** đổi chi phí không cần chạy lại mô hình; cần chốt lưới phân vị và metadata. B. Chỉ lưu lượng nhập cuối: ít dữ liệu nhưng khó đổi chi phí và kiểm tra lại. | **Chọn A**; lưu `forecast_origin_date`, phiên bản dữ liệu, mã, cấu hình, phương pháp. ML chốt lưới, cutoff và fallback; kiểm thử chống dùng dữ liệu tương lai ở Phase 2. | QĐ-03 |
| 10 | Ai kiểm tra dữ liệu CSV? | **A. Backend kiểm tra tệp, ML cung cấp hàm kiểm tra nội dung dùng chung:** một bộ quy tắc; backend phụ thuộc gói ML. B. Mỗi bên tự kiểm tra: độc lập nhưng dễ lệch. | **Chọn A**. Phân biệt lỗi khiến tệp bị từ chối với cảnh báo "chưa đủ cho mô hình". Nơi lưu cảnh báo: `run_product.warnings`. Xem phản biện 2 ở mục 5. | QĐ-11 |

Hai nội dung cần thêm ý kiến của **sản phẩm và cửa hàng**, bên cạnh Backend và ML: tính ổn định của mã SKU, và khả năng xuất đủ lịch sử cùng tín hiệu hết hàng từ POS.

## 4. Phép đo bổ sung của người rà soát

Chạy ngày 11/11/2026 trên máy cá nhân, bằng tệp mẫu 180 dòng (hai chuỗi) và hàm `validate_csv` hiện có. Đây là kết quả của một lần chạy trên một máy; cần chạy lại khi sửa mã.

**Cờ hết hàng và lượng bán theo giờ, trên tệp mẫu 180 dòng:**

| Khung giờ | Tỷ lệ dòng có cờ `1` | Lượng bán |
|---|---|---|
| 0 đến 5 giờ | 19% đến 44% | Rất thấp (từ 1,2 đến 8,3 mỗi giờ, cộng trên 180 dòng) |
| 6 đến 21 giờ | 17% đến 38% | Gần như toàn bộ lượng bán |
| 22 và 23 giờ | 41% đến 43% | Rất thấp (2,8 và 4,3) |

Trong khung 6 đến 21 giờ của mẫu này, lượng bán ở các giờ bị đánh dấu hết hàng là 11,0 trên tổng 493,7. Có 92/180 dòng có ít nhất một giờ hết hàng trong khung, và 88 dòng còn hàng cả khung.

**Tốc độ hàm kiểm tra, bảng 200 mặt hàng × 365 ngày (73.000 dòng, đủ 48 cột giờ):**

| Trường hợp | Thời gian | Số lỗi trả về |
|---|---|---|
| Tệp hợp lệ | 45 giây | 0 |
| Tệp sai ở mọi dòng | 24 giây | 73.000 |

**Hàm kiểm tra với tệp kiểu Excel Việt Nam:**

| Tệp | Kết quả |
|---|---|
| Chuẩn, có BOM ở đầu tệp | Hợp lệ |
| Số thập phân dấu phẩy (`2,5`) có ngoặc kép | `invalid_quantity` |
| Ngày kiểu Việt Nam `01/06/2024` | `invalid_date` |
| Tệp phân cách bằng dấu chấm phẩy | `missing_column` cho mọi cột, và `unsupported_column` |
| Tên cột viết hoa (`SALE_QTY`) | `missing_column` và `unsupported_column` |
| `1_000`, `1e3`, `+2` | **Hợp lệ** (đặc tả nói không ghi dấu ngăn nghìn) |

## 5. Phản biện và đề xuất sửa

**Phản biện 1: cờ hết hàng ngoài khung 6 đến 21 giờ có thể làm sai mô-đun A.** Báo cáo gốc dùng con số 2.654/4.850 chỉ để xác nhận khung giờ. Con số đó còn cho biết khoảng **45% dòng (2.196/4.850) có cờ `1` ở giờ 22** (train 2.064/4.500, eval 132/350). Đo trên tệp mẫu ở mục 4 cho thấy cờ `1` nhiều ở ngoài khung nhưng lượng bán ở đó gần như bằng không, nên nhiều khả năng chúng nghĩa là "đóng cửa" hoặc "không theo dõi", không phải hết hàng. Nếu mô-đun A đọc cả 24 cờ, nó sẽ "phục hồi" nhu cầu cho các giờ không bán. Đây là suy luận từ hai chuỗi và từ một con số tổng hợp; cần kiểm lại trên cả mẫu 50 chuỗi.

- Mô-đun A chỉ dùng cờ trong khung giờ bán. Đã ghi vào [Mô-đun A](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md) và [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md).
- Thêm vào [báo cáo chất lượng](Kiem-tra-chat-luong-du-lieu.md) tỷ lệ cờ và lượng bán theo từng giờ trên cả mẫu 50 chuỗi.

**Phản biện 2: hàm kiểm tra quá chậm cho thiết kế "kiểm tra đồng bộ khi tải lên".** [Backend và API](../03-Ky-thuat/Backend-va-API.md) để việc kiểm tra chạy ngay trong yêu cầu tải lên. 45 giây cho 73.000 dòng dễ vượt thời gian chờ của trình duyệt, và tệp sai hàng loạt trả về phản hồi hàng chục nghìn lỗi.

- Viết lại vòng lặp từng dòng thành phép tính theo cột.
- Giới hạn số lỗi trả về (ví dụ 100 lỗi đầu kèm tổng số lỗi).
- Có bài kiểm thử đo thời gian trên bảng cỡ một cửa hàng.

**Phản biện 3: đặc tả và mã lệch nhau.** Đặc tả ghi "không ghi dấu ngăn nghìn" nhưng mã nhận `1_000`. Ký hiệu khoa học (`1e3`) và dấu cộng đứng trước chưa được đặc tả. Cần chốt có cho phép không, rồi sửa mã hoặc đặc tả cho khớp.

**Phản biện 4: người dùng đích có thể bị từ chối ngay tệp đầu tiên.** Excel cài định dạng Việt Nam thường xuất dấu `;`, số thập phân `2,5` và ngày `01/06/2024`. Cả ba đều bị từ chối theo đặc tả 0.1. Không cần đổi đặc tả ngay, nhưng câu hỏi "tệp xuất từ POS thật của cửa hàng trông thế nào" nên đứng đầu danh sách khảo sát ([Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md)).

**Phản biện 5: quyết định 3 (bắt buộc cột đơn vị trên từng dòng) có thể khó với POS thật.** Tệp xuất từ POS thường không có cột đơn vị. Cân nhắc cho người dùng chọn đơn vị theo mặt hàng trên giao diện thay vì bắt buộc trong tệp. Cần khảo sát để biết.

**Phản biện 6: mẫu thiên lệch.** Chọn cửa hàng có nhiều sản phẩm nhất là chọn một cửa hàng lớn, không điển hình, và quy ước khung 6 đến 21 giờ mới được xác nhận trên một cửa hàng. Lấy thêm một mẫu nhỏ trải trên khoảng 10 cửa hàng cho biết quy ước này có đúng chung không với chi phí thấp.

## 6. Việc cần làm tiếp

Phase 04 của lộ trình backend là giai đoạn thảo luận và hoàn thiện schema, nên không cần schema đã được duyệt để bắt đầu.

- [x] Có kết quả khảo sát, giới hạn mẫu và nguồn dữ liệu để đối chiếu.
- [x] Có hợp đồng CSV, Data Contract và ERD ở dạng đề xuất.
- [x] Có danh sách khác biệt cụ thể giữa hợp đồng CSV và ERD.
- [ ] Backend và ML cùng rà soát các đề xuất; ghi người chịu trách nhiệm và các vấn đề cần hỏi sản phẩm và cửa hàng.
- [ ] Kiểm tra lại các giả định cần dữ liệu POS thật; mục nào chưa xác minh được ghi rõ là giả định của MVP.
- [ ] Sửa `validate_csv`: viết lại theo phép tính cột, giới hạn số lỗi trả về, thêm bài đo thời gian (phản biện 2).
- [ ] Chốt quy tắc cho `1_000`, `1e3`, `+2` và sửa mã hoặc đặc tả (phản biện 3).
- [ ] Đo cờ và lượng bán theo giờ trên cả mẫu 50 chuỗi và một mẫu nhiều cửa hàng; ghi vào báo cáo chất lượng (phản biện 1 và 6).
- [ ] Trong BE-04: cập nhật thống nhất hợp đồng CSV, Data Contract, các quyết định kỹ thuật và ERD theo kết quả thảo luận.
- [ ] **Để kết thúc BE-04 và bắt đầu BE-05:** nhóm phê duyệt schema và hợp đồng, đồng thời xử lý các vấn đề còn mở có ảnh hưởng tới migration.

Trạng thái phase ghi ở [bảng theo dõi](../06-Lo-trinh/Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái), không ghi lại ở đây (đề xuất [QĐ-12](../03-Ky-thuat/Quyet-dinh-ky-thuat.md)).
