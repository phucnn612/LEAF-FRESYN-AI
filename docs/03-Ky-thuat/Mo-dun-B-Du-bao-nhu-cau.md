# Mô-đun B: Dự báo nhu cầu của ngày mai

> **Trạng thái ngày 12/11/2026:** đã có `features/build.py`, `forecast/quantile_model.py` và tích hợp trong `run_pipeline` (PR ML #9). Cấu hình MVP hiện nằm trong `configs/model.yaml`; các trường mở rộng trong bảng ý tưởng bên dưới chưa mặc nhiên được triển khai. Rà soát trước BE-11 bổ sung xử lý cờ thiếu và kiểm tra trạng thái/giờ bán khi lưu, nạp model; xem [báo cáo](Ra-soat-Backend-ML-truoc-BE11.md).

## 1. Mô-đun này làm gì

Từ nhu cầu đã phục hồi của các ngày trước (kết quả của [Mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md)), mô-đun B dự báo nhu cầu của **ngày mai** cho từng mặt hàng. Kết quả không phải một con số mà là một dãy mức, gọi là các **phân vị**. [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md) chọn một mức trong dãy theo chi phí.

Vị trí mã: `FRESYN-ml/src/fresyn_ml/features/` (tạo đặc trưng) và `FRESYN-ml/src/fresyn_ml/forecast/` (huấn luyện, dự báo, lưu và nạp mô hình).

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

**Đã triển khai:** `lag_1`, `lag_7`, `mean_7`, `mean_14`, `label_days_14`, `day_of_week`, `is_weekend`, `promo_planned`, `product`, `stockout_hours_lag_1`, `stockout_rate_7`, theo thứ tự trong YAML. CSV 0.1 chưa có lịch lễ/khuyến mãi/nhóm hàng: `promo_planned=0`, mặt hàng dùng mã; chưa thêm các trường đó vào đầu vào. Với `stockout_hours_lag_1`, thiếu bất kỳ cờ giờ bán nào thì để NaN; riêng tỷ lệ ngày hết hàng vẫn tính ngày có ít nhất một cờ True là có hết hàng. Giờ ngoài khung bán không tham gia tổng.

Biến trễ tính trên nhu cầu **phục hồi**, không phải lượng bán. Đây chính là điểm khác biệt mà dự án muốn kiểm chứng: so với mô hình cơ sở "LightGBM học thẳng trên lượng bán", việc phục hồi có giúp dự báo tốt hơn không.

## 5. Huấn luyện

**Mô hình:** LightGBM với mục tiêu hồi quy phân vị (`objective=quantile`, tham số `alpha` là mức phân vị), theo [tài liệu tham số LightGBM](https://lightgbm.readthedocs.io/en/latest/Parameters.html). Mỗi mức phân vị là một mô hình riêng.

**Một mô hình chung cho mọi mặt hàng [Đã triển khai]:** gộp các mặt hàng của một cửa hàng vào bảng huấn luyện, dùng mã mặt hàng làm đặc trưng phân loại; CSV 0.1 chưa có nhóm hàng.

**Nhãn** (giá trị mô hình học để đoán) là nhu cầu phục hồi của ngày đích. Với ngày có hết hàng, đây là ước lượng của A; nếu không phục hồi được thì bỏ ngày đó khỏi tập huấn luyện. Với trạng thái hết hàng chưa biết, `demand_labels` dùng lượng quan sát làm nhãn thay thế, không diễn giải nó là nhu cầu thật đã đo được.

**Hàm mất mát** của hồi quy phân vị ở mức α (thường gọi là *pinball loss*), với `y` là nhu cầu thật và `ŷ` là dự báo:

```
mất mát = α × max(y − ŷ, 0) + (1 − α) × max(ŷ − y, 0)
```

Dự báo thấp hơn thực tế bị phạt với trọng số α, dự báo cao hơn bị phạt với trọng số 1 − α. Với α = 0,75, đoán thiếu bị phạt nặng gấp ba đoán dư, nên mô hình học cách đoán cao lên. Công thức này có cùng dạng với chi phí dư/thiếu ở [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md), và đó là lý do phân vị là câu trả lời đúng cho bài toán nhập hàng.

**Chia dữ liệu** theo thứ tự thời gian, không chia ngẫu nhiên. Cách chia cụ thể và nơi huấn luyện (nghiên cứu hay ứng dụng) ở [Pipeline học máy, mục 5](Pipeline-hoc-may.md#5-huấn-luyện-và-suy-luận).

**Siêu tham số:** `FRESYN-ml/configs/model.yaml` hiện ghi 400 vòng boosting, learning rate 0,03, 7 lá, tối thiểu 50 dòng/lá, seed 0 và chế độ deterministic. Đây là cấu hình ML-10 chọn trên kỳ validation; không tự chọn lại tham số trong đợt sửa lỗi này.

## 6. Suy luận

**Lưới phân vị [Đã triển khai]:** 0,10 đến 0,90 bước 0,10, thêm 0,95 (10 mức), theo YAML. Dãy này được lưu lại để mô-đun C tra mà không chạy lại mô hình khi đổi chi phí (xem [Kiến trúc hệ thống, mục 4](Kien-truc-he-thong.md#4-luồng-xuyên-suốt)).

**Phân vị chéo:** vì mỗi mức là một mô hình riêng, đôi khi mức cao hơn lại cho lượng thấp hơn. Mã hiện sắp xếp các giá trị theo thứ tự tăng dần trên mỗi dòng và ghi số dòng chéo trong thống kê lần fit.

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

| Tình huống | Cách dự phòng hiện có |
|---|---|
| Mặt hàng có quá ít ngày để tạo biến trễ | Dùng phân vị thực nghiệm: sắp xếp nhu cầu phục hồi của các ngày đã có và lấy các mức tương ứng. Phương pháp ghi là `fallback_baseline`. |
| Mặt hàng chỉ có vài ngày | Không gợi ý. Trả cảnh báo để giao diện nói rõ cần thêm dữ liệu. |
| Cả cửa hàng có quá ít dữ liệu để huấn luyện | Mọi mặt hàng dùng cách dự phòng. |

Ngưỡng hiện có: dưới 300 dòng có nhãn của cả cửa hàng thì dùng dự phòng; mỗi sản phẩm cần ít nhất 14 ngày có nhãn trong cửa sổ 28 ngày. Đã đo ML trên 72.750 dòng mẫu nhân bản ở macOS và Docker 2 CPU/2 GiB trong [BE-10](../../FRESYN-backend/BE-10-handoff.md); đây là benchmark local, không phải kết luận chất lượng mô hình hoặc SLA production.

## 9. Vấn đề còn bỏ ngỏ

Ứng dụng huấn luyện mỗi lượt trên dữ liệu cửa hàng theo QĐ-04, người phụ trách Backend–ML xác nhận ngày 12/11/2026. Lưới, đặc trưng và tham số MVP nằm trong YAML. Các câu hỏi mở còn lại:

- Khuyến mãi của ngày mai lấy từ đâu.
- Có đưa nhãn ước lượng (ngày bị che khuất) vào huấn luyện với trọng số thấp hơn không.
- Khảo sát thời gian giao thực tế trước khi xem xét dự báo xa hơn một ngày sau MVP.
