# Pipeline học máy

> **Trạng thái ngày 12/11/2026:** đã có validator, mô-đun A/B/C, backtest và `run_pipeline` trong `fresyn_ml`; Backend BE-08 gọi ML thật và sở hữu giao dịch công bố. `simulate_costs`/API scenarios vẫn hoãn. Cấu hình hiện hành ở `FRESYN-ml/configs/`; trạng thái review ở [Lộ trình backend](../06-Lo-trinh/Lo-trinh-backend.md).

Tài liệu này mô tả phần chung của pipeline. Chi tiết từng mô-đun ở [Mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md), [Mô-đun B](Mo-dun-B-Du-bao-nhu-cau.md), [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md).

## 1. Ba khái niệm phải phân biệt

Mọi người làm ở phần này cần dùng đúng ba từ sau, vì nhầm chúng là nguồn lỗi chính của bài toán:

| Khái niệm | Là gì | Tính chất |
|---|---|---|
| **Lượng bán quan sát** | Số đã bán, đọc từ sổ. | Số đo. Khi hết hàng, nó **thấp hơn** nhu cầu thật. |
| **Nhu cầu phục hồi** | Ước lượng số khách muốn mua trong một ngày **đã qua**, gồm cả phần bị bỏ lỡ vì hết hàng. Kết quả của A. | Ước lượng, có bất định. Không có giao dịch nào để đối chiếu. Luôn ≥ lượng bán quan sát. |
| **Nhu cầu dự báo** | Ước lượng nhu cầu của một ngày **chưa tới**, cho dưới dạng nhiều mức phân vị. Kết quả của B. | Ước lượng, có bất định. |

Ví dụ: cửa hàng bán hết 30 túi rau lúc 16 giờ. Lượng bán quan sát là 30. Nếu thường thì 75% lượng mua diễn ra trước 16 giờ, nhu cầu phục hồi là 30 ÷ 0,75 = 40. Nhu cầu dự báo cho ngày mai là chuyện khác, do B tính từ nhiều ngày như vậy.

## 2. Hai bối cảnh dùng chung một bộ mã

| | Nghiên cứu ngoại tuyến | Trong ứng dụng |
|---|---|---|
| Dữ liệu | FreshRetailNet-50K (nhiều cửa hàng) | Tệp CSV của một cửa hàng |
| Mục đích | Chọn phương pháp, siêu tham số, đặc trưng. Tạo số liệu cho báo cáo. | Tạo gợi ý nhập cho ngày mai. |
| Chạy bằng | Script trong `FRESYN-ml/scripts/`, notebook | Backend gọi hàm của `fresyn_ml` |
| Kết quả | Tệp cấu hình mô hình, bảng và hình trong `FRESYN-ml/reports/` | Các dòng trong cơ sở dữ liệu |

Cả hai gọi **cùng các hàm** trong `fresyn_ml`. Nhờ vậy cách phục hồi và dự báo được đánh giá trong nghiên cứu chính là cách chạy trong ứng dụng.

## 3. Bản đồ gói `fresyn_ml`

| Gói con | Trách nhiệm | Nhận | Trả |
|---|---|---|---|
| `data` | Đọc dữ liệu (Parquet nghiên cứu hoặc bảng từ backend), đổi về một bộ tên cột chung, kiểm tra dữ liệu theo hợp đồng bằng một hàm dùng chung cho nghiên cứu và backend (xem [QĐ-11](Quyet-dinh-ky-thuat.md)). | Tệp hoặc DataFrame thô | Bảng bán theo giờ, bảng bán theo ngày |
| `recovery` | Mô-đun A. | Bảng theo giờ | Bảng nhu cầu phục hồi theo ngày |
| `features` | Tạo đặc trưng cho B từ lịch sử. | Bảng nhu cầu phục hồi, bảng theo ngày | Bảng đặc trưng, mỗi dòng một cặp mặt hàng và ngày đích |
| `forecast` | Mô-đun B: huấn luyện, dự báo phân vị, lưu và nạp mô hình. | Bảng đặc trưng | Bảng phân vị |
| `decision` | Mô-đun C. | Dãy phân vị, chi phí | Lượng nhập |
| `evaluation` | Giả lập hết hàng, backtest, các chỉ số, chi phí mô phỏng. | Dự báo và giá trị thực | Bảng chỉ số |

