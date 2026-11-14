# Quy ước đóng góp

Tài liệu này nói cách đặt tên nhánh, viết commit, mở yêu cầu gộp (PR) và rà soát, để ba người cùng làm trên một kho mà không giẫm lên nhau.

> **Trạng thái:** viết ngày 11/11/2026 dựa trên cách nhóm đang làm (tên nhánh và commit đã có trong lịch sử git). Ngày 12/11/2026 người phụ trách kho chốt bốn điểm kỹ thuật ở mục 9 và đã áp dụng vào cài đặt GitHub. **Hai thành viên còn lại chưa xác nhận.** Điểm nào nhóm muốn đổi thì sửa thẳng vào tài liệu này và đổi cài đặt GitHub cho khớp.

## 1. Luồng làm việc

```mermaid
flowchart LR
    A["Tạo nhánh<br/>từ main"] --> B["Viết mã<br/>và kiểm thử"]
    B --> C["Chạy kiểm tra<br/>ở máy"]
    C --> D["Đẩy nhánh,<br/>mở PR"]
    D --> E{"CI xanh và<br/>1 người duyệt?"}
    E -- "chưa" --> B
    E -- "rồi" --> F["Gộp vào main"]
    F --> G["Cập nhật<br/>bảng theo dõi"]
```

Ba quy tắc nền:

1. **`main` luôn chạy được.** Không đẩy thẳng lên `main`. Mọi thay đổi đi qua nhánh và PR.
2. **Mỗi PR một việc.** PR nhỏ được duyệt nhanh hơn và ít xung đột hơn.
3. **Không tự duyệt.** Người gộp không phải người viết.

Ngoại lệ: sửa lỗi chính tả hoặc liên kết hỏng trong `docs/` có thể gộp không cần duyệt, nhưng vẫn qua PR để CI chạy.

## 2. Đặt tên nhánh

Dạng `<loại>/<mô-tả-ngắn>`, chữ thường, không dấu, nối bằng gạch ngang.

| Loại | Dùng khi | Ví dụ |
|---|---|---|
| `feat` | Thêm chức năng | `feat/backend-setup`, `feat/mo-dun-c` |
| `fix` | Sửa lỗi | `fix/validate-ngay-sai` |
| `docs` | Chỉ đổi tài liệu | `docs/backend-roadmap` |
| `chore` | Cấu hình, CI, dọn dẹp | `chore/ci-ml-tests` |
| `exp` | Thử nghiệm mô hình, có thể không gộp | `exp/lightgbm-quantile` |

Nhánh sống ngắn: gộp xong thì xóa nhánh trên GitHub.

## 3. Viết commit

Dạng `<loại>(<phạm vi>): <mô tả>`. Phạm vi không bắt buộc.

```
feat(data): thêm hàm kiểm tra CSV theo hợp đồng 0.1
fix(backend): trả 422 khi chi phí bằng 0
docs: cập nhật bảng theo dõi Phase 1
chore: thêm CI chạy pytest cho fresyn_ml
```

| Quy tắc | Lý do |
|---|---|
| Loại dùng cùng bộ với tên nhánh, thêm `test` và `refactor`. | Nhìn lịch sử biết ngay commit làm gì. |
| Dòng đầu dưới khoảng 70 ký tự, nói **thay đổi gì**. | Hiện đủ trên GitHub. |
| Thân commit (nếu cần) nói **vì sao**. | Cái gì đã có trong diff. |
| Không dùng loại `update`. | Không cho biết đây là chức năng, sửa lỗi hay tài liệu. |
| Viết tiếng Việt hoặc tiếng Anh đều được, nhưng một commit một ngôn ngữ. | Lịch sử hiện đang có cả hai. |

## 4. Trước khi mở PR

Chạy ở máy phần bạn đã đụng tới:

| Bạn sửa | Chạy | Đã có CI |
|---|---|---|
| `FRESYN-ml/` | `python -m pytest` trong `FRESYN-ml` | Có (`ml-tests.yml`) |
| `FRESYN-backend/` | `python -m pytest` trong `FRESYN-backend` | Có (`backend-tests.yml`) |
| `FRESYN-frontend/` | `npm run typecheck && npm test && npm run build` trong `FRESYN-frontend` | Có (`frontend-tests.yml`) |
| `docs/` | Bấm thử các liên kết bạn thêm hoặc sửa | Chưa |

Và tự kiểm bốn điều dễ sai nhất của dự án này:

