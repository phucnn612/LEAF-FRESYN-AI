# Lộ trình ML

Lộ trình riêng của mảng Học máy để hoàn thành phần ML trong [Kế hoạch MVP](Ke-hoach-MVP.md): Phase 2 đến 6 và phần thực nghiệm của Phase 9. Tài liệu này chia các phase đó thành 12 bước nhỏ, mỗi bước là một PR, và ghi model cùng mức nỗ lực nên dùng khi làm với Claude Code.

> **Trạng thái:** đề xuất của người phụ trách ML, viết ngày 12/11/2026, chưa được nhóm duyệt. Phạm vi, thứ tự và tiêu chí xong lấy từ Kế hoạch MVP và các đặc tả trong `docs/03-Ky-thuat/`. Cột model và mức nỗ lực là khuyến nghị dựa trên tính chất từng việc, **chưa được đo trên dự án này**.

## 1. Cách đọc

| Từ khóa | Nghĩa |
|---|---|
| **ML-01 … ML-12** | Bước của lộ trình này. Dùng tiền tố `ML-` để không nhầm với Phase 1 đến 9 của lộ trình chung và BE-01 đến BE-11 của [lộ trình backend](Lo-trinh-backend.md). |
| **Ứng với** | Mục của Kế hoạch MVP mà bước này hoàn thành. Tiêu chí "xong khi" của Kế hoạch MVP vẫn là tiêu chí gốc. |
| **Model, nỗ lực** | Model Claude và mức nỗ lực (`low`, `medium`, `high`, `xhigh`, `max`) nên chọn khi bắt đầu bước đó. Cách chọn ở mục 4. |
| **Trạng thái** | Dùng bộ năm giá trị của [Lộ trình tổng thể, mục 7](Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái). Trạng thái từng bước ML ghi ở bảng mục 3 của tài liệu này. Trạng thái Phase 2 đến 6 vẫn ghi ở Lộ trình tổng thể. |

Mỗi bước đi theo nhịp chung của Kế hoạch MVP: đọc tài liệu, viết kiểm thử, làm, ghi bằng chứng, nhóm xác nhận. Mỗi bước mở một nhánh và một PR theo [Quy ước đóng góp](../05-Huong-dan/Quy-uoc-dong-gop.md).

## 2. Bản đồ

Màu theo mức ưu tiên của Kế hoạch MVP: xanh là bắt buộc, vàng là nên có, xám là cắt được.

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

ML-03 không phụ thuộc bước nào, nên làm được bất cứ lúc nào trước ML-04. Lộ trình này có một người làm, nên các bước còn lại đi tuần tự.

## 3. Tổng quan

| Bước | Công việc | Ứng với | Phụ thuộc | Ưu tiên | Model | Nỗ lực | Trạng thái |
|---|---|---|---|---|---|---|---|
| ML-01 | Bảng làm việc `daily`, `hourly` và dữ liệu thử tự tạo | Việc phát sinh, xem mục 5 | Phase 1 | Bắt buộc | Sonnet 5.5 | `medium` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-02 | MAE, WAPE, bias và cách chia theo thời gian | Phase 2a, mục 1 và 2 | ML-01 | Bắt buộc | Sonnet 5.5 | `medium` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-03 | Mô-đun C và chi phí mô phỏng | Phase 3 | Không | Bắt buộc | Sonnet 5.5 | `medium` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-04 | Trung bình 7 ngày, phân vị từ sai số, backtest cuốn chiếu | Phase 2a, mục 3 | ML-02, ML-03 | Bắt buộc | Opus 5.5 | `high` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-05 | Giả lập hết hàng và bài "cắt tương lai" | Phase 2a, mục 4 và 5 | ML-04 | Bắt buộc | Opus 5.5 | `medium` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-06 | Mô-đun A, tỷ lệ tích lũy theo giờ | Phase 4 | ML-05 | Bắt buộc | Opus 5.5 | `high` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-07 | Lát mỏng xuyên suốt, `run_pipeline` | Phase 5, Mốc 1 | ML-03, ML-06 | Bắt buộc | Opus 5.5 | `medium` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-08 | Đặc trưng cho mô-đun B | Phase 6, mục 1 | ML-07 | Nên có | Opus 5.5 | `high` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-09 | LightGBM hồi quy phân vị, lưu mô hình, đo thời gian | Phase 6, mục 2 đến 5 | ML-08 | Nên có | Opus 5.5 | `high` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-10 | So sánh với phương pháp cơ sở, đánh giá đầy đủ | Phase 6, mục 6 và Phase 2b | ML-09 | Nên có | Fable 5.2 | `high` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-11 | Thực nghiệm tập lớn, bảng số cho báo cáo | Phase 9, phần ML | ML-07 tối thiểu | Bắt buộc | Opus 5.5 để chạy, Fable 5.2 để diễn giải | `medium`, `high` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |
| ML-12 | LightGBM theo giờ, phương pháp đối chứng của tác giả | Phase 4, phần cắt được | ML-10 | Cắt được | Opus 5.5 | `high` | Xong — rà soát kỹ thuật độc lập 12/11/2026; phạm vi/bằng chứng ở ghi chú dưới bảng |