Thứ tự chạy: `data` → `recovery` → `features` → `forecast` → `decision`. Không gói nào đọc ghi cơ sở dữ liệu hay biết về HTTP.

```mermaid
flowchart TD
    IN["Bán theo giờ + trạng thái hàng theo giờ"] --> A["A. recovery<br/>phục hồi nhu cầu từng ngày đã qua"]
    A --> R["Nhu cầu phục hồi theo ngày"]
    R --> F["features<br/>biến trễ, trung bình trượt, lịch"]
    CTX["Ngày trong tuần, lễ, khuyến mãi"] --> F
    F --> TR["B. forecast: huấn luyện<br/>một mô hình cho mỗi mức phân vị"]
    TR --> Q["Dãy phân vị cho ngày mai"]
    TR --> BT["Dãy phân vị backtest"]
    Q --> C["C. decision"]
    COST["c_d, c_t từ người dùng"] --> C
    C --> OUT["Mức hàng nên có cho ngày đích"]
    BT --> EV["evaluation: chi phí mô phỏng"]
    COST --> EV
```

## 4. Quy tắc thời gian

Đây là quy tắc quan trọng nhất của pipeline và là **[Kế hoạch]** đã ghi trong [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md):

> Tại mỗi lần chốt nhập (thật hoặc giả lập), chỉ được dùng dữ liệu đã biết tới thời điểm đó.

Gọi **thời điểm chốt** là lúc chủ cửa hàng quyết định lượng nhập. Mọi con số dùng để dự báo cho ngày đích phải có sẵn trước thời điểm chốt. Vi phạm quy tắc này gọi là **rò rỉ dữ liệu tương lai**: mô hình trông rất tốt khi đánh giá nhưng kém khi dùng thật, vì lúc dùng thật không có thông tin tương lai.

Bốn nơi dễ vi phạm:

