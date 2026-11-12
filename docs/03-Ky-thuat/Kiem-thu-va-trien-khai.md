# Kiểm thử và triển khai

> **Trạng thái:** phần lớn là thiết kế. **Đã có:** một bài kiểm thử backend (`FRESYN-backend/tests/test_health.py`), `FRESYN-backend/Dockerfile`, dịch vụ PostgreSQL trong `FRESYN-infra/docker-compose.yml`, và quy trình CI `.github/workflows/backend-tests.yml`. **Chưa có:** kiểm thử cho học máy và frontend, `Dockerfile` của frontend (rỗng). **Lệnh duy nhất đã chạy thử thành công** tính đến ngày 11/11/2026 là pytest của backend: 1 bài qua ở máy cá nhân (Python 3.14 trên Windows) và trong CI trên GitHub (Ubuntu). Docker, kết nối PostgreSQL và migration **chưa được chạy thử** trong lần rà soát đó. Lệnh chạy backend nằm ở [README của backend](../../FRESYN-backend/README.md).

## 1. Kiểm thử phần mềm khác đánh giá mô hình

Hai việc này trả lời hai câu hỏi khác nhau và không thay thế cho nhau:

| | Kiểm thử phần mềm | Đánh giá mô hình |
|---|---|---|
| Câu hỏi | Mã có làm đúng điều nó được viết để làm không? | Phương pháp có cho kết quả tốt không? |
| Ví dụ | "`c_t = 3 × c_d` có ra α = 0,75 không?" | "Phục hồi nhu cầu có giảm WAPE so với phương pháp cơ sở không?" |
| Kết quả | Đạt hoặc không đạt | Một con số, cần diễn giải |
| Chạy khi nào | Mỗi lần đổi mã, tự động | Theo đợt thử nghiệm |
| Thời gian chạy | Giây đến phút | Phút đến giờ |
| Dữ liệu | Dữ liệu nhỏ tự tạo, biết trước đáp án | FreshRetailNet-50K |
| Tài liệu | Tài liệu này | [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md) |

Một mô hình có thể qua mọi bài kiểm thử phần mềm mà vẫn dự báo kém. Ngược lại, một con số đánh giá đẹp có thể đến từ lỗi rò rỉ dữ liệu tương lai, là thứ mà kiểm thử phần mềm bắt được.

## 2. Kiểm thử phần mềm theo từng phần

**[Đề xuất]** Mức tối thiểu cho MVP. Danh sách chi tiết nằm ở cuối tài liệu của từng mô-đun.