**Ghi chú đóng trạng thái 12/11/2026:** theo yêu cầu người phụ trách và
[biên bản rà soát độc lập](../03-Ky-thuat/Ra-soat-doc-lap-Backend-ML.md).
“Xong” áp dụng cho đầu ra ML trong repo; không thay CI/review PR. ML-10/11
giữ nguyên kết quả lịch sử và giới hạn tái lập; xem
[diễn giải ML-11](../04-Thuc-nghiem/Ket-qua/Dien-giai-ML11.md).
Không tuyên bố đã chạy lại nghiên cứu trên HEAD hoặc đã nghiệm thu POS thật.

## 4. Chọn model và mức nỗ lực

Bốn model hiện có, giá theo bảng giá API của Anthropic tại ngày 03/11/2026 (đô la cho một triệu token vào và ra). Nếu dùng gói thuê bao thì con số này phản ánh mức tiêu hạn mức tương đối, không phải tiền trả theo lượt.

| Model | Giá vào / ra | So với Opus 5.5 | Dùng khi |
|---|---|---|---|
| Fable 5.2 | 8 / 40 | Gấp 2 | Việc cần phán đoán phương pháp và kết luận sẽ đi vào báo cáo dự thi. Một lượt có thể chạy nhiều phút. |
| Opus 5.5 | 4 / 20 | 1 | Mặc định cho mã có rủi ro sai mà không ai thấy: quy tắc thời gian, trường hợp biên, giao diện với backend. |
| Sonnet 5.5 | 2 / 10 | Một nửa | Việc có đặc tả đầy đủ và kết quả kiểm được bằng tay. |
| Haiku 5.5 | 0,10 / 0,50 | Khoảng 1/40 | Việc lặp lại không cần suy luận: đánh dấu ô, sửa liên kết, đổi tên. |

Ba câu hỏi quyết định lựa chọn cho từng bước:

