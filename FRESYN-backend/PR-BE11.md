Title: `build(backend): verify Docker delivery and prepare frontend handoff`

## Thay đổi gì

Đưa kiểm tra image Backend vào workflow: build Docker rồi chạy HTTP/ML/
PostgreSQL thật với 2 CPU/2 GiB. Script kiểm tra chỉ chấp nhận DB và role
`fresyn_test`, tự tạo/dọn cửa hàng riêng; kiểm chứng upload, CORS/preflight,
khuyến nghị, retry và phục hồi sau restart.

Bổ sung bàn giao BE-11 với luồng demo Swagger, hướng dẫn vận hành Docker,
API base URL/CORS cho Frontend, polling đúng run và quản lý cache theo cặp
ID, các trạng thái null/fallback/unavailable và checklist nghiệm thu browser.
Có liên kết từ README và tài liệu chạy dự án. Backend local chờ review;
nghiệm thu toàn hệ thống vẫn chờ Frontend.

## Đã kiểm tra thế nào

- Script `FRESYN-backend/scripts/docker_smoke.py` đạt local trên image runtime
  mới nhất `fresyn-backend:be10`, Linux ARM64, 2 CPU/2 GiB, PostgreSQL test riêng.
- Mốc hồi quy runtime hiện tại: 474 passed (278 Backend + 196 ML), `-W error`.
  BE-11 không đổi mã runtime/schema; script smoke mới được chạy riêng.
- Workflow được kiểm tra cú pháp local; job GitHub mới còn chờ push/PR.
- Docker Compose startup/stop/up và smoke lớn đã có bằng chứng ở BE-10;
  không coi đó là UI E2E hoặc nghiệm thu máy sạch của thành viên khác.

## Ảnh hưởng và điều kiện gộp

- API/CSV/database schema giữ nguyên. Frontend đọc schema thật tại `/openapi.json`.
- Workflow Backend thêm build image và smoke; không thêm CD công khai.
- Phụ thuộc các thay đổi BE-10 đang cùng nhánh local. Nếu gộp một PR, dùng
  description BE-10 và bổ sung mục BE-11 này; nếu tách PR, kiểm tra lại nền/diff.
- Chờ Backend/ML/security CI xanh và review nhóm. Cần nghiệm thu browser/cả
  stack khi Frontend xong trước khi đánh dấu toàn bộ BE-11 hoàn thành.

## Tự kiểm

- [x] Không thêm secret/.env/dữ liệu/model sinh ra vào Git
- [x] Có smoke kiểm tra đóng gói và phụ thuộc runtime thật
- [x] Cập nhật tài liệu và trạng thái đúng phạm vi bằng chứng
- [x] Giữ scenarios/POS thật/CD public ngoài phạm vi đã chốt

## Rà soát bổ sung sau BE-11

Sửa kiểm tra đầu ra ML: khóa recovered phải khớp input, lượng đã biết hữu
hạn, phân vị không có null hoặc mã ngoài đầu vào. Sáu ca hồi quy/đối chứng
mới; bộ đầy đủ hiện đạt **480 tests (278 Backend + 202 ML)**, `-W error`,
không skip. Chi tiết và giới hạn ở
[rá soát tổng thể](../docs/03-Ky-thuat/Ra-soat-tong-the-sau-BE11.md).

Đã build image mới `fresyn-backend:be11` sau sửa; smoke HTTP/ML/PostgreSQL,
CORS/retry/restart đạt local với 2 CPU/2 GiB trên DB test riêng.

## Bổ sung theo yêu cầu đóng các đầu việc

- Rà soát kỹ thuật bởi reviewer Codex riêng: không phát hiện blocker P1/P2 mới;
  60 tests mục tiêu leakage/recovery/features/model đạt. Không thay review GitHub.
- Chạy lại BE-03 theo giờ, lưu artifact tổng hợp 100 chuỗi/11 cửa hàng, hash
  nguồn khớp; cập nhật các trạng thái đủ bằng chứng, không đóng UI E2E còn thiếu.
- Diễn giải ML-11 bằng tiếng Việt từ artifact lịch sử: chưa có ưu thế toàn diện,
  tách ngày còn hàng, chi phí mô phỏng và hiệu quả vận hành chưa đo.
- Thêm Compose/script nghiệm thu máy khác, đã PASS trên máy hiện tại: DB tmpfs
  riêng không mở port, migration upgrade/downgrade, HTTP/ML/CORS/retry/restart,
  tự dọn project. Máy thứ hai vẫn chờ người chạy và log.
- Hướng dẫn Backend/infra được bổ sung; sửa hướng dẫn cũ về migration và cài ML.
- ML Docker ba lượt: 18,90/16,94/17,33 giây; API p95 mẫu container 0,73–3,95 ms.
  Người phụ trách đã chốt ngưỡng local import 120 s, ML 60 s, API p95 250 ms;
  yêu cầu không OOM trong 2 GiB và đo lại trên đúng máy demo trước khi ghi đạt.
- Ba điểm Backend trong lộ trình chung đã đối chiếu với phạm vi/quyết định hiện có.

Người phụ trách chọn bàn giao bộ lệnh để thành viên khác chạy máy thứ hai;
chưa có kết quả trên máy đó. Quyền yêu cầu chuyển phase thuộc người phụ trách
dự án, trưởng nhóm backend hoặc người rà soát độc lập; không thay điều kiện đóng phase.
