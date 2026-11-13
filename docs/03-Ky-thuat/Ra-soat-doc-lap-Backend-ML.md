# Rà soát độc lập Backend–ML và đối chiếu trạng thái

Ngày 12/11/2026, nền `1572d4a`. Theo yêu cầu người phụ trách, giao một reviewer
Codex riêng ở chế độ chỉ đọc theo CLAUDE.md; reviewer không tham gia viết diff,
không sửa file, không đọc `.env`, không dùng DB dev và không commit/push.
Đây là rà soát kỹ thuật của agent độc lập, không phải review GitHub của thành
viên nhóm hoặc nghiệm thu máy thứ hai.

## Kết quả

Reviewer không phát hiện blocker P1/P2 mới trong phạm vi đã xem:

| Phạm vi | Bằng chứng mã |
|---|---|
| CSV | Reader giới hạn tệp; validator chung; Decimal trước ghi; đơn vị/mã/tên và khóa cửa hàng trong import. |
| DB/Backend | Nhận lượt/retry khóa store; publish kiểm tra running và công bố kết quả/status/active trong một transaction; khóa owner và phục hồi restart. |
| Phục hồi A | `recovery/hourly_profile.py`: cumulative sums loại ngày hiện tại; không dùng dữ liệu ngày đích để học profile. |
| Features/B | `features/build.py`: shift trước target; `forecast/quantile_model.py`: fit tới train_end, target phải sau train_end. |
| Baseline/chọn cấu hình | `evaluation/backtest.py` cắt đầu vào trước target; `scripts/select_config.py` chỉ dùng thời gian trước tuần eval; mô hình phục hồi theo giờ fit trước tuần đích. |
| Business | Null khác 0; fallback/unavailable khác lỗi run; sai số dự báo khác chi phí mô phỏng. |

Reviewer chạy riêng:

```bash
OMP_NUM_THREADS=2 FRESYN-ml/.venv/bin/python -m pytest \
  FRESYN-ml/tests/test_features.py FRESYN-ml/tests/test_recovery.py \
  FRESYN-ml/tests/test_simulation_leakage.py FRESYN-ml/tests/test_quantile_model.py \
  -q -W error
```

**60 passed, 4,77 giây**. Bộ mục tiêu này bổ sung cho bằng chứng **480 tests**
đầy đủ và Docker/DB của lần trước, không thay thế chúng. Không có kết luận mô
hình tốt hơn baseline, an toàn production hoặc mọi trường hợp đều không có lỗi.

## Cách cập nhật lộ trình

Yêu cầu đóng task của người phụ trách không được dùng để ghi CI/review đã xanh
khi chưa kiểm chứng. Cập nhật các đầu ra đủ điều kiện trong phạm vi của chúng:

- BE-01/02: nền tảng và ERD đã có mã/kiểm thử; đóng phần kỹ thuật theo yêu cầu
  rà soát này, không giữ trạng thái ERD chưa tồn tại.
- BE-03: phép đo theo giờ được chạy lại, có artifact tổng hợp trong docs; đóng
  khảo sát mẫu nghiên cứu, POS thật vẫn hoãn.
- BE-04: đối chiếu schema/contract, migration/test đã thực hiện ở BE-05; PR #6
  được người phụ trách xác nhận đủ review/CI ở lần đóng BE-05 trước đó. Không
  ghi một ngày duyệt schema mới giả định.
- ML-01–12: các đầu ra hiện có đã qua rà soát kỹ thuật. ML-10/11 là kết quả
  nghiên cứu lịch sử, không ghi là thực nghiệm trên HEAD hiện tại. Có diễn giải
  ML-11 và giữ cảnh báo metadata dirty của artifact gốc.
- BE-07/08: triển khai và rà soát kỹ thuật đạt; vẫn giữ chờ xác minh CI/review
  PR, chưa tự khẳng định điều kiện nhóm đã đủ.
- BE-09/10/11: không đóng toàn bộ khi Frontend/browser/cả stack còn thiếu.

Không thay các trạng thái Phase chung liên nhóm bằng cách tìm/thay toàn bộ
“Chờ rà soát”. Người phụ trách đóng PR sau CI/review và bổ sung bằng chứng máy
thứ hai khi có người thực hiện.
