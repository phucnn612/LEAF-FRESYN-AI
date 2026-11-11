# Lộ trình phát triển Backend FRESYN

> Cập nhật: 11/11/2026. Đây là tài liệu kế hoạch và theo dõi, không phải phê duyệt của nhóm. Phase 03 được người phụ trách Backend/ML yêu cầu thực hiện trên nhánh làm việc; Phase 04 vẫn cần nhóm duyệt. Nguồn là Backend Development Master Plan do người dùng cung cấp, [tài liệu kỹ thuật](../03-Ky-thuat/README.md) và kiểm tra repo local.

## Quy ước trạng thái

- **Chưa bắt đầu:** chưa bắt đầu. **Đang làm:** đang thực hiện.
- **Bị chặn:** không thể tiếp tục một phần việc vì thiếu điều kiện cụ thể. **Chờ rà soát:** đã có đầu ra nhưng còn thiếu xác minh hoặc phê duyệt.
- **Xong:** mọi tiêu chí đã có bằng chứng và đã được nhóm phê duyệt nếu yêu cầu. Trạng thái bên dưới không thay thế quyết định của nhóm.

## Tổng quan phase

| Phase | Công việc chính | Phụ thuộc | Tiêu chí chấp nhận | Trạng thái |
|---|---|---|---|---|
| 01 Foundation | FastAPI, môi trường, PostgreSQL, SQLAlchemy/Alembic, health, test, Docker. | Môi trường phát triển và Docker. | Backend, Swagger, DB, health, tests hoạt động. | Chờ rà soát — có bằng chứng ban đầu; xem mục 2. |
| 02 Requirements & ERD | Phân tích MVP, ERD, khóa, ràng buộc, câu hỏi nghiệp vụ. | Tài liệu hiện có. | Có ERD để nhóm thảo luận; đánh dấu điều chưa chốt. | Chờ rà soát — ERD là bản đề xuất chưa duyệt. |
| 03 Data exploration | Khảo sát FreshRetailNet-50K, tập con tái lập, kiểm tra chất lượng, mapping, hợp đồng dữ liệu. | Quyền truy cập nguồn, môi trường và giới hạn dữ liệu; xem mục 4. | Data dictionary, CSV spec, báo cáo chất lượng, mẫu kiểm thử, đề xuất contract và thay đổi ERD có bằng chứng. | Chờ rà soát — đã có mẫu, audit, CSV 0.1 và validator; cần nhóm duyệt contract. |
| 04 Finalize schema | Đối chiếu ERD với dữ liệu; thống nhất CSV, sản phẩm, dữ liệu thiếu, vòng đời, phân vị, đơn vị và contract. | Phase 03 và quyết định của nhóm/backend/ML. | Schema được nhóm phê duyệt; không còn vấn đề mở ảnh hưởng migration; backend–ML đồng thuận contract. | Chưa bắt đầu. |
| 05 Database implementation | SQLAlchemy models, khóa, constraints, index, Alembic, schemas cần thiết, tests. | **Phase 04 được nhóm phê duyệt.** | Migration upgrade/downgrade, schema khớp ERD, kiểm thử ràng buộc trên PostgreSQL. | Chưa bắt đầu. |
| 06 CSV import | Parser, validation, mapping, transaction, lỗi, fixtures và tests. | Phase 04–05 và CSV contract đã duyệt. | Import đúng, từ chối dữ liệu sai, rollback, không ghi dở dang hoặc trùng trái quy tắc. | Chưa bắt đầu. |
| 07 Core services & API | Triển khai router, service, schemas và endpoint theo contract; mock ML nếu cần và ghi rõ. | Schema Phase 05, import Phase 06, contract API; phần ML phụ thuộc interface tương ứng. | Request/response, status, OpenAPI, lỗi thống nhất; unit và integration tests. | Chưa bắt đầu. |
| 08 ML integration | Tích hợp A/B/C, chạy nền, lưu kết quả, tiến độ, retry và cảnh báo. | Contract và interface ML được duyệt; Phase 05–07. | Chạy pipeline với CSV hợp lệ, lưu đúng, theo dõi và phục hồi lỗi an toàn, đổi chi phí không huấn luyện lại, kiểm tra leakage. | Chưa bắt đầu. |
| 09 Frontend integration | CORS và luồng upload, dashboard, kết quả, chi phí, kịch bản. | Frontend và API/ML tương ứng. | Luồng frontend–backend hoạt động; kết quả và trạng thái chính xác, không hardcode trong demo chính. | Chưa bắt đầu. |
| 10 Testing & security | Unit, integration, end-to-end, upload, đồng thời, hiệu năng, logs và secrets. | Các luồng cần kiểm thử. | Có bằng chứng cho các kiểm tra tương ứng; nhóm xác định ngưỡng hiệu năng. | Chưa bắt đầu. |
| 11 Deployment & delivery | Docker, CI/CD, môi trường, migration, tài liệu và demo. | Phase liên quan sẵn sàng; nhóm chọn nền tảng. | Triển khai và tái lập được, demo CSV → gợi ý, có tài liệu; không tuyên bố vượt bằng chứng. | Chưa bắt đầu. |

