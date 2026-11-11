# Kiến trúc hệ thống

> Đây là kiến trúc dự kiến. Các endpoint API, cấu trúc cơ sở dữ liệu, đăng nhập và hạ tầng triển khai chưa được quyết định.

## Luồng dữ liệu

Từ lịch sử bán đến lượng nhập, dữ liệu đi qua ba mô-đun:

```
Lịch sử bán theo giờ          A. Phục hồi          B. Dự báo            C. Chọn lượng nhập
+ trạng thái còn/hết hàng ──► nhu cầu ngày ──────► nhu cầu ngày ──────► theo chi phí ──────► Gợi ý nhập
                              đã qua               mai (nhiều mức)      dư/thiếu
```

- [Mô-đun A: Phục hồi nhu cầu](Mo-dun-A-Phuc-hoi-nhu-cau.md)
- [Mô-đun B: Dự báo nhu cầu](Mo-dun-B-Du-bao-nhu-cau.md)
- [Mô-đun C: Quyết định nhập hàng](Mo-dun-C-Quyet-dinh-nhap-hang.md)

## Công nghệ và cấu trúc kho mã

| Thành phần | Công nghệ dự kiến | Thư mục |
|---|---|---|
| Xử lý dữ liệu và học máy | Python, Pandas, LightGBM | `FRESYN-ml/` |
| API | FastAPI | `FRESYN-backend/` |
| Giao diện web | React | `FRESYN-frontend/` |
| Triển khai | Docker Compose | `FRESYN-infra/` |
| Tài liệu | Markdown | `docs/` |

Trong `FRESYN-ml/`, mã được tách theo đúng luồng dữ liệu ở trên: `data` → `features` → `recovery` (mô-đun A) → `forecast` (mô-đun B) → `decision` (mô-đun C) → `evaluation`.
