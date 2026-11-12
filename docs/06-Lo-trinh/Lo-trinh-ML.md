# Lộ trình ML

Lộ trình của mảng Học máy để hoàn thành phần ML trong [Kế hoạch MVP](Ke-hoach-MVP.md): Phase 2 đến 6 và phần thực nghiệm của Phase 9. Tài liệu chia các phase đó thành 12 bước, mỗi bước là một PR, và ghi những điều Backend và Frontend cần biết.

> **Trạng thái:** đề xuất của người phụ trách ML, viết ngày 12/11/2026, chưa được nhóm duyệt. Phạm vi, thứ tự và tiêu chí xong lấy từ Kế hoạch MVP và các đặc tả trong `docs/03-Ky-thuat/`.

## 1. Cách đọc

- **ML-01 … ML-12** là bước của lộ trình này. Tiền tố `ML-` để không nhầm với Phase 1 đến 9 của lộ trình chung và BE-01 đến BE-11 của [lộ trình backend](Lo-trinh-backend.md).
- **Ứng với** là mục của Kế hoạch MVP mà bước đó hoàn thành. Tiêu chí "xong khi" của Kế hoạch MVP vẫn là tiêu chí gốc.
- **Trạng thái** dùng bộ năm giá trị của [Lộ trình tổng thể, mục 7](Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái). Trạng thái từng bước ghi ở mục 3; trạng thái Phase 2 đến 6 ghi ở Lộ trình tổng thể.
- Mỗi bước đi theo nhịp chung: đọc tài liệu, viết kiểm thử, làm, ghi bằng chứng, nhóm xác nhận. Nhánh và PR theo [Quy ước đóng góp](../05-Huong-dan/Quy-uoc-dong-gop.md).

## 2. Bản đồ

Màu theo mức ưu tiên của Kế hoạch MVP: xanh là bắt buộc, vàng là nên có, xám là cắt được. ML-03 không phụ thuộc bước nào nên làm được bất cứ lúc nào trước ML-04. Các bước còn lại đi tuần tự.

```mermaid
flowchart LR
    M01["ML-01<br/>Bảng làm việc"] --> M02["ML-02<br/>Chỉ số,<br/>chia thời gian"]
    M02 --> M04["ML-04<br/>Phương pháp cơ sở,<br/>backtest"]
    M03["ML-03<br/>Mô-đun C"] --> M04
    M04 --> M05["ML-05<br/>Giả lập hết hàng,<br/>cắt tương lai"]
    M05 --> M06["ML-06<br/>Mô-đun A"]
    M06 --> M07["ML-07<br/>Lát mỏng<br/>Mốc 1"]
    M03 --> M07
    M07 --> M08["ML-08<br/>Đặc trưng"]
    M08 --> M09["ML-09<br/>Mô-đun B"]
    M09 --> M10["ML-10<br/>So sánh,<br/>đánh giá đầy đủ"]
    M10 --> M11["ML-11<br/>Thực nghiệm<br/>và số liệu dự thi"]
    M10 -.-> M12["ML-12<br/>Cách phục hồi<br/>thứ hai, thứ ba"]
    M07 -. "run_pipeline" .-> BE["Backend<br/>BE-08"]
    M09 -. "số đo thời gian,<br/>bộ nhớ" .-> BE

    classDef must fill:#bfe3c0,stroke:#2e7d32,color:#1a1a1a
    classDef should fill:#fff0b3,stroke:#b58900,color:#1a1a1a
    classDef later fill:#e0e0e0,stroke:#757575,color:#1a1a1a
    class M01,M02,M03,M04,M05,M06,M07,M11 must
    class M08,M09,M10 should
    class M12,BE later
```

## 3. Tổng quan

