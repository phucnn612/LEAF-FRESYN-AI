# Phân công vai trò

Tài liệu này ghi ai chịu trách nhiệm mảng nào, để mỗi việc có một người quyết và một người duyệt.

> **Trạng thái:** khung chờ nhóm điền, tạo ngày 11/11/2026. **Cột tên người đang để trống.** Hồ sơ dự thi chỉ nêu ba mảng (thiết kế hệ thống và AI, dữ liệu và ứng dụng, phân tích kinh tế và thuyết trình), chưa gán người. Trưởng nhóm và người hướng dẫn cũng chưa được ghi.

## Thành viên

| Thành viên | Vai trò chính | Ghi chú |
|---|---|---|
| Phạm Quốc Cường | *(chưa ghi)* | |
| Nguyễn Ngọc Phúc | *(chưa ghi)* | |
| Võ Chí Thành | *(chưa ghi)* | |

| Vị trí | Người |
|---|---|
| Trưởng nhóm | *(chưa ghi)* |
| Người hướng dẫn | *(chưa ghi)* |

## Gợi ý chia việc thành ba gói

Đây là **gợi ý** để nhóm điền tên, chưa phải phân công. Gợi ý dựa trên ba mảng mà hồ sơ dự thi đã nêu và trên thứ tự phụ thuộc giữa các phase. Nó không dựa trên thế mạnh của từng người, vì tài liệu không có thông tin đó; nhóm nên đổi nếu thế mạnh thực tế khác.

| Gói | Tương ứng trong hồ sơ dự thi | Phụ trách các mảng | Việc nặng nhất | Người nhận |
|---|---|---|---|---|
| **A. Mô hình** | Thiết kế hệ thống và AI | Học máy | Mô-đun A, B, C và khung đánh giá (Phase 2 đến 6). Đây là đường găng: mọi thứ khác chờ kết quả của gói này. | |
| **B. Dữ liệu và dịch vụ** | Dữ liệu và ứng dụng | Dữ liệu, Backend, Hạ tầng | Hợp đồng dữ liệu (Phase 1), cơ sở dữ liệu và API (Phase 7), CI và Docker (Phase 0, 9). | |
| **C. Sản phẩm và dự thi** | Phân tích kinh tế và thuyết trình | Frontend, Kinh tế và kinh doanh, Dự thi, Tài liệu | Năm màn hình (Phase 8), mô hình kinh doanh, thuyết minh, slide, video. | |

**Vì sao chia như vậy:**

- **Mỗi gói có việc ngay từ hôm nay,** không ai phải chờ. Gói A bắt đầu Phase 2 và 3. Gói B hoàn tất Phase 1 và chuẩn bị ERD. Gói C dựng màn hình bằng dữ liệu giả, viết mô hình kinh doanh và dàn ý dự thi.
- **Gói A chỉ có một mảng** vì nó là đường găng và khó nhất. Không nên giao thêm việc khác cho người này.
- **Dữ liệu đi với Backend** vì hai mảng dùng chung hợp đồng CSV và cấu trúc bảng, và lịch sử commit cho thấy hai việc này đang được làm cùng nhau.
- **Gói C gom nhiều mảng nhỏ** nhưng chúng dàn theo thời gian: tài liệu và kinh doanh làm trước, giao diện làm giữa, slide và video làm cuối.

**Duyệt chéo theo vòng tròn,** để không ai tự duyệt việc của mình và mỗi người hiểu thêm một mảng:

```mermaid
flowchart LR
    A["Gói A<br/>Mô hình"] -- "duyệt" --> B["Gói B<br/>Dữ liệu và dịch vụ"]
    B -- "duyệt" --> C["Gói C<br/>Sản phẩm và dự thi"]
    C -- "duyệt" --> A
```

| Người giữ gói | Duyệt PR của | Lý do ghép cặp |
|---|---|---|
| A | Gói B | Người làm mô hình là người dùng hợp đồng dữ liệu và các bảng kết quả, nên thấy ngay chỗ không khớp. |
| B | Gói C | Người làm API biết giao diện gọi đúng hợp đồng chưa. |
| C | Gói A | Người viết thuyết minh cần hiểu mô hình để không nói quá, và là người đọc "ngoài cuộc" kiểm tra cách diễn giải kết quả. |

