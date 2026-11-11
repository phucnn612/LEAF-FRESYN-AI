# Mô-đun B: Dự báo nhu cầu của ngày mai

> **Trạng thái:** thiết kế. `FRESYN-ml/src/fresyn_ml/forecast/__init__.py` và `features/__init__.py` rỗng. Việc dùng LightGBM hồi quy phân vị, các nhóm đặc trưng (ngày trong tuần, lịch lễ, khuyến mãi, đặc điểm mặt hàng, biến trễ, trung bình trượt) và các phương pháp cơ sở là **[Kế hoạch]** của nhóm. Danh sách đặc trưng cụ thể, lưới phân vị, cách xử lý phân vị chéo và cách dự phòng là **[Đề xuất]**.

## 1. Mô-đun này làm gì

Từ nhu cầu đã phục hồi của các ngày trước (kết quả của [Mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md)), mô-đun B dự báo nhu cầu của **ngày mai** cho từng mặt hàng. Kết quả không phải một con số mà là một dãy mức, gọi là các **phân vị**. [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md) chọn một mức trong dãy theo chi phí.

Vị trí mã dự kiến: `FRESYN-ml/src/fresyn_ml/features/` (tạo đặc trưng) và `FRESYN-ml/src/fresyn_ml/forecast/` (huấn luyện, dự báo, lưu và nạp mô hình).

## 2. Dự báo phân vị khác dự báo trung bình thế nào

Một **phân vị** là mức mà nhu cầu dự kiến không vượt quá với một xác suất cho trước. "Phân vị 80% là 43 túi" nghĩa là: nếu mô hình được hiệu chỉnh tốt, trong khoảng 80% những ngày tương tự, nhu cầu thật không quá 43 túi.

Dự báo trung bình trả lời "nhu cầu khoảng bao nhiêu". Dự báo phân vị trả lời thêm "nhu cầu dao động rộng hay hẹp". Câu thứ hai mới quyết định nên nhập dư ra bao nhiêu.

Ví dụ với số giả định, hai mặt hàng cùng có mức giữa là 36:

| | Phân vị 10% | Phân vị 50% | Phân vị 75% | Phân vị 90% |
|---|---|---|---|---|
| Mặt hàng ổn định | 33 | 36 | 38 | 39 |
| Mặt hàng thất thường | 20 | 36 | 47 | 60 |

Nếu chi phí thiếu gấp ba chi phí dư, mô-đun C chọn phân vị 75%: nhập 38 cho mặt hàng ổn định và 47 cho mặt hàng thất thường. Một mô hình chỉ dự báo trung bình sẽ đề xuất 36 cho cả hai, và không có cơ sở để phân biệt.

## 3. Đầu vào và đầu ra

**Đầu vào:**

| Bảng | Nội dung | Nguồn |
|---|---|---|
| Nhu cầu phục hồi theo ngày | Lượng quan sát, lượng phục hồi, cờ che khuất | Mô-đun A |
| Bán theo ngày | Các cột bối cảnh: khuyến mãi, ngày lễ, chương trình | Dữ liệu đã nhập |
| Thông tin mặt hàng | Mã, nhóm hàng nếu có | Dữ liệu đã nhập |

**Đầu ra:** bảng phân vị. Mỗi dòng gồm mã mặt hàng, ngày đích, phương pháp, mức phân vị (0 đến 1) và giá trị (cùng đơn vị với lượng bán, không âm).

## 4. Đặc trưng

Một **đặc trưng** là một cột số mô tả hoàn cảnh của ngày đích, dùng làm đầu vào cho mô hình. Mỗi dòng của bảng đặc trưng ứng với một cặp (mặt hàng, ngày đích).

Các nhóm đặc trưng **[Kế hoạch]** và ví dụ cụ thể **[Đề xuất]**:

