# Rà soát Backend–ML trước BE-11

Ngày 12/11/2026, nhánh `test/be10-backend-security`, nền `b73ec68`.
Rà soát trên working tree có phần BE-10 chưa commit; bổ sung kiểm chứng Docker
và hướng dẫn vận hành local, chưa nghiệm thu/đóng BE-11.
Kết quả là bằng chứng local, còn chờ PR/CI/review và ứng dụng Frontend.

## Phạm vi đã đối chiếu

- Reader/validator/import CSV, giới hạn, đơn vị và khả năng lưu PostgreSQL.
- API, giao dịch công bố, khóa cửa hàng, retry/restart và kết quả đang phục vụ.
- ML: chuyển bảng, phục hồi, đặc trưng, LightGBM, lưu/nạp model, backtest,
  so sánh phương pháp và recommendation.
- Dockerfile, dependency/CI và tài liệu liên quan. Không đọc secret trong `.env`,
  không dùng DB cửa hàng, không thay số liệu thực nghiệm lịch sử.

## Sáu vấn đề đã sửa

Các ca tái hiện dùng dữ liệu tổng hợp; không phải bằng chứng rằng dữ liệu mẫu
hoặc dữ liệu cửa hàng đã bị ảnh hưởng. Các phát hiện có mức P2.

| Vấn đề | Bằng chứng trước sửa | Cách sửa và tác động |
|---|---|---|
| 1. Lượng quan sát mất độ chính xác khi qua float | Ngày còn hàng bán `10000000000.000001` nhưng DB lưu phục hồi `10000000000.000002`. Với `100000000000.000001` hoặc `99999999999999.999999`, import hợp lệ nhưng run `failed`. | Khi ML trả lượng bằng quan sát theo float, lưu lại Decimal nguồn. Ước lượng khác vẫn kiểm tra phạm vi và chặn dưới theo contract; phân vị tràn vẫn bị từ chối. |
| 2. Số giờ hết hàng bị tính thiếu | Ngày có 3 giờ hết hàng, thiếu/null cờ giờ 21, đặc trưng hôm sau vẫn ghi `3` như đã biết đủ. | Chỉ đếm khi đủ mọi cờ trong khung bán; thiếu giữ NaN. Ngày có True vẫn tính vào tỷ lệ ngày hết hàng, không suy trạng thái cả ngày thành unknown. Cờ thiếu ngoài giờ bán không ảnh hưởng. |
| 3. Lưu model khi chưa có lần fit hoàn tất | Instance mới gây `AttributeError` sau khi tạo thư mục; instance đã fit rồi fallback vẫn lưu model cũ với tên phiên bản dữ liệu mới. | Save từ chối trước khi tạo thư mục nếu chưa fit hoàn tất. Fallback xóa model/ngày train cũ; refit xóa ngày train trước khi chạy để không lưu bộ dang dở khi bị ngắt. |
| 4. Nạp model với khung bán khác | Model học khung 06–21 vẫn nạp bằng 07–20; metadata cũ không đủ thông tin để đối chiếu. | Lưu `selling_hours`; load kiểm tra đúng khung, thiếu/khác báo `ModelMismatch`. Cần tạo lại artifact cũ thiếu trường, không điền giờ suy đoán. |
| 5. Calibration trên mẫu không có ngày còn hàng | NumPy phát `RuntimeWarning: Mean of empty slice`; bộ test `-W error` thất bại. | Trả NaN cho từng mức rõ ràng, không báo 0 như một tỷ lệ đo được. |
| 6. So sánh tương đối chia cho 0 | Mẫu rỗng, tổng baseline bằng 0 hoặc lần bootstrap toàn cụm baseline 0 đều phát cảnh báo/cho kết quả không hữu hạn. | Mẫu rỗng/tổng baseline 0: cả ba kết quả NaN. Nếu chỉ có mẫu số bootstrap 0: giữ point hợp lệ, khoảng tin cậy NaN; không loại các lượt đó để làm đẹp kết quả. |

Mã sửa nằm ở `app/services/pipeline_output.py` và các mô-đun ML
`features/build.py`, `forecast/quantile_model.py`, `evaluation/compare.py`.

## Bằng chứng kiểm chứng

- Lần tái hiện đầu: **14 failed, 52 passed** trong bộ kiểm tra mục tiêu.
- Bổ sung **16 ca**: 3 Backend và 13 ML, gồm các ca lỗi và ca đối chứng.
- Sau sửa: **474 passed = 278 Backend + 196 ML**, không skip,
  **22,12 giây**, với `-W error`, `CI=true`, `OMP_NUM_THREADS=2`.
- Môi trường: macOS ARM64, Python 3.14.7, PostgreSQL test 17.11 qua Docker.
  Fixture chỉ chấp nhận database và role `fresyn_test`, dọn dữ liệu test riêng.
- Bộ đầy đủ có ML thật, kiểm tra cắt tương lai/tính tái lập, số lượng/phân vị,
  rollback/công bố/restart và Uvicorn qua HTTP. Không thay thế nghiệm thu UI.

