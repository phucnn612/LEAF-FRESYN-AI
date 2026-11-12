# Bàn giao Frontend (Phase 8)

Ngày 12/11/2026. Bằng chứng nghiệm thu Frontend với Backend thật, để nhóm rà soát trước khi đóng Phase 8 và mục Frontend của [BE-09](../FRESYN-backend/BE-09-handoff.md). Kế hoạch và trạng thái từng bước: [Lộ trình Frontend](../docs/06-Lo-trinh/Lo-trinh-frontend.md). **Chưa đánh dấu Phase 8 "Xong"**: cần nhóm xác nhận.

## Chạy

Từ gốc repo, sau khi đã làm theo [FRESYN-infra/README.md](../FRESYN-infra/README.md) để có Backend và DB:

```bash
fresyn_compose() {
  docker compose --env-file FRESYN-backend/.env \
    -f FRESYN-infra/docker-compose.yml \
    -f FRESYN-infra/docker-compose.backend.yml \
    -f FRESYN-infra/docker-compose.frontend.yml "$@"
}
fresyn_compose up -d --wait frontend      # http://localhost:5173
```

Phát triển cục bộ: `npm install && npm run dev` trong `FRESYN-frontend/`, hoặc đặt `VITE_USE_FIXTURES=true` để chạy bằng dữ liệu giả ([README](README.md)).

Frontend phải phục vụ ở `http://localhost:5173` (hoặc `127.0.0.1:5173`) để khớp `CORS_ORIGINS` của Backend. Địa chỉ API được nướng vào bản build qua `VITE_API_BASE_URL` (mặc định `http://127.0.0.1:8000/api/v1`).

## Bằng chứng

Môi trường: Docker Desktop 29.9, PostgreSQL 17 và Backend từ `docker-compose.backend.yml`, `alembic` ở `0001 (head)`, `STORE_ID=1`. Trình duyệt Chrome điều khiển bằng script (không lưu trong repo). Dữ liệu: `FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv` (2 mặt hàng, 28/03 đến 25/06/2024) và `docs/02-Du-lieu/Mau-CSV-0.1.csv`.

| Tiêu chí | Kết quả |
|---|---|
| `openapi.json` của Backend đang chạy trùng bản dùng để sinh kiểu | Trùng cả đường dẫn và schema |
| Cửa hàng chưa có dữ liệu | Trang Nhập dữ liệu hiện "Chưa có dữ liệu"; `GET /datasets/active` 404 được xử lý, không báo lỗi |
| CSV sai (ngày `01/06/2024`, số âm, đơn vị trống) | 422 `csv_invalid`: "Tệp có 3 lỗi" kèm bảng dòng, cột và cách sửa; dữ liệu đang dùng không đổi |
| CSV hợp lệ | Hỏi đúng `run_id` cho tới `succeeded` (2 giây), thông báo xong, danh sách sản phẩm cập nhật |
| Danh sách, gợi ý, hết hàng với số thật | Hiển thị đúng; mặt hàng `fallback` kèm cảnh báo; `normalized` hiện "đơn vị chuẩn hóa"; ngày chưa biết và hết hàng khớp API |
| Mặt hàng `unavailable` (tệp mẫu 2 ngày) | "Chưa có gợi ý cho mặt hàng này" kèm cảnh báo; màn hết hàng vẫn mở được |
| Xem thử chi phí rồi lưu | Chỉ gửi xem thử khi cả hai ô hợp lệ; một `PUT /costs` khi bấm lưu; tải lại trang còn nguyên chi phí đã lưu |
| Đổi chi phí giữ nguyên lượt | `active_run_id` và `run_id` của recommendation (đã lưu và xem thử) cùng bằng 1 trước và sau khi lưu; α khác nhau theo chi phí |
| Lượt mới bị gián đoạn (khởi động lại container Backend giữa lượt) | Màn hình chuyển "đang xử lý" → "Xử lý không thành công", `active` vẫn 1/1 và danh sách vẫn đọc được; "Chạy lại" tạo lượt mới thành công, `active` chuyển sang 2/3 |
| Frontend đóng gói (nginx) | Image build được; `/san-pham/1/goi-y` trả 200 nhờ `try_files`; chạy lại luồng tải tệp → lưu chi phí qua container, không lỗi CORS hay console |
| Kiểm tra tĩnh | `tsc --noEmit`, 17 test Vitest và `vite build` đạt |

## Chưa kiểm chứng

- **Điện thoại và màn hình cảm ứng thật.** Đã thử ở bề rộng 390px bằng Chrome, chưa thử trên thiết bị.
- **Chặn trộn dataset/run khi công bố giữa hai lần gọi.** Logic có kiểm thử và đã thử bằng dữ liệu giả (`?mismatch=1`). Tình huống thật cần hai client công bố đúng lúc nên chưa tái hiện được trên Backend thật.
- **Tải lại trang giữa lượt xử lý.** Tiến độ không khôi phục được vì Backend chưa có endpoint "lượt gần nhất"; lượt vẫn chạy và kết quả hiện sau khi tải lại.
- **Tệp CSV lớn (hàng chục nghìn dòng).** Mới thử với tệp mẫu nhỏ; thời gian xử lý thật phụ thuộc Backend.
- Màn so sánh kịch bản: hoãn.

## Thay đổi phát sinh khi nghiệm thu

- Thêm nhãn cho các mã lỗi CSV thật mà Backend trả (`required`, `unsupported_column`, `product_code_too_long`, `hourly_sum_mismatch`) và bỏ một mã tự đặt không tồn tại.
- Thêm `docker-compose.frontend.yml` trong `FRESYN-infra/`.