| Nhóm | Ví dụ | Dùng dữ liệu của |
|---|---|---|
| Biến trễ | Nhu cầu phục hồi của hôm qua, của cùng thứ tuần trước | Các ngày trước ngày đích |
| Trung bình trượt | Trung bình nhu cầu phục hồi 7 ngày và 14 ngày gần nhất | Các ngày trước ngày đích |
| Lịch | Thứ trong tuần, có phải ngày lễ không | Ngày đích (biết trước) |
| Khuyến mãi | Mức giảm giá, có chương trình không | Ngày đích nếu đã lên kế hoạch. Xem [Pipeline học máy, mục 11](Pipeline-hoc-may.md#11-vấn-đề-còn-bỏ-ngỏ). |
| Mặt hàng | Mã mặt hàng, nhóm hàng | Không đổi theo ngày |
| Lịch sử hết hàng | Số giờ hết hàng của hôm qua, tỷ lệ ngày hết hàng trong 7 ngày gần nhất | Các ngày trước ngày đích |

Mọi đặc trưng phải tuân [quy tắc thời gian](Pipeline-hoc-may.md#4-quy-tắc-thời-gian): không cột nào được dùng thông tin từ ngày đích trở đi, trừ thông tin biết trước như lịch. Thời tiết thực đo của ngày đích không được dùng.

Biến trễ tính trên nhu cầu **phục hồi**, không phải lượng bán. Đây chính là điểm khác biệt mà dự án muốn kiểm chứng: so với mô hình cơ sở "LightGBM học thẳng trên lượng bán", việc phục hồi có giúp dự báo tốt hơn không.

## 5. Huấn luyện

**Mô hình:** LightGBM với mục tiêu hồi quy phân vị (`objective=quantile`, tham số `alpha` là mức phân vị), theo [tài liệu tham số LightGBM](https://lightgbm.readthedocs.io/en/latest/Parameters.html). Mỗi mức phân vị là một mô hình riêng.

**Một mô hình chung cho mọi mặt hàng [Đề xuất]:** mỗi mặt hàng chỉ có vài chục ngày lịch sử, quá ít để học riêng. Gộp mọi mặt hàng vào một bảng huấn luyện, dùng mã mặt hàng và nhóm hàng làm đặc trưng.

**Nhãn** (giá trị mô hình học để đoán) là nhu cầu phục hồi của ngày đích. Lưu ý: với ngày đích có hết hàng, nhãn này là ước lượng của A chứ không phải số đo. Ngày mà A không phục hồi được (để trống) thì bỏ khỏi tập huấn luyện.

**Hàm mất mát** của hồi quy phân vị ở mức α (thường gọi là *pinball loss*), với `y` là nhu cầu thật và `ŷ` là dự báo:

```
mất mát = α × max(y − ŷ, 0) + (1 − α) × max(ŷ − y, 0)
```

Dự báo thấp hơn thực tế bị phạt với trọng số α, dự báo cao hơn bị phạt với trọng số 1 − α. Với α = 0,75, đoán thiếu bị phạt nặng gấp ba đoán dư, nên mô hình học cách đoán cao lên. Công thức này có cùng dạng với chi phí dư/thiếu ở [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md), và đó là lý do phân vị là câu trả lời đúng cho bài toán nhập hàng.

**Chia dữ liệu** theo thứ tự thời gian, không chia ngẫu nhiên. Cách chia cụ thể và nơi huấn luyện (nghiên cứu hay ứng dụng) ở [Pipeline học máy, mục 5](Pipeline-hoc-may.md#5-huấn-luyện-và-suy-luận).

**Siêu tham số** (số cây, độ sâu, tốc độ học) chưa chọn. Chúng được chọn trong nghiên cứu ngoại tuyến và ghi vào `FRESYN-ml/configs/model.yaml`.

## 6. Suy luận

**Lưới phân vị [Đề xuất]:** dự báo một dãy mức cách đều, ví dụ từ 0,10 đến 0,95 với bước 0,05. Dãy này được lưu lại để mô-đun C tra mà không cần chạy lại mô hình khi người dùng đổi chi phí (xem [Kiến trúc hệ thống, mục 4](Kien-truc-he-thong.md#4-luồng-xuyên-suốt)). Kế hoạch đánh giá thử mức phân vị chi phí từ 0,3 đến 0,9, nên lưới phải phủ ít nhất khoảng đó. Số mức cụ thể chưa chốt: nhiều mức thì tra chính xác hơn nhưng phải huấn luyện nhiều mô hình hơn.

**Phân vị chéo:** vì mỗi mức là một mô hình riêng, đôi khi phân vị 80% ra thấp hơn phân vị 75%, điều vô lý về mặt xác suất. **[Đề xuất]** sau khi dự báo, sắp xếp lại các giá trị của mỗi mặt hàng theo thứ tự tăng dần, và ghi lại số lần phải sắp xếp để theo dõi chất lượng mô hình.

**Giá trị âm:** nhu cầu không thể âm. Giá trị dự báo âm được đưa về 0.

**Ngày đích:** ngày liền sau ngày cuối trong dữ liệu. Biến trễ "hôm qua" là ngày cuối trong dữ liệu.

## 7. Cách kiểm chứng

Đánh giá mô hình thuộc [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md). Tóm tắt những gì liên quan tới người viết mô-đun:

- **So với ba phương pháp cơ sở.** Hai phương pháp dự báo điểm dùng phân vị của sai số quá khứ. LightGBM học trực tiếp trên lượng bán dự báo trên cùng lưới với mô hình dùng nhãn phục hồi. [Phương pháp cơ sở](../04-Thuc-nghiem/Phuong-phap-co-so.md).
- **Chỉ số:** MAE, WAPE, bias cho mức giữa. Sai số nhu cầu chỉ tính trên những ngày còn hàng cả ngày, vì chỉ những ngày đó lượng bán mới là nhu cầu thật.
- **Hiệu chỉnh phân vị.** Với mỗi mức, đếm tỷ lệ ngày có nhu cầu quan sát không vượt quá dự báo. Trên các ngày có đủ kết quả, đối chiếu tỷ lệ này với mức phân vị tương ứng.

**Bài kiểm thử phần mềm tối thiểu:**

- Bảng phân vị trả về có đủ mọi mức trong lưới cho mỗi mặt hàng.
- Giá trị không âm và tăng dần theo mức.
- Bài "cắt tương lai" cho đặc trưng (xem [Pipeline học máy, mục 4](Pipeline-hoc-may.md#4-quy-tắc-thời-gian)).
- Huấn luyện hai lần với cùng dữ liệu, cùng cấu hình, cùng hạt giống cho cùng kết quả trên cùng máy.
- Lưu rồi nạp lại mô hình cho cùng dự báo.

## 8. Khi không đủ dữ liệu

| Tình huống | Cách dự phòng [Đề xuất] |
|---|---|
| Mặt hàng có quá ít ngày để tạo biến trễ | Dùng phân vị thực nghiệm: sắp xếp nhu cầu phục hồi của các ngày đã có và lấy các mức tương ứng. Phương pháp ghi là `fallback_baseline`. |
| Mặt hàng chỉ có vài ngày | Không gợi ý. Trả cảnh báo để giao diện nói rõ cần thêm dữ liệu. |
| Cả cửa hàng có quá ít dữ liệu để huấn luyện | Mọi mặt hàng dùng cách dự phòng. |

Các ngưỡng số chưa chốt. Bảng đầy đủ ở [Pipeline học máy, mục 9](Pipeline-hoc-may.md#9-khi-không-đủ-dữ-liệu).

## 9. Vấn đề còn bỏ ngỏ

- Mô hình trong ứng dụng học từ dữ liệu cửa hàng hay dùng mô hình huấn luyện sẵn ([QĐ-04](Quyet-dinh-ky-thuat.md)).
- ML chọn lưới phân vị chung và số ngày sai số tối thiểu bằng backtest theo thời gian trước kỳ đánh giá cuối.
- Danh sách đặc trưng cuối cùng và siêu tham số. Phụ thuộc thực nghiệm.
- Khuyến mãi của ngày mai lấy từ đâu.
- Có đưa nhãn ước lượng (ngày bị che khuất) vào huấn luyện với trọng số thấp hơn không.
- Khảo sát thời gian giao thực tế trước khi xem xét dự báo xa hơn một ngày sau MVP.
