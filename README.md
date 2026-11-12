# Fresyn AI

Fresyn AI giúp chủ cửa hàng thực phẩm tươi trả lời câu hỏi lặp lại mỗi ngày: **"Ngày mai nên nhập bao nhiêu cho từng mặt hàng?"**

Hệ thống đọc lịch sử bán hàng, ước lượng phần nhu cầu bị bỏ lỡ khi kệ trống, dự báo nhu cầu cho ngày liền sau ngày cuối trong dữ liệu và đề xuất mức hàng nên có theo chi phí dư và thiếu. API đã hỗ trợ xem gợi ý và thử cặp chi phí khác. Giao diện cho chủ cửa hàng đang ở bước thiết kế.

Dự án dự thi **AI in Economics 2026**, Trường Đại học Công nghệ Kỹ thuật TP.HCM.

> **Tình trạng (12/11/2026):** Backend và ML đã chạy được luồng CSV mẫu → xử lý nền → công bố kết quả trong PostgreSQL → gợi ý nhập qua API. `main` đã có mã Backend–ML và hạ tầng bàn giao đến BE-11 qua PR #11 (`ffe2a42`). Frontend mới có khung thư mục. So sánh kịch bản và tích hợp POS thật được hoãn. Xem [bàn giao BE-11](FRESYN-backend/BE-11-handoff.md) và [lộ trình tổng thể](docs/06-Lo-trinh/Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái).

## Hệ thống làm gì

```
Lịch sử bán theo giờ          A. Phục hồi          B. Dự báo            C. Chọn lượng nhập
+ trạng thái còn/hết hàng ──► nhu cầu ngày ──────► nhu cầu ngày ──────► theo chi phí ──────► Gợi ý nhập
                              đã qua               mai (nhiều mức)      dư/thiếu
```

Ví dụ: cửa hàng bán hết 30 túi rau lúc 16 giờ. Sổ chỉ ghi 30 túi, dù sau đó vẫn có người muốn mua. Nếu thường 75% lượng mua diễn ra trước 16 giờ, nhu cầu thật của ngày đó ước khoảng 30 ÷ 0,75 = 40 túi. Bỏ qua 10 túi này thì dự báo sẽ thấp dần và hàng lại hết sớm. *(Số liệu giả định để minh họa.)*

Giải thích đầy đủ ở [Tổng quan dự án](docs/01-Tong-quan/Tong-quan-du-an.md).

## Bắt đầu từ đâu

| Bạn muốn | Đọc |
|---|---|
| Hiểu dự án trong 5 phút | [Tổng quan dự án](docs/01-Tong-quan/Tong-quan-du-an.md) |
| Cài đặt và chạy | [Cài đặt môi trường](docs/05-Huong-dan/Cai-dat-moi-truong.md), [Chạy dự án](docs/05-Huong-dan/Chay-du-an.md) |
| Viết mã | [Mục lục kỹ thuật](docs/03-Ky-thuat/README.md), có lộ trình đọc theo vai trò |
| Biết việc gì đang làm, việc gì tiếp theo | [Lộ trình tổng thể](docs/06-Lo-trinh/Lo-trinh-tong-the.md) |
| Đóng góp | [Quy ước đóng góp](docs/05-Huong-dan/Quy-uoc-dong-gop.md) |
| Xem toàn bộ tài liệu | [Mục lục docs](docs/README.md) |

## Cấu trúc kho mã

| Thư mục | Nội dung | Tình trạng |
|---|---|---|
| `FRESYN-ml/` | Gói Python `fresyn_ml`: dữ liệu, A/B/C và đánh giá | Có pipeline, LightGBM phân vị, phương pháp dự phòng và backtest. [Cách chạy](FRESYN-ml/README.md) |
| `FRESYN-backend/` | API FastAPI | Có upload CSV, xử lý nền, retry, công bố kết quả, sản phẩm, chi phí và gợi ý nhập. [Hợp đồng API](docs/03-Ky-thuat/Backend-va-API.md) |
| `FRESYN-frontend/` | Khung thư mục cho ứng dụng React | Chưa có ứng dụng hoặc lệnh chạy. [Thiết kế giao diện](docs/03-Ky-thuat/Giao-dien-nguoi-dung.md) |
| `FRESYN-infra/` | Docker Compose | PostgreSQL + overlay Backend local, [cách chạy](FRESYN-infra/README.md) |
| `docs/` | Tài liệu | Xem [mục lục](docs/README.md) |

## Chạy thử nhanh

Để chạy Backend + PostgreSQL bằng Docker, xem [hướng dẫn hạ tầng](FRESYN-infra/README.md).
[Bàn giao BE-11](FRESYN-backend/BE-11-handoff.md) có luồng demo API, cấu hình
Frontend, smoke image/CI và checklist nghiệm thu khi giao diện sẵn sàng.

Cần Python 3.14. Backend cài kèm gói ML từ cùng repo để dùng validator CSV chung.

```bash
cd FRESYN-backend
python -m venv .venv
source .venv/Scripts/activate        # macOS, Linux: source .venv/bin/activate
python -m pip install -c constraints.txt ../FRESYN-ml -e ".[dev]"
python -m pytest
uvicorn app.main:app --reload
```

Mở <http://127.0.0.1:8000/health> để thấy `{"status":"ok"}`. Hướng dẫn đầy đủ, gồm phần học máy và cơ sở dữ liệu, ở [Chạy dự án](docs/05-Huong-dan/Chay-du-an.md).

## Nhóm

Phạm Quốc Cường, Nguyễn Ngọc Phúc, Võ Chí Thành. Phân công theo mảng ở [Phân công vai trò](docs/01-Tong-quan/Phan-cong-vai-tro.md).

## Giấy phép và ghi công

**Mã nguồn** được cấp phép theo [Apache License 2.0](LICENSE). Bạn được dùng, sửa và phân phối lại, với điều kiện giữ thông báo bản quyền và tệp [NOTICE](NOTICE), và ghi rõ những thay đổi đã làm.

**Dữ liệu** không thuộc giấy phép trên. Dự án dùng bộ dữ liệu [FreshRetailNet-50K](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K) của **Dingdong-Inc**, giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Tệp mẫu `FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv` là bản đã chọn tập con và đổi cột từ dữ liệu gốc. Lượng bán trong bộ dữ liệu đã được chuẩn hóa, không mang đơn vị kg hay tiền.

Trích dẫn: Wang và cộng sự (2025), *FreshRetailNet-50K: A Stockout-Annotated Censored Demand Dataset for Latent Demand Recovery and Forecasting in Fresh Retail*, [arXiv:2505.16319](https://arxiv.org/abs/2505.16319).

Cách ghi công khi làm báo cáo, slide, video và đồ thị ở [Bộ dữ liệu FreshRetailNet-50K](docs/02-Du-lieu/Bo-du-lieu-FreshRetailNet-50K.md).