Sau khi cập nhật ML, đã build/cài lại gói local trong cả hai venv. Nếu đang dùng
wheel thay vì editable install, sửa `src/` rồi chạy pytest ngay có thể vẫn chạy
gói cũ; xem [README ML](../../FRESYN-ml/README.md#rà-soát-trước-be-11).

Kiểm tra venv ML độc lập phát hiện thiếu LightGBM và PyYAML. Đã cài đủ theo
constraints Backend (kèm SciPy phụ thuộc), không đổi dependency trong repo;
**196 test ML độc lập đạt trong 12,30 giây** với `-W error`. `pip check` ở cả
hai venv và `alembic check` trên DB test đều đạt. Quét working tree mới bằng
Gitleaks 8.30.1 không phát hiện secret; không quét các tệp `.env` bị ignore.

Chạy từ `FRESYN-backend`, sau khi PostgreSQL test đã khởi động:

```bash
OMP_NUM_THREADS=2 CI=true \
FRESYN_TEST_DATABASE_URL='postgresql+psycopg://fresyn_test:fresyn_test_local@127.0.0.1:55433/fresyn_test' \
  .venv/bin/python -m pytest tests ../FRESYN-ml/tests -q -ra -W error
```

Không thay dependency runtime. Bằng chứng quét secret/dependency và số đo
hiệu năng nằm ở [bàn giao BE-10](../../FRESYN-backend/BE-10-handoff.md).

## Hoàn tất phần local theo xác nhận người phụ trách

Ngày 12/11/2026 người phụ trách xác nhận QĐ-04 cho MVP: huấn luyện trên dữ liệu
cửa hàng sau mỗi upload. Đồng thời chọn giữ cách chạy một worker, giới hạn
Docker **2 CPU/2 GiB không swap**, chưa thêm cơ chế ngắt cứng riêng từng run.
Đã cập nhật sổ quyết định; đây không thay cho review PR của nhóm.

- Đo ML riêng sau sửa bằng script có sẵn: 72.750 dòng/750 SKU mẫu nhân bản,
  macOS **14,43 giây/RSS 825,9 MiB**; Docker giới hạn trên **16,07 giây/RSS
  Python 592,3 MiB**. Không gồm HTTP/import/DB, không phải SLA/chất lượng mô hình.
- Build image Backend mới, kiểm tra cgroup thực tế, HTTP/ML/PostgreSQL và
  CORS/retry/restart trên DB test riêng: đạt. Chạy đúng Compose command,
  `stop`/`up --wait`: đạt, exit 0; giữ bản công bố và xử lý run còn dở đúng.
- Luồng HTTP đầy đủ với 73.000 dòng tổng hợp và 24 cờ giờ cũng đạt, đỉnh cgroup
  **1,92 GiB**, sát giới hạn 2 GiB. Chưa thử gây OOM hoặc tải nhiều client.
- Thêm [overlay Backend](../../FRESYN-infra/docker-compose.backend.yml) và
  [hướng dẫn vận hành](../../FRESYN-infra/README.md). Không thay schema/migration,
  không chạy các lệnh khởi tạo/migration trên DB phát triển trong lần này.

## Ảnh hưởng tới nhóm và tài liệu

- **ERD/migration:** không đổi bảng, khóa, kiểu cột hay dữ liệu đã lưu.
- **Frontend:** không đổi endpoint, cấu trúc request/response hoặc mã lỗi.
- **CSV:** không đổi cột, giới hạn, quy tắc làm tròn; sửa việc áp dụng ngữ nghĩa
  dữ liệu thiếu và bảo toàn lượng nguồn ở biên ML.
- **ML:** metadata artifact cần `selling_hours`; model cũ thiếu trường phải được
  huấn luyện/lưu lại từ cấu hình xác minh. Luồng Backend hiện huấn luyện mỗi run
  và lưu kết quả DB, không nạp artifact để phục vụ.
- Đã cập nhật Data Contract, mô-đun B, Pipeline học máy và Kế hoạch đánh giá;
  sửa các câu còn ghi mã A/B/C hoặc cấu hình là rỗng/chưa triển khai.
- Không chọn lại siêu tham số, không chạy lại thực nghiệm hoặc ghi đè báo cáo
  ML cũ. Khi ML tái chạy nghiên cứu, cần ghi revision và cấu hình của lần mới.

## Điều kiện còn lại trước bàn giao

- [ ] Commit/push và PR có Backend/ML tests, job security xanh và review nhóm.
  Đối chiếu nền PR #10 trước khi gộp phần BE-10.
- [x] Người phụ trách xác nhận QĐ-04 và phạm vi giới hạn Docker cho MVP;
  đã ghi ngày và phạm vi xác nhận trong sổ quyết định.
- [x] Build image và kiểm chứng vận hành Backend Docker local, có hướng dẫn.
- [ ] Frontend nối API thật, nghiệm thu upload/polling/kết quả/chi phí/lỗi,
  rồi mới đóng BE-09 và phần UI E2E của BE-10.
- [ ] Thực hiện BE-11 theo lộ trình: hướng dẫn vận hành, bàn giao và demo trên
  phiên bản đã được nhóm duyệt; chưa đánh dấu BE-11 hoàn thành ở đây.

Giữ phạm vi MVP cục bộ/dữ liệu mẫu: giờ bán 06–21 đã xác minh cho mẫu; POS thật
và scenarios hoãn. Các giới hạn đã ghi ở BE-10 vẫn còn: một API worker cho mỗi
STORE_ID, chưa có hard timeout/cancel riêng ML. Docker đã giới hạn container,
nhưng nhiều request cùng validate vẫn có thể làm đầy RAM; venv không có giới
hạn này. Số đo local không phải SLA production.