| Phần | Công cụ | Nơi đặt | Kiểm thử gì trước |
|---|---|---|---|
| **Mô-đun C** | pytest | `FRESYN-ml/tests/` | Công thức α, nội suy, từ chối chi phí không hợp lệ. Xem [Mô-đun C, mục 4](Mo-dun-C-Quyet-dinh-nhap-hang.md#4-điều-kiện-phải-kiểm-tra). Viết đầu tiên vì đơn giản nhất và sai ở đây thì mọi gợi ý đều sai. |
| **Mô-đun A** | pytest | `FRESYN-ml/tests/` | Hai ví dụ tính tay ra 40, ràng buộc phục hồi ≥ quan sát. Xem [Mô-đun A, mục 6](Mo-dun-A-Phuc-hoi-nhu-cau.md#6-độ-bất-định-và-cách-kiểm-chứng). |
| **Quy tắc thời gian** | pytest | `FRESYN-ml/tests/` | Bài "cắt tương lai" cho phục hồi và đặc trưng. Xem [Pipeline học máy, mục 4](Pipeline-hoc-may.md#4-quy-tắc-thời-gian). |
| **Mô-đun B** | pytest | `FRESYN-ml/tests/` | Trên dữ liệu nhỏ tự tạo: đủ mức phân vị, không âm, tăng dần, lưu rồi nạp cho cùng kết quả. Không kiểm tra độ chính xác. |
| **Pipeline đầu cuối** | pytest | `FRESYN-ml/tests/` | Một bộ dữ liệu nhỏ (vài mặt hàng, vài chục ngày) chạy qua A → B → C không lỗi. |
| **Kiểm tra CSV** | pytest | Quy tắc dữ liệu: `FRESYN-ml/tests/`. An toàn tệp và chuyển lỗi thành phản hồi: `FRESYN-backend/tests/` | Mỗi loại lỗi một bảng hoặc tệp mẫu. Tệp đúng được nhận. Cách chia theo [QĐ-11](Quyet-dinh-ky-thuat.md). |
| **API** | pytest với công cụ thử của FastAPI | `FRESYN-backend/tests/` | Mỗi endpoint: một trường hợp đúng, mỗi mã lỗi một trường hợp. Xem [Backend và API, mục 5](Backend-va-API.md#5-định-dạng-lỗi). |
| **Frontend** | Vitest | `FRESYN-frontend/` | Hàm định dạng số và đơn vị, kiểm tra biểu mẫu chi phí. Không kiểm thử toàn bộ giao diện ở MVP. |

Hai nguyên tắc:

- **Dữ liệu kiểm thử nhỏ và nằm trong kho.** Không bài kiểm thử nào cần tải FreshRetailNet-50K. Tạo vài chuỗi giả có đáp án tính tay được.
- **Kiểm thử logic nghiệp vụ ở `fresyn_ml`, không ở backend.** Backend chỉ kiểm thử việc của nó: nhận tệp, điều phối, trả đúng khuôn.

## 3. Các thành phần khi chạy

Một bản chạy đầy đủ của hệ thống gồm:

```mermaid
flowchart LR
    B["Trình duyệt"] --> FE["Frontend<br/>tệp tĩnh"]
    B --> API["Backend<br/>FastAPI + fresyn_ml"]
    API --> DB[("Cơ sở dữ liệu")]
    API --> FS[("Kho tệp")]
```

| Thành phần | Là gì khi chạy | Cần gì |
|---|---|---|
| Frontend | Các tệp HTML, CSS, JavaScript đã đóng gói, phục vụ bởi một máy chủ tệp tĩnh. | Địa chỉ của backend, đặt lúc đóng gói. |
| Backend | Một tiến trình Python chạy FastAPI, có cài `fresyn_ml`. | Kết nối cơ sở dữ liệu, thư mục kho tệp, tệp cấu hình mô hình. |
| Cơ sở dữ liệu | Một máy chủ cơ sở dữ liệu. | Nơi lưu bền. |
| Kho tệp | Một thư mục (ở máy cá nhân) hoặc dịch vụ lưu tệp. | Nơi lưu bền, nếu muốn giữ CSV gốc và mô hình. |

Phần nghiên cứu ngoại tuyến (notebook, script) **không** thuộc bản chạy này. Nó chạy ở máy của người làm ML và không cần backend hay cơ sở dữ liệu.

### Hai cách chạy

| Cách | Dùng khi | Trạng thái |
|---|---|---|
| **Docker Compose ở máy cá nhân** | Phát triển và trình diễn MVP một cửa hàng với dữ liệu mẫu | Compose đã có PostgreSQL. Cần ghép backend và frontend rồi chạy kiểm thử đầu cuối. |
| **Nền tảng thuê ngoài** (Vercel cho frontend, Render hoặc Railway cho backend và cơ sở dữ liệu) | Cần đường dẫn công khai | [Chưa quyết định]. Đánh giá ở [Bộ công nghệ, mục 3.7](Bo-cong-nghe.md#37-phương-án-triển-khai-có-hợp-không). |

Những điểm cần giải quyết trước khi chọn nền tảng thuê ngoài:

1. **Đo một lượt xử lý thật:** thời gian và bộ nhớ đỉnh khi chạy A + B trên một tệp cỡ một cửa hàng. Chưa có con số này thì chưa biết gói nào đủ.
2. **Dịch vụ ngủ khi không có truy cập** (gói miễn phí của Render): lượt xử lý nền đang chạy sẽ mất, và lần mở đầu tiên chờ lâu.
3. **Đĩa không bền** (gói miễn phí của Render): CSV gốc và tệp mô hình mất khi khởi động lại. Thiết kế đã để gợi ý nhập không phụ thuộc tệp mô hình, nhưng khả năng kiểm tra lại và tái lập thì mất.
4. **Cơ sở dữ liệu miễn phí hết hạn sau 30 ngày** (Render): phải tính theo ngày thi.
5. **Kiểm soát truy cập:** xem [Bảo mật, mục 2](Bao-mat.md#2-có-cần-đăng-nhập-trong-mvp-không).

## 4. Cấu hình

**Đã triển khai ở BE-07:** `DATABASE_URL`, `STORE_ID` và
`IMPORT_TIMEOUT_SECONDS` (mặc định 120), theo `FRESYN-backend/.env.example`.
`STORE_ID` trỏ tới cửa hàng tạo bằng lệnh `app.init_store`, không tự seed lúc
startup. Những cấu hình còn lại trong bảng vẫn là đề xuất cho các phase sau.

| Cấu hình | Dùng bởi | Là secret không | Ghi chú |
|---|---|---|---|
| Chuỗi kết nối cơ sở dữ liệu | Backend | **Có** | Chứa mật khẩu. |
| `STORE_ID` | Backend | Không | ID cửa hàng đã khởi tạo; bắt buộc cho API nghiệp vụ. |
| `IMPORT_TIMEOUT_SECONDS` | Backend | Không | Ngân sách import, mặc định 120 giây; kiểm tra tại các mốc và giới hạn câu lệnh DB, không ngắt CPU tức thì. |
| Thư mục kho tệp | Backend | Không | Nơi lưu CSV gốc và mô hình. |
| Đường dẫn tệp cấu hình mô hình | Backend | Không | Trỏ tới bản `model.yaml` đã chọn từ nghiên cứu. |
| `CORS_ORIGINS` | Backend | Không | JSON array origin chính xác; mặc định localhost:5173 và 127.0.0.1:5173 qua HTTP. `[]` tắt cross-origin; không có wildcard hoặc `/` cuối. Restart khi đổi. |
| Giới hạn kích thước tệp tải lên | Backend | Không | |
| Mức ghi nhật ký | Backend | Không | |
| Địa chỉ backend | Frontend, lúc đóng gói | Không | Mọi giá trị đưa vào frontend đều công khai với người dùng, nên **không bao giờ** đặt secret ở đây. |
| Mật khẩu cơ sở dữ liệu | Dịch vụ cơ sở dữ liệu trong Docker Compose | **Có** | |

Tham số của mô hình (đặc trưng, siêu tham số, lưới phân vị) **không** phải cấu hình triển khai. Chúng nằm trong `FRESYN-ml/configs/` và được quản lý phiên bản cùng mã (xem [Pipeline học máy, mục 7](Pipeline-hoc-may.md#7-tính-tái-lập-và-từ-notebook-sang-pipeline)).

Cách quản lý secret ở [Bảo mật, mục 4](Bao-mat.md#4-secret-và-cấu-hình).

## 5. Cách nhận biết hệ thống đang hoạt động

**[Đề xuất]** Ba mức kiểm tra, từ nhanh tới đầy đủ:

| Mức | Kiểm tra | Cho biết |
|---|---|---|
| 1. Sống | Gọi endpoint health. Hiện là `GET /health`, chỉ cho biết backend đang chạy. Bản đề xuất `GET /api/v1/health` kiểm tra thêm cơ sở dữ liệu. | Backend đang chạy. |
| 2. Giao diện | Mở frontend, thấy trang nhập dữ liệu, không có lỗi gọi API. | Frontend được phục vụ và biết đúng địa chỉ backend. |
| 3. Luồng chính | Tải một tệp CSV mẫu → chờ lượt xử lý `succeeded` → mở gợi ý nhập của một mặt hàng → đổi chi phí → thấy lượng nhập đổi theo. | Toàn bộ luồng A → B → C hoạt động. |

Mức 3 dùng [CSV mẫu 180 dòng](../../FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv) có ghi công Dingdong-Inc. Nghiệm thu trên Docker Compose cục bộ bằng luồng tải CSV, xử lý, xem dự báo và đổi chi phí. Sau đó thử một lượt mới thất bại và xác nhận bản công bố trước đó vẫn đọc được.

Khi một lượt xử lý thất bại, nơi xem đầu tiên là trường `error` của lượt đó (qua API) rồi tới nhật ký của backend.

## 6. CI

Đã có `.github/workflows/backend-tests.yml`: mỗi lần đẩy mã lên `main` và mỗi yêu cầu gộp, quy trình cài backend theo `constraints.txt` rồi chạy pytest. Lần chạy đầu tiên trên GitHub qua ngày 11/11/2026. **[Đề xuất]** thêm dần theo thứ tự: pytest của `fresyn_ml` (khi gói cài được), kiểm tra kiểu và Vitest của frontend, quét secret bằng gitleaks.

Không đưa đánh giá mô hình vào CI. Nó cần bộ dữ liệu lớn và chạy lâu.

Tự động triển khai (phần "CD") chưa cần cho tới khi chọn nền tảng.

## 7. Thứ tự dựng hạ tầng

1. `.gitignore` đã có (tệp `.env`, môi trường ảo, `build/`, `node_modules/`, dữ liệu và mô hình của `FRESYN-ml`). Bổ sung mỗi khi có thư mục sinh tệp mới.
2. Điền `pyproject.toml` của `FRESYN-ml` để cài được gói và chạy được pytest.
3. CI chạy pytest của backend đã có. Thêm pytest của `fresyn_ml` sau bước 2.
4. `docker-compose.yml` đã có cơ sở dữ liệu. Khi tới tuần làm API: thêm backend, rồi frontend.
5. Điền `.env.example`.
6. Viết [Cài đặt môi trường](../05-Huong-dan/Cai-dat-moi-truong.md) và [Chạy dự án](../05-Huong-dan/Chay-du-an.md) với những lệnh **đã chạy thử thành công**.

## 8. Vấn đề còn bỏ ngỏ

- Nền tảng triển khai ([QĐ-09](Quyet-dinh-ky-thuat.md)).
- Thời gian và bộ nhớ của một lượt xử lý (chưa đo).
- Kho tệp khi triển khai lên nền tảng không giữ đĩa.
- Công cụ quản lý gói Python và Node (chưa chọn, không thuộc phạm vi tài liệu này).
- Có cần môi trường thử nghiệm riêng tách khỏi bản trình diễn không.
