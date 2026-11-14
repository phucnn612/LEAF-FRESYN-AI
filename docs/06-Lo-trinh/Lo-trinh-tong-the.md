# Lộ trình tổng thể

Tài liệu này là **bản đồ chung** của dự án: làm gì, theo thứ tự nào, phần nào song song được và nếu hạn dự thi đến sớm thì cắt phần nào. Chi tiết từng phase nằm ở hai file đi kèm:

- [Kế hoạch MVP](Ke-hoach-MVP.md): Phase 0 đến 9, tới bản dự thi.
- [Giai đoạn mở rộng](Giai-doan-mo-rong.md): Phase 10 đến 15, sau MVP.

Hai mảng có lộ trình riêng chia nhỏ các phase trên: [Lộ trình backend](Lo-trinh-backend.md) (BE-01 đến BE-11) và [Lộ trình ML](Lo-trinh-ML.md) (ML-01 đến ML-12, đề xuất chưa duyệt).

> **Trạng thái tài liệu:** đề xuất để nhóm duyệt, ghi ngày 11/11/2026. **Hạn dự thi đã được báo là sắp đến**, nên lộ trình này không gắn ngày hay số tuần vào từng phase. Khi có hạn, thêm ngày vào mục 1. Hướng của giai đoạn V (Phase 12 đến 15) đã được người phụ trách tài liệu đồng ý ở mức định hướng, chưa phải cam kết của cả nhóm.

## Cách đọc

| Từ khóa | Nghĩa |
|---|---|
| **Phase** | Một bước làm có kết quả kiểm tra được. Đánh số 0 đến 15. |
| **Giai đoạn** | Nhóm các phase cùng mục tiêu. Có 5 giai đoạn, I đến V. |
| **Mảng** | Nhóm việc theo chuyên môn: ML, Backend, Frontend, Hạ tầng, Dữ liệu. |
| **Mức ưu tiên** | **Bắt buộc** (thiếu thì không có sản phẩm trình diễn), **Nên có** (làm tăng giá trị rõ rệt), **Cắt được** (bỏ khi hết thời gian mà không hỏng luồng chính). |
| **Mốc trình diễn** | Thời điểm hệ thống đủ để cho người khác xem. Có 3 mốc, xem mục 4. |

## 1. Bản đồ năm giai đoạn

Màu cho biết mức ưu tiên khi hạn gần: xanh lá là bắt buộc, vàng là nên có, xám là cắt được hoặc làm sau MVP.

```mermaid
flowchart TB
    subgraph G1["I. Nền tảng"]
        P0["Phase 0<br/>Kho mã và quy trình"]
        P1["Phase 1<br/>Hợp đồng dữ liệu"]
    end
    subgraph G2["II. Lõi quyết định"]
        P2["Phase 2<br/>Khung đánh giá"]
        P3["Phase 3<br/>Mô-đun C"]
        P4["Phase 4<br/>Mô-đun A"]
        P5["Phase 5<br/>Lát mỏng<br/>xuyên suốt"]
        P6["Phase 6<br/>Mô-đun B"]
    end
    subgraph G3["III. Sản phẩm MVP"]
        P7["Phase 7<br/>Backend"]
        P8["Phase 8<br/>Frontend"]
        P9["Phase 9<br/>Đóng gói<br/>và dự thi"]
    end
    subgraph G4["IV. Kiểm chứng thực tế"]
        P10["Phase 10<br/>Khảo sát<br/>cửa hàng"]
        P11["Phase 11<br/>Thí điểm"]
    end
    subgraph G5["V. Mở rộng"]
        P12["Phase 12<br/>Quyết định<br/>nhiều kỳ"]
        P13["Phase 13<br/>Nhiều cửa hàng<br/>và tài khoản"]
        P14["Phase 14<br/>Tự động hóa"]
        P15["Phase 15<br/>Thương mại hóa"]
    end

    P0 --> P1 --> P3 --> P4 --> P5 --> P7 --> P8 --> P9
    P1 --> P2
    P2 --> P4
    P5 --> P6
    P6 -.->|"nâng cấp, giữ nguyên<br/>hợp đồng"| P7
    P9 --> P10 --> P11
    P11 --> P12
    P11 --> P13
    P11 --> P14
    P13 --> P15
    P14 --> P15

    classDef must fill:#bfe3c0,stroke:#2e7d32,color:#1a1a1a
    classDef should fill:#fff0b3,stroke:#b58900,color:#1a1a1a
    classDef later fill:#e0e0e0,stroke:#757575,color:#1a1a1a
    class P0,P1,P3,P4,P5,P7,P8,P9 must
    class P2,P6 should
    class P10,P11,P12,P13,P14,P15 later
```

