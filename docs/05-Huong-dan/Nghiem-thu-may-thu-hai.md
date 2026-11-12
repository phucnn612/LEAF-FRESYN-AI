# Nghiệm thu Docker và PostgreSQL trên máy thứ hai

**Phân công 12/11/2026:** theo lựa chọn người phụ trách, đã chuẩn bị bộ lệnh
để thành viên khác chạy. Chờ người thực hiện trên máy thứ hai và gửi log;
không có yêu cầu truy cập SSH hoặc tự chạy máy khác trong phiên này.

## Một lệnh kiểm tra cô lập

Cần Git, Docker Desktop/Engine đang chạy và Docker Compose hỗ trợ `--wait`.
Máy cần đủ RAM cho Backend 2 GiB, PostgreSQL và Docker; không cần Python host.
Clone repo và checkout đúng commit/nhánh cần review, rồi từ gốc repo:

```bash
sh FRESYN-infra/scripts/verify_delivery.sh > delivery-check.log 2>&1
```

Windows dùng Git Bash; nếu Docker Desktop yêu cầu quyền chia sẻ thư mục, cho
phép thư mục repo này. Không dùng lệnh tạo DB dev hay sao chép `.env` để chạy test.
Nếu checkout bằng SSH/HTTPS, dùng URL repo mà nhóm đang có quyền truy cập.

Script ghi revision, hệ điều hành/kiến trúc, Docker/Compose, build image, tạo DB
`fresyn_test` trên tmpfs, chạy `pip check`, migration upgrade/check/downgrade/
upgrade, rồi HTTP → ML → PostgreSQL → khuyến nghị → retry/restart và CORS.
Mỗi lần chạy có project riêng, không publish port và không dùng volume DB dev.
Kết thúc tự dọn project test; log phải có `Delivery acceptance: PASS` và exit 0.
Nếu kill cứng cả terminal/daemon khiến trap không chạy, xem đúng project
`fresyn-delivery-check-<số>` trong log và dọn **chỉ project đó**, không prune toàn Docker.

Đây là bộ kiểm tra Backend/DB, chưa phải UI E2E hoặc bằng chứng chất lượng ML.
Script dùng command smoke với fixture nhỏ, không chứng minh ngưỡng hiệu năng tải lớn.

## Biên bản cần người chạy máy khác điền

| Trường | Kết quả |
|---|---|
| Người thực hiện / ngày | Chờ điền |
| Máy/OS/kiến trúc thứ hai | Chờ điền (khác máy phát triển hiện tại) |
| Commit và diff local | Chờ điền; `git rev-parse HEAD`, `git status --short` |
| Docker/Compose | Ghi từ đầu log |
| Build / migration / smoke / cleanup | Chờ log và exit code |
| Frontend | Chưa nằm trong bài này |

Chỉ gửi log đã kiểm tra không có secret, không gửi `.env`. Khi kết quả đạt,
ghi link artifact/log và người chạy vào lộ trình; không tự thay “chờ chạy máy
khác” bằng kết quả của Docker VM trên cùng máy.

## Bằng chứng hiện có

Ngày 12/11/2026 script đã PASS trên **máy hiện tại**: macOS ARM64,
Docker Engine 29.7.2 Linux ARM64, Compose 5.3.1, nền `1572d4a` kèm file nghiệm
thu mới chưa commit. PostgreSQL test, migration và HTTP/ML/CORS/retry/restart
đạt; project đã được dọn. **Chưa có kết quả máy thứ hai.**

Chạy ứng dụng thực tế: [infra README](../../FRESYN-infra/README.md).
Chạy bằng venv và pytest: [Backend README](../../FRESYN-backend/README.md).

Nếu đây cũng là máy demo, chạy thêm các bài đo theo
[ngưỡng hiệu năng đã chốt](../03-Ky-thuat/Nghiem-thu-hieu-nang-MVP.md), gồm
điều kiện không OOM trong 2 GiB. Smoke PASS riêng chưa có nghĩa hiệu năng đạt.
