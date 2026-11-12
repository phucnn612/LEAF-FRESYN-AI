# BE-11 — bàn giao Backend và kết nối Frontend

Ngày 12/11/2026. Hoàn thành phần Backend local, chờ PR/CI/review và Frontend.
Không đánh dấu toàn hệ thống Xong. Phạm vi: một cửa hàng, mẫu FreshRetailNet
đã xác minh giờ bán 06–21, không đăng nhập; scenarios/POS thật tiếp tục hoãn.

## 1. Thành viên mới bắt đầu từ đâu

1. Làm theo [hướng dẫn Docker](../FRESYN-infra/README.md): build → DB → migration
   → tạo cửa hàng nếu chưa có → điền STORE_ID → bật Backend.
2. Mở `/docs`, kiểm tra `/api/v1/health`. Health không thay cho xác nhận STORE_ID.
3. Dùng [CSV mẫu](../FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv),
   có ghi công Dingdong-Inc, CC BY 4.0; lượng là `normalized`, không hiển thị kg.
4. Trong Swagger: POST `/api/v1/datasets` với file mẫu, giữ dataset_id/run_id;
   GET trạng thái đúng run tới succeeded/failed. Đọc products, chọn product_id,
   preview recommendation với c_d=1, c_t=3. PUT costs để lưu, đọc lại gợi ý.
   Mẫu nhỏ có thể fallback; đó là trạng thái hợp lệ, không phải lỗi pipeline.
5. Thử retry, dừng/khởi động lại theo hướng dẫn; luôn kiểm tra active trước khi
   hiển thị kết quả. Chưa có Frontend thì có thể demo API bằng Swagger.

## 2. Hợp đồng kết nối dành cho Frontend

Nguồn request/response thực tế: <http://127.0.0.1:8000/openapi.json> và
[schemas](app/schemas/products.py). Luồng endpoint/mã lỗi chi tiết nằm trong
[bàn giao BE-09](BE-09-handoff.md); không cần chờ Backend thêm route mới cho
upload, polling, demand, stockouts, costs hoặc recommendation.

| Thiết lập | Giá trị cho local |
|---|---|
| Frontend dự kiến | Vite `http://localhost:5173` hoặc `http://127.0.0.1:5173` |
| Biến Frontend đề nghị | `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1` |
| CORS Backend | `CORS_ORIGINS=["http://localhost:5173","http://127.0.0.1:5173"]` |
| Upload | FormData, một trường `file`; để browser tự đặt Content-Type/boundary |
| Chi phí | JSON numbers dương/hữu hạn; gửi cả c_d và c_t |
| Phiên đăng nhập | Chưa dùng cookie/token; không bật credentials |

Tên biến Vite là đề nghị bàn giao, chưa có ứng dụng sử dụng biến này. Base URL
là địa chỉ **trình duyệt** gọi, kể cả khi Frontend được đóng gói trong Docker;
không đặt `http://backend:8000` vào mã chạy trong browser. Nếu nhóm thêm proxy
server, đích nội bộ có thể là `backend:8000` trong cùng network; thống nhất lúc
có Dockerfile Frontend thật. Giữ origin Vite cố định hoặc thêm origin mới vào
CORS rồi recreate Backend; không cần đổi hợp đồng API.

Các quy tắc hiển thị/cache cần áp dụng:

- 202 là đã nhận dữ liệu, chưa phải kết quả. Poll đúng dataset_id/run_id;
  có thể bắt đầu mỗi 1 giây (đề nghị UI), không gửi chồng request. Dừng khi
  terminal hoặc rời màn hình; mạng lỗi thì cho thử lại kiểm tra trạng thái,
  không tự POST upload/retry để tránh tạo lượt ngoài ý muốn.
- Với TanStack Query, gắn dataset_id/run_id vào key của nhóm kết quả. Sau
  succeeded, đọc lại active/products rồi invalidate demand/stockouts/gợi ý.
  Nếu phản hồi có cặp ID khác nhau, tải lại; bỏ phản hồi của lựa chọn cũ.
- Khi run mới failed, giữ active cũ và hiển thị lỗi riêng. `step` là tên bước,
  không phải phần trăm hoàn thành. `available/fallback/unavailable` là trạng
  thái từng sản phẩm, khác với queued/running/succeeded/failed của run.
- Giữ null khác 0. `target_date` là ngày sau ngày cuối CSV, có thể khác ngày
  mai theo đồng hồ; hiển thị ngày đó và `unit` từ API. Đơn vị normalized chưa
  chứng minh lượng kg/túi hay tiền tiết kiệm.