| Bước | Công việc | Ứng với | Phụ thuộc | Ưu tiên | Trạng thái |
|---|---|---|---|---|---|
| ML-01 | Bảng làm việc `daily`, `hourly` và dữ liệu thử tự tạo | Việc phát sinh, xem mục 5 | Phase 1 | Bắt buộc | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-02 | MAE, WAPE, bias và cách chia theo thời gian | Phase 2a, mục 1 và 2 | ML-01 | Bắt buộc | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-03 | Mô-đun C và chi phí mô phỏng | Phase 3 | Không | Bắt buộc | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-04 | Trung bình 7 ngày, phân vị từ sai số, backtest cuốn chiếu | Phase 2a, mục 3 | ML-02, ML-03 | Bắt buộc | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-05 | Giả lập hết hàng và bài "cắt tương lai" | Phase 2a, mục 4 và 5 | ML-04 | Bắt buộc | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-06 | Mô-đun A, tỷ lệ tích lũy theo giờ | Phase 4 | ML-05 | Bắt buộc | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-07 | Lát mỏng xuyên suốt, `run_pipeline` | Phase 5, Mốc 1 | ML-03, ML-06 | Bắt buộc | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-08 | Đặc trưng cho mô-đun B | Phase 6, mục 1 | ML-07 | Nên có | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-09 | LightGBM hồi quy phân vị, lưu mô hình, đo thời gian | Phase 6, mục 2 đến 5 | ML-08 | Nên có | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-10 | So sánh với phương pháp cơ sở, đánh giá đầy đủ | Phase 6, mục 6 và Phase 2b | ML-09 | Nên có | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-11 | Thực nghiệm tập lớn, bảng số cho báo cáo | Phase 9, phần ML | ML-07 tối thiểu | Bắt buộc | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-12 | LightGBM theo giờ, phương pháp đối chứng của tác giả | Phase 4, phần cắt được | ML-10 | Cắt được | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |

**Ghi chú đóng trạng thái 12/11/2026:** theo yêu cầu người phụ trách và
[biên bản rà soát độc lập](../03-Ky-thuat/Ra-soat-doc-lap-Backend-ML.md).
“Xong” áp dụng cho đầu ra ML trong repo; không thay CI/review PR. ML-10/11
giữ nguyên kết quả lịch sử và giới hạn tái lập; xem
[diễn giải ML-11](../04-Thuc-nghiem/Ket-qua/Dien-giai-ML11.md).
Không tuyên bố đã chạy lại nghiên cứu trên HEAD hoặc đã nghiệm thu POS thật.

## 4. Chi tiết từng bước

Với mỗi bước, "Đầu ra" là thứ bước đó giao, "Xong khi" là tiêu chí kiểm được, "Cần chốt" là điểm bỏ ngỏ mà bước đó phải quyết bằng số đo (xem mục 5).

### ML-01. Bảng làm việc và dữ liệu thử