## 2. Bằng chứng kiểm tra hiện trạng

| Tiêu chí Phase 01 | Bằng chứng | Trạng thái |
|---|---|---|
| FastAPI, health và OpenAPI | `app/main.py` khai báo `GET /health`; kiểm tra bằng FastAPI TestClient ngày 11/11/2026: `/health`, `/docs`, `/openapi.json` đều 200. | Đã kiểm tra trong tiến trình test; chưa thay cho xác nhận server thực tế trong lần rà soát này. |
| Môi trường, dependency | `pyproject.toml`, `constraints.txt`, `.venv`; `python -m pip check` báo không có dependency xung đột. | Đã kiểm tra môi trường local hiện tại. |
| PostgreSQL | SQLAlchemy thực thi `SELECT 1` thành công trong lần rà soát ngày 11/11/2026. Trước đó kết nối PostgreSQL 17.11 và `alembic upgrade head` thành công. | Đã xác nhận kết nối hiện tại; chưa chạy lại migration trong lần rà soát này. |
| SQLAlchemy và Alembic | Có `app/database.py`, `alembic.ini`, `alembic/env.py`; chưa có migration nghiệp vụ. | Có cấu hình ban đầu; schema chưa được triển khai. |
| pytest | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider`: **1 passed**, 1 cảnh báo Starlette/TestClient liên quan httpx. | Đạt test hiện có; phạm vi test chỉ gồm health. |
| Docker backend | Dockerfile và Compose DB hiện có; image backend đã build thành công trong lần cấu hình trước. | Build đã kiểm tra trước đó; chưa xác minh lại toàn bộ chuỗi khởi động trong lần rà soát này. |
| Tái lập môi trường | Backend README yêu cầu `cp .env.example .env`. `FRESYN-backend/.env.example` hiện có trên `main`; giữ ví dụ này đồng bộ với cấu hình khi thay đổi. | Đã có tệp mẫu trên `main`; kiểm tra lại khi thay đổi cấu hình. |

`GET /health` hiện chỉ xác nhận ứng dụng phản hồi, **không kiểm tra DB**; tài liệu kỹ thuật đề xuất `/api/v1/health` có kiểm tra DB. Đây là khác biệt đã nhận diện, chưa thay đổi API hay tự quyết định contract. Swagger 200 bằng TestClient không chứng minh triển khai mạng đã sẵn sàng. Các nhận xét cũ trong docs rằng toàn bộ backend rỗng không còn phản ánh trạng thái repo hiện tại.

**Phase 02:** [ERD PostgreSQL](../03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md) đề xuất 11 bảng, khóa, ràng buộc và vấn đề cần duyệt; hiện chưa thấy bằng chứng nhóm phê duyệt. Bản ERD đã được đưa vào nhánh làm việc này để nhóm review, chưa được phê duyệt. [Đặc tả CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md), [Từ điển dữ liệu](../02-Du-lieu/Tu-dien-du-lieu.md) và [Kiểm tra chất lượng](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md) đã có bản khảo sát/đề xuất trên nhánh làm việc. Chưa có phê duyệt schema để migration.

## 3. Blocker, phụ thuộc và quyết định

| Mục | Tình trạng / tác động | Bước xử lý đề xuất |
|---|---|---|
| `.env.example` backend | Đã có trên `main`. | Giữ tệp mẫu đồng bộ với cấu hình khi thay đổi. |
| Quyền truy cập và phiên bản FreshRetailNet-50K | Đã tải train/eval từ snapshot cố định, xác minh SHA-256 và giấy phép CC BY 4.0; dữ liệu lớn nằm ngoài Git. | Giữ revision/hash và kiểm tra lại nếu nguồn thay đổi. |
| Tín hiệu hết hàng và cột CSV | Trong 4.850 dòng mẫu, cờ 1 khớp số giờ hết hàng `[6,22)`; CSV POS thật chưa có. | Không áp dụng quy ước của nguồn nghiên cứu cho POS khi chưa kiểm chứng. |
| Data Contract | Kiểu/cột đầu vào đầu ra backend–ML, đơn vị và dữ liệu thiếu chưa được hai bên duyệt. | Soạn đề xuất dựa trên kết quả Phase 03, nhóm backend và ML duyệt ở Phase 04. |
| ERD, active dataset/run và nhận diện sản phẩm | Các lựa chọn trong ERD vẫn là đề xuất, không có bằng chứng phê duyệt. | Thảo luận sau kết quả khảo sát; gate trước Phase 05. |
| Dữ liệu mẫu | Fixture 180 hàng từ nguồn CC BY 4.0, có ghi công; chỉ đại diện hai chuỗi của một cửa hàng. | Không dùng fixture để tuyên bố hiệu quả trên POS Việt Nam. |
| Công cụ và phạm vi liên nhóm | Người phụ trách Backend và ML đã yêu cầu thực hiện trình tự; script, fixture và validator đặt trong `FRESYN-ml`. | Nhóm duyệt hợp đồng trước khi Backend tích hợp upload. |

## 4. Kế hoạch Phase 03 — Data Exploration & Data Engineering Foundation

**Mục tiêu:** tạo bằng chứng để backend và ML thống nhất dữ liệu; không huấn luyện mô hình hay triển khai schema. Đã thực hiện phần khảo sát và đề xuất theo yêu cầu ngày 11/11/2026; kết quả chờ nhóm duyệt.

### 4.1 Trình tự thực hiện dự kiến

| Bước | Việc làm | Đầu ra / cách xác minh |
|---|---|---|
| 1. Chuẩn bị | Xem metadata, cấu trúc, giấy phép và revision chính thức của dataset; thống nhất nơi đặt script, thư mục dữ liệu không đưa lên Git, môi trường, dependency và giới hạn tải. | Ghi nguồn/revision, điều kiện sử dụng, lệnh và giới hạn tài nguyên; không ghi dữ liệu hoặc secret nhạy cảm. |
| 2. Lấy tập đại diện | Thiết kế script lấy tập con có seed hoặc quy tắc chọn cố định, giữ nguyên train/test và danh tính chuỗi; ghi revision, tham số, số dòng và hash đầu ra. Trước khi tải xác định quy mô theo khả năng hệ thống. | Chạy lại cùng revision và tham số cho cùng danh sách mẫu/hash nếu nguồn và môi trường cho phép; mô tả các giới hạn đại diện và không chọn dựa vào nhãn tương lai. |
| 3. Khảo sát schema | Ghi kiểu, ý nghĩa nguồn, khoảng giá trị, khóa và đơn vị biết được; phân biệt quantity gốc đã chuẩn hóa với đơn vị kinh doanh thật. | Data dictionary dẫn tới nguồn hoặc phép kiểm đã thực hiện; các mục chưa biết được đánh dấu chưa xác minh. |
| 4. Chất lượng và thời gian | Đếm missing, trùng khóa ứng viên, giá trị bất thường/outlier và tính liên tục theo chuỗi/ngày/giờ. Không mặc định outlier là sai. | Báo cáo mẫu số, phương pháp, số lượng, ví dụ không nhạy cảm và các trường hợp cần xem lại. Kiểm tra khả năng thiếu ngày/giờ, không tự khẳng định mọi chuỗi đủ. |
| 5. Xác minh hết hàng | Đối chiếu tổng theo giờ với `stock_hour6_22_cnt` cho cả hai giả thuyết, thử rõ khoảng biên 6–22 và trường hợp thiếu/khác quy ước. Kiểm tra tổng giờ với lượng ngày khi định nghĩa cho phép. | Báo cáo số dòng khớp/không khớp, ngoại lệ và mức tin cậy; chỉ kết luận khi bằng chứng đủ, không tự gán 0/1 nếu còn mơ hồ. |
| 6. Mapping và validation | Phân biệt nguồn nghiên cứu với CSV cửa hàng; đề xuất mapping theo từng trường, giá trị bắt buộc/tùy chọn, missing, trùng, ngày/giờ, số âm và cột chưa hỗ trợ. | Đặc tả CSV đề xuất, có ví dụ hợp lệ/không hợp lệ; ghi rõ phần chưa thể xác nhận từ POS thực tế. |
| 7. Contract và tác động ERD | Đề xuất DataFrame/kiểu, cột, đơn vị, khóa, nullability, cảnh báo và quy tắc thời gian trao đổi A/B/C; so sánh ERD. | Data Contract đề xuất + danh sách tác động ERD, có chủ sở hữu quyết định; không sửa schema như đã chốt. |
| 8. Mẫu và bàn giao | Tạo fixture nhỏ phù hợp chính sách bản quyền và Git; kiểm tra script và tài liệu, sau đó báo cáo nhóm. | Mẫu dùng được để kiểm thử, cách tái tạo, bằng chứng kiểm tra và danh sách câu hỏi cần duyệt. |

### 4.2 Tệp thực hiện

Các tệp đã tạo trên nhánh làm việc:

- Cập nhật `docs/02-Du-lieu/Tu-dien-du-lieu.md`, `Dac-ta-CSV-dau-vao.md`, `Kiem-tra-chat-luong-du-lieu.md`.
- [Data Contract Backend–ML](../03-Ky-thuat/Data-Contract-Backend-ML.md) liệt kê tác động lên ERD.
- Script `FRESYN-ml/scripts/explore_freshretailnet.py`, mapper/validator trong `fresyn_ml.data`, fixture trong `FRESYN-ml/tests/fixtures/`. Dataset lớn không vào Git.
- Cập nhật roadmap này với lệnh kiểm tra, kết quả và trạng thái khi có bằng chứng.

### 4.3 Acceptance criteria Phase 03

- [x] Data dictionary phân biệt thông tin đã xác minh và chưa biết, có nguồn hoặc bằng chứng kiểm tra.
- [x] CSV spec đề xuất và validation bao phủ kiểu, thiếu, trùng, thời gian và đơn vị; khác biệt dữ liệu nghiên cứu so với POS thật được ghi rõ.
- [x] Báo cáo chất lượng nêu mẫu số, phương pháp, missing, trùng, outliers, liên tục thời gian và kết quả kiểm tra tín hiệu hết hàng.
- [x] Có dataset mẫu/fixture được phép dùng và hướng dẫn tạo lại; dữ liệu không xác định nguồn gốc hoặc đơn vị không bị trình bày như dữ liệu thật.
- [x] Có Data Contract Backend–ML đề xuất và danh sách thay đổi ERD cần nhóm quyết định.
- [x] Không triển khai model DB, migration, CRUD API hay huấn luyện ML trong Phase 03.

## 5. Kiểm thử, quyết định và bước tiếp theo

- **Kiểm thử đã thực hiện:** backend health 1 test trong lần rà soát trước; ML validator 6 test qua, audit 4.850 dòng mẫu đã chạy. Không huấn luyện mô hình.
- **Quyết định:** chưa có quyết định nghiệp vụ hoặc phê duyệt schema mới. PostgreSQL và cách tổ chức ML theo thư viện là hướng làm việc trong kế hoạch, không xem các QĐ trong docs đã được nhóm duyệt.
- **Bước tiếp theo:** nhóm duyệt [CSV 0.1](../02-Du-lieu/Dac-ta-CSV-dau-vao.md), [Data Contract](../03-Ky-thuat/Data-Contract-Backend-ML.md) và [ERD](../03-Ky-thuat/Thiet-ke-ERD-PostgreSQL.md). Chỉ sau phê duyệt mới lập migration/API.