- Preview c_d/c_t không lưu. PUT costs thành công mới invalidate costs và
  recommendation; đổi chi phí không chạy lại ML. Không làm tròn lượng theo
  bao gói vì API hiện ghi `pack_rounding=not_applied`.
- Đọc error.code/message/details với mọi HTTP lỗi; 422 có total_errors và
  tối đa 100 chi tiết. Mất kết nối khi upload không chứng minh rollback;
  kiểm tra trạng thái trước khi người dùng gửi lại.

## 3. Smoke image có thể chạy lại

[Script docker_smoke.py](scripts/docker_smoke.py) dùng HTTP thật + ML thật,
kiểm tra CORS/preflight/422, upload → công bố → recommendation, preview không
lưu, retry và phục hồi run dở sau restart. Script chỉ chấp nhận database **và
role fresyn_test**, tạo cửa hàng riêng và dọn đúng dữ liệu đó khi kết thúc.
Watchdog 15/20 giây cho fixture nhỏ không phải SLA sản phẩm.

Từ gốc repo, sau khi bật PostgreSQL test và áp dụng migration test theo
[README Backend](README.md#postgresql-riêng-cho-kiểm-thử-database-be-05):

```bash
docker build -f FRESYN-backend/Dockerfile -t fresyn-backend:local .
docker run --rm --network fresyn-test_default \
  --cpus=2 --memory=2g --memory-swap=2g \
  -e DATABASE_URL=postgresql+psycopg://fresyn_test:fresyn_test_local@db_test:5432/fresyn_test \
  -e OMP_NUM_THREADS=2 \
  -v "$PWD/FRESYN-backend/scripts/docker_smoke.py:/smoke/smoke.py:ro" \
  -v "$PWD/FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv:/smoke/sample.csv:ro" \
  fresyn-backend:local python /smoke/smoke.py
```

Đã chạy lệnh tương ứng trên image `fresyn-backend:be10` có cùng mã runtime:
**passed** trên Linux ARM64 với 2 CPU/2 GiB, PostgreSQL test riêng. Bộ hồi quy
trước đó **474 passed (278 Backend + 196 ML)**; lần này chỉ thêm script/workflow/
tài liệu, không đổi runtime/schema. Bằng chứng Docker lớn và giới hạn bộ nhớ
ở [BE-10](BE-10-handoff.md#52-image-và-giới-hạn-docker).

Workflow Backend bổ sung build image và chạy script này trên Ubuntu với
PostgreSQL service qua host network, giữ giới hạn 2 CPU/2 GiB. Chưa chạy job
trên GitHub; local đạt không thay cho CI xanh/review. CD công khai vẫn hoãn
QĐ-09, không tự triển khai khi push.

## 4. Khi Frontend sẵn sàng

- [ ] Hai bên xác nhận origin, API base URL và revision cùng bản bàn giao.
- [ ] Browser thật: upload/poll/products/demand/stockouts/recommendation/costs.
- [ ] Trạng thái rỗng, thiếu chi phí, null/0, fallback/unavailable và lỗi CSV.
- [ ] Preview không lưu; PUT lưu xong, refresh trang vẫn đúng.
- [ ] Upload/retry mới lỗi giữ kết quả cũ; không trộn ID khi đổi sản phẩm/run.
- [ ] Frontend build được, bổ sung service/proxy dựa trên ứng dụng thực tế,
  rồi kiểm tra cả stack; chưa tạo Dockerfile giả khi chưa biết build output.
- [ ] Thành viên khác chạy trên máy sạch theo hướng dẫn và ghi bằng chứng.
- [ ] CI Backend/ML/security xanh, nhóm review PR; sau đó nghiệm thu và đóng
  BE-09, UI E2E BE-10 và toàn bộ BE-11 theo điều kiện tương ứng.

## Rà soát bổ sung sau BE-11

Sửa kiểm tra đầu ra ML: khóa recovered phải khớp input, lượng đã biết hữu
hạn, phân vị không có null hoặc mã ngoài đầu vào. Sáu ca hồi quy/đối chứng
mới; bộ đầy đủ hiện đạt **480 tests (278 Backend + 202 ML)**, `-W error`,
không skip. Chi tiết và giới hạn ở
[rá soát tổng thể](../docs/03-Ky-thuat/Ra-soat-tong-the-sau-BE11.md).

Đã build image mới `fresyn-backend:be11` sau sửa; smoke HTTP/ML/PostgreSQL,
CORS/retry/restart đạt local với 2 CPU/2 GiB trên DB test riêng.
