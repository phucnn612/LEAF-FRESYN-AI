Title: `fix(backend-ml): harden BE-10 and correct pipeline edge cases`

## Thay đổi gì

Sửa upload multipart thiếu dấu kết thúc: trước đây một file hoàn chỉnh trước
part bị cắt vẫn có thể trả 202 và ghi DB; nay trả 400/file_rejected trước import,
đồng thời đóng file tạm dở dang.

Bổ sung kiểm thử upload bất thường, HTTP đầu cuối qua Uvicorn/ML/PostgreSQL
thật, chi phí đồng thời và restart. Thêm công cụ benchmark an toàn cho database
test và CI quét secret/dependency. Cập nhật tài liệu theo bằng chứng hiện tại.

Sửa thêm các lỗi qua rà soát trước BE-11: mất độ chính xác lượng quan sát khi
ML trả float; đếm giờ hết hàng khi cờ thiếu; lưu model cũ/chưa fit hoàn tất;
nạp model sai giờ bán; calibration và bootstrap trên mẫu không xác định.

Thêm Compose Backend cục bộ một worker, 2 CPU/2 GiB không swap và hướng dẫn
khởi tạo/migration/dừng/restart. Ghi nhận người phụ trách chốt QĐ-04 cho MVP:
huấn luyện trên dữ liệu cửa hàng sau mỗi upload, giữ ngân sách import 120 giây.

## Vì sao

Thực hiện phần Backend BE-10 trong khi Frontend chưa có ứng dụng. BE-10 dựa
trên BE-08/09 của PR #10; cần gộp PR #10 và cập nhật nền trước khi review diff
BE-10. MVP giữ phạm vi cục bộ, dữ liệu mẫu, chưa đặt SLA mới theo lựa chọn
người phụ trách. UI E2E/scenarios/POS thật chưa nằm trong nghiệm thu lần này.

## Đã kiểm tra thế nào

Từ `FRESYN-backend`, với PostgreSQL test riêng:

```bash
OMP_NUM_THREADS=2 CI=true \
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

- **474 passed: 278 Backend + 196 ML**, không skip trên macOS, `-W error`;
  gồm các bài ML theo thời gian/leakage. Có ba ca tái hiện multipart lỗi trước
  sửa; đợt rà soát Backend–ML bổ sung 16 ca, 14 ca đã thất bại trước sửa.
- Gitleaks 8.30.1: không phát hiện secret trong 32 commit và working tree theo
  rule đã chạy. pip-audit 2.10.1: 46 dependency công khai, không advisory tìm
  thấy, không skip; `fresyn-ml` là source local được loại rõ khỏi truy vấn PyPI.
- `pip check`, `alembic check`, `git diff --check`, parse YAML workflow đạt.
- Venv ML riêng thiếu LightGBM/PyYAML đã được đồng bộ theo constraints Backend;
  196 test ML độc lập đạt với `-W error`. QĐ-04 được người phụ trách xác nhận
  ngày 12/11/2026; xác nhận không thay thế review PR.
- Benchmark local: HTTP 400 dòng qua LightGBM đến công bố 1,364 s, RSS API
  208,8 MiB; import 73.000 dòng có 24 cờ giờ đến commit 27,416 s, RSS 589,6 MiB.
  Đây là baseline trước đợt sửa ML, hai phép đo có phạm vi khác nhau, không
  phải SLA hoặc hiệu năng production.
- Sau sửa: ML riêng trên 72.750 dòng/750 SKU mẫu nhân bản mất 14,43 s/RSS
  825,9 MiB ở macOS; Docker 2 CPU/2 GiB mất 16,07 s/RSS Python 592,3 MiB.
  Không gồm HTTP/import/DB và không đánh giá chất lượng mô hình từ mẫu nhân bản.
- Build image mới, kiểm tra HTTP/ML/DB, CORS, retry/restart và đúng lệnh
  Compose stop/up trên DB test riêng đều đạt. Tệp tổng hợp 73.000 dòng/24 cờ
  giờ qua toàn luồng với LightGBM; cgroup đỉnh khoảng 1,92 GiB, sát giới hạn.
- Chưa có UI E2E hoặc kết quả GitHub CI/review cho BE-10. Chi tiết/cách chạy
  trong `FRESYN-backend/BE-10-handoff.md`, vận hành ở `FRESYN-infra/README.md`.

## Ảnh hưởng tới mảng khác

- Multipart đầy đủ và CSV hợp lệ giữ nguyên hành vi; multipart bị cắt trả lỗi
  sẵn có 400/file_rejected (`invalid_multipart`) thay vì có thể được nhận.
- Không đổi cột/giới hạn CSV, schema PostgreSQL, migration hoặc endpoint.
  Data Contract làm rõ bảo toàn Decimal và dữ liệu thiếu theo ngữ nghĩa đã có.
- Metadata model bổ sung `selling_hours`; model cũ thiếu trường cần huấn luyện/
  lưu lại. Backend hiện lưu kết quả trong DB, không nạp artifact để phục vụ.
  Không chọn lại siêu tham số hoặc ghi đè báo cáo thực nghiệm cũ; sửa cách biểu
  diễn kết quả đánh giá không xác định bằng NaN.
- Thêm job CI `Secrets and dependencies`; công cụ audit cài riêng, không đổi
  dependency runtime. Image Gitleaks khóa digest, mặc định không bỏ qua phát hiện.
- Luồng HTTP/socket và benchmark dùng POSIX; các ca đó skip trên Windows,
  còn ASGI/PostgreSQL tests giữ nguyên. GitHub CI dùng Ubuntu.
- Giới hạn Docker áp dụng cho Backend, không gồm DB; chưa thêm hủy cứng riêng
  từng run ML theo lựa chọn giữ MVP của người phụ trách. Chưa đóng BE-11.

- [x] Có đổi metadata model nội bộ, đã ghi tác động; Backend và ML cần review

## Tự kiểm

- [x] Không có `.env`, secret thật, dữ liệu/model sinh ra, tệp nén hoặc `.DS_Store`
- [x] Có kiểm thử tái hiện lỗi và kiểm thử logic mới
- [x] Sửa đặc trưng/cách lưu model và đánh giá; kiểm tra thời gian/leakage đạt,
  chưa chạy lại thực nghiệm để kết luận chất lượng mô hình
- [x] Tài liệu liên quan cập nhật cùng thay đổi
- [x] Ghi rõ giới hạn bằng chứng; chưa đánh dấu toàn bộ BE-10 Xong

## Bổ sung BE-11 cùng nhánh

Build/smoke image trong workflow Backend và bàn giao kết nối Frontend đã được
thêm sau phần BE-10. Xem [description BE-11](PR-BE11.md) và
[bàn giao BE-11](BE-11-handoff.md). Smoke image mới đạt local; GitHub CI/review
và nghiệm thu UI vẫn chờ.

## Rà soát bổ sung sau BE-11

Sửa kiểm tra đầu ra ML: khóa recovered phải khớp input, lượng đã biết hữu
hạn, phân vị không có null hoặc mã ngoài đầu vào. Sáu ca hồi quy/đối chứng
mới; bộ đầy đủ hiện đạt **480 tests (278 Backend + 202 ML)**, `-W error`,
không skip. Chi tiết và giới hạn ở
[rá soát tổng thể](../docs/03-Ky-thuat/Ra-soat-tong-the-sau-BE11.md).

Đã build image mới `fresyn-backend:be11` sau sửa; smoke HTTP/ML/PostgreSQL,
CORS/retry/restart đạt local với 2 CPU/2 GiB trên DB test riêng.
