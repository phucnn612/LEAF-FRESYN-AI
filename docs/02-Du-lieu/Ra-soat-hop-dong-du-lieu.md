# Rà soát hợp đồng dữ liệu (Phase 03 của lộ trình backend)

Tài liệu này ghi kết quả rà soát đợt khảo sát dữ liệu và hợp đồng CSV, gồm bằng chứng đã có, các quyết định MVP của nhóm, và những phản biện rút ra khi đối chiếu với mã. Nó thay thế báo cáo rà soát riêng từng nằm ở gốc kho.

> **Trạng thái:** nhóm FRESYN đã duyệt hợp đồng CSV 0.1 và các lựa chọn MVP ngày 11/11/2026. Duyệt migration còn phụ thuộc việc đối chiếu ERD với ca trình diễn và backtest. Mọi con số về dữ liệu nghiên cứu đến từ một mẫu **50 chuỗi của một cửa hàng** (ID 18). Các phép đo do người rà soát chạy trên máy cá nhân được ghi riêng ở mục 4.

**Cách gọi phase.** Lộ trình backend và lộ trình chung đánh số phase khác nhau, nên tài liệu này dùng tiền tố: **BE-03** là "Data exploration" của [lộ trình backend](../06-Lo-trinh/Lo-trinh-backend.md), **Phase 3** là mô-đun C của [lộ trình chung](../06-Lo-trinh/Lo-trinh-tong-the.md). Công việc của BE-03 tương ứng Phase 1 của lộ trình chung.

## 1. Đã làm xong

- Khảo sát một tập con FreshRetailNet-50K tái lập được: **50 chuỗi sản phẩm của một cửa hàng**, gồm 4.500 dòng train và 350 dòng eval.
- Có [Từ điển dữ liệu](Tu-dien-du-lieu.md), [Đặc tả CSV 0.1](Dac-ta-CSV-dau-vao.md), [Kiểm tra chất lượng](Kiem-tra-chat-luong-du-lieu.md) và [Data Contract Backend–ML](../03-Ky-thuat/Data-Contract-Backend-ML.md).
- Có script khảo sát, bộ ánh xạ dữ liệu nguồn, hàm `validate_csv` và tệp mẫu gồm 180 dòng của hai sản phẩm.
- Có [ERD PostgreSQL đề xuất](../03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md) và danh sách điểm lệch giữa ERD và CSV.
- **6 bài kiểm thử của `fresyn_ml` qua.** Bản báo cáo gốc ghi bài kiểm thử đã qua ở lần trước mà không chạy lại. Ngày 11/11/2026 người rà soát chạy lại ở máy cá nhân (Python 3.14.7, Windows): 6 bài qua. CI của `FRESYN-ml` trên `main` cũng xanh.

## 2. Hiện trạng ghi nhận trước khi nhóm duyệt MVP

| Vấn đề | Bằng chứng và ý nghĩa |
|---|---|
| **Mẫu chưa đại diện cho POS thật** | Cả 4.850 dòng thuộc một cửa hàng trong dữ liệu nghiên cứu. Mẫu không có dòng thiếu, trùng khóa hay đứt ngày; điều này không chứng minh cửa hàng khác cũng sạch. |
| **Chưa xác nhận quy ước hết hàng của POS** | Trong mẫu, tổng cờ `1` từ giờ 06 đến hết giờ 21 khớp `stock_hour6_22_cnt` ở **4.850/4.850 dòng**. Tính thêm giờ 22 thì chỉ 2.654/4.850 dòng khớp. Bằng chứng cho snapshot và mẫu đã khảo sát. |
| **Đơn vị kinh doanh chưa có** | Lượng bán FreshRetailNet đã chuẩn hóa; dữ liệu không có kg hay cái, giá vốn, giá bán. Không suy ra tiền tiết kiệm hay khối lượng thực phẩm. |
| **Tên sản phẩm và dữ liệu giờ chưa khớp ERD** | Nguồn không có tên sản phẩm; CSV cho phép thiếu tên nhưng ERD yêu cầu `dataset_product.name NOT NULL`. CSV cho phép có cờ hết hàng mà thiếu lượng bán giờ, trong khi ERD yêu cầu `sales_hourly.sale_qty NOT NULL`. |
| **Độ chính xác số chưa chốt** | Tổng bán theo giờ và theo ngày chênh tối đa khoảng `1,78e-15` do biểu diễn số. CSV cho sai lệch tối đa `0,000001`; ERD đề xuất `numeric(20,6)` nhưng chưa quy định cách làm tròn trước khi lưu. |
| **Vòng đời dữ liệu và kết quả chưa chốt** | ERD đề xuất bộ dữ liệu active và lượt chạy `succeeded`, nhưng chưa quyết định đầy đủ retry, chạy đồng thời và lượt nào được phục vụ. |

