# Rà soát tổng thể sau BE-11

Ngày 12/11/2026, nhánh `test/be10-backend-security`, working tree chưa commit.
Đối chiếu mã, kiểm thử và tài liệu; chưa xác minh CI/review GitHub hoặc giao diện
Frontend. Không sử dụng DB cửa hàng, không thay schema/migration hay báo cáo
chất lượng mô hình lịch sử.

## Phạm vi

- CSV reader/validator/adapter, giới hạn và Decimal, danh tính/đơn vị/tên sản phẩm.
- Giao dịch nhận lượt/công bố, khóa owner, rollback, retry/restart, active snapshot.
- API/CORS/log lỗi, chi phí và recommendation, null/0, trạng thái từng run/sản phẩm.
- ML A/B/C, đặc trưng theo thời gian, dự phòng, kiểm tra đầu ra, lưu/nạp model,
  đánh giá và kiểm thử leakage. Không chạy lại nghiên cứu để kết luận chất lượng.
- Docker/Compose, dependency khóa phiên bản, migration/test CI, smoke delivery.
- Business MVP: dữ liệu mẫu normalized, ngày dự báo, chi phí mô phỏng, phạm vi
  scenarios/POS thật và điều kiện bàn giao Frontend.

## Phát hiện và sửa

| Mức | Vấn đề và bằng chứng | Sửa |
|---|---|---|
| P2 | `validate_output` nhận bảng recovered giữ đúng số dòng nhưng thay một product_code hoặc date không tồn tại trong daily. Hai test không phát sinh lỗi trước sửa. | Đối chiếu đúng tập khóa sản phẩm/ngày với daily, không chỉ đếm dòng/trùng khóa. |
| P2 | Thay recovered_qty đầu tiên bằng `inf` vẫn qua validation vì chỉ kiểm tra chặn dưới. | Lượng phục hồi đã biết phải hữu hạn; lượng quan sát cũng phải hữu hạn. Null phục hồi vẫn hợp lệ theo contract. |
| P2 | Đặt method của toàn nhóm backtest thành null vẫn qua validation: groupby bỏ nhóm null nên không kiểm tra lưới/giá trị. | Từ chối null ở các cột phân vị trước groupby và chặn sản phẩm ngoài đầu vào. |
| Tài liệu | Mục lục còn ghi ERD chờ duyệt, nhãn triển khai chỉ dành cho nền Backend, bảng BE-08 cũ dễ bị hiểu là hiện tại. | Sửa chỉ dẫn ERD/nhãn; đánh dấu bảng BE-08 là lịch sử và dẫn tới bàn giao mới. |
| Business | Câu giới thiệu README nói người dùng thử kịch bản mà không phân biệt chức năng đang hoãn. | Diễn đạt đúng MVP: đổi chi phí dư/thiếu để xem gợi ý; API scenarios tiếp tục hoãn. |

Bổ sung sáu ca hồi quy/đối chứng trong `FRESYN-ml/tests/test_pipeline.py`:
trước sửa **4 failed, 17 passed**, sau sửa **21 passed** ở bộ mục tiêu.
Hai ca sản phẩm phân vị lạ/observed vô cực đã bị từ chối trước sửa, được giữ
làm đối chứng. Không coi chúng là hai lỗi mới.

Backend đã có lớp kiểm tra khả năng lưu và khóa đối chiếu nguồn, vì vậy các
ca tái hiện này chưa chứng minh dữ liệu sai từng được công bố. Sửa ở ML giúp
người gọi pipeline/validator trực tiếp cũng nhận `PipelineOutputError` đúng hợp
đồng. Không đổi endpoint, CSV, schema, thuật toán dự báo hoặc tham số mô hình.

## Kiểm chứng

**480 passed = 278 Backend + 202 ML**, 22,53 giây, không skip, `CI=true`,
`OMP_NUM_THREADS=2`, `-W error`; PostgreSQL 17.11 test riêng và Python 3.14.7.
Đã build/cài lại gói ML local trước khi kiểm tra Backend. Cách chạy bộ đầy đủ ở [BE-10](../../FRESYN-backend/BE-10-handoff.md),
smoke image ở [BE-11](../../FRESYN-backend/BE-11-handoff.md). Mốc trước rà soát
là 474 tests; không dùng số cũ để tuyên bố mã sửa mới đã được kiểm chứng.

**Kiểm tra bổ sung:** `pip check` cả hai venv đạt; YAML workflows và 364
đường dẫn Markdown local đạt; `git diff --check` đạt. Gitleaks offline trên
bản xuất working tree unignored không phát hiện secret theo rule đã chạy;
không quét `.env` bị ignore. Image mới `fresyn-backend:be11` build thành công
từ bản sửa hiện tại. Smoke image mới qua HTTP/ML/PostgreSQL, CORS, retry
và restart đạt trong giới hạn 2 CPU/2 GiB, chỉ dùng `fresyn_test`. Không có
commit/push hoặc kết quả GitHub CI mới.

## Điều kiện business/vận hành tiếp tục giữ

- Cửa hàng một điểm bán, một API worker, Docker 2 CPU/2 GiB. Smoke 73.000 dòng
  trước đó gần 1,92 GiB; chưa đảm bảo mọi tệp cực đại hoặc nhiều client đồng thời.
  CSV ít dòng nhưng trải nhiều năm cũng có thể tạo lịch đặc trưng lớn; trước POS
  thật cần chốt/đo khoảng lịch sử và tải, không tự thêm giới hạn CSV trong đợt này.
- Ngắt cứng từng ML run đã được người phụ trách chọn hoãn. Dừng/restart cả
  container là phương án MVP; chưa thử chủ động gây OOM.
- QĐ-04 đã chốt huấn luyện sau mỗi upload; số đo runtime không chứng minh
  chất lượng dự báo, lợi nhuận hay giảm lãng phí tại cửa hàng thật.
- Ngày dự báo là sau ngày cuối CSV; giữ normalized khác kg/túi, không tự suy
  ra tiền, tồn kho chuyển ngày hoặc làm tròn bao gói. Có đủ trạng thái thiếu dữ
  liệu/fallback/unavailable, không lấp kết quả thiếu bằng số giả.
- Tái sử dụng cùng mã/cùng đơn vị cho hàng khác chưa tự phát hiện; đối soát nguồn
  và cấp mã mới theo contract. Không tự thêm heuristic đổi danh tính.
- Frontend/UI E2E, nghiệm thu máy sạch của thành viên khác và CI/review PR còn
  chờ. Không đóng toàn bộ BE-09/10/11 hoặc triển khai public trong đợt rà soát.