- [ ] **Không đưa tệp không nên đưa.** Chạy `git status` trước khi `git add`. Không có `.env`, dữ liệu trong `FRESYN-ml/data/`, mô hình, tệp nén, `.DS_Store`.
- [ ] **Không có secret trong mã, cấu hình hay tài liệu.**
- [ ] **Không dùng dữ liệu tương lai.** Nếu sửa phần phục hồi, đặc trưng, huấn luyện hoặc backtest, đọc lại [quy tắc thời gian](../03-Ky-thuat/Pipeline-hoc-may.md#4-quy-tắc-thời-gian).
- [ ] **Tài liệu khớp với mã.** Đổi hành vi thì sửa tài liệu liên quan trong cùng PR.

## 5. Mở PR

GitHub tự điền [mẫu PR](../../.github/pull_request_template.md). Điền đủ các mục, đặc biệt là **"Đã kiểm tra thế nào"**: ghi lệnh đã chạy và kết quả, không ghi "đã test".

Tiêu đề PR theo cùng dạng với commit.

## 6. Rà soát

Người rà soát xem theo thứ tự:

1. **Đúng không?** Có bài kiểm thử cho thay đổi không, và nó có kiểm đúng điều cần kiểm không.
2. **Có vượt phạm vi không?** PR có sửa thứ không liên quan tới mục đích đã nêu không.
3. **Có khớp hợp đồng không?** Thay đổi ở hợp đồng [CSV](../02-Du-lieu/Dac-ta-CSV-dau-vao.md), [dữ liệu Backend–ML](../03-Ky-thuat/Data-Contract-Backend-ML.md) hoặc [API](../03-Ky-thuat/Backend-va-API.md) phải có người của mảng bị ảnh hưởng duyệt.
4. **Có nói quá không?** Tài liệu và mô tả không ghi "đã xong", "đã kiểm chứng" cho thứ chưa có bằng chứng.

Nhận xét nêu rõ mức độ: **phải sửa** (chặn gộp) hay **gợi ý** (không chặn).

## 7. Gộp và sau khi gộp

- Gộp khi CI xanh và có ít nhất một người duyệt. Chọn **Squash and merge**; tiêu đề PR trở thành commit trên `main`, nên viết theo dạng ở mục 3.
- GitHub tự xóa nhánh sau khi gộp.
- Nếu PR hoàn thành một việc trong lộ trình: đánh dấu vào [Kế hoạch MVP](../06-Lo-trinh/Ke-hoach-MVP.md) và sửa dòng tương ứng trong [bảng theo dõi](../06-Lo-trinh/Lo-trinh-tong-the.md#7-bảng-theo-dõi-trạng-thái). Mỗi trạng thái chỉ ghi ở một nơi (đề xuất [QĐ-12](../03-Ky-thuat/Quyet-dinh-ky-thuat.md)).
- Nếu PR chốt một lựa chọn kỹ thuật: sửa trạng thái trong [Quyết định kỹ thuật](../03-Ky-thuat/Quyet-dinh-ky-thuat.md).

## 8. Quy ước cho tài liệu

- Tên thư mục và tệp trong `docs/` viết tiếng Việt không dấu, nối bằng gạch ngang.
- Thêm tệp mới thì thêm một dòng vào [mục lục](../README.md).
- Nội dung chưa triển khai phải mang nhãn trạng thái, xem [cách đọc nhãn](../03-Ky-thuat/README.md#cách-đọc-nhãn-trạng-thái).
- Số liệu ví dụ phải ghi rõ là giả định. Không ghi tỷ lệ giảm lãng phí, mức tăng lợi nhuận hay số tiền tiết kiệm khi chưa đo.
- Dùng bộ dữ liệu FreshRetailNet-50K ở đâu thì ghi công Dingdong-Inc và giấy phép CC BY 4.0 ở đó.

## 9. Đã chốt và còn phải thống nhất

**Đã chốt ngày 12/11/2026** bởi người phụ trách kho (chờ hai thành viên còn lại xác nhận):

- **Bảo vệ `main`:** bắt buộc PR, hai check `ML pytest` và `Backend pytest` xanh, và một người duyệt. Quản trị viên kho vẫn gộp được khi cần (không áp dụng cho quản trị viên). Việc này được cài trên GitHub, không chỉ ghi ở đây.
- **Kiểu gộp:** chỉ squash. Hai kiểu gộp còn lại đã tắt trên GitHub.
- **Xóa nhánh sau khi gộp:** tự động.
- **Công cụ định dạng và kiểm tra mã (ruff):** chưa dùng. Thêm sau khi có thêm mã Python, vì bật ngay sẽ kéo theo sửa mã hiện có.

**Còn phải thống nhất:**

- Ai duyệt PR của mảng nào, phụ thuộc [Phân công vai trò](../01-Tong-quan/Phan-cong-vai-tro.md), hiện chưa điền tên. Kho mới có hai người có quyền ghi, nên cần thêm người hoặc nới yêu cầu duyệt nếu có người không thể duyệt.