<a id="3-mười-quyết-định-backend-và-ml-cần-thống-nhất"></a>

## 3. Mười quyết định Backend và ML dùng cho MVP

| Nội dung | Phương án nhóm duyệt ngày 11/11/2026 |
|---|---|
| 1. Tên sản phẩm | Cho phép thiếu tên. Giao diện hiển thị mã nếu thiếu, giữ tên trống trong dữ liệu. |
| 2. Mã sản phẩm | Dùng cặp cửa hàng và mã POS. Khi phát hiện mã đổi đơn vị hoặc được tái sử dụng, đối soát trước khi kế thừa chi phí. |
| 3. Đơn vị | Mỗi dòng có `quantity_unit`, một đơn vị cho mỗi mã trong cùng bản chụp. `normalized` dành riêng cho nghiên cứu. |
| 4. Tệp chỉ có doanh số ngày | Nhận dữ liệu ngày hợp lệ. Giữ cờ giờ ba trạng thái và phát cảnh báo khi thiếu tín hiệu phục hồi. |
| 5. Giờ bán | Lưu ngày theo lịch cửa hàng, giữ cờ theo giờ. Với mẫu cửa hàng 18 dùng 06 đến hết 21. Mở rộng quy ước sau khi đo trên nhiều cửa hàng. Với POS thật cần xác minh giờ bán và quy ước ghi cờ. |
| 6. Số lượng | Kiểm tra chênh lệch tổng giờ/ngày trước làm tròn bằng số thập phân với sai số tuyệt đối `0.000001`. Lưu sáu chữ số lẻ trong `numeric(20,6)`, tính cả sai số làm tròn của 24 giờ và ngày khi đối soát sau lưu. |
| 7. Bản chụp | Mỗi CSV là toàn bộ lịch sử của một cửa hàng. Giữ bộ đang dùng cho đến khi bộ mới xử lý thành công. |
| 8. Chạy lại | Tạo lượt mới, giữ lịch sử lỗi. Mỗi cửa hàng chỉ có một lượt xử lý tại một thời điểm. Chuyển bộ dữ liệu và lượt thành công cùng giao dịch sau khi ghi đủ kết quả. |
| 9. Dự báo | Lưu các phân vị theo mặt hàng, ngày gốc, ngày đích, phương pháp và lượt chạy. Dùng cùng lưới khi so sánh. ML chọn lưới và ngưỡng đủ lịch sử bằng backtest theo thời gian. |
| 10. Kiểm tra CSV | Backend kiểm tra an toàn tệp. Dữ liệu/ML duy trì quy tắc nội dung tại `fresyn_ml.data.validate_csv`. Trả tổng lỗi và tối đa 100 lỗi chi tiết. Đo lại hiệu năng trước tích hợp đồng bộ. |

Chi tiết hành vi và ca nghiệm thu nằm trong [CSV 0.1](Dac-ta-CSV-dau-vao.md) và [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md). Cách cửa hàng giữ mã SKU, xuất toàn bộ lịch sử và ghi hết hàng cần xác minh bằng tệp POS thật.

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

**Đo lại sau khi sửa hàm, ngày 12/11/2026** (Python 3.14.7, Windows, cùng cỡ bảng 200 mặt hàng × 365 ngày, đủ 48 cột giờ, lấy lần nhanh nhất trong 3 lần chạy). Hàm mới tính theo cột, chỉ dùng `Decimal` cho các dòng có chênh lệch tổng giờ/ngày sát ngưỡng `0.000001`.

| Trường hợp | Bản cũ (cùng máy) | Bản mới | Kết quả bản mới |
|---|---|---|---|
| Tệp hợp lệ | 52,0 giây | 0,42 giây | `total_errors = 0` |
| Tệp sai ở mọi dòng (`sale_qty = -1`) | 42,4 giây | 0,33 giây | `total_errors = 73.000`, 100 chi tiết |