Hai phase có màu vàng vì mỗi phase chia đôi: phần tối thiểu là bắt buộc, phần làm dày là nên có.

- **Phase 2:** hàm đo sai số, một backtest cho một phương pháp cơ sở và bài kiểm thử "cắt tương lai" là **bắt buộc**. Phần còn lại (nhiều phương pháp cơ sở, kiểm tra hiệu chỉnh phân vị, nhật ký thực nghiệm) làm dày sau Phase 9.
- **Phase 6:** nếu chưa kịp, Phase 5 đã có phân vị thực nghiệm thay cho mô hình LightGBM, nên hệ thống vẫn chạy được. Phần LightGBM là nâng cấp.

## 2. Mỗi phase trong một dòng

| Phase | Tên | Kết quả cuối phase | Mảng | Mức ưu tiên |
|---|---|---|---|---|
| 0 | Kho mã và quy trình | Cài được gói, chạy được pytest, CI xanh, có quy ước nhánh | Hạ tầng, Backend | Bắt buộc |
| 1 | Hợp đồng dữ liệu | Từ điển dữ liệu, đặc tả CSV, bộ kiểm tra tệp, tệp CSV mẫu | Dữ liệu, ML | Bắt buộc |
| 2 | Khung đánh giá | Backtest theo thời gian, các chỉ số, bài kiểm thử "cắt tương lai" | ML | Bắt buộc (tối thiểu), nên có (đầy đủ) |
| 3 | Mô-đun C | Công thức α, tra phân vị, kiểm tra chi phí | ML | Bắt buộc |
| 4 | Mô-đun A | Phục hồi nhu cầu bằng tỷ lệ tích lũy theo giờ | ML | Bắt buộc |
| 5 | Lát mỏng xuyên suốt | Một lệnh: CSV → A → phân vị → C → lượng nhập | ML | Bắt buộc |
| 6 | Mô-đun B | LightGBM phân vị, ba phương pháp cơ sở, đo thời gian | ML | Nên có |
| 7 | Backend | Bảng dữ liệu, tải tệp, lượt xử lý, API | Backend | Bắt buộc |
| 8 | Frontend | Nối API thật cho nhập CSV, sản phẩm và gợi ý nhập | Frontend | Bắt buộc (màn 1, 2, 4), nên có (màn 3); màn 5 hoãn |
| 9 | Đóng gói và dự thi | Docker Compose, hướng dẫn chạy, số liệu, slide, video | Hạ tầng, cả nhóm | Bắt buộc |
| 10 | Khảo sát cửa hàng | Dữ liệu POS thật, các quy tắc nghiệp vụ được chốt | Cả nhóm | Sau MVP |
| 11 | Thí điểm | Số đo vận hành đầu tiên ở cửa hàng thật | Cả nhóm | Sau MVP |
| 12 đến 15 | Mở rộng | Xem [Giai đoạn mở rộng](Giai-doan-mo-rong.md) | | Sau MVP |

## 3. Ai làm song song với ai

Bốn mảng có thể chạy cùng lúc, nối với nhau ở các điểm gạch nét. Phần việc của mỗi người nằm trong một làn.

```mermaid
flowchart TB
    CT["Hợp đồng API đề xuất<br/>Backend-va-API.md"]

    subgraph ML["Mảng ML và Dữ liệu"]
        direction TB
        M1["Phase 1<br/>Dữ liệu, CSV mẫu"] --> M2["Phase 2<br/>Khung đánh giá"]
        M2 --> M4["Phase 3 và 4<br/>Mô-đun C, A"]
        M4 --> M5["Phase 5<br/>Hàm điều phối"]
        M5 --> M6["Phase 6<br/>Mô-đun B"]
    end

    subgraph BE["Mảng Backend"]
        direction TB
        B0["Phase 0<br/>Nền backend<br/>đã có trên main"] --> B7["Phase 7<br/>Bảng, tải tệp,<br/>lượt xử lý, API"]
    end

    subgraph FE["Mảng Frontend"]
        direction TB
        F0["Phase 8a<br/>Dựng màn hình<br/>với dữ liệu giả"] --> F8["Phase 8b<br/>Nối API thật"]
    end

    subgraph HT["Mảng Hạ tầng"]
        direction TB
        H0["Phase 0<br/>CI chạy pytest"] --> H9["Phase 9<br/>Docker Compose,<br/>hướng dẫn chạy"]
    end

    CT --> B7
    CT --> F0
    M1 -. "CSV mẫu làm fixture" .-> B7
    M5 -. "hàm điều phối duy nhất" .-> B7
    B7 --> F8
    F8 --> H9
    M6 -. "nâng cấp mô hình" .-> B7
```