| Nơi | Vi phạm thường gặp | Cách đúng |
|---|---|---|
| **Phục hồi (A)** | Tính nhịp mua theo giờ từ toàn bộ lịch sử, gồm cả những ngày sau ngày đang phục hồi. | Chỉ dùng các ngày trước đó. Xem [Mô-đun A, mục 5](Mo-dun-A-Phuc-hoi-nhu-cau.md#5-quy-tắc-thời-gian). |
| **Tạo đặc trưng** | Trung bình trượt 7 ngày tính gồm cả ngày đích. Thống kê theo mặt hàng (trung bình, độ lệch) tính trên toàn bộ dữ liệu. | Mọi biến trễ và trung bình trượt lùi ít nhất một ngày so với ngày đích. Thống kê chỉ tính trên phần trước thời điểm chốt. |
| **Huấn luyện** | Chia ngẫu nhiên các dòng thành tập huấn luyện và kiểm tra. Chọn siêu tham số dựa trên 7 ngày đánh giá cuối. | Chia theo thứ tự thời gian. Tập dùng để chọn siêu tham số nằm trước 7 ngày đánh giá cuối và không chồng lên chúng. |
| **Backtest** | Dùng một mô hình đã thấy ngày đang giả lập. | Với mỗi ngày giả lập, mô hình và đặc trưng chỉ dùng dữ liệu trước ngày đó. |

Thông tin về ngày đích chia hai loại:

| Loại | Ví dụ | Dùng được không |
|---|---|---|
| Biết trước chắc chắn | Thứ trong tuần, ngày lễ theo lịch | Được |
| Biết trước nếu cửa hàng đã lên kế hoạch | Khuyến mãi, chương trình của ngày mai | Được, nhưng phải có nguồn. Xem mục 11. |
| Chỉ biết sau | Thời tiết thực đo của ngày mai, lượng bán của ngày mai | **Không** |

Bộ FreshRetailNet-50K có sẵn thời tiết thực đo của mọi ngày, kể cả ngày đích. Theo kế hoạch của nhóm, thời tiết chỉ dùng trong dự báo vận hành khi đã có tại thời điểm chốt. MVP không có nguồn dự báo thời tiết, nên **[Đề xuất]** không dùng các trường thời tiết của ngày đích làm đặc trưng.

**Cách kiểm chứng [Đề xuất]:** một bài kiểm thử "cắt tương lai". Tính đặc trưng cho ngày đích T hai lần: một lần với toàn bộ dữ liệu, một lần với dữ liệu đã xóa mọi thứ từ ngày T trở đi. Hai kết quả phải giống hệt nhau. Bài kiểm thử tương tự áp dụng cho nhu cầu phục hồi.

Trong MVP, ngày đích là ngày liền sau ngày cuối dữ liệu. Giả định chốt khi kết thúc ngày bán và hàng về trước khi mở cửa hôm sau. Xác minh mốc chốt và thời gian giao của POS thật trong [khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).

## 5. Huấn luyện và suy luận

### Trong nghiên cứu

Theo [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md) và [Bộ dữ liệu](../02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md): mỗi chuỗi có 90 ngày huấn luyện và 7 ngày đánh giá, giữ nguyên cách chia của bộ gốc. Hồ sơ của nhóm nêu có thể dựng quy trình trên 50 đến 200 chuỗi trước rồi mới chạy tập lớn. Kết quả nghiên cứu là: cách phục hồi được chọn, danh sách đặc trưng, siêu tham số, ghi vào `FRESYN-ml/configs/model.yaml`.

### Trong ứng dụng

**Hiện trạng:** ứng dụng dùng phương án 1; người phụ trách Backend–ML đã xác nhận QĐ-04 cho MVP ngày 12/11/2026 sau phép đo local. Review/CI của PR vẫn theo quy trình nhóm. Hai phương án được đối chiếu ban đầu:

| Phương án | Cách làm | Ưu điểm | Nhược điểm |
|---|---|---|---|
| **1. Huấn luyện trên dữ liệu cửa hàng tải lên** | Mỗi lần tải tệp, huấn luyện một mô hình chung cho mọi mặt hàng của cửa hàng, dùng cấu hình đã chọn trong nghiên cứu. | Đúng đơn vị và đúng thói quen mua của cửa hàng đó. Không phụ thuộc thang đo của bộ nghiên cứu. | Dữ liệu ít. Phải huấn luyện mỗi lần tải tệp. Mặt hàng mới không đủ lịch sử. |
| 2. Dùng mô hình huấn luyện sẵn trên FreshRetailNet-50K | Huấn luyện một lần ngoại tuyến, ứng dụng chỉ suy luận. | Không huấn luyện trong ứng dụng. Học được từ nhiều chuỗi. | Lượng bán của bộ nghiên cứu đã nhân với một hệ số không công bố, nên thang đo không khớp với kg hay túi của cửa hàng. Dữ liệu từ thị trường khác. Phải chuẩn hóa từng chuỗi và chứng minh mô hình chuyển sang được. |

QĐ-04 chọn phương án 1 vì phương án 2 cần thêm chuẩn hóa và kiểm chứng chuyển mô hình. Triển khai hiện có thực hiện một lượt như sau:

1. A phục hồi nhu cầu cho mọi ngày lịch sử.
2. Tạo đặc trưng.
3. **Backtest:** huấn luyện trên dữ liệu trừ đi K ngày cuối, dự báo từng ngày trong K ngày đó (mỗi ngày dùng dữ liệu thật tới hôm trước). Lưu các phân vị cho so sánh; `backtest_days=7` trong cấu hình hiện tại. API scenarios vẫn hoãn.
4. **Chọn phương pháp chính (thêm ngày 13/11/2026):** so LightGBM với trung bình 7 ngày bằng pinball loss trung bình trên các cặp sản phẩm–ngày backtest **còn hàng** mà cả hai cùng có phân vị (lượng bán ở ngày còn hàng là nhu cầu thật). Chọn một phương pháp cho cả cửa hàng; hòa hoặc không có cặp nào thì giữ LightGBM. Kết quả ghi ở `metadata.methods.selection` (`metric`, `pairs`, `losses`, `chosen`). Lý do: ML-11 cho thấy trên 164 chuỗi, LightGBM có pinball cao hơn trung bình 7 ngày ở ngày còn hàng, nên không mặc định một mô hình cho mọi cửa hàng.
5. **Dự báo ngày mai:** dùng phương pháp đã chọn. Nếu là LightGBM thì huấn luyện lại trên toàn bộ dữ liệu; nếu là trung bình 7 ngày thì không huấn luyện thêm. Sản phẩm vẫn phải đủ điều kiện của `fallback_baseline` mới được phục vụ bằng phương pháp chính. Lưu dãy phân vị.

Đã đo HTTP/ML trên 400 dòng, import 73.000 dòng và ML riêng trên 72.750 dòng mẫu nhân bản. ML mất 14,43 giây ở macOS; trong Docker 2 CPU/2 GiB là 16,07 giây, RSS Python 592,3 MiB. Các phép đo có phạm vi khác nhau; xem [BE-10](../../FRESYN-backend/BE-10-handoff.md), chưa suy ra SLA hoặc chất lượng mô hình từ benchmark này.

Dù chọn phương án nào, bản trình diễn có thể dùng một tệp CSV trích từ FreshRetailNet-50K cho một cửa hàng, vì chưa có dữ liệu cửa hàng Việt Nam.

## 6. Lưu, nạp mô hình và phiên bản

`LightGBMQuantile.save/load` đã có cho nghiên cứu. Mỗi lần lưu tạo một thư mục riêng, không ghi đè thư mục cũ. Backend hiện lưu kết quả phân vị vào DB sau mỗi lượt, chưa dùng tệp model để phục vụ lại.

| Tệp trong thư mục | Nội dung |
|---|---|
| Tệp mô hình | Một tệp cho mỗi mức phân vị, lưu bằng định dạng của LightGBM. |
| `metadata.json` | Thông tin để biết mô hình này từ đâu ra. |

`metadata.json` ghi tối thiểu:

| Trường | Ví dụ | Để làm gì |
|---|---|---|
| Phiên bản dữ liệu | Nghiên cứu: tên bộ, phiên bản 1.0, mã phiên bản trên Hugging Face. Ứng dụng: mã băm của tệp CSV. | Biết mô hình học từ dữ liệu nào. |
| Phiên bản mã | Mã commit git | Chạy lại đúng mã đó. |
| Cấu hình | Nội dung hoặc mã băm của tệp cấu hình | Chạy lại đúng tham số. |
| Hạt giống ngẫu nhiên | Số nguyên | Tái lập. |
| Phiên bản thư viện | LightGBM, Pandas, NumPy | Kết quả có thể đổi theo phiên bản. |
| Danh sách đặc trưng, theo thứ tự | | Kiểm tra lúc nạp. |
| `selling_hours` | `[6, 21]` | Khung giờ dùng để tạo đặc trưng hết hàng. |
| Danh sách mức phân vị | | Mô-đun C cần biết lưới. |
| Khoảng ngày huấn luyện | | Kiểm tra quy tắc thời gian. |

Khi nạp, so thứ tự đặc trưng, ngưỡng `min_labels` và `selling_hours`. Khác giờ bán hoặc metadata thiếu giờ bán thì báo `ModelMismatch`. Model cũ thiếu trường này cần huấn luyện/lưu lại từ nguồn đã xác minh giờ bán; không tự thêm giờ để bỏ qua kiểm tra.

Chỉ lưu sau khi fit hoàn tất. Instance chưa fit, vừa fallback do thiếu dòng, hoặc refit bị ngắt không được tạo artifact mới. Khi fallback, xóa bộ model/ngày train cũ để tránh gắn model trước đó với phiên bản dữ liệu mới.

Nơi lưu: nghiên cứu dùng `FRESYN-ml/models/`, ứng dụng dùng kho tệp của backend (xem [Lưu trữ dữ liệu](Luu-tru-du-lieu.md)). Tệp mô hình không đưa lên git.

## 7. Tính tái lập và từ notebook sang pipeline

Một kết quả là tái lập được khi người khác chạy cùng lệnh trên cùng dữ liệu ra cùng con số.

Quy tắc **[Đề xuất]**:

1. **Notebook gọi hàm, không định nghĩa hàm.** Mã viết thử trong notebook mà dùng được thì chuyển vào `fresyn_ml` kèm bài kiểm thử, rồi notebook gọi lại.
2. **Số trong báo cáo phải sinh ra từ script.** Mỗi bảng hoặc hình trong `FRESYN-ml/reports/` có một script trong `FRESYN-ml/scripts/` tạo ra nó, đọc tham số từ `FRESYN-ml/configs/`.
3. **Tham số nằm trong tệp cấu hình,** không nằm rải trong mã. Ba tệp hiện có nội dung: `data.yaml` (đường dẫn, tập con chuỗi, cách chia), `model.yaml` (đặc trưng, siêu tham số, mức phân vị), `cost.yaml` (các kịch bản chi phí cho backtest).
4. **Cố định hạt giống.** Tài liệu LightGBM ghi rằng đặt `deterministic=true` giúp kết quả ổn định khi cùng dữ liệu và tham số, nhưng kết quả vẫn có thể khác giữa các phiên bản LightGBM hoặc giữa các hệ thống ([tài liệu tham số LightGBM](https://lightgbm.readthedocs.io/en/latest/Parameters.html)). Vì vậy cần khóa phiên bản thư viện và ghi lại trong `metadata.json`.
5. **Dữ liệu trung gian có thể xóa và tạo lại.** `data/interim/` và `data/processed/` sinh từ `data/raw/` bằng script.
6. **Ghi nhật ký mỗi lần chạy đáng kể** vào [Nhật ký thực nghiệm](../04-Thuc-nghiem/Nhat-ky-thuc-nghiem.md).

## 8. Giao diện gọi từ backend

`validate_csv` là hàm kiểm tra nội dung dùng chung. `run_pipeline` và `recommend` đã triển khai; `simulate_costs` còn là giao diện đề xuất, chưa được Backend gọi.

| Hàm | Nhận | Trả | Khi nào gọi |
|---|---|---|---|
| `fresyn_ml.data.validate_csv` | Bảng bán hàng đã đọc từ tệp | Theo hợp đồng MVP, tổng số lỗi và tối đa 100 lỗi chi tiết gồm dòng, cột, mã lỗi | Sau khi backend đọc tệp, trước khi lưu. Đo lại hiệu năng trước khi tích hợp. |
| `run_pipeline` | Bảng bán theo ngày, bảng bán theo giờ, cấu hình | Bảng nhu cầu phục hồi, bảng phân vị ngày mai, bảng phân vị backtest, cảnh báo theo mặt hàng, thông tin phiên bản | Chạy nền sau khi tải tệp |
| `recommend` | Dãy phân vị của một mặt hàng, `c_d`, `c_t` | Mức hàng nên có cho ngày đích, α, cảnh báo | Mỗi yêu cầu gợi ý |
| `simulate_costs` | Bảng phân vị backtest, giá trị thực, `c_d`, `c_t` | Tỷ lệ dư, thiếu, tổng chi phí theo phương pháp | Mỗi yêu cầu so sánh kịch bản |

Các bảng trao đổi là DataFrame với cột tối thiểu:

| Bảng | Cột |
|---|---|
| Bán theo giờ | mã mặt hàng, ngày, giờ (0 đến 23), lượng bán, có hết hàng không |
| Bán theo ngày | mã mặt hàng, ngày, lượng bán, các cột bối cảnh nếu có |
| Nhu cầu phục hồi | mã mặt hàng, ngày, lượng quan sát, lượng phục hồi, có bị che khuất không, phương pháp |
| Phân vị | mã mặt hàng, ngày gốc dự báo, ngày đích, phương pháp, mức phân vị, giá trị |

`run_pipeline` nhận callback tiến độ; các bước hiện có là `recovery`, `backtest`, `forecast`, `validate`. Backend cập nhật run và kiểm tra quyền sở hữu tại checkpoint.

Đã áp dụng [đầu ra ML cho BE-04](Data-Contract-Backend-ML.md#đầu-ra-ml-để-duyệt-schema-be-04): trả trạng thái cho mọi sản phẩm, một origin cho mỗi nhóm phân vị, metadata chứa lưới/cấu hình và cảnh báo nhất quán. Backend kiểm tra hợp đồng và khả năng lưu số trước khi công bố; đầu ra sai không thay cặp dataset/run đang phục vụ.

## 9. Khi không đủ dữ liệu

Pipeline trả kết quả cho mọi mặt hàng hoặc giải thích vì sao không có dự báo. Cấu hình hiện có: ít nhất 14 ngày có nhãn trong 28 ngày cho mỗi mặt hàng; ít nhất 300 dòng huấn luyện có nhãn của cả cửa hàng để fit B; A cần 7 ngày profile và tỷ trọng giờ còn hàng tối thiểu 0,2. Các cách dự phòng:

| Tình huống | Cách dự phòng | Cảnh báo trả về |
|---|---|---|
| Mặt hàng có quá ít ngày lịch sử để tạo biến trễ | Không dùng LightGBM. Dùng phân vị thực nghiệm của các ngày đã có, hoặc không gợi ý nếu ít hơn một ngưỡng tối thiểu. | `short_history` |
| Mặt hàng không có ngày nào còn hàng cả ngày | A không có nhịp mua riêng. Dùng nhịp mua chung của cửa hàng. | `shared_profile` |
| Một ngày hết hàng gần như cả ngày | Phép chia trong A không ổn định. Không phục hồi ngày đó, đánh dấu thiếu và không dùng làm nhãn huấn luyện. | `unrecoverable_day` |
| Thiếu tín hiệu hết hàng theo giờ | Giữ trạng thái chưa biết khi thiếu thông tin để kết luận. Nếu không thể phục hồi, để trống lượng phục hồi. [Mô-đun A, mục 7](Mo-dun-A-Phuc-hoi-nhu-cau.md#7-khi-không-đủ-dữ-liệu). | `missing_stockout_signal` |
| Cả cửa hàng có quá ít dữ liệu để huấn luyện | Mọi mặt hàng dùng cách dự phòng. | `short_history` |

Gợi ý sinh từ cách dự phòng phải mang `method: fallback_baseline` để giao diện nói rõ với người dùng.

## 10. Giới hạn khi diễn giải dữ liệu chuẩn hóa

Theo [trang bộ dữ liệu](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), `sale_amount` và `hours_sale` là lượng bán "sau chuẩn hóa toàn cục (nhân với một hệ số)". Hệ số không được công bố. Hệ quả:

- **Không quy được ra kg, túi hay tiền.** Một giá trị 0,8 không cho biết đó là 0,8 kg hay 80 túi.
- **Tỷ lệ vẫn có nghĩa.** Vì là phép nhân với một hệ số chung, các tỷ lệ (WAPE, mức thay đổi so với phương pháp cơ sở, tỷ lệ phục hồi) không đổi. Theo kế hoạch của nhóm, trên dữ liệu chuẩn hóa nên ưu tiên trình bày mức thay đổi so với phương pháp cơ sở.
- **Chi phí mô phỏng chỉ so sánh được tương đối.** Tổng chi phí tính bằng `c_d` và `c_t` nhân với đơn vị chuẩn hóa không phải là số tiền thật. Bộ dữ liệu cũng không có giá vốn, giá bán hay nhãn hàng hỏng.
- **Lượng nhập trên dữ liệu này không phải lượng đặt thật.** Muốn đề xuất số kg hay số túi, cần dữ liệu có đơn vị bán thật.

## 11. Vấn đề còn bỏ ngỏ

- Ngắt cứng riêng từng lượt ML chưa có; người phụ trách chọn giữ MVP một worker và giới hạn Docker, dùng dừng/restart container khi cần.
- Thời điểm chốt nhập thật của cửa hàng.
- Khuyến mãi của ngày mai lấy từ đâu. Lịch sử tải lên chỉ có khuyến mãi đã qua. Nếu muốn dùng khuyến mãi ngày mai làm đặc trưng, người dùng phải nhập, và hồ sơ chưa có màn hình cho việc đó. Tạm thời coi ngày mai không có khuyến mãi.
- Lưới, ngưỡng và K hiện đã có trong YAML; việc thay đổi sau MVP cần bằng chứng thực nghiệm mới.
- Trước khi áp dụng quy ước giờ bán ngoài mẫu FreshRetailNet đã kiểm tra, đo theo giờ trên toàn mẫu 50 chuỗi và mẫu nhiều cửa hàng. [Mô-đun A, mục 2](Mo-dun-A-Phuc-hoi-nhu-cau.md#2-đầu-vào-và-đầu-ra).
