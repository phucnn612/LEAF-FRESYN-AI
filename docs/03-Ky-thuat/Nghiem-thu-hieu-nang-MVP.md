# Ngưỡng nghiệm thu hiệu năng MVP local

Ngày 12/11/2026. **Trạng thái: đã chốt ngưỡng nghiệm thu MVP local**, người
phụ trách xác nhận. Không phải SLA cho tải đồng thời hoặc POS thật. Ngân sách
import 120 giây giữ nguyên; 60 giây ML là tiêu chí nghiệm thu, không phải cơ
chế tự ngắt ML khi chạy quá thời gian.

**Chưa xác nhận đạt trên máy demo.** Phải đo lại trên đúng máy dùng trình diễn
(có thể Windows/x86), đúng revision và cấu hình Docker, đồng thời xác nhận
không OOM trong giới hạn 2 GiB trước khi ghi “đạt”.

## Phạm vi và tiêu chí đã chốt

Một cửa hàng, API một worker/OMP 2, Docker 2 CPU/2 GiB không swap, PostgreSQL
riêng. Đo tuần tự, không có traffic đồng thời. Mỗi kết quả phải kèm phiên bản,
hình dạng dữ liệu, thời gian và mức bộ nhớ; không gọi benchmark là chất lượng ML.

| Hạng mục | Ngưỡng | Phạm vi phép đo |
|---|---|---|
| Import | ≤120 s (đã chốt trước) | Đọc/validate/ghi tới trước commit; ngân sách kiểm tra tại checkpoint, không ngắt CPU tức thì |
| ML riêng | ≤60 s/lượt (đã chốt) | 72.750 dòng/750 SKU mẫu nhân bản; không gồm HTTP/DB/import |
| API đọc sau công bố | p95 ≤250 ms/endpoint (đã chốt) | health/products/demand/stockouts/recommendation; 20 request tuần tự/endpoint trên fixture nhỏ |
| Bộ nhớ container | Không OOM ở trần 2 GiB, không swap | Áp dụng cho mọi ca nghiệm thu trên máy demo; ghi đỉnh cgroup và trạng thái OOM/exit, không chỉ RSS Python |

Khi nghiệm thu ngưỡng ML, chạy ít nhất ba lượt; ghi mọi lần đo, không chọn lần
nhanh nhất. Với API 20 mẫu, p95 dùng phần tử thứ 19 sau sắp tăng dần; đây là
p95 mẫu nhỏ, không suy ra p95 tải production. Chưa đặt ngưỡng end-to-end cho
mọi CSV 100.000 dòng/20 MiB hoặc nhiều request cùng lúc.

## Baseline ARM64 và giới hạn bằng chứng

Các số trong BE-10 ban đầu là phép đo một lần: import theo giờ khoảng 27,4 s,
RSS Python khoảng 590 MiB; ML riêng khoảng 16,1 s/RSS 592 MiB; API đọc khoảng
6 ms p95 tùy endpoint. Chúng thấp hơn ngưỡng thời gian nhưng chưa chứng minh
máy demo Windows/x86 đạt. Hai số RSS đo ở các tiến trình/case khác nhau, không
cộng thành tổng RAM hoặc dùng để kết luận không OOM toàn luồng. Smoke đầy đủ
73.000 dòng trước đó có đỉnh cgroup khoảng **1,92 GiB**, sát trần 2 GiB.

## Bằng chứng bổ sung trên bản sửa 1572d4a

Image `fresyn-backend:be11`, Linux ARM64, 2 CPU/2 GiB, OMP 2. Script ML có sẵn
`measure_pipeline.py --one 15 --repeat 3`, mount parquet mẫu read-only, không mạng:

- Ba lượt ML: **18,90 / 16,94 / 17,33 giây**, trung vị 17,33 giây.
- RSS đỉnh Python của tiến trình ba lượt: **667,6 MiB**, không gồm PostgreSQL
  hoặc tổng cgroup. Chuẩn bị bảng 1,37 giây được ghi riêng.
- 750/750 SKU available; dữ liệu nhân bản chỉ dùng đo thời gian, không so chất lượng.

API loopback venv/macOS, CSV tổng hợp 400 dòng: upload đến công bố 1,647 giây,
RSS API 208,9 MiB. P95 health/products/demand/stockouts/recommendation lần lượt
**1,88 / 5,69 / 7,85 / 8,29 / 5,93 ms**. Đây là case ngoài Docker, không gộp
với RSS/ML container. Đo container riêng sau công bố trên fixture 180 dòng: p95 health/products/
demand/stockouts/recommendation là **0,73 / 3,13 / 3,50 / 3,90 / 3,95 ms**,
20 request tuần tự/endpoint, HTTP loopback bên trong container, bao gồm JSON
decode của client. Không so trực tiếp với case 400 dòng venv hoặc latency
trình duyệt qua host/network; chưa đo trên cửa hàng 73.000 dòng.

Các số import lớn và đỉnh 1,92 GiB của toàn luồng 73.000 dòng là bằng chứng
trước đó ở [BE-10](../../FRESYN-backend/BE-10-handoff.md). Dư địa RAM còn nhỏ;
chốt ngưỡng local không thay cho load test hoặc xác minh POS thật.

## Khi vượt ngưỡng

Ghi case và log, không giảm số dòng/loại kết quả để báo đạt. Nếu cần đổi tài
nguyên, giới hạn dữ liệu, thuật toán hoặc thêm hủy ML, trao đổi lại phạm vi.
Không tự tăng timeout runtime khi chỉ sửa tài liệu nghiệm thu.

Artifact số đo mới: [MVP-performance-measurements.json](MVP-performance-measurements.json).

## Biên bản nghiệm thu máy demo

- [ ] Ghi máy/OS/kiến trúc, Docker/Compose, commit và diff local.
- [ ] Import đúng ca đã chọn ≤120 giây; ghi rõ có/không HTTP và tới bước nào.
- [ ] ML 72.750 dòng/750 SKU: ít nhất ba lượt, mọi lượt ≤60 giây.
- [ ] API đọc sau công bố: 20 request tuần tự/endpoint, mỗi p95 ≤250 ms.
- [ ] Không OOM trong 2 GiB ở mọi ca; ghi đỉnh cgroup, OOMKilled và exit code.
- [ ] Người chạy và người xác nhận ký/ghi tên, đính kèm log.

Bộ lệnh migration/smoke máy thứ hai ở
[hướng dẫn nghiệm thu](../05-Huong-dan/Nghiem-thu-may-thu-hai.md). Bộ smoke
fixture nhỏ không tự thực hiện ba bài hiệu năng trên; cần chạy riêng và ghi
kết quả. Chưa có biên bản máy demo nên không tự đánh dấu các ô trên.
