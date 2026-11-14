# Lộ trình Frontend

Lộ trình của mảng Frontend để hoàn thành [Phase 8](Ke-hoach-MVP.md#phase-8-frontend) và phần Frontend của [BE-09](Lo-trinh-backend.md). Tài liệu này ghi trạng thái, điểm giao với Backend và ML, và việc đang chờ người khác.

> **Trạng thái (12/11/2026):** ứng dụng đã dựng xong và đã chạy trọn luồng với Backend thật; bằng chứng ở [bàn giao Frontend](../../FRESYN-frontend/FE-handoff.md). Phase 8 **chờ nhóm xác nhận** trước khi chuyển sang "Xong". Cột trạng thái dùng bộ năm giá trị của [Lộ trình tổng thể, mục 7](Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái). Thư viện, debounce và chu kỳ poll là **[Đề xuất]**, chưa được nhóm duyệt.

**Đọc trước:** [Giao diện người dùng](../03-Ky-thuat/Giao-dien-nguoi-dung.md), [Bàn giao BE-09](../../FRESYN-backend/BE-09-handoff.md). Cách chạy và các tham số dữ liệu giả: [FRESYN-frontend/README.md](../../FRESYN-frontend/README.md).

## 1. Các bước

| Bước | Nội dung | Trạng thái |
|---|---|---|
| F1 | Dựng ứng dụng (Vite, React, TypeScript, Tailwind, TanStack Query, Recharts), lớp gọi API, kiểu dữ liệu sinh từ OpenAPI, dữ liệu giả, token thiết kế. | Chờ rà soát |
| F2 | Ba màn bắt buộc (Phase 8a): Nhập CSV, Sản phẩm, Gợi ý nhập; đủ ba trạng thái tải, rỗng, lỗi. | Chờ rà soát |
| F3 | Nối API thật (Phase 8b): dữ liệu đang dùng, tải tệp, theo dõi đúng lượt xử lý, chạy lại, đối chiếu dataset/run giữa các phản hồi. | Chờ rà soát |
| F4 | Gợi ý và chi phí: xem thử khi đổi chi phí, chỉ lưu khi bấm lưu, giữ kết quả cũ khi lỗi. | Chờ rà soát |
| F5 | Màn phân tích hết hàng: lượng bán và nhu cầu ước lượng theo ngày, tỷ lệ hết hàng theo giờ và theo thứ. | Chờ rà soát |
| F6 | Nghiệm thu và bàn giao: rà soát thiết kế, Dockerfile, bằng chứng, checklist Phase 8. | Chờ rà soát |
| F7 | **Đơn nhập và dùng dễ hơn** (13/11/2026): màn Đơn nhập cho cả cửa hàng với `GET /api/v1/recommendations`, in và tải CSV, đặt chi phí chung cho nhiều mặt hàng, thanh tab ở đáy điện thoại, trang Nhập dữ liệu có kéo thả, danh sách bước xử lý và nhớ lượt đang chạy khi tải lại trang. | Đang làm |

CI `Frontend check` (`.github/workflows/frontend-tests.yml`, thêm 13/11/2026) chạy typecheck, test và build. Đã có: kiểm tra kiểu, 28 test Vitest (định dạng số và đơn vị, kiểm tra chi phí, chọn mặt hàng áp chi phí chung, dựng CSV đơn nhập, đối chiếu dataset/run, đọc lỗi API) và build đạt. Đã chạy trên Chrome với Backend thật (Docker Compose): tải CSV sai và đúng, theo dõi lượt xử lý, xem thử và lưu chi phí, lượt mới bị gián đoạn vẫn giữ kết quả cũ, mặt hàng `unavailable`, và qua container nginx. Đã thử ở nền sáng và tối, bề rộng 1180px và 390px, bằng bàn phím; tương phản, vùng chạm và trợ năng đã rà soát. Màn 5 (so sánh kịch bản) tiếp tục hoãn.

## 2. Việc còn lại

| Việc | Cần gì | Ai |
|---|---|---|
| Xác nhận chuyển Phase 8 sang "Xong" và cập nhật dòng trạng thái ở [Lộ trình tổng thể](Lo-trinh-tong-the.md) | Nhóm xem [bàn giao Frontend](../../FRESYN-frontend/FE-handoff.md) | Cả nhóm |
| Ghép Frontend vào nghiệm thu toàn hệ thống (Phase 9) và hai mục Frontend còn lại của [BE-09](../../FRESYN-backend/BE-09-handoff.md) | Review hợp đồng và bằng chứng, CI xanh | Hạ tầng, Backend |
| Thử trên điện thoại hoặc màn hình cảm ứng thật | Thiết bị | Frontend |
| Thử với tệp CSV lớn (hàng chục nghìn dòng) | Tệp thử | Frontend, Backend |

Chạy Frontend cùng Backend bằng Docker Compose: [FRESYN-infra/README.md](../../FRESYN-infra/README.md#frontend).

## 3. Điểm giao với Backend và ML

Frontend chỉ định dạng và vẽ, không tính số nghiệp vụ. Kiểu dữ liệu sinh từ `FRESYN-frontend/openapi.json`, một bản chụp từ mã Backend; khi đổi schema, xuất lại tệp này rồi chạy `npm run gen:api`.

| Điều Frontend dựa vào | Ở đâu | Ghi chú cho người sửa phía đó |
|---|---|---|
| Khuôn lỗi `error.code/message/details` và các mã `csv_invalid`, `file_rejected`, `run_in_progress`, `cost_invalid`, `not_found`, `run_not_ready`, `run_failed` | Backend | Mã mới cần thêm nhãn hướng dẫn ở `src/lib/labels.ts`. Mã lạ vẫn hiện được nhưng không có hướng dẫn sửa. |
| Mọi phản hồi kết quả có `dataset_id` và `run_id` | Backend | Frontend so với bộ dữ liệu đang dùng và không ghép hai lượt lên một màn hình; lệch thì tải lại. |
| `warnings` là mã trong danh mục của ML (`short_history`, `missing_hourly_sales`, `missing_stockout_signal`, `shared_profile`, `unrecoverable_day`, `insufficient_forecast_data`, `alpha_clamped`) | ML | Mã mới cần thêm nhãn tiếng Việt ở `src/lib/labels.ts`. |
| `method` là `lightgbm_quantile`, `moving_average_7` (ML chọn phương pháp chính mỗi lượt theo backtest) hoặc `fallback_baseline` | ML | Tên phương pháp mới cần thêm nhãn; không thì hiện mã thô. |
| `is_censored` ba giá trị: `true` (hết hàng), `false` (đủ cờ xác nhận còn hàng), `null` (chưa biết). `recovered_qty` null khi không ước lượng được | ML, Backend | Frontend hiện `null` là "chưa biết", không phải 0. |
| `weekday` là 0 cho thứ Hai (isodow trừ 1) | Backend | Đổi quy ước phải báo Frontend. |
| `unit` là `normalized` | ML, Backend | Hiện "đơn vị chuẩn hóa" và không gắn "đ" cho chi phí. |
| Giới hạn tệp 20 MiB | `FRESYN-backend/app/services/csv_reader.py` | Backend không công bố giới hạn qua API; Frontend giữ một hằng số khớp ở `src/config.ts`. Đổi giới hạn thì sửa cả hai. |
| Origin `http://localhost:5173` và `http://127.0.0.1:5173` trong `CORS_ORIGINS` | Backend | Frontend chạy cố định cổng 5173. |

Chưa có endpoint cho "lượt xử lý gần nhất", nên Frontend nhớ cặp dataset/run đang theo dõi trong `sessionStorage` (từ F7). Tải lại trang giữa lượt thì tiếp tục hỏi trạng thái đúng lượt đó; mở tab mới hoặc xóa dữ liệu trình duyệt thì không khôi phục được, nhưng lượt vẫn chạy ở Backend và kết quả hiện ra ở Dữ liệu đang dùng.

## 4. Quyết định đã chọn

| Điểm | Lựa chọn | Lý do |
|---|---|---|
| Chu kỳ hỏi trạng thái lượt xử lý | 1,5 giây, dừng khi xong, lỗi hoặc rời màn hình | [Giao diện người dùng, mục 4.1](../03-Ky-thuat/Giao-dien-nguoi-dung.md#41-nhập-csv) ghi "vài giây một lần"; cần cập nhật cho khớp nếu nhóm duyệt. |
| Xem thử chi phí | Gửi sau khi ngừng gõ 400 ms, chỉ khi cả hai chi phí dương và hữu hạn | Backend chỉ tra dãy phân vị đã lưu nên yêu cầu nhẹ. |
| Số có dấu ngăn nghìn như `6.000` | Từ chối, yêu cầu gõ `6000` | `6.000` có thể là sáu hoặc sáu nghìn; không đoán. |
| Hiển thị nhu cầu ước lượng | Cột xanh là số đo, phần cam là ước lượng thêm; ngày thiếu tín hiệu có vòng xám | Phân biệt số đo và ước lượng theo [Giao diện người dùng, mục 3](../03-Ky-thuat/Giao-dien-nguoi-dung.md#quy-tắc-hiển-thị-con-số). Phần cam = `recovered_qty` trừ `observed_qty`, chỉ để chồng cột. |
| Tải màn hết hàng | Tách thành gói riêng | Recharts chỉ cần ở màn này. |

## 5. Ngoài phạm vi

- So sánh kịch bản (màn 5): hoãn, Backend chưa có endpoint scenarios.
- Thêm, sửa, xóa mặt hàng bằng tay, đăng nhập, đa ngôn ngữ.
- Nghiệm thu trên điện thoại hoặc màn hình cảm ứng thật: chưa làm.

## Phụ lục. Gợi ý khi làm bằng Claude Code

Chỉ dành cho người thực hiện từng bước, không ảnh hưởng tới tiêu chí xong.

| Bước | Model | Mức nỗ lực | Skill |
|---|---|---|---|
| F1, F3, F5, F6 | Sonnet 5.5 | `medium` | `apple-design` (F1, F6), `dataviz` (F5) |
| F2, F4 | Fable 5.2 hoặc Opus 5.5 | `high` | `apple-design`, `dataviz` (màn gợi ý) |

Rà soát độc lập bằng Codex ở chế độ chỉ đọc theo `CLAUDE.md` cho F3 và F4, nơi dễ ghép nhầm kết quả giữa các lượt. Nâng mức nỗ lực một bậc khi sửa hai lần mà vẫn lỗi.
