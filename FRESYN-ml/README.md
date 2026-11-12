# FRESYN ML — dữ liệu và hợp đồng đầu vào

Phase 1 hiện có script khảo sát FreshRetailNet-50K, fixture CSV và hàm `fresyn_ml.data.validate_csv`. Phase 2a có bảng làm việc, chỉ số, backtest phương pháp cơ sở và giả lập hết hàng; có mô-đun C và mô-đun A (tỷ lệ tích lũy theo giờ). Có `run_pipeline` (ML-07) và mô-đun B, LightGBM hồi quy phân vị (ML-09).

```bash
cd FRESYN-ml
python3.14 -m venv .venv
.venv/bin/python -m pip install '.[dev]'
.venv/bin/python -m pytest -q
.venv/bin/python scripts/explore_freshretailnet.py --series 50
```

Sau khi có tập con, `.venv/bin/python scripts/run_baseline_backtest.py` chạy backtest cuốn chiếu của trung bình 7 ngày trên 7 ngày đánh giá cuối (cấu hình tạm ở `configs/model.yaml` và `configs/cost.yaml`).

`.venv/bin/python scripts/run_recovery_simulation.py [--sweep]` đo mô-đun A trên hết hàng giả lập: cắt 10% số ngày còn hàng tại một giờ ngẫu nhiên rồi so nhu cầu phục hồi với lượng bán thật đã giấu. Kết quả ghi ở [Nhật ký thực nghiệm](../docs/04-Thuc-nghiem/Nhat-ky-thuc-nghiem.md).

`.venv/bin/python scripts/run_pipeline.py [tệp.csv] [--cost-over 1 --cost-under 3]` chạy cả luồng A → dự báo → C trên một tệp CSV 0.1 (mặc định là mẫu 50 chuỗi) và in mức hàng nên có của từng mặt hàng cho ngày sau ngày cuối tệp.

### Gọi từ Backend

```python
import pandas as pd
from fresyn_ml.data import to_working_tables, validate_csv
from fresyn_ml.decision import recommend
from fresyn_ml.pipeline import PipelineOutputError, run_pipeline

frame = pd.read_csv(path, dtype=str, keep_default_na=False)
assert validate_csv(frame)["total_errors"] == 0   # Backend trả lỗi CSV trước bước này
daily, hourly = to_working_tables(frame)
try:
    result = run_pipeline(daily, hourly, progress=lambda step: update_run(step))
except PipelineOutputError as error:               # đầu ra sai hợp đồng: lượt `failed`
    mark_failed(error.problems)
result.products    # product_code, result_status (available/fallback/unavailable), method, warnings (list)
result.quantiles   # product_code, kind (tomorrow/backtest), method, forecast_origin_date, target_date, quantile_level, value
result.recovered   # product_code, date, observed_qty, recovered_qty, is_censored, method, warnings
result.metadata    # dict JSON: metadata_version, quantile_levels, config, seed, libraries, ...

# Mỗi yêu cầu gợi ý: phân vị `tomorrow` của một mặt hàng và hai chi phí.
group = result.quantiles.query("kind == 'tomorrow' and product_code == @code")
choice = recommend(list(zip(group.quantile_level, group.value)), cost_over=c_d, cost_under=c_t)
choice.recommended_qty, choice.alpha, choice.target_date, choice.warnings
```

`update_run` và `mark_failed` là hàm phía Backend. `run_pipeline` không ghi gì vào cơ sở dữ liệu; Backend sở hữu giao dịch công bố lượt. Phương pháp chính là LightGBM hồi quy phân vị (`method = lightgbm_quantile`, ML-09), huấn luyện trên chính tệp tải lên mỗi lượt. Cửa hàng dưới 300 dòng huấn luyện hoặc mặt hàng dưới 14 ngày có nhãn dùng `fallback_baseline` với cảnh báo `short_history`. `primary=None` chỉ dùng dự phòng. Bước tiến độ: `recovery`, `backtest`, `forecast`, `validate`.

`.venv/bin/python scripts/measure_pipeline.py` đo thời gian và bộ nhớ đỉnh của một lượt trên mẫu 50 chuỗi và trên bảng khoảng 73.000 dòng nhân bản từ mẫu.

### Rà soát trước BE-11

Đã sửa đặc trưng số giờ hết hàng khi thiếu cờ trong giờ bán; giờ thiếu giữ NaN,
không thành giờ còn hàng. Lưu model chỉ được thực hiện sau fit hoàn tất; fallback
xóa model cũ. Metadata model bổ sung `selling_hours`, load từ chối giờ bán khác
hoặc thiếu. Artifact cũ thiếu trường này cần huấn luyện/lưu lại. Backend hiện dùng
kết quả trong DB, chưa phục vụ bằng cách nạp artifact.

Calibration/so sánh tương đối trả NaN rõ ràng khi không đủ dữ liệu hoặc mẫu số
bằng 0. Không tự thay số liệu thực nghiệm đã công bố. Bằng chứng và giới hạn ở
[báo cáo rà soát](../docs/03-Ky-thuat/Ra-soat-Backend-ML-truoc-BE11.md).

Sau khi sửa ML, cài lại gói local trong cả hai venv trước khi test; cài kiểu wheel
không tự nhận thay đổi trong `src/`:

```bash
# Từ thư mục gốc repo; cài cả dependency/dev theo phiên bản đã khóa của Backend.
FRESYN-ml/.venv/bin/python -m pip install -c FRESYN-backend/constraints.txt './FRESYN-ml[dev]'
# Venv Backend đã cài đầy đủ: thay wheel ML bằng mã hiện tại.
FRESYN-backend/.venv/bin/python -m pip install -c FRESYN-backend/constraints.txt --no-deps --force-reinstall ./FRESYN-ml
```

Lệnh `explore_freshretailnet.py` ở trên tải snapshot nguồn về `data/raw/` và tạo tập con cùng `audit.json` ở `data/processed/`; các tệp lớn bị Git bỏ qua. Snapshot được ghim revision và SHA-256 trong script. Cần mạng để tải lần đầu. Python 3.14 đã được dùng để kiểm tra trên máy phát triển ngày 11/11/2026. Xem [báo cáo chất lượng](../docs/02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md) và [CSV spec](../docs/02-Du-lieu/Dac-ta-CSV-dau-vao.md).

`tests/fixtures/freshretailnet_train_sample.csv` gồm 180 hàng của hai chuỗi train, một cửa hàng. Dữ liệu gốc: **Dingdong-Inc, FreshRetailNet-50K**, [Hugging Face dataset](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). CSV này là bản chuyển cột và chọn tập con của dữ liệu gốc; giá trị bán đã chuẩn hóa, không mang đơn vị kg hay doanh thu. Không dùng eval để tạo fixture train.

## Rà soát sau BE-11

Bổ sung kiểm tra khóa product-day và giá trị hữu hạn ở đầu ra phục hồi,
từ chối phân vị có null/mã ngoài đầu vào trước groupby. Bộ hồi quy tích hợp
đạt 480 tests (278 Backend + 202 ML), không skip, `-W error`. Không đổi
thuật toán/siêu tham số hoặc báo cáo thực nghiệm. Xem
[báo cáo tổng thể](../docs/03-Ky-thuat/Ra-soat-tong-the-sau-BE11.md).
