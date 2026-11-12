# Kiến trúc hệ thống

> **Trạng thái.** Backend–ML đã triển khai luồng một cửa hàng với PostgreSQL. Sơ đồ có cả Frontend dự kiến. Xem [bảng tình trạng triển khai](README.md#bảng-tình-trạng-triển-khai).

## 1. Hệ thống trong một đoạn

Chủ cửa hàng tải lên một tệp CSV lịch sử bán hàng. Hệ thống kiểm tra tệp, lưu lại, rồi chạy một lượt xử lý nền gồm ba bước: phục hồi nhu cầu của những ngày đã hết hàng (A), dự báo nhu cầu ngày mai ở nhiều mức phân vị (B) và lưu các mức đó. Khi chủ cửa hàng mở màn hình gợi ý và nhập chi phí dư, chi phí thiếu, hệ thống chỉ làm một phép tính nhẹ (C) trên các mức đã lưu để ra lượng nhập. Đổi chi phí thì tính lại C, không chạy lại mô hình.

## 2. Các thành phần và ranh giới

```mermaid
flowchart LR
    U["Chủ cửa hàng<br/>(trình duyệt)"]
    FE["Frontend<br/>React<br/>FRESYN-frontend/"]
    BE["Backend API<br/>FastAPI<br/>FRESYN-backend/"]
    ML["Thư viện fresyn_ml<br/>A, B, C<br/>FRESYN-ml/"]
    DB[("Cơ sở dữ liệu<br/>dữ liệu vận hành")]
    RES["Nghiên cứu ngoại tuyến<br/>notebook, script<br/>FreshRetailNet-50K"]

    U --> FE
    FE -- "HTTP/JSON" --> BE
    BE -- "gọi hàm Python" --> ML
    BE --> DB
    RES -- "dùng chung mã" --> ML
    RES -. "cấu hình mô hình đã chọn" .-> ML
```

| Thành phần | Chịu trách nhiệm | Không làm | Vị trí | Trạng thái |
|---|---|---|---|---|
| **Frontend** | Hiển thị bốn màn hình ưu tiên, kiểm tra biểu mẫu ở mức cơ bản, gọi API, vẽ biểu đồ. | Không tính lượng nhập, không tự suy ra nhu cầu. Mọi con số nghiệp vụ lấy từ API. | `FRESYN-frontend/` | [Kế hoạch] React. Chưa có mã. |
| **Backend API** | Nhận CSV, điều phối run, công bố snapshot, trả gợi ý và lưu chi phí. | Công thức A/B/C nằm trong `fresyn_ml`. | `FRESYN-backend/app/` | [Đã triển khai] FastAPI. |
| **Thư viện `fresyn_ml`** | Logic A/B/C, tạo đặc trưng và đánh giá. | Không phụ thuộc HTTP hay cơ sở dữ liệu. | `FRESYN-ml/src/fresyn_ml/` | [Đã triển khai] Pipeline và các mô-đun. |
| **Cơ sở dữ liệu** | Lưu dữ liệu bán, run, nhu cầu phục hồi, phân vị và chi phí. | Bộ nghiên cứu gốc tải riêng. | `FRESYN-backend/app/models/` | [Đã triển khai] PostgreSQL và migration `0001`. |
| **Nghiên cứu ngoại tuyến** | Thử nghiệm và lập báo cáo trên FreshRetailNet-50K. | Chạy riêng với luồng API. | `FRESYN-ml/scripts/`, `FRESYN-ml/reports/` | [Đã triển khai] Script và báo cáo. |

Hai ranh giới quan trọng nhất:

1. **Công thức nghiệp vụ chỉ có một nơi.** Lượng nhập, nhu cầu phục hồi và phân vị đều do `fresyn_ml` tính. Backend và frontend không viết lại công thức. Nhờ vậy ứng dụng và phần nghiên cứu cho cùng một kết quả.
2. **`fresyn_ml` không phụ thuộc web.** Nó chạy được trong notebook, trong script và trong backend mà không cần sửa.

## 3. Backend gọi phần học máy thế nào

Backend gọi trực tiếp thư viện `fresyn_ml`. A và B chạy nền trong tiến trình backend. Frontend hỏi trạng thái theo ID lượt chạy. Mỗi cửa hàng có tối đa một lượt đang chờ hoặc đang chạy. [Backend và API](Backend-va-API.md#vòng-đời-một-lượt-xử-lý).

| Phương án | Ưu điểm | Nhược điểm | Kết luận cho MVP |
|---|---|---|---|
| **Thư viện trong cùng tiến trình** | Một thứ để chạy và triển khai. Không cần hàng đợi, không cần giao thức riêng. | Lượt xử lý nặng chiếm CPU của tiến trình API. Nếu tiến trình khởi động lại giữa chừng thì lượt đó mất. | **Chọn.** Một cửa hàng, một lượt xử lý mỗi lần tải tệp. |
| Tiến trình worker riêng + hàng đợi | Tách tải nặng khỏi API, chạy lại được khi lỗi. | Thêm Redis hoặc RabbitMQ, thêm một thứ để triển khai và theo dõi. | Để sau, khi có nhiều cửa hàng hoặc lượt xử lý kéo dài. |
| Dịch vụ ML riêng (HTTP) | Mở rộng độc lập. | Phải thiết kế thêm một API nội bộ, phiên bản, xác thực giữa dịch vụ. | Không cần ở quy mô này. |

Thời gian và bộ nhớ của các lượt xử lý đã được đo local trong [bàn giao BE-10](../../FRESYN-backend/BE-10-handoff.md). Cần đo trên máy và tải đích khi cân nhắc tách worker.

Khi backend khởi động lại, đánh dấu các lượt `queued` hoặc `running` còn dang dở là `failed`. Chạy lại tạo ID mới. Kết quả đã công bố vẫn phục vụ người dùng cho đến khi một lượt khác thành công.

## 4. Luồng xuyên suốt

```mermaid
sequenceDiagram
    actor U as Chủ cửa hàng
    participant FE as Frontend
    participant BE as Backend
    participant ML as fresyn_ml
    participant DB as CSDL

    U->>FE: Chọn tệp CSV
    FE->>BE: POST tệp
    BE->>BE: Kiểm tra tệp (đồng bộ)
    alt Tệp sai
        BE-->>FE: 422 + danh sách lỗi theo dòng, cột
        FE-->>U: Chỉ chỗ cần sửa
    else Tệp hợp lệ
        BE->>DB: Lưu dữ liệu bán, tạo lượt xử lý
        BE-->>FE: 202 + mã lượt xử lý
        Note over BE,ML: Chạy nền
        BE->>ML: A: phục hồi nhu cầu
        BE->>ML: Tạo đặc trưng, huấn luyện B
        BE->>ML: B: phân vị cho ngày mai + backtest
        BE->>DB: Lưu nhu cầu phục hồi, phân vị
        loop Cho tới khi xong
            FE->>BE: GET trạng thái lượt xử lý
        end
    end
    U->>FE: Mở gợi ý nhập, nhập chi phí
    FE->>BE: GET gợi ý (c_d, c_t)
    BE->>DB: Đọc phân vị đã lưu
    BE->>ML: C: chọn lượng nhập
    BE-->>FE: Lượng nhập + giải thích
    U->>FE: Đổi chi phí
    FE->>BE: GET gợi ý (c_d, c_t mới)
    BE->>ML: C: chọn lại (không chạy A, B)
    BE-->>FE: Lượng nhập mới
```

| Bước | Việc xảy ra | Nơi xử lý | Có chạy mô hình không |
|---|---|---|---|
| 1. Tải CSV | Người dùng chọn tệp, frontend gửi lên. | Frontend → Backend | Không |
| 2. Kiểm tra dữ liệu | Kiểm tra cột bắt buộc, kiểu, định dạng ngày, khóa trùng. Sai thì trả lỗi ngay, không lưu gì. | Backend, theo quy tắc ở [Kiểm tra chất lượng dữ liệu](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md) | Không |
| 3. Lưu trữ | Lưu dòng bán hàng, tên tệp và mã băm; tạo lượt xử lý. | Backend → PostgreSQL | Không |
| 4. A: phục hồi | Ước lượng nhu cầu cho những ngày có giờ hết hàng. | `fresyn_ml.recovery` | Có (chạy nền) |
| 5. B: dự báo | Tạo đặc trưng, huấn luyện, dự báo các mức phân vị cho ngày mai, chạy backtest theo cấu hình. | `fresyn_ml.features`, `forecast`, `evaluation` | Có (chạy nền) |
| 6. C: quyết định | Từ chi phí và các phân vị đã lưu, tính lượng nhập. | `fresyn_ml.decision` | **Không.** Chỉ là phép tính số học. |
| 7. Hiển thị | Lượng nhập, mức phân vị đã chọn, lời giải thích. | Frontend | Không |
| 8. Đổi chi phí | Lặp lại bước 6 và 7 với chi phí mới. | Backend + Frontend | **Không** |
| 9. Tải tệp mới hoặc chạy lại | Upload tạo dataset và run mới. Retry tạo run mới cho dataset hiện có. | Backend | Có |

### Vì sao đổi chi phí không cần chạy lại mô hình

Mô-đun B trả một dãy phân vị. Backend lưu dãy cùng ngày gốc, ngày đích và phương pháp. Khi chi phí đổi, mô-đun C tra lại dãy đã lưu để tính mức hàng nên có. ML chọn các mức cụ thể qua backtest. [Mô-đun C](Mo-dun-C-Quyet-dinh-nhap-hang.md).

Màn hình so sánh kịch bản được hoãn. Pipeline có backtest; API gợi ý đọc phân vị ngày đích đã công bố.

## 5. Việc nào chạy lúc nào

| Thời điểm | Việc chạy | Chạy ở đâu | Tần suất |
|---|---|---|---|
| **Nghiên cứu ngoại tuyến** | Thử các cách phục hồi, so sánh mô hình, chọn siêu tham số và danh sách đặc trưng trên FreshRetailNet-50K. Kết quả là một tệp cấu hình mô hình và các bảng số trong `04-Thuc-nghiem`. | Máy của thành viên phụ trách ML | Theo đợt thử nghiệm |
| **Khi tải CSV** | Kiểm tra tệp (đồng bộ). Sau đó chạy nền: A → đặc trưng → huấn luyện B trên dữ liệu của cửa hàng → dự báo phân vị ngày mai → backtest. | Backend | Mỗi lần tải tệp |
| **Khi người dùng xem hoặc đổi chi phí** | C: tra phân vị và tính lượng nhập. | Backend | Mỗi yêu cầu, phải nhanh |
| **Theo lịch** | Không có trong MVP. Dữ liệu mới chỉ vào hệ thống khi người dùng tải tệp, nên không có gì để chạy định kỳ. | | |

**[Đã chốt cho MVP]** Mô hình B huấn luyện trên dữ liệu cửa hàng sau mỗi upload, người phụ trách Backend–ML xác nhận ngày 12/11/2026. Cấu hình/phương pháp lấy từ nghiên cứu; không dùng model FreshRetailNet huấn luyện sẵn để phục vụ trực tiếp. Lý do và phương án thay thế nằm ở [Pipeline học máy, mục 5](Pipeline-hoc-may.md#5-huấn-luyện-và-suy-luận) và [QĐ-04](Quyet-dinh-ky-thuat.md).

## 6. Giả định ảnh hưởng tới kiến trúc

Nhóm dùng các giả định sau cho bản trình diễn MVP.

| Nội dung | Giả định MVP | Ảnh hưởng nếu thay đổi |
|---|---|---|
| "Ngày mai" là ngày nào | Ngày liền sau ngày cuối cùng có trong tệp CSV. | Nếu chủ cửa hàng chốt đơn giữa ngày, dữ liệu ngày hiện tại chưa đủ, phải đổi cách tạo đặc trưng. |
| Thời gian giao hàng | Đặt hôm nay, có hàng trước giờ mở cửa ngày mai. | Nếu giao chậm hơn, phải dự báo xa hơn một ngày. |
| Tồn kho từ hôm trước | Chưa tính. Con số trả về là mức hàng nên có, chưa trừ tồn. | Thêm một đầu vào (tồn dùng được) và một bước trừ trong C. |
| Quy cách đặt hàng (thùng, bó) | Chưa làm tròn theo quy cách. | Thêm bước làm tròn trong C. |
| Cửa hàng không ghi nhận giờ hết hàng | Không chạy được A. Xem [Mô-đun A, mục 7](Mo-dun-A-Phuc-hoi-nhu-cau.md#7-khi-không-đủ-dữ-liệu). | Cần cách suy ra hết hàng hoặc bỏ qua A. |

Các giả định vận hành sẽ được đối chiếu với POS và cách đặt hàng thực tế trong [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).

## 7. Cấu trúc kho mã

| Thư mục | Nội dung dự kiến | Tài liệu |
|---|---|---|
| `FRESYN-frontend/` | Ứng dụng React: `src/pages/` (màn hình), `src/components/`, `src/api/` (gọi backend). | [Giao diện người dùng](Giao-dien-nguoi-dung.md) |
| `FRESYN-backend/` | Ứng dụng FastAPI: `app/routers/`, `app/schemas/`, `app/services/`, `tests/`. | [Backend và API](Backend-va-API.md) |
| `FRESYN-ml/` | Gói `fresyn_ml` trong `src/`, cùng `configs/`, `notebooks/`, `scripts/`, `data/`, `models/`, `reports/`, `tests/`. | [Pipeline học máy](Pipeline-hoc-may.md) |
| `FRESYN-infra/` | `docker-compose.yml`, `deploy/`. | [Kiểm thử và triển khai](Kiem-thu-va-trien-khai.md) |
| `docs/` | Tài liệu. | [Mục lục](../README.md) |

Trong `fresyn_ml` có sáu gói con. Thứ tự chạy là `data` → `recovery` (A) → `features` → `forecast` (B) → `decision` (C), còn `evaluation` dùng cho backtest và nghiên cứu. Đặc trưng được tạo sau bước phục hồi vì chúng dùng nhu cầu đã phục hồi.
