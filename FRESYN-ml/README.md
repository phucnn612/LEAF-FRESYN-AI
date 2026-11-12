# FRESYN ML — dữ liệu và hợp đồng đầu vào

Phase 1 hiện có script khảo sát FreshRetailNet-50K, fixture CSV và hàm `fresyn_ml.data.validate_csv`. Phase 2a có bảng làm việc, chỉ số, backtest phương pháp cơ sở và giả lập hết hàng; có mô-đun C và mô-đun A (tỷ lệ tích lũy theo giờ). Chưa có mô-đun B hay pipeline huấn luyện.

```bash
cd FRESYN-ml
python3.14 -m venv .venv
.venv/bin/python -m pip install '.[dev]'
.venv/bin/python -m pytest -q
.venv/bin/python scripts/explore_freshretailnet.py --series 50
```

Sau khi có tập con, `.venv/bin/python scripts/run_baseline_backtest.py` chạy backtest cuốn chiếu của trung bình 7 ngày trên 7 ngày đánh giá cuối (cấu hình tạm ở `configs/model.yaml` và `configs/cost.yaml`).

`.venv/bin/python scripts/run_recovery_simulation.py [--sweep]` đo mô-đun A trên hết hàng giả lập: cắt 10% số ngày còn hàng tại một giờ ngẫu nhiên rồi so nhu cầu phục hồi với lượng bán thật đã giấu. Kết quả ghi ở [Nhật ký thực nghiệm](../docs/04-Thuc-nghiem/Nhat-ky-thuc-nghiem.md).

Lệnh `explore_freshretailnet.py` ở trên tải snapshot nguồn về `data/raw/` và tạo tập con cùng `audit.json` ở `data/processed/`; các tệp lớn bị Git bỏ qua. Snapshot được ghim revision và SHA-256 trong script. Cần mạng để tải lần đầu. Python 3.14 đã được dùng để kiểm tra trên máy phát triển ngày 11/11/2026. Xem [báo cáo chất lượng](../docs/02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md) và [CSV spec](../docs/02-Du-lieu/Dac-ta-CSV-dau-vao.md).

`tests/fixtures/freshretailnet_train_sample.csv` gồm 180 hàng của hai chuỗi train, một cửa hàng. Dữ liệu gốc: **Dingdong-Inc, FreshRetailNet-50K**, [Hugging Face dataset](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). CSV này là bản chuyển cột và chọn tập con của dữ liệu gốc; giá trị bán đã chuẩn hóa, không mang đơn vị kg hay doanh thu. Không dùng eval để tạo fixture train.