Trên 300 bảng sinh ngẫu nhiên từ tệp mẫu (đổi ô, thêm dòng trùng), bản mới trả cùng tập lỗi với bản cũ, trừ thay đổi có chủ ý về `1_000`, `1e3`, `+2`. Kiểm thử `test_store_sized_table_validates_quickly` giữ ngưỡng 15 giây cho bảng 73.080 dòng.

**Giới hạn chờ của API chưa được chốt** trong tài liệu nào. Với mức dưới 1 giây cho một cửa hàng một năm, kiểm tra nội dung không phải lý do để bỏ kiểm tra đồng bộ. Thời gian đọc tệp và ghi cơ sở dữ liệu chưa được đo; Backend đặt giới hạn chờ ở Phase 7 theo [Backend và API](../03-Ky-thuat/Backend-va-API.md).

**Bổ sung từ BE-06 ngày 12/11/2026:** trên macOS ARM64/Python 3.14.7,
CSV tổng hợp 73.000 dòng đủ 53 cột được đo ba lần: đọc + validate/adapter hợp lệ
trung vị 2,592 giây; tệp `sale_qty=-1` mọi dòng trung vị 0,262 giây, đếm đủ
73.000 lỗi và giới hạn 100 chi tiết. Một lần import PostgreSQL 17.11 tới commit
mất 28,486 giây, ghi 73.000 hàng ngày và 1.752.000 hàng giờ. Phép đo này bổ sung
phần đọc/ghi còn thiếu ở nhận xét trước; không so trực tiếp thời gian với máy
Windows ở trên. Timeout API vẫn do BE-07 chốt theo toàn bộ import. Xem
[script, cách đo và giới hạn](../../FRESYN-backend/BE-06-handoff.md#đo-73000-dòng).

**Hàm kiểm tra với tệp kiểu Excel Việt Nam:**

| Tệp | Kết quả |
|---|---|
| Chuẩn, có BOM ở đầu tệp | Hợp lệ |
| Số thập phân dấu phẩy (`2,5`) có ngoặc kép | `invalid_quantity` |
| Ngày kiểu Việt Nam `01/06/2024` | `invalid_date` |
| Tệp phân cách bằng dấu chấm phẩy | `missing_column` cho mọi cột, và `unsupported_column` |
| Tên cột viết hoa (`SALE_QTY`) | `missing_column` và `unsupported_column` |
| `1_000`, `1e3`, `+2` | Mã tại lần đo chấp nhận cả ba. Đã sửa ngày 12/11/2026: cả ba trả `invalid_quantity`. |

## 5. Phản biện và đề xuất sửa

Các ghi nhận dưới đây xuất phát từ lần rà soát trước khi nhóm chốt MVP. Mục 3 ghi lựa chọn đã duyệt, mục 6 theo dõi công việc còn lại.

**Phản biện 1: cờ hết hàng ngoài khung 6 đến 21 giờ có thể làm sai mô-đun A.** Báo cáo gốc dùng con số 2.654/4.850 chỉ để xác nhận khung giờ. Con số đó còn cho biết khoảng **45% dòng (2.196/4.850) có cờ `1` ở giờ 22** (train 2.064/4.500, eval 132/350). Đo trên tệp mẫu ở mục 4 cho thấy cờ `1` nhiều ở ngoài khung nhưng lượng bán ở đó gần như bằng không, nên nhiều khả năng chúng nghĩa là "đóng cửa" hoặc "không theo dõi", không phải hết hàng. Nếu mô-đun A đọc cả 24 cờ, nó sẽ "phục hồi" nhu cầu cho các giờ không bán. Đây là suy luận từ hai chuỗi và từ một con số tổng hợp; cần kiểm lại trên cả mẫu 50 chuỗi.

- Mô-đun A chỉ dùng cờ trong khung giờ bán. Đã ghi vào [Mô-đun A](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md) và [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md).
- Thêm vào [báo cáo chất lượng](Kiem-tra-chat-luong-du-lieu.md) tỷ lệ cờ và lượng bán theo từng giờ trên cả mẫu 50 chuỗi.
- **Kết quả đo ngày 12/11/2026** trên mẫu 50 chuỗi và mẫu 10 cửa hàng: khung 06–21 khớp `stock_hour6_22_cnt` ở mọi dòng của 11 cửa hàng. Tuy vậy, lượng bán ngoài khung chiếm 4,5–7,5%, không gần bằng không như trên hai chuỗi, và khoảng 20% số đó rơi vào giờ có cờ `1`. Cách hiểu "đóng cửa" không được ủng hộ. Quyết định chỉ dùng cờ 06–21 vẫn giữ, với lý do là khung này có căn cứ đối chiếu. Chi tiết ở [báo cáo chất lượng](Kiem-tra-chat-luong-du-lieu.md#cờ-hết-hàng-và-lượng-bán-theo-giờ).

**Phản biện 2: hàm kiểm tra quá chậm cho thiết kế "kiểm tra đồng bộ khi tải lên".** [Backend và API](../03-Ky-thuat/Backend-va-API.md) để việc kiểm tra chạy ngay trong yêu cầu tải lên. 45 giây cho 73.000 dòng dễ vượt thời gian chờ của trình duyệt, và tệp sai hàng loạt trả về phản hồi hàng chục nghìn lỗi.

- Viết lại vòng lặp từng dòng thành phép tính theo cột.
- Trả tổng số lỗi và tối đa 100 lỗi chi tiết.
- Có bài kiểm thử đo thời gian trên bảng cỡ một cửa hàng.

**Phản biện 3: đặc tả và mã lệch nhau.** Đặc tả ghi "không ghi dấu ngăn nghìn" nhưng mã nhận `1_000`. Tại thời điểm rà soát, đặc tả còn thiếu quy tắc cho `1e3` và `+2`. CSV 0.1 đã duyệt yêu cầu báo lỗi cho cả ba dạng, cần sửa mã.

**Phản biện 4: người dùng đích có thể bị từ chối ngay tệp đầu tiên.** Excel cài định dạng Việt Nam thường xuất dấu `;`, số thập phân `2,5` và ngày `01/06/2024`. Cả ba đều bị từ chối theo đặc tả 0.1. Không cần đổi đặc tả ngay, nhưng câu hỏi "tệp xuất từ POS thật của cửa hàng trông thế nào" nên đứng đầu danh sách khảo sát ([Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md)).

**Phản biện 5: quyết định 3 (bắt buộc cột đơn vị trên từng dòng) có thể khó với POS thật.** Tệp xuất từ POS thường không có cột đơn vị. MVP giữ cột đơn vị bắt buộc. Khảo sát tệp xuất thật trước khi xem xét thêm bước gán đơn vị khi nhập.

**Phản biện 6: mẫu thiên lệch.** Chọn cửa hàng có nhiều sản phẩm nhất là chọn một cửa hàng lớn, không điển hình, và quy ước khung 6 đến 21 giờ mới được xác nhận trên một cửa hàng. Lấy thêm một mẫu nhỏ trải trên khoảng 10 cửa hàng cho biết quy ước này có đúng chung không với chi phí thấp.

## 6. Việc cần làm tiếp

- [x] Ghi nhận giới hạn của mẫu nghiên cứu, phép đo ban đầu và các chỗ lệch giữa hợp đồng CSV và bản thảo ERD.
- [x] Nhóm duyệt CSV 0.1, hợp đồng Backend–ML và các quy tắc MVP tại mục 3.
- [x] Dữ liệu/ML sửa `validate_csv` cho đúng quy tắc số, đếm đủ lỗi và chỉ giữ tối đa 100 chi tiết. Chạy lại hai ca hiệu năng ở mục 4 (xong ngày 12/11/2026, dưới 0,5 giây mỗi ca). Backend chốt giới hạn chờ của API ở Phase 7.
- [x] Dữ liệu/ML đo cờ và lượng bán theo từng giờ trên cả mẫu 50 chuỗi và mẫu nhiều cửa hàng. Ghi phạm vi và kết quả vào [báo cáo chất lượng](Kiem-tra-chat-luong-du-lieu.md) (xong ngày 12/11/2026, mẫu 10 cửa hàng cũng xử lý luôn phản biện 6).
- [ ] Nhóm sản phẩm xác minh mã, đơn vị, định dạng xuất, giờ bán và tín hiệu hết hàng tại [khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).
- [ ] Backend và ML rà từng bảng của ERD theo ca trình diễn và backtest đã cam kết. Kiểm tra ngày có 24 lượng lẻ qua một lần ghi/đọc và ca tải bộ mới thất bại vẫn xem được lượt cũ. Ghi kết quả duyệt lược đồ trước khi chuyển BE-05.

Trạng thái phase nằm ở [bảng theo dõi](../06-Lo-trinh/Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái).
