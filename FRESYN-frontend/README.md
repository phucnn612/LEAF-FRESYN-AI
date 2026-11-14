# FRESYN-frontend

React, TypeScript, Vite, Tailwind CSS, TanStack Query, Recharts. Kế hoạch: [Lộ trình frontend](../docs/06-Lo-trinh/Lo-trinh-frontend.md).

```bash
cp .env.example .env.local   # đặt VITE_API_BASE_URL; VITE_USE_FIXTURES=true để chạy bằng dữ liệu giả
npm install
npm run dev                  # http://localhost:5173 (đúng cổng CORS của Backend)
npm run typecheck && npm test && npm run build
```

- Chạy cùng Backend bằng Docker Compose: [FRESYN-infra/README.md](../FRESYN-infra/README.md#frontend). Bằng chứng nghiệm thu: [FE-handoff.md](FE-handoff.md).
- `src/api/`: lớp gọi Backend. Trang không gọi `fetch` trực tiếp. `schema.d.ts` sinh từ `openapi.json`.
- Cập nhật hợp đồng: xuất lại `openapi.json` từ Backend rồi chạy `npm run gen:api`.
- Dữ liệu giả: `src/api/mock.ts`. Tham số trên địa chỉ để xem từng trạng thái:
  - `?scenario=empty` (chưa có dữ liệu), `?scenario=error` (mọi lệnh gọi lỗi).
  - `?upload=csv_invalid|file_rejected|run_failed|busy|network` cho kết quả của lần tải tệp.
  - `?preview=error` và `?save=error` làm lỗi lần xem thử hoặc lần lưu chi phí; `?jitter=1` cho phản hồi về lộn thứ tự; `?mismatch=1` cho phản hồi lệch lượt.
  - Nền sáng/tối mặc định theo hệ thống (đặt bằng script trong `index.html`, trước khi vẽ trang). `?theme=light|dark` ép một nền cụ thể và không đổi theo hệ thống nữa.
  - Chi phí lưu ở chế độ dữ liệu giả nằm trong `sessionStorage`, nên còn sau khi tải lại trang và mất khi đóng tab.
  - Mặt hàng 1 có chi phí đã lưu, 2 dùng cách tính đơn giản, 3 chưa có gợi ý, 4 chưa có chi phí, 5 không tên và dùng đơn vị chuẩn hóa.
- Chạy `npm test` từ PowerShell hoặc cmd. Trên máy Windows đã thử, chạy từ Git Bash thì Vitest báo lỗi `reading 'config'` dù cùng mã nguồn; nguyên nhân chưa được xác minh.