1. **Sai thì có ai thấy không?** Rò rỉ dữ liệu tương lai cho kết quả đẹp và không báo lỗi. Bước nào đụng tới [quy tắc thời gian](../03-Ky-thuat/Pipeline-hoc-may.md#4-quy-tắc-thời-gian) thì dùng Opus 5.5 ở `high` (ML-04, ML-06, ML-08, ML-09).
2. **Đặc tả đã đủ chưa?** Mô-đun C có công thức, ví dụ số và danh sách kiểm thử, nên Sonnet 5.5 đủ. Mô-đun A còn ngưỡng chưa chốt, nên cần model mạnh hơn và người quyết.
3. **Kết quả là mã hay là kết luận?** ML-10 và phần diễn giải của ML-11 tạo ra nhận định "phục hồi có giúp dự báo không". Đây là chỗ dùng Fable 5.2.

Quy tắc dùng mức nỗ lực:

- Bắt đầu ở mức ghi trong bảng. Opus 5.5 mặc định `medium`, nên phải đặt `high` bằng tay ở các bước ghi `high`.
- Nâng một mức khi sửa hai lần mà kiểm thử vẫn hỏng, hoặc khi model bỏ sót trường hợp biên đã ghi trong đặc tả. Với Fable 5.2, chỉ lên `xhigh` khi `high` cho kết quả kém rõ rệt.
- Hạ xuống `low` cho việc theo sau trong cùng bước: cập nhật bảng trạng thái, sửa chính tả, chạy lại lệnh.
- Không dùng `max`. Không bước nào trong lộ trình này cần tới.

Hai quy tắc không phụ thuộc model:

- **Người quyết các ngưỡng.** Model đề xuất và chạy backtest. Ngưỡng tỷ trọng, số ngày tối thiểu, lưới phân vị do người phụ trách ML chốt và ghi vào `FRESYN-ml/configs/`.
- **Rà soát độc lập trước khi gộp** cho ML-04, ML-06, ML-08 và ML-09: dùng một model khác model đã viết, hoặc Codex theo `CLAUDE.md`, với câu hỏi cụ thể là "chỗ nào dùng dữ liệu từ ngày đích trở đi".

Bảng model nên được xem lại khi có model mới hoặc khi một bước cho thấy khuyến nghị sai.

## 5. Chi tiết từng bước

### ML-01. Bảng làm việc và dữ liệu thử

**Vì sao có bước này.** Kế hoạch MVP không liệt kê việc này, nhưng mọi mô-đun đều cần nó. Kho mã hiện có `validate_csv` và bộ ánh xạ từ nguồn nghiên cứu sang CSV, chưa có hàm đổi CSV 0.1 thành hai bảng `daily` và `hourly` mà [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md#bảng-làm-việc-và-trạng-thái-thiếu) quy định. Theo quy tắc 2 của Lộ trình tổng thể, việc phát sinh được ghi vào lộ trình trước khi làm.

- [x] Hàm đổi bảng CSV 0.1 đã qua `validate_csv` thành `daily` và `hourly`. Ngày thành kiểu ngày, lượng bán thành số, cờ hết hàng thành ba trạng thái (hết, còn, chưa biết).
- [x] Khung giờ bán 06 đến 21 đặt trong `configs/data.yaml`, không viết cứng trong mã.
- [x] Bộ sinh dữ liệu nhỏ dùng chung cho kiểm thử: vài mặt hàng, vài chục ngày, có ngày hết hàng, ngày thiếu cờ và mặt hàng chỉ có số bán ngày.

**Xong khi:** tệp mẫu 180 dòng đổi được sang hai bảng; tổng 24 giờ của `hourly` khớp `daily`; ô cờ trống vẫn là "chưa biết" sau khi đổi; tệp chỉ có số bán ngày cho bảng `hourly` rỗng mà không lỗi.

**Model:** Sonnet 5.5, `medium`. Hợp đồng đã ghi rõ từng cột và trạng thái thiếu.

### ML-02. Chỉ số và chia theo thời gian

- [x] Hàm MAE, WAPE, bias. Ghi rõ quy ước dấu của bias và cách xử lý khi tổng thực tế bằng 0.
- [x] Mặt nạ "ngày còn hàng suốt khung giờ bán". Sai số nhu cầu chỉ tính trên các ngày này ([Mô-đun B, mục 7](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md#7-cách-kiểm-chứng)).
- [x] Cách chia theo thứ tự thời gian: 90 ngày huấn luyện, 7 ngày đánh giá, giữ như bộ gốc.

**Xong khi:** mỗi chỉ số khớp một ví dụ tính tay; hai phần chia không chồng ngày; ngày có giờ hết hàng hoặc chưa biết trạng thái bị loại khỏi phép tính sai số.

**Model:** Sonnet 5.5, `medium`. Công thức ngắn, kiểm được bằng tay.

### ML-03. Mô-đun C

- [x] `α = c_t / (c_t + c_d)` và nội suy tuyến tính giữa hai mức phân vị.
- [x] Từ chối chi phí bằng 0, âm, vô hạn hoặc không phải số, với mã lỗi `cost_invalid`.
- [x] α ngoài lưới thì lấy mức gần nhất và cảnh báo `alpha_clamped`.
- [x] Hàm `recommend` trả mức hàng nên có, α, ngày đích và cảnh báo.
- [x] Hàm chi phí mô phỏng trong `fresyn_ml.evaluation`, cộng riêng nhóm ngày còn hàng và nhóm ngày có hết hàng.

**Xong khi:** toàn bộ bài kiểm thử ở [Mô-đun C, mục 4](../03-Ky-thuat/Mo-dun-C-Quyet-dinh-nhap-hang.md#4-điều-kiện-phải-kiểm-tra) qua, gồm hai ví dụ nội suy ra 40 và khoảng 37,3.

**Model:** Sonnet 5.5, `medium`. Đây là bước có đặc tả đầy đủ nhất của cả lộ trình.

### ML-04. Phương pháp cơ sở và backtest cuốn chiếu

- [x] Dự báo trung bình 7 ngày. Thiếu một ngày trong cửa sổ thì đánh dấu thiếu dự báo.
- [x] Phân vị từ sai số lịch sử của chính phương pháp, theo bốn bước ở [Phương pháp cơ sở](../04-Thuc-nghiem/Phuong-phap-co-so.md). Ghi số ngày sai số đã dùng và lý do khi để trống.
- [x] Vòng backtest cuốn chiếu: mỗi ngày đánh giá chỉ dùng dữ liệu trước ngày đó.
- [x] Một lệnh trong `FRESYN-ml/scripts/` chạy backtest trên mẫu 50 chuỗi, in MAE, WAPE, bias, chi phí mô phỏng và tỷ lệ cặp mã hàng–ngày có kết quả.

**Cần chốt trong bước này:** lưới phân vị tạm thời (đề xuất 0,10 đến 0,95, bước 0,05) và số ngày sai số tối thiểu tạm thời. Cả hai được chọn lại ở ML-10.

**Xong khi:** một lệnh chạy backtest; hai lần chạy cho cùng con số; đổi dữ liệu từ ngày T trở đi không làm đổi dự báo cho T và số ngày sai số dùng cho T.

**Model:** Opus 5.5, `high`. Sai số `e(d)` chỉ được tính từ dự báo lập trước ngày d, và chỉ trên ngày còn hàng. Đây là chỗ rò rỉ đầu tiên có thể xảy ra.

### ML-05. Giả lập hết hàng và bài "cắt tương lai"

- [x] Hàm giả lập: lấy ngày còn hàng suốt khung giờ bán, giả vờ hết hàng từ một giờ, giấu lượng bán sau giờ đó, giữ lại đáp án. Có hạt giống cố định.
- [x] Hàm trợ giúp kiểm thử "cắt tương lai" dùng chung: chạy một phép tính hai lần, một lần đủ dữ liệu và một lần đã xóa từ ngày D, rồi so kết quả của các ngày trước D.
- [x] Áp bài kiểm thử đó cho phương pháp cơ sở của ML-04.

**Xong khi:** hàm giả lập trả đúng số ngày và đáp án trên dữ liệu tự tạo; bài "cắt tương lai" bắt được một phép tính cố ý dùng trung bình toàn kỳ.

**Model:** Opus 5.5, `medium`. Mã ngắn, nhưng đây là thước đo cho mô-đun A, nên phải có bài kiểm thử chứng minh thước đo phát hiện được lỗi.

**Ghi chú.** Kế hoạch MVP yêu cầu bài "cắt tương lai" cho đặc trưng và nhu cầu phục hồi. Hai thứ đó chưa có ở bước này. ML-05 dựng công cụ; ML-06 áp cho nhu cầu phục hồi, ML-08 áp cho đặc trưng.

### ML-06. Mô-đun A

- [x] Giao diện chung cho mọi cách phục hồi, trả bảng theo [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md#bảng-làm-việc-và-trạng-thái-thiếu): `observed_qty`, `recovered_qty`, `is_censored`, `method`, `warnings`.
- [x] Tỷ lệ tích lũy theo giờ. Nhịp mua của ngày D chỉ học từ các ngày trước D còn hàng suốt khung giờ bán. Chỉ dùng cờ 06 đến 21.
- [x] Ràng buộc `recovered_qty ≥ observed_qty`.
- [x] Các cách dự phòng ở [Mô-đun A, mục 7](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md#7-khi-không-đủ-dữ-liệu), kèm cảnh báo `shared_profile`, `unrecoverable_day`, `missing_stockout_signal`, `missing_hourly_sales`.
- [x] Chạy giả lập hết hàng của ML-05 trên mẫu 50 chuỗi, ghi sai số phục hồi vào [Nhật ký thực nghiệm](../04-Thuc-nghiem/Nhat-ky-thuc-nghiem.md).

**Cần chốt trong bước này:** ngưỡng tỷ trọng tối thiểu để còn phục hồi; số ngày còn hàng tối thiểu để tin nhịp mua riêng của mặt hàng. "Ngày tương đồng" bắt đầu với mọi ngày còn hàng trước D.

**Xong khi:** hai ví dụ 40 túi ra đúng; ngày không hết hàng giữ nguyên lượng bán; mọi dòng thỏa ràng buộc; bài "cắt tương lai" qua; có số đo sai số phục hồi đầu tiên, kèm lưu ý kết quả có thể lạc quan.

**Model:** Opus 5.5, `high`, rồi rà soát độc lập trước khi gộp. Đây là bước khó nhất trên đường găng: nhiều trường hợp biên, và sai ở đây làm lệch nhãn huấn luyện của mọi bước sau.

### ML-07. Lát mỏng xuyên suốt (Mốc trình diễn 1)

- [x] `run_pipeline` nhận bảng bán theo giờ, theo ngày và cấu hình; trả nhu cầu phục hồi, phân vị ngày mai, phân vị backtest, cảnh báo theo mặt hàng và thông tin phiên bản. Nhận một hàm báo tiến độ. Tên và cột theo [Pipeline học máy, mục 8](../03-Ky-thuat/Pipeline-hoc-may.md#8-giao-diện-gọi-từ-backend).
- [x] Dự báo tạm bằng phân vị thực nghiệm của nhu cầu phục hồi các ngày trước, ghi `method: fallback_baseline`.
- [x] Một lệnh chạy cả luồng trên tệp CSV mẫu và in mức hàng nên có của từng mặt hàng.
- [x] Bài kiểm thử đầu cuối trên dữ liệu tự tạo của ML-01.

**Đầu ra theo [hợp đồng BE-04](../03-Ky-thuat/Data-Contract-Backend-ML.md#đầu-ra-ml-để-duyệt-schema-be-04)** (bổ sung từ PR #5 ngày 12/11/2026, đang chờ nhóm duyệt cùng schema BE-04):

- [x] Trả một kết quả cho **mọi** sản phẩm của bản chụp, kèm `result_status`: `available` (phương pháp chính), `fallback` (`fallback_baseline`) hoặc `unavailable` (không có phân vị ngày mai, bắt buộc có cảnh báo như `insufficient_forecast_data`). Sản phẩm không có lịch sử trước ngày đích cũng phải có dòng, không bị bỏ như ở `forecast_for_day` hiện tại.
- [x] Mỗi nhóm phân vị có `forecast_origin_date`. Ngày mai: `target_date = date_max + 1`, origin `date_max`, chung cho cả bộ, kể cả sản phẩm có lịch sử kết thúc sớm. Backtest ngày T: origin T−1. Mỗi sản phẩm chỉ có một phương pháp phục vụ cho ngày mai.
- [x] Lưới đúng như cấu hình, mức duy nhất trong (0, 1) và tối đa 6 chữ số lẻ; giá trị hữu hạn, không âm, không giảm. Không tự điền mức thiếu.
- [x] Cảnh báo là mảng mã duy nhất, `[]` khi không có, chỉ dùng danh mục `short_history`, `missing_hourly_sales`, `missing_stockout_signal`, `shared_profile`, `unrecoverable_day`, `insufficient_forecast_data`. Ánh xạ các lý do nội bộ của ML-04 (`missing_point_forecast`, `insufficient_error_days`, `no_history`) sang danh mục này. Không lưu `alpha_clamped`.
- [x] Metadata của lượt: `metadata_version`, lưới thực tế, nội dung cấu hình đầy đủ (gồm quy tắc dữ liệu thiếu và ngưỡng fallback), hạt giống, phiên bản thư viện.
- [x] Không tự cập nhật dataset hay lượt phục vụ; Backend sở hữu giao dịch công bố. Đầu ra sai hợp đồng phải làm lượt `failed`, nên có hàm tự kiểm đầu ra trước khi trả.
- [x] Đổi tên cột phân vị `q{level:.2f}` của ML-04 sang dạng không trùng khi lưới có mức lẻ hơn 2 chữ số (ví dụ bảng dài `quantile_level`, `value` như hợp đồng).

**Cần chốt trong bước này:** số ngày tối thiểu để còn gợi ý (`short_history`); số ngày backtest K trong ứng dụng (bộ nghiên cứu dùng 7); quy tắc cho sản phẩm có lịch sử kết thúc trước `date_max` (fallback hay `unavailable`).

**Xong khi:** một lệnh ra mức hàng nên có cho tệp mẫu; hàm điều phối đã đặt tên và kiểu dữ liệu; Backend nhận được một ví dụ gọi hàm; sáu ca nghiệm thu trong bảng của hợp đồng BE-04 (chính, dự phòng, không đủ dữ liệu, backtest ngày T, đầu ra sai, mọi sản phẩm `unavailable`) có bài kiểm thử phía ML.

**Model:** Opus 5.5, `medium`. Phần lớn là ghép các mảnh đã có. Chỗ cần cẩn thận là chữ ký hàm, vì Backend sẽ gọi nó và đổi sau thì tốn.

### ML-08. Đặc trưng cho mô-đun B

- [x] Sáu nhóm đặc trưng ở [Mô-đun B, mục 4](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md#4-đặc-trưng). Biến trễ và trung bình trượt tính trên nhu cầu phục hồi, lùi ít nhất một ngày so với ngày đích.
- [x] Không dùng thời tiết của ngày đích. Khuyến mãi ngày mai tạm coi là không có.
- [x] Danh sách đặc trưng theo thứ tự cố định, ghi trong `configs/model.yaml`.
- [x] Bài "cắt tương lai" cho bảng đặc trưng.

**Xong khi:** bài "cắt tương lai" qua với mọi cột; mỗi cột có một ví dụ tính tay; mặt hàng thiếu lịch sử được đánh dấu thay vì nhận giá trị bịa.

**Model:** Opus 5.5, `high`, rồi rà soát độc lập. Rò rỉ dữ liệu trong đặc trưng là lỗi phổ biến nhất của dự báo chuỗi thời gian.

### ML-09. Mô-đun B

- [x] Thêm LightGBM vào `pyproject.toml` với phiên bản khóa.
- [x] Một mô hình cho mỗi mức phân vị, một mô hình chung cho mọi mặt hàng. Bỏ ngày mà A không phục hồi được khỏi tập huấn luyện.
- [x] Sắp xếp lại phân vị bị chéo và ghi số lần phải sắp xếp. Đưa giá trị âm về 0.
- [x] Lưu mô hình kèm `metadata.json` theo [Pipeline học máy, mục 6](../03-Ky-thuat/Pipeline-hoc-may.md#6-lưu-nạp-mô-hình-và-phiên-bản). Khi nạp, danh sách đặc trưng lệch thì báo lỗi.
- [x] Nối vào `run_pipeline` mà không đổi kiểu đầu ra. Mặt hàng thiếu lịch sử vẫn dùng `fallback_baseline`.
- [x] **Đo thời gian và bộ nhớ của một lượt xử lý** trên bảng cỡ một cửa hàng.

**Xong khi:** năm bài kiểm thử ở [Mô-đun B, mục 7](../03-Ky-thuat/Mo-dun-B-Du-bao-nhu-cau.md#7-cách-kiểm-chứng) qua; có số đo thời gian và bộ nhớ để chốt [QĐ-04 và QĐ-09](../03-Ky-thuat/Quyet-dinh-ky-thuat.md); Backend không phải sửa gì.

**Model:** Opus 5.5, `high`. Lệnh đo và lệnh huấn luyện lặp lại thì hạ xuống `low`.

### ML-10. So sánh và đánh giá đầy đủ

Phần bắt buộc của Phase 6:

- [x] Bảng so sánh mô hình B với trung bình 7 ngày trên cùng cặp mã hàng–ngày, cùng lưới, cùng cặp chi phí. Báo số cặp so sánh được trên tổng số cặp.

Phần làm dày của Phase 2b:

- [x] Hai phương pháp cơ sở còn lại: cùng ngày tuần trước, LightGBM học thẳng trên lượng bán.
- [x] Kiểm tra hiệu chỉnh phân vị trên ngày còn hàng suốt khung giờ bán.
- [x] Tách kết quả theo nhóm sản phẩm và mức độ hết hàng.
- [x] Nhật ký chạy ghi phiên bản dữ liệu, mã, cấu hình, hạt giống.
- [x] Chọn lưới phân vị, ngưỡng số ngày sai số và siêu tham số trên các mốc lịch sử **trước** 7 ngày đánh giá cuối, rồi giữ cố định. Ghi vào `configs/model.yaml` và `configs/cost.yaml`.

**Xong khi:** có bảng so sánh sinh từ một script; báo riêng sai số dự báo và chi phí mô phỏng; ghi rõ nhóm nào tốt lên và nhóm nào kém đi.

**Model:** Fable 5.2, `high`. Kết luận của bước này đi thẳng vào thuyết minh, nên cần model biết nói "chưa đủ bằng chứng". Nếu mô hình B không tốt hơn phương pháp cơ sở thì ghi đúng như vậy.

### ML-11. Thực nghiệm tập lớn và số liệu dự thi

- [x] Chạy lại các bước đánh giá trên tập lớn hơn mẫu 50 chuỗi (hồ sơ nêu 50 đến 200 chuỗi trước khi chạy tập lớn).
- [x] Ghi bảng số vào `docs/04-Thuc-nghiem/`, hình vào `FRESYN-ml/reports/`, mỗi bảng và hình có một script sinh ra.
- [x] Ghi công Dingdong-Inc và giấy phép CC BY 4.0 trên từng hình và bảng.
- [x] Soát câu chữ của thuyết minh và slide: phân biệt sai số dự báo, chi phí mô phỏng và kết quả vận hành (chưa có).

[Bảng số ML-11](../04-Thuc-nghiem/Ket-qua/ml-11-164-chuoi.md) và [hình pinball](../../FRESYN-ml/reports/ml-11-164-chuoi.svg).

**Xong khi:** có bảng số cho báo cáo; không câu nào tuyên bố tỷ lệ giảm lãng phí, mức tăng lợi nhuận hay số tiền tiết kiệm.

**Model:** Opus 5.5 ở `medium` để chạy và sinh bảng, Fable 5.2 ở `high` để đọc kết quả và soát câu chữ. Nếu ML-08 đến ML-10 bị cắt, bước này chạy với phân vị thực nghiệm của ML-07 và ghi rõ điều đó.

### ML-12. Cách phục hồi thứ hai và thứ ba (cắt được)

- [x] LightGBM theo giờ, chỉ học trên giờ còn hàng, mô hình cho ngày D không thấy dữ liệu từ D trở đi.
- [x] Đối chứng bằng biến thể DLinear từ danh sách phương pháp của tác giả. Đã kiểm tra giấy phép Apache 2.0 của kho Dingdong. Kết quả dùng bản NumPy thích ứng với giả lập ML-05.
- [x] So ba cách bằng giả lập hết hàng của ML-05. [Bảng kết quả](../04-Thuc-nghiem/Ket-qua/ml-12-phuc-hoi.md).

**Model:** Opus 5.5, `high`. Chỉ làm khi ML-10 xong và còn thời gian.

## 6. Quyết định còn mở và nơi chốt

Các điểm dưới đây đang bỏ ngỏ trong đặc tả. Mỗi điểm được chốt ở một bước, bằng số đo, và ghi vào tệp cấu hình.

| Điểm cần chốt | Chốt ở | Cách chốt |
|---|---|---|
| Lưới phân vị | Tạm ở ML-04, chốt ở ML-10 | Phủ ít nhất 0,3 đến 0,9. Chọn trên lịch sử trước kỳ đánh giá cuối. |
| Số ngày sai số tối thiểu của phương pháp cơ sở | Tạm ở ML-04, chốt ở ML-10 | Như trên. |
| Ngưỡng tỷ trọng tối thiểu để còn phục hồi | ML-06 | Xem sai số phục hồi theo tỷ trọng trong giả lập. |
| Số ngày tối thiểu để tin nhịp mua riêng | ML-06 | So nhịp mua riêng với nhịp mua chung trong giả lập. |
| Số ngày tối thiểu để còn gợi ý | ML-07 | Người phụ trách ML đề xuất, nhóm duyệt vì ảnh hưởng tới giao diện. |
| Số ngày backtest K trong ứng dụng | ML-07, xem lại ở ML-09 | Phụ thuộc thời gian chạy đo được. |
| Danh sách đặc trưng và siêu tham số | ML-10 | Backtest trước kỳ đánh giá cuối. |
| Mô hình B học từ dữ liệu nào (QĐ-04) | Đã chốt cho MVP, người phụ trách Backend–ML xác nhận 12/11/2026 | Huấn luyện trên dữ liệu cửa hàng sau mỗi upload; có số đo ML/Docker trong [bàn giao BE-10](../../FRESYN-backend/BE-10-handoff.md). Review PR vẫn theo quy trình nhóm. |
| Có dùng nhãn ước lượng với trọng số thấp hơn không | Sau ML-10, nếu còn thời gian | So hai cách trong backtest. |

## 7. Điểm giao với Backend

| Sau bước | ML giao | Backend dùng để |
|---|---|---|
| ML-03 | `recommend`, hàm chi phí mô phỏng | Endpoint gợi ý nhập và so sánh kịch bản; có thể nối trước với phân vị giả. |
| ML-07 | `run_pipeline`, tên cột các bảng, `result_status` cho mọi sản phẩm, danh mục mã cảnh báo, metadata lượt, một ví dụ gọi | BE-08 và kiểm tra hợp đồng trước khi công bố. Đây là điểm chạm duy nhất với pipeline. |
| ML-09 | Số đo thời gian và bộ nhớ của một lượt | Chọn cách chạy nền và đặt giới hạn chờ. |

Đổi tên cột hay chữ ký hàm sau ML-07 là đổi hợp đồng, cần người phụ trách Backend duyệt.

## 8. Thứ tự cắt khi gần hạn

Theo [Lộ trình tổng thể, mục 4](Lo-trinh-tong-the.md#4-khi-hạn-dự-thi-gần-ba-mốc-trình-diễn), cắt từ trên xuống:

1. ML-12.
2. Phần làm dày của ML-10. Báo cáo ghi rõ chưa kiểm tra hiệu chỉnh phân vị.
3. ML-08, ML-09 và phần bắt buộc của ML-10. Hệ thống dùng phân vị thực nghiệm của ML-07 và ghi rõ trên giao diện là cách dự phòng.

**Không được cắt:** bài "cắt tương lai" (ML-05, ML-06), ràng buộc nhu cầu phục hồi ≥ lượng bán (ML-06) và điều kiện chi phí dương (ML-03).

## 9. Quy tắc cập nhật

1. Làm xong một bước thì sửa cột trạng thái ở mục 3 và đánh dấu mục tương ứng trong Kế hoạch MVP, kèm bằng chứng.
2. Khi cả các bước của một phase xong, sửa dòng phase đó ở [Lộ trình tổng thể, mục 7](Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái).
3. Mọi ngưỡng đã chốt ở mục 6 ghi vào `FRESYN-ml/configs/` và cập nhật mục "Vấn đề còn bỏ ngỏ" của đặc tả liên quan.
4. Mọi con số về hiệu quả dùng thì dự kiến cho tới khi có số đo, và nói rõ đó là sai số dự báo, chi phí mô phỏng hay kết quả vận hành.
