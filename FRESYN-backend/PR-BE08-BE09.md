## Thay đổi gì

Hoàn thiện BE-08: upload CSV chạy pipeline ML nền, theo dõi/retry đúng run,
kiểm tra và công bố kết quả trong một giao dịch PostgreSQL. Recommendation
dùng phân vị đã lưu; thay chi phí không huấn luyện lại A/B.

Hoàn thành phần Backend của BE-09: cấu hình CORS theo origin, gồm phản hồi lỗi,
kiểm thử contract cross-origin và tài liệu bàn giao cho Frontend. Frontend
hiện chưa có ứng dụng; **chưa nghiệm thu UI E2E hoặc đóng toàn bộ BE-09**.

Sửa các phát hiện khi rà soát: log 500 có thể lộ input/SQL, mã sản phẩm dài vượt
khóa B-tree, thiếu config ML trong Docker, runtime mất owner session, α sai khi
hai chi phí preview rất lớn và Demand thiếu số giờ hết hàng.

## Vì sao

Nối ML từ PR #9 với Backend BE-05–07 và chuẩn bị hợp đồng tích hợp Frontend.
Theo phạm vi người phụ trách chốt: chỉ nghiệm thu FreshRetailNet mẫu (giờ bán
06–21), hoãn scenarios/POS thật; BE-09 làm phần Backend rồi chờ Frontend.
MVP cục bộ chưa có đăng nhập theo QĐ-05.

## Đã kiểm tra thế nào

Từ `FRESYN-backend`, trên PostgreSQL test riêng:

```bash
OMP_NUM_THREADS=2 CI=true \
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

**442 passed: 259 Backend + 183 ML**. Có ML thật/LightGBM/fallback/unavailable,
leakage tests, rollback tại các mốc công bố, cạnh tranh retry/upload, phục hồi
khi restart/takeover/mất owner giữa giao dịch, ranh giới UTF-8, chi phí cực trị
và đối chiếu stockout_hours trên 180 ngày mẫu. CORS kiểm tra origin/method/
header, lỗi 500 và flow upload → kết quả → chi phí → recommendation qua ASGI.

`pip check`, `git diff --check` đạt; không đổi model/schema/migration PostgreSQL.
Build Docker `fresyn-backend:be09` và HTTP smoke với ML thật/PostgreSQL test
đạt: upload, recommendation, retry, restart/phục hồi, CORS preflight và lỗi 422.
Chi tiết ở [bàn giao BE-09](https://github.com/phucnn612/FRESYN-AI/blob/feat/be08-ml-integration/FRESYN-backend/BE-09-handoff.md).
Chưa có bằng chứng UI E2E hoặc hiệu năng production. CI GitHub cần xác nhận
trên PR sau push; kiểm thử local không thay cho CI/review của nhóm.

## Ảnh hưởng tới mảng khác

- Backend–ML: CSV Contract bổ sung `product_code` tối đa 1.024 byte UTF-8 sau
  trim; lỗi `product_code_too_long` trả 422 trước ghi. Giới hạn đã được người
  phụ trách đồng ý; cần ML review validator và sửa α trong cùng PR.
- Frontend: thêm API run/retry/recommendation; upload 202 khởi chạy nền. Cần poll
  đúng run ID, giữ kết quả active cũ khi lượt mới lỗi và giữ null khác 0.
- CORS dùng JSON array `CORS_ORIGINS`; mặc định hai origin local port 5173,
  không có wildcard/credentials. Cần thống nhất origin/base URL với Frontend.
- Cần cài lại gói ML và OpenMP trên macOS; Docker có libgomp1/configs.
  Chạy một API worker/STORE_ID; runtime mất owner cần restart.
- Scenarios/POS thật/UI E2E tiếp tục hoãn; không đổi ERD vật lý/migration.

- [x] Có đổi hợp đồng, đã ghi rõ ở trên

## Tự kiểm

- [x] Không có `.env`, secret thật, dữ liệu/model sinh ra, tệp nén hoặc `.DS_Store` trong PR
- [x] Có kiểm thử cho thay đổi về logic
- [x] Bộ kiểm thử ML theo thời gian/leakage đạt; không thay đổi logic train/eval hoặc tạo đặc trưng trong PR này
- [x] Tài liệu liên quan đã cập nhật
- [x] Các phần chưa nghiệm thu được ghi rõ, BE-09 chưa đánh dấu Xong