Ba điểm nối quan trọng:

| Điểm nối | Ai giao | Ai nhận | Giao cái gì |
|---|---|---|---|
| Hợp đồng API | Backend và Frontend cùng duyệt | Cả hai | Các endpoint và ví dụ JSON trong [Backend và API](../03-Ky-thuat/Backend-va-API.md). Frontend dựng màn hình bằng dữ liệu giả được ngay khi hợp đồng được duyệt, không cần chờ backend. |
| CSV mẫu và hàm điều phối | ML | Backend | Một tệp CSV mẫu và một hàm Python duy nhất mà backend gọi (xem [Pipeline học máy, mục 8](../03-Ky-thuat/Pipeline-hoc-may.md#8-giao-diện-gọi-từ-backend)). |
| Nâng cấp mô hình B | ML | Backend | Mô hình mới thay phân vị thực nghiệm mà **không đổi hợp đồng**, nên backend không phải sửa. |

## 4. Khi hạn dự thi gần: ba mốc trình diễn

Mỗi mốc là một thứ **cho người khác xem được**. Nếu hạn đến giữa chừng, nhóm trình diễn mốc cao nhất đã đạt.

```mermaid
flowchart LR
    S0(["Bắt đầu"]) --> MK1["Mốc 1<br/>sau Phase 5<br/>Chạy bằng một lệnh"]
    MK1 --> MK2["Mốc 2<br/>sau Phase 8<br/>Chạy trên trình duyệt"]
    MK2 --> MK3["Mốc 3<br/>sau Phase 9<br/>Bản dự thi đầy đủ"]

    classDef m1 fill:#ffd6d6,stroke:#c62828,color:#1a1a1a
    classDef m2 fill:#fff0b3,stroke:#b58900,color:#1a1a1a
    classDef m3 fill:#bfe3c0,stroke:#2e7d32,color:#1a1a1a
    class MK1 m1
    class MK2 m2
    class MK3 m3
```

| Mốc | Có gì | Còn thiếu so với mốc sau | Dùng khi |
|---|---|---|---|
| **1. Chạy bằng một lệnh** (sau Phase 5) | Từ tệp CSV mẫu ra lượng nhập cho từng mặt hàng. Phục hồi nhu cầu (A) và chọn lượng nhập theo chi phí (C) đã chạy. Dự báo dùng phân vị thực nghiệm. Có bài kiểm thử, có số đo sai số phục hồi đầu tiên. | Chưa có giao diện, chưa có API. | Hạn đến rất gấp: trình bày ý tưởng kèm một demo dòng lệnh hoặc notebook. |
| **2. Chạy trên trình duyệt** (sau Phase 8) | Tải CSV, xem hết hàng, nhập chi phí, thấy lượng nhập đổi theo. | Mô hình B chưa thật (hoặc chưa so sánh đầy đủ), hướng dẫn chạy và tài liệu chưa gọn. | Hạn gấp: demo trực tiếp cho giám khảo. |
| **3. Bản dự thi đầy đủ** (sau Phase 9) | Mốc 2 cộng mô hình B thật, so sánh với phương pháp cơ sở, đóng gói bằng Docker, hướng dẫn chạy, slide và video. | | Mục tiêu mặc định. |

### Thứ tự cắt khi thiếu thời gian

Cắt từ trên xuống. Các mục cắt đều **không làm hỏng luồng CSV → gợi ý nhập**.

| Thứ tự cắt | Bỏ gì | Hệ quả |
|---|---|---|
| 1 | Triển khai lên mạng công khai (Vercel, Render, Railway) | Demo chạy ở máy cá nhân bằng Docker Compose. |
| 2 | Vitest, shadcn/ui, kiểm thử giao diện | Chỉ giữ kiểm thử logic ở ML và backend. |
| 3 | Đăng nhập, phân quyền | MVP vốn không có (xem [Bảo mật](../03-Ky-thuat/Bao-mat.md)). |
| 4 | Màn hình 5 (so sánh kịch bản) hoặc màn hình 3 (phân tích hết hàng) | Vẫn có tải tệp, chọn mặt hàng, gợi ý nhập. Số so sánh đưa vào slide thay vì giao diện. |
| 5 | Phương pháp phục hồi thứ hai và thứ ba trong mô-đun A (LightGBM theo giờ, phương pháp đối chứng) | Chỉ giữ tỷ lệ tích lũy. |
| 6 | Mô-đun B bằng LightGBM (Phase 6) | Dùng phân vị thực nghiệm của Phase 5, ghi rõ trên giao diện là cách dự phòng. |
| 7 | Phần làm dày của Phase 2 | Giữ backtest tối thiểu. Báo cáo ghi rõ chưa kiểm tra hiệu chỉnh phân vị. |

**Không được cắt:** bài kiểm thử "cắt tương lai", ràng buộc "nhu cầu phục hồi ≥ lượng bán", và điều kiện chi phí dương ở mô-đun C. Cắt các kiểm tra này làm kết quả sai mà không ai biết.

## 5. Mỗi phase đặt nền cho điều gì

Mỗi phase giao một thứ dùng được ngay, và để sẵn một chỗ nối cho phần lớn hơn về sau. Cột cuối giải thích vì sao việc nhỏ bây giờ tránh được việc làm lại sau này.

| Phase | Đặt sẵn | Cho phép về sau |
|---|---|---|
| 0 | Test và CI từ đầu | Thêm người vào nhóm mà không làm vỡ mã. |
| 1 | Một lớp ánh xạ từ tên trường nguồn sang tên cột chung, đặc tả CSV có số phiên bản | Thêm nguồn dữ liệu mới (POS, cửa hàng Việt Nam, API) bằng cách viết thêm một bộ ánh xạ. |
| 2 | Một thước đo duy nhất cho mọi phương pháp | Mô hình hay dữ liệu mới đều so được công bằng với bản cũ. |
| 3 | Mô-đun C là chuỗi bước, mới có bước đầu (tra phân vị) | Thêm tồn kho chuyển ngày, thời gian giao hàng, quy cách đặt hàng mà không sửa công thức lõi. |
| 4 | Giao diện chung cho mọi cách phục hồi | Thêm LightGBM theo giờ và phương pháp đối chứng chỉ là thêm một lớp. |
| 5 | Một hàm điều phối là điểm chạm duy nhất với backend | Chuyển sang worker riêng hay chạy theo lịch mà không đụng logic A, B, C. |
| 6 | Lưu phiên bản dữ liệu, mã, cấu hình cho từng mô hình | Huấn luyện lại tự động, theo dõi chất lượng theo thời gian. |
| 7 | Bảng dữ liệu có khóa cửa hàng, API có số phiên bản | Nhiều cửa hàng, tài khoản và API cho bên thứ ba mà không phá hợp đồng cũ. |
| 8 | Lớp gọi API tách riêng, kiểu dữ liệu sinh từ OpenAPI | Thêm màn hình mới (bảng nhập cho cả cửa hàng, cảnh báo thiếu hàng) mà không viết lại lớp dữ liệu. |
| 9 | Môi trường chạy lặp lại được | Triển khai thật ở thí điểm. |
| 10 | Dữ liệu và quy tắc nghiệp vụ thật | Biến các ô còn trống (tồn kho, giao hàng, quy cách, chi phí) thành yêu cầu cụ thể. |
| 11 | Dữ liệu phản hồi: gợi ý so với thực nhập và thực bán | Nguồn cải tiến mô hình mà bộ dữ liệu công khai không có. |

Điều lộ trình này **cố ý chưa làm sớm**: đăng nhập, phân quyền theo tổ chức, hàng đợi, kết nối POS. Xây trước khi có cửa hàng thật thì nhiều khả năng phải làm lại sau khảo sát, và tốn thời gian của MVP.

## 6. Đối chiếu với lộ trình backend

[Lộ trình backend](Lo-trinh-backend.md) có 11 phase. Khi viết chung, dùng tiền tố **BE-03**, **BE-04** để phân biệt phase của backend với Phase 3, 4 của toàn dự án.

| Phase backend ([chi tiết](Lo-trinh-backend.md)) | Tương ứng trong lộ trình chung | Ghi chú |
|---|---|---|
| 01 Foundation | Phase 0 (phần backend) | Đã rà soát và gộp vào `main` ngày 11/11/2026. Docker và PostgreSQL chưa được chạy thử trong lần rà soát đó. |
| 02 Requirements and ERD | Phase 1 và đầu Phase 7 | Schema nghiệp vụ đã triển khai ở BE-05. |
| 03 Data exploration | Phase 1 | Cùng một việc. Nên làm **một lần**, không làm hai lần ở hai mảng. |
| 04 Finalize schema | Cổng giữa Phase 1 và Phase 7 | Áp dụng hợp đồng MVP và duyệt schema bằng luồng trình diễn và backtest. |
| 05 Database implementation | Phase 7 | |
| 06 CSV import | Phase 7 (đặc tả ở Phase 1) | |
| 07 Core services and API | Phase 7 | |
| 08 ML integration | Nối hàm điều phối (Phase 5) và mô hình B (Phase 6) vào Phase 7 | |
| 09 Frontend integration | Phase 8 | |
| 10 Testing and security | Rải qua Phase 2, 7, 9, và 11 | |
| 11 Deployment and delivery | Phase 9 (chạy ở máy) và Phase 11 (triển khai thật) | |

**Ba điểm Backend — đối chiếu/chốt phạm vi ngày 12/11/2026:**

1. **Frontend không cần chờ đủ các phase Backend.** Có thể dựng theo hợp đồng
   API trước và nối API thật ngay khi endpoint tương ứng sẵn sàng. Hiện Backend
   đã có upload/status/products/demand/stockouts/costs/recommendation và CORS;
   [bàn giao BE-11](../../FRESYN-backend/BE-11-handoff.md) là đầu mối. Mock khi
   dựng UI không được coi là nghiệm thu demo chính; scenarios tiếp tục hoãn.
2. **Schema vẫn phải được đối chiếu trước migration.** BE-04/05 đã có 11 models,
   migration, kiểm thử Decimal, rollback/giữ active và backtest; PR #6 đã có xác
   nhận review/CI của người phụ trách ở lộ trình Backend. Không còn yêu cầu chờ
   viết schema lần đầu; mọi thay đổi schema mới vẫn phải review contract/ERD.
3. **Người được ra yêu cầu chuyển phase:** người phụ trách dự án, trưởng nhóm
   backend hoặc người rà soát độc lập, theo xác nhận người phụ trách ngày
   12/11/2026. Yêu cầu một batch cho phép thực hiện trọn batch trong phạm vi;
   hỏi khi thay hợp đồng/phạm vi hoặc thiếu quyết định. Quyền yêu cầu chuyển
   phase không thay điều kiện đóng phase, CI/review PR hoặc nghiệm thu liên nhóm.

Người phụ trách xác nhận điểm 1 và 2 đã được vượt qua: Frontend đang dùng mock,
schema BE-05 đã chạy. Nghiệm thu giao diện với API thật vẫn là bước riêng.
Ngưỡng hiệu năng local đã chốt: import 120 giây, ML 60 giây, API đọc p95
250 ms, không OOM ở 2 GiB; phải đo lại trên đúng máy demo trước khi ghi đạt.
Xem [tiêu chí và biên bản](../03-Ky-thuat/Nghiem-thu-hieu-nang-MVP.md).

**Danh sách đồng bộ tài liệu từ nhánh `docs/backend-roadmap`** (theo đề xuất [QĐ-12](../03-Ky-thuat/Quyet-dinh-ky-thuat.md)):

- [x] Đổi tên `Backend-Development-Roadmap.md` thành tiếng Việt không dấu theo quy ước của `docs/`, rồi thêm liên kết tới tệp đó vào bảng trên và vào mục lục `docs/README.md`.
- [x] Đổi bộ từ trạng thái của lộ trình backend sang bộ dùng chung ở mục 7.
- [x] Sửa trạng thái Phase 01 của lộ trình backend cho khớp thực tế: nền backend đã được rà soát và gộp vào `main` ngày 11/11/2026.
- [x] Bỏ phần trạng thái backend bị chép ở bảng mục 7, thay bằng liên kết sang lộ trình backend.
- [x] Các câu hỏi ở mục 5 của bản ERD: câu nào đã có đề xuất thì dẫn tới mã quyết định tương ứng, không ghi lại trạng thái.
- [x] Chỉ lấy hai tài liệu cần thiết; không mang theo `docs.zip`, `.DS_Store` hay xóa `.env.example` từ nhánh cũ.

## 7. Bảng theo dõi trạng thái

Người nào làm xong một phase thì sửa dòng của phase đó. Trạng thái chỉ có năm giá trị: **Chưa bắt đầu**, **Đang làm**, **Bị chặn** (không tiếp tục được vì thiếu một điều kiện cụ thể, ghi rõ điều kiện), **Chờ rà soát** (đã có kết quả, chưa ai kiểm lại), **Xong** (có bằng chứng và đã được nhóm xác nhận). Mỗi trạng thái chỉ ghi ở một nơi, xem quy tắc 5 ở mục 8.

Trạng thái kiểm tra trên `main` ngày 11/11/2026; dòng Phase 8 và 9 cập nhật ngày 13/11/2026 trên nhánh `feat/frontend`:

| Phase | Trạng thái | Bằng chứng / ghi chú | Người phụ trách |
|---|---|---|---|
| 0 | Chờ rà soát | Backend, ML, PostgreSQL và Compose đã có. Có bằng chứng local cho DB và Docker ở [BE-11](../../FRESYN-backend/BE-11-handoff.md). | Nhóm |
| 1 | Chờ rà soát | Có CSV 0.1, validator, fixture, kiểm tra theo giờ trên mẫu và số đo import 73.000 dòng. Mapping POS thật thuộc Phase 10. | Backend và ML |
| 2 đến 6 | Chờ rà soát | Mã ML-01–12 đã vào main qua PR #9, gồm chỉ số, A/B/C, pipeline và backtest. Xem [lộ trình ML](Lo-trinh-ML.md) và báo cáo thực nghiệm. | ML |
| 7 | Chờ rà soát | Schema, CSV import, API và tích hợp ML đã có trên main. Xem [lộ trình backend](Lo-trinh-backend.md). | Backend |
| 8 | Chờ rà soát | Ứng dụng React có màn 1–4, đã chạy trọn luồng với Backend thật; CI `Frontend check` chạy typecheck, test, build. Xem [bàn giao Frontend](../../FRESYN-frontend/FE-handoff.md) và [lộ trình Frontend](Lo-trinh-frontend.md). Màn 5 hoãn. | Frontend |
| 9 | Đang làm | Có Compose DB + Backend + Frontend và lệnh demo `sh FRESYN-infra/scripts/demo.sh`. ML-11 đã chạy lại trên commit sạch `08fe0ca`, ra cùng số liệu. Còn: nghiệm thu máy thứ hai, hồ sơ dự thi (nhóm tự viết). | Cả nhóm |
| 10, 11 | Chưa bắt đầu | Xem [Khảo sát cửa hàng](Khao-sat-cua-hang.md) và [Thí điểm](Thi-diem.md). | Chưa ghi |
| 12 đến 15 | Chưa bắt đầu | Xem [Giai đoạn mở rộng](Giai-doan-mo-rong.md). | Chưa ghi |

## 8. Quy tắc cập nhật

1. Mỗi phase kết thúc bằng một **tiêu chí "xong khi"** kiểm tra được. Không đóng phase nếu chưa có bằng chứng (kết quả test, tệp trong kho, số đo).
2. Việc phát sinh mà chưa có trong lộ trình thì **thêm vào đây trước, làm sau**, để người khác thấy.
3. Khi có hạn dự thi cụ thể, ghi vào đầu tài liệu và rà lại mục 4: mốc nào còn kịp.
4. Tra thiết kế MVP và các lựa chọn còn hoãn ở [Quyết định kỹ thuật](../03-Ky-thuat/Quyet-dinh-ky-thuat.md). Câu hỏi cần bằng chứng POS thực tế nằm trong [Khảo sát cửa hàng](Khao-sat-cua-hang.md).
5. **Mỗi trạng thái chỉ ghi ở một nơi** (đề xuất [QĐ-12](../03-Ky-thuat/Quyet-dinh-ky-thuat.md)). Trạng thái phase chung ghi ở mục 7 của tài liệu này. Trạng thái phase backend chi tiết ghi ở lộ trình backend. Trạng thái từng bước ML ghi ở lộ trình ML. Trạng thái quyết định ghi ở Quyết định kỹ thuật. Tài liệu khác chỉ dẫn liên kết, không chép lại, để không có chuyện một nơi ghi "Xong" còn nơi khác ghi "chờ duyệt".