Các mô-đun dùng chung bảng `daily` và `hourly` từ CSV 0.1 theo [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md#bảng-làm-việc-và-trạng-thái-thiếu). ML-01 bổ sung bước chuyển đổi này sau `validate_csv`.

- **Đầu ra:** hàm đổi bảng CSV 0.1 đã qua `validate_csv` thành `daily` và `hourly` (cờ hết hàng có ba trạng thái: hết, còn, chưa biết); khung giờ bán 06 đến 21 trong `configs/data.yaml`; bộ sinh dữ liệu thử dùng chung cho kiểm thử.
- **Xong khi:** tệp mẫu 180 dòng đổi được sang hai bảng; tổng 24 giờ của `hourly` khớp `daily`; ô cờ trống vẫn là "chưa biết"; tệp chỉ có số bán ngày cho bảng `hourly` rỗng mà không lỗi.

### ML-02. Chỉ số và chia theo thời gian

- **Đầu ra:** MAE, WAPE, bias (ghi rõ quy ước dấu và trường hợp tổng thực tế bằng 0); mặt nạ "ngày còn hàng suốt khung giờ bán", vì sai số nhu cầu chỉ tính trên các ngày này ([Mô-đun B, mục 7](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md#7-cách-kiểm-chứng)); cách chia theo thời gian (90 ngày huấn luyện, 7 ngày đánh giá).
- **Xong khi:** mỗi chỉ số khớp một ví dụ tính tay; hai phần chia không chồng ngày; ngày có giờ hết hàng hoặc chưa biết bị loại khỏi phép tính sai số.

### ML-03. Mô-đun C

- **Đầu ra:** `α = c_t / (c_t + c_d)` và nội suy tuyến tính giữa hai mức phân vị; từ chối chi phí bằng 0, âm, vô hạn hoặc không phải số (`cost_invalid`); α ngoài lưới thì lấy mức gần nhất và cảnh báo `alpha_clamped`; hàm `recommend` trả mức hàng nên có, α, ngày đích và cảnh báo; hàm chi phí mô phỏng cộng riêng nhóm ngày còn hàng và nhóm ngày có hết hàng.
- **Xong khi:** toàn bộ bài kiểm thử ở [Mô-đun C, mục 4](../03-Ky-thuat/Mo-dun-C-Quyet-dinh-nhap-hang.md#4-điều-kiện-phải-kiểm-tra) qua, gồm hai ví dụ nội suy ra 40 và khoảng 37,3.

### ML-04. Phương pháp cơ sở và backtest cuốn chiếu

- **Đầu ra:** dự báo trung bình 7 ngày (thiếu một ngày trong cửa sổ thì đánh dấu thiếu dự báo); phân vị từ sai số lịch sử của chính phương pháp theo [Phương pháp cơ sở](../04-Thuc-nghiem/Phuong-phap-co-so.md), ghi số ngày sai số đã dùng; vòng backtest cuốn chiếu mà mỗi ngày chỉ dùng dữ liệu trước ngày đó; một lệnh trong `FRESYN-ml/scripts/` chạy trên mẫu 50 chuỗi và in MAE, WAPE, bias, chi phí mô phỏng, tỷ lệ cặp mã hàng–ngày có kết quả.
- **Cần chốt:** lưới phân vị tạm (đề xuất 0,10 đến 0,95, bước 0,05) và số ngày sai số tối thiểu tạm. Cả hai chọn lại ở ML-10.
- **Xong khi:** hai lần chạy cho cùng con số; đổi dữ liệu từ ngày T trở đi không làm đổi dự báo cho T và số ngày sai số dùng cho T.

### ML-05. Giả lập hết hàng và bài "cắt tương lai"

- **Đầu ra:** hàm giả lập (lấy ngày còn hàng suốt khung giờ bán, giả vờ hết hàng từ một giờ, giấu lượng bán sau giờ đó, giữ đáp án, hạt giống cố định); hàm trợ giúp kiểm thử "cắt tương lai" (chạy một phép tính hai lần, một lần đủ dữ liệu và một lần xóa từ ngày D, rồi so kết quả các ngày trước D), áp cho phương pháp cơ sở.
- **Xong khi:** hàm giả lập trả đúng số ngày và đáp án trên dữ liệu tự tạo; bài "cắt tương lai" bắt được một phép tính cố ý dùng trung bình toàn kỳ.
- **Ghi chú:** ML-05 chỉ dựng công cụ. ML-06 áp cho nhu cầu phục hồi, ML-08 áp cho đặc trưng.

### ML-06. Mô-đun A

- **Đầu ra:** giao diện chung cho mọi cách phục hồi, trả `observed_qty`, `recovered_qty`, `is_censored`, `method`, `warnings` theo [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md#bảng-làm-việc-và-trạng-thái-thiếu); tỷ lệ tích lũy theo giờ, trong đó nhịp mua của ngày D chỉ học từ các ngày trước D còn hàng suốt khung giờ bán; ràng buộc `recovered_qty ≥ observed_qty`; các cách dự phòng ở [Mô-đun A, mục 7](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md#7-khi-không-đủ-dữ-liệu) kèm cảnh báo `shared_profile`, `unrecoverable_day`, `missing_stockout_signal`, `missing_hourly_sales`; sai số phục hồi trên mẫu 50 chuỗi ghi vào [Nhật ký thực nghiệm](../04-Thuc-nghiem/Nhat-ky-thuc-nghiem.md).
- **Cần chốt:** ngưỡng tỷ trọng tối thiểu để còn phục hồi; số ngày còn hàng tối thiểu để tin nhịp mua riêng.
- **Xong khi:** hai ví dụ 40 túi ra đúng; ngày không hết hàng giữ nguyên lượng bán; mọi dòng thỏa ràng buộc; bài "cắt tương lai" qua; có số đo sai số phục hồi đầu tiên, kèm lưu ý kết quả có thể lạc quan.

### ML-07. Lát mỏng xuyên suốt (Mốc trình diễn 1)

Đây là điểm chạm duy nhất của Backend với pipeline (xem mục 6).

- **Đầu ra:** `run_pipeline` nhận bảng bán theo giờ, theo ngày và cấu hình, trả nhu cầu phục hồi, phân vị ngày mai, phân vị backtest, cảnh báo theo mặt hàng và thông tin phiên bản, nhận một hàm báo tiến độ (tên và cột theo [Pipeline học máy, mục 8](../03-Ky-thuat/Pipeline-hoc-may.md#8-giao-diện-gọi-từ-backend)); dự báo tạm bằng phân vị thực nghiệm của nhu cầu phục hồi các ngày trước, ghi `method: fallback_baseline`; một lệnh chạy cả luồng trên CSV mẫu và in mức hàng nên có của từng mặt hàng; bài kiểm thử đầu cuối trên dữ liệu tự tạo.
- **Hợp đồng đầu ra** ([BE-04](../03-Ky-thuat/Data-Contract-Backend-ML.md#đầu-ra-ml-để-duyệt-schema-be-04)), Backend kiểm tra trước khi công bố:
  - Một kết quả cho **mọi** sản phẩm của bản chụp, kèm `result_status`: `available` (phương pháp chính), `fallback` (`fallback_baseline`) hoặc `unavailable` (không có phân vị ngày mai, bắt buộc có cảnh báo như `insufficient_forecast_data`). Sản phẩm không có lịch sử trước ngày đích cũng phải có dòng.
  - Mỗi nhóm phân vị có `forecast_origin_date`. Ngày mai: `target_date = date_max + 1`, origin `date_max`, chung cho cả bộ. Backtest ngày T: origin T−1. Mỗi sản phẩm chỉ có một phương pháp phục vụ cho ngày mai.
  - Lưới đúng như cấu hình, mức duy nhất trong (0, 1), tối đa 6 chữ số lẻ; giá trị hữu hạn, không âm, không giảm; không tự điền mức thiếu. Phân vị ở dạng bảng dài (`quantile_level`, `value`).
  - Cảnh báo là mảng mã duy nhất (`[]` khi không có) trong danh mục `short_history`, `missing_hourly_sales`, `missing_stockout_signal`, `shared_profile`, `unrecoverable_day`, `insufficient_forecast_data`. Các lý do nội bộ của ML-04 được ánh xạ sang danh mục này; `alpha_clamped` không lưu.
  - Metadata của lượt: `metadata_version`, lưới thực tế, cấu hình đầy đủ, hạt giống, phiên bản thư viện.
  - Pipeline không tự cập nhật dataset hay lượt phục vụ; Backend sở hữu giao dịch công bố. Có hàm tự kiểm đầu ra; đầu ra sai hợp đồng làm lượt `failed`.
- **Cần chốt:** số ngày tối thiểu để còn gợi ý (`short_history`); số ngày backtest K trong ứng dụng (bộ nghiên cứu dùng 7); quy tắc cho sản phẩm có lịch sử kết thúc trước `date_max`.
- **Xong khi:** một lệnh ra mức hàng nên có cho tệp mẫu; hàm điều phối đã đặt tên và kiểu dữ liệu; Backend nhận được một ví dụ gọi hàm; sáu ca nghiệm thu của hợp đồng BE-04 (chính, dự phòng, không đủ dữ liệu, backtest ngày T, đầu ra sai, mọi sản phẩm `unavailable`) có kiểm thử phía ML.

### ML-08. Đặc trưng cho mô-đun B

- **Đầu ra:** sáu nhóm đặc trưng ở [Mô-đun B, mục 4](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md#4-đặc-trưng); biến trễ và trung bình trượt tính trên nhu cầu phục hồi, lùi ít nhất một ngày so với ngày đích; không dùng thời tiết của ngày đích; khuyến mãi ngày mai tạm coi là không có; danh sách đặc trưng theo thứ tự cố định trong `configs/model.yaml`.
- **Xong khi:** bài "cắt tương lai" qua với mọi cột; mỗi cột có một ví dụ tính tay; mặt hàng thiếu lịch sử được đánh dấu thay vì nhận giá trị bịa.

### ML-09. Mô-đun B

- **Đầu ra:** LightGBM (phiên bản khóa trong `pyproject.toml`), một mô hình cho mỗi mức phân vị và dùng chung cho mọi mặt hàng, bỏ ngày mà A không phục hồi được khỏi tập huấn luyện; sắp xếp lại phân vị bị chéo (ghi số lần) và đưa giá trị âm về 0; lưu mô hình kèm `metadata.json` theo [Pipeline học máy, mục 6](../03-Ky-thuat/Pipeline-hoc-may.md#6-lưu-nạp-mô-hình-và-phiên-bản), nạp lệch danh sách đặc trưng thì báo lỗi; nối vào `run_pipeline` mà không đổi kiểu đầu ra; **số đo thời gian và bộ nhớ** của một lượt trên bảng cỡ một cửa hàng.
- **Xong khi:** năm bài kiểm thử ở [Mô-đun B, mục 7](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md#7-cách-kiểm-chứng) qua; có số đo để chốt [QĐ-04 và QĐ-09](../03-Ky-thuat/Quyet-dinh-ky-thuat.md); Backend không phải sửa gì.

### ML-10. So sánh và đánh giá đầy đủ

- **Đầu ra, phần bắt buộc (Phase 6):** bảng so sánh mô hình B với trung bình 7 ngày trên cùng cặp mã hàng–ngày, lưới và cặp chi phí, báo số cặp so sánh được trên tổng số cặp.
- **Đầu ra, phần làm dày (Phase 2b):** hai phương pháp cơ sở còn lại (cùng ngày tuần trước, LightGBM học thẳng trên lượng bán); kiểm tra hiệu chỉnh phân vị trên ngày còn hàng suốt khung giờ bán; kết quả tách theo nhóm sản phẩm và mức độ hết hàng; nhật ký chạy ghi phiên bản dữ liệu, mã, cấu hình, hạt giống; lưới phân vị, ngưỡng số ngày sai số và siêu tham số chọn trên các mốc **trước** 7 ngày đánh giá cuối rồi giữ cố định, ghi vào `configs/model.yaml` và `configs/cost.yaml`.
- **Xong khi:** có bảng so sánh sinh từ một script; báo riêng sai số dự báo và chi phí mô phỏng; ghi rõ nhóm nào tốt lên và nhóm nào kém đi. Nếu mô hình B không tốt hơn phương pháp cơ sở thì ghi đúng như vậy.

### ML-11. Thực nghiệm tập lớn và số liệu dự thi

- **Đầu ra:** các bước đánh giá chạy lại trên tập lớn hơn mẫu 50 chuỗi; bảng số trong `docs/04-Thuc-nghiem/`, hình trong `FRESYN-ml/reports/`, mỗi bảng và hình có một script sinh ra; ghi công Dingdong-Inc và giấy phép CC BY 4.0 trên từng hình và bảng; soát câu chữ thuyết minh và slide để phân biệt sai số dự báo, chi phí mô phỏng và kết quả vận hành (chưa có).
- **Kết quả:** [bảng số](../04-Thuc-nghiem/Ket-qua/ml-11-164-chuoi.md) và [hình pinball](../../FRESYN-ml/reports/ml-11-164-chuoi.svg) trên 164 chuỗi.
- **Xong khi:** có bảng số cho báo cáo; không câu nào tuyên bố tỷ lệ giảm lãng phí, mức tăng lợi nhuận hay số tiền tiết kiệm. Nếu ML-08 đến ML-10 bị cắt, chạy với phân vị thực nghiệm của ML-07 và ghi rõ điều đó.

### ML-12. Cách phục hồi thứ hai và thứ ba (cắt được)

- **Đầu ra:** LightGBM theo giờ, chỉ học trên giờ còn hàng, mô hình cho ngày D không thấy dữ liệu từ D trở đi; đối chứng bằng biến thể DLinear từ danh sách phương pháp của tác giả (kho Dingdong giấy phép Apache 2.0; dùng bản NumPy thích ứng với giả lập ML-05); so ba cách bằng giả lập hết hàng của ML-05.
- **Kết quả:** [bảng so sánh](../04-Thuc-nghiem/Ket-qua/ml-12-phuc-hoi.md). Chỉ làm khi ML-10 xong và còn thời gian.

## 5. Quyết định còn mở và nơi chốt

Mỗi điểm được chốt ở một bước, bằng số đo, và ghi vào tệp cấu hình.

| Điểm cần chốt | Chốt ở | Cách chốt |
|---|---|---|
| Lưới phân vị; số ngày sai số tối thiểu của phương pháp cơ sở | Tạm ở ML-04, chốt ở ML-10 | Lưới phủ ít nhất 0,3 đến 0,9. Chọn trên lịch sử trước kỳ đánh giá cuối. |
| Ngưỡng tỷ trọng tối thiểu để còn phục hồi | ML-06 | Xem sai số phục hồi theo tỷ trọng trong giả lập. |
| Số ngày tối thiểu để tin nhịp mua riêng | ML-06 | So nhịp mua riêng với nhịp mua chung trong giả lập. |
| Số ngày tối thiểu để còn gợi ý | ML-07 | Người phụ trách ML đề xuất, nhóm duyệt vì ảnh hưởng tới giao diện. |
| Số ngày backtest K trong ứng dụng | ML-07, xem lại ở ML-09 | Phụ thuộc thời gian chạy đo được. |
| Danh sách đặc trưng và siêu tham số | ML-10 | Backtest trước kỳ đánh giá cuối. |
| Mô hình B học từ dữ liệu nào (QĐ-04) | Đã chốt cho MVP, xác nhận 12/11/2026 | Huấn luyện trên dữ liệu cửa hàng sau mỗi upload; số đo ML/Docker trong [bàn giao BE-10](../../FRESYN-backend/BE-10-handoff.md). Review PR vẫn theo quy trình nhóm. |
| Có dùng nhãn ước lượng với trọng số thấp hơn không | Sau ML-10, nếu còn thời gian | So hai cách trong backtest. |

Người phụ trách ML chốt các ngưỡng và ghi vào `FRESYN-ml/configs/`. Cần rà soát độc lập trước khi gộp ML-04, ML-06, ML-08 và ML-09, với câu hỏi cụ thể là "chỗ nào dùng dữ liệu từ ngày đích trở đi".

## 6. Điểm giao với Backend và Frontend

| Sau bước | ML giao | Dùng để |
|---|---|---|
| ML-03 | `recommend`, hàm chi phí mô phỏng | Endpoint gợi ý nhập và so sánh kịch bản; có thể nối trước với phân vị giả. |
| ML-07 | `run_pipeline`, tên cột các bảng, `result_status` cho mọi sản phẩm, danh mục mã cảnh báo, metadata lượt, một ví dụ gọi | BE-08 và kiểm tra hợp đồng trước khi công bố. |
| ML-09 | Số đo thời gian và bộ nhớ của một lượt | Chọn cách chạy nền và đặt giới hạn chờ. |

- Đổi tên cột hay chữ ký hàm sau ML-07 là đổi hợp đồng, cần người phụ trách Backend duyệt.
- **Frontend** dịch các mã `warnings` và `method` sang tiếng Việt ở `FRESYN-frontend/src/lib/labels.ts`. Thêm mã cảnh báo hoặc tên phương pháp mới thì báo Frontend để thêm nhãn; không thì giao diện hiện mã thô. Chi tiết ở [Lộ trình Frontend, mục 3](Lo-trinh-frontend.md#3-điểm-giao-với-backend-và-ml).

## 7. Thứ tự cắt khi gần hạn

Theo [Lộ trình tổng thể, mục 4](Lo-trinh-tong-the.md#4-khi-hạn-dự-thi-gần-ba-mốc-trình-diễn), cắt từ trên xuống:

1. ML-12.
2. Phần làm dày của ML-10. Báo cáo ghi rõ chưa kiểm tra hiệu chỉnh phân vị.
3. ML-08, ML-09 và phần bắt buộc của ML-10. Hệ thống dùng phân vị thực nghiệm của ML-07 và ghi rõ trên giao diện là cách dự phòng.

**Không được cắt:** bài "cắt tương lai" (ML-05, ML-06), ràng buộc nhu cầu phục hồi ≥ lượng bán (ML-06) và điều kiện chi phí dương (ML-03).

## 8. Quy tắc cập nhật

1. Làm xong một bước thì sửa cột trạng thái ở mục 3 và đánh dấu mục tương ứng trong Kế hoạch MVP, kèm bằng chứng.
2. Khi cả các bước của một phase xong, sửa dòng phase đó ở [Lộ trình tổng thể, mục 7](Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái).
3. Mọi ngưỡng đã chốt ở mục 5 ghi vào `FRESYN-ml/configs/` và cập nhật mục "Vấn đề còn bỏ ngỏ" của đặc tả liên quan.
4. Mọi con số về hiệu quả dùng thì dự kiến cho tới khi có số đo, và nói rõ đó là sai số dự báo, chi phí mô phỏng hay kết quả vận hành.

## Phụ lục. Gợi ý khi làm bằng Claude Code

Chỉ dành cho người thực hiện từng bước, không ảnh hưởng tới tiêu chí xong. Khuyến nghị dựa trên tính chất việc, **chưa đo trên dự án này**.

| Bước | Model | Mức nỗ lực | Lý do |
|---|---|---|---|
| ML-01, ML-02, ML-03 | Sonnet 5.5 | `medium` | Đặc tả đủ, kết quả kiểm được bằng tay. |
| ML-04, ML-05 | Opus 5.5 | `high`, `medium` | Quy tắc thời gian: sai không báo lỗi mà cho kết quả đẹp. |
| ML-06, ML-08, ML-09 | Opus 5.5 | `high` | Nhiều trường hợp biên và nguy cơ rò rỉ dữ liệu tương lai. |
| ML-07 | Opus 5.5 | `medium` | Phần lớn là ghép mảnh; cẩn thận chữ ký hàm vì Backend gọi nó. |
| ML-10 | Fable 5.2 | `high` | Kết luận đi vào thuyết minh, cần nói được "chưa đủ bằng chứng". |
| ML-11 | Opus 5.5 để chạy (`medium`), Fable 5.2 để diễn giải (`high`) | | |
| ML-12 | Opus 5.5 | `high` | Chỉ làm khi còn thời gian. |

Nâng một mức nỗ lực khi sửa hai lần mà kiểm thử vẫn hỏng; hạ xuống `low` cho việc theo sau như cập nhật bảng trạng thái. Không bước nào cần `max`. Opus 5.5 mặc định `medium`, nên phải đặt `high` bằng tay ở các bước ghi `high`.
