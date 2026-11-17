# MVP+ — đề xuất thiết kế, chưa phê duyệt

> Trạng thái: khảo sát và đề xuất ngày 16/11/2026. [Design Review Phase 02](Design-review-Phase-02.md) kết luận NOT READY; [Resolution Tracking](Resolution-tracking.md) ghi phương án xử lý và quyết định còn chờ, chưa phải phê duyệt triển khai. Không thay thế hợp đồng CSV 0.1, ERD hay lộ trình MVP đã chốt. Chưa có mã, migration hoặc API MVP+ trong repo. Các phase **MVP+ P1–P7** ở đây khác Phase 1–7 của [Kế hoạch MVP](../06-Lo-trinh/Ke-hoach-MVP.md).

## A. Current State

Ứng dụng React gọi FastAPI cho một cửa hàng được chọn bằng `STORE_ID`. Một CSV 0.1 hợp lệ là **toàn bộ snapshot lịch sử**; upload tạo `dataset` và `pipeline_run`, xử lý A/B ở nền, công bố cặp dataset/run trong một giao dịch. API tính C từ phân vị đã công bố và chi phí dư/thiếu. Tải CSV mới không tích lũy vào snapshot cũ. [Chi tiết khảo sát](Gap-analysis.md).

## B. MVP+ Target State

Một không gian import nhận nhiều CSV/XLSX và sheet độc lập, đề xuất loại dữ liệu/mapping, để người dùng xác nhận rồi mới chuẩn hóa. Dữ liệu nguồn và nguồn gốc được giữ riêng với dữ liệu nghiệp vụ đã chấp nhận. Hệ thống đánh giá khả năng phân tích theo dữ liệu thực có và chỉ tạo snapshot ML tương thích khi đủ điều kiện. Luồng CSV 0.1 hiện tại tiếp tục hoạt động.

## C. Gap Analysis

[Gap analysis](Gap-analysis.md) ghi bằng chứng mã, phần tái sử dụng, khác biệt tài liệu và rủi ro. Điểm khó nhất là đổi từ “một file = toàn bộ snapshot” sang “nhiều lần import = lịch sử hợp nhất” mà không trộn hoặc nhân đôi bản ghi.

## D. Proposed Architecture

`upload → inspect → đề xuất mapping → người dùng xác nhận → validate → import có truy vết → đánh giá capability → tạo snapshot ML → công bố kết quả`. [Đặc tả chức năng/API](Yeu-cau-chuc-nang.md), [schema và migration](Kien-truc-du-lieu.md), [thiết kế AI](Thiet-ke-AI.md). API `/api/v1/datasets` hiện có vẫn dành cho CSV 0.1; các API MVP+ là **đề xuất**, chưa phải hợp đồng được duyệt.

## E. Development Phases

[Lộ trình MVP+ P1–P7](Lo-trinh-phat-trien.md) có phụ thuộc, đầu ra, phép kiểm chứng và điều kiện chuyển phase. Đây là nhánh thiết kế sản phẩm mới; cần đối chiếu với [Giai đoạn mở rộng](../06-Lo-trinh/Giai-doan-mo-rong.md), nhất là Phase 10 (khảo sát file POS), Phase 12 (tồn kho/đặt hàng) và Phase 13 (quyền truy cập).

## F. Decisions Required

**Cập nhật 17/11/2026:** phạm vi đã chốt và mặc định tạm nằm ở [Nhật ký quyết định](Quyet-dinh-MVP-plus.md); P1 dùng fixture mô phỏng theo [đặc tả fixture P1](Fixture-P1.md). Danh sách gốc bên dưới giữ để đối chiếu.

Nhóm cần chốt trước khi viết code: mẫu file thực tế và ngữ nghĩa giao dịch; chính sách trùng/chồng lấn/sửa dữ liệu; định danh sản phẩm và đơn vị; phạm vi một hay nhiều cửa hàng và kiểm soát truy cập; quy tắc sử dụng tồn kho/lead time để gọi kết quả là “lượng phải đặt”; chính sách lưu file và dữ liệu nhạy cảm; giới hạn XLSX, import một phần và việc có dùng LLM hay không. Danh sách có phương án đề xuất và ảnh hưởng nằm ở [mục Quyết định](Gap-analysis.md#quyết-định-cần-nhóm-phê-duyệt).

## G. Recommended First Implementation Task

Sau khi chốt P1–P2: viết **hợp đồng inspection của một file/sheet** kèm fixture CSV và XLSX thật đã được ẩn thông tin nhạy cảm, test giới hạn file và preview; chưa ghi dữ liệu nghiệp vụ. Việc này tạo đầu vào ổn định cho mapping, validation và import mà không đụng luồng CSV 0.1.