**Trưởng nhóm:** gợi ý là người giữ gói C, vì gói này lo nội dung nộp, theo dõi bảng tiến độ và ít nằm trên đường găng kỹ thuật nhất. Nếu nhóm đã có trưởng nhóm thì giữ nguyên.

**Hai điểm cần cân nhắc khi điền tên:**

- **Gói C nặng lên ở cuối.** Phase 8 và Phase 9 dồn giao diện, slide và video vào cùng lúc. Khi gần hạn, người giữ gói B (đã xong phần API) nên nhận bớt phần giao diện hoặc đóng gói.
- **Nếu gói A bị chậm,** cả nhóm bị chậm. Nên thống nhất trước ai hỗ trợ gói A: hợp lý nhất là người giữ gói B, vì đã quen với dữ liệu.

Sau khi chọn gói, điền tên vào cột "Người nhận" ở trên, rồi chép sang các bảng bên dưới.

## Phân công theo mảng

Mỗi mảng cần **một người phụ trách** (quyết định cuối và chịu trách nhiệm tiến độ) và **một người duyệt** (rà soát PR của mảng đó, không phải người phụ trách). Một người có thể phụ trách nhiều mảng.

| Mảng | Việc chính | Thư mục | Phase liên quan | Gói gợi ý | Người phụ trách | Người duyệt |
|---|---|---|---|---|---|---|
| **Dữ liệu** | Khảo sát bộ dữ liệu, hợp đồng CSV, quy tắc kiểm tra, tệp mẫu | `FRESYN-ml/src/fresyn_ml/data/`, `docs/02-Du-lieu/` | 1 | B | | |
| **Học máy** | Mô-đun A, B, C, khung đánh giá, thực nghiệm | `FRESYN-ml/` | 2 đến 6 | A | | |
| **Backend** | API, cơ sở dữ liệu, nhập CSV, lượt xử lý | `FRESYN-backend/` | 0, 7 | B | | |
| **Frontend** | Năm màn hình, nối API | `FRESYN-frontend/` | 8 | C | | |
| **Hạ tầng** | CI, Docker Compose, cấu hình, triển khai | `.github/`, `FRESYN-infra/` | 0, 9 | B | | |
| **Kinh tế và kinh doanh** | Mô hình chi phí dư và thiếu, mô hình kinh doanh, khảo sát cửa hàng | `docs/01-Tong-quan/`, `docs/06-Lo-trinh/` | 9, 10 | C | | |
| **Dự thi** | Thuyết minh, slide, video, thuyết trình | `docs/07-Cuoc-thi/` | 9 | C | | |
| **Tài liệu** | Giữ `docs/` khớp với mã, mục lục, bảng theo dõi | `docs/` | Mọi phase | C | | |

## Ai quyết định gì

| Loại quyết định | Người quyết | Cần ai đồng ý |
|---|---|---|
| Thay đổi trong một mảng, không đổi hợp đồng | Người phụ trách mảng | Người duyệt của mảng |
| Hợp đồng CSV, hợp đồng dữ liệu Backend–ML | Người phụ trách Dữ liệu | Học máy và Backend |
| Hợp đồng API | Người phụ trách Backend | Frontend |
| Cấu trúc bảng (ERD) | Người phụ trách Backend | Học máy |
| Chuyển phase, cắt phạm vi khi gần hạn | Trưởng nhóm | Cả nhóm |
| Nội dung nộp dự thi | Trưởng nhóm | Cả nhóm |

Bảng này là **đề xuất**. Sau khi nhóm điền tên, các quyết định kỹ thuật đang chờ ở [Quyết định kỹ thuật](../03-Ky-thuat/Quyet-dinh-ky-thuat.md) sẽ có người chốt cụ thể.

## Việc cần làm với tài liệu này

- [ ] Điền tên vào ba bảng trên.
- [ ] Chép người phụ trách vào cột tương ứng của [bảng theo dõi](../06-Lo-trinh/Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái).
- [ ] Xác nhận hoặc sửa bảng "Ai quyết định gì".
