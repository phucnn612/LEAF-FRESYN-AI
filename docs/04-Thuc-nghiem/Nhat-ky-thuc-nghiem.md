# Nhật ký thực nghiệm

Mỗi lần chạy đáng kể ghi một mục: ngày, lệnh, dữ liệu, cấu hình, kết quả và cách đọc. Số trong mục phải sinh lại được bằng đúng lệnh ghi ở đó ([Pipeline học máy, mục 7](../03-Ky-thuat/Pipeline-hoc-may.md#7-tính-tái-lập-và-từ-notebook-sang-pipeline)).

Dữ liệu chung cho các mục dưới đây: mẫu 50 chuỗi của một cửa hàng FreshRetailNet-50K, snapshot `08c1fab7f9257bc73679d415d65d644165d351d4`, tạo bằng `scripts/explore_freshretailnet.py --series 50`. 90 ngày train (28/03–25/06/2024) và 7 ngày eval (26/06–02/07/2024). Lượng bán `normalized`, không phải kg hay tiền. Môi trường: Python 3.14.7, pandas 3.1.1, numpy 2.5.4.

## 12/11/2026 · ML-04 · Trung bình 7 ngày, backtest cuốn chiếu

**Lệnh:** `cd FRESYN-ml && .venv/Scripts/python.exe scripts/run_baseline_backtest.py`

**Cấu hình tạm** (`configs/model.yaml`, `configs/cost.yaml`): cửa sổ 7 ngày, tối thiểu 14 ngày sai số, lưới phân vị 0,10–0,95 bước 0,05. Bốn kịch bản chi phí α = 0,3 / 0,5 / 0,7 / 0,9, mỗi cặp trọng số cộng bằng 10.

**Kết quả** trên 7 ngày eval, mỗi ngày đích chỉ dùng dữ liệu trước nó:

| Chỉ số | Giá trị |
|---|---|
| Cặp mã hàng–ngày có đủ phân vị | 348/350 (99,4%); 2 cặp thiếu vì chưa đủ 14 ngày sai số |
| Cặp được chấm (còn hàng suốt 06–21) | 207 |
| Mức 0,5: MAE · WAPE · bias | 0,4568 · 0,3165 · −0,0076 |
| Dự báo điểm: MAE · WAPE · bias | 0,4390 · 0,3041 · −0,0108 |
| Chi phí mô phỏng trên ngày còn hàng, α 0,3 / 0,5 / 0,7 / 0,9 | 363,5 / 472,8 / 449,9 / 288,7 |

**Cách đọc.** Đây là mốc so sánh đầu tiên, chưa phải kết luận. Sai số chỉ tính trên ngày còn hàng suốt khung giờ bán, vì chỉ ở đó lượng bán bằng nhu cầu. Chi phí trên ngày có hết hàng chưa tính được vì cần nhu cầu phục hồi; tổng chi phí chỉ dùng để so các phương pháp trong cùng kịch bản. Chạy hai lần cho cùng con số.

## 12/11/2026 · ML-06 · Sai số phục hồi trên hết hàng giả lập

**Lệnh:** `cd FRESYN-ml && .venv/Scripts/python.exe scripts/run_recovery_simulation.py --sweep` (thêm `--seed 1`, `--seed 2` cho hai lần chạy còn lại).

**Cách làm.** Trong 2.549 ngày còn hàng suốt 06–21, chọn ngẫu nhiên 10% (254 ngày), giả vờ hết hàng từ một giờ ngẫu nhiên trong 07–21 và giấu lượng bán từ giờ đó. Mô-đun A phục hồi các ngày này từ nhịp mua học trên các ngày còn hàng trước đó, rồi so với lượng bán thật đã giấu. Chỉ giả lập một phần để các ngày còn lại vẫn dạy được nhịp mua.

**Cấu hình** (`configs/model.yaml`, mục `recovery`, đã chốt): tỷ trọng tối thiểu của các giờ còn hàng 0,2; tối thiểu 7 ngày còn hàng trước đó để dùng nhịp mua riêng, ít hơn thì dùng nhịp mua chung của cửa hàng.

**Kết quả** (so với lượng bán thật cả ngày, trên các ngày phục hồi được):

| Hạt giống | Phần bị giấu | Phục hồi được | Có phục hồi: MAE · WAPE · bias | Không phục hồi: MAE · WAPE · bias |
|---|---|---|---|---|
| 0 | 42,1% | 208/254 (81,9%) | 0,2346 · 0,2100 · −0,0339 | 0,3656 · 0,3272 · −0,3272 |
| 1 | | 192/254 (75,6%) | 0,2052 · 0,1778 · −0,0264 | 0,3921 · 0,3398 · −0,3398 |
| 2 | | 215/254 (84,6%) | 0,2293 · 0,1992 · −0,0098 | 0,4195 · 0,3643 · −0,3643 |

Với hạt giống 0: 177 ngày dùng nhịp mua riêng, 31 ngày dùng nhịp mua chung, 46 ngày không phục hồi vì các giờ còn hàng chiếm dưới 20% nhịp mua.

**Độ nhạy ngưỡng** (hạt giống 0). Mỗi dòng tính trên tập ngày phục hồi được của chính nó, nên WAPE giữa các dòng không so trực tiếp được:

| Tỷ trọng tối thiểu | Phục hồi được (min 3 / 7 / 14 ngày) | WAPE (min 7 ngày) |
|---|---|---|
| 0,1 | 90,2% / 90,2% / 90,6% | 0,2625 |
| 0,2 | 81,9% / 81,9% / 81,5% | 0,2100 |
| 0,3 | 74,8% / 75,2% / 75,2% | 0,1876 |
| 0,5 | 59,1% / 59,8% / 60,6% | 0,1550 |

**Cách đọc.**

- Phục hồi giảm độ lệch gần hết: bias từ khoảng −0,33 (coi lượng bán là nhu cầu) còn −0,01 đến −0,03. WAPE giảm từ 0,33–0,36 còn 0,18–0,21.
- Phần lệch âm còn lại có một nguồn đã biết: giả lập giấu cả lượng bán sau 21 giờ, còn A không phục hồi ngoài khung 06–21.
- Ngưỡng tỷ trọng đổi số ngày phục hồi được lấy độ chính xác. Số ngày tối thiểu cho nhịp mua riêng hầu như không ảnh hưởng trên mẫu này.
- **Kết quả có thể lạc quan:** ngày giả lập là ngày bán bình thường, còn ngày hết hàng thật có thể đông khách hơn ([Mô-đun A, mục 6](../03-Ky-thuat/Mo-dun-A-Phuc-hoi-nhu-cau.md#6-độ-bất-định-và-cách-kiểm-chứng)). Mẫu chỉ có một cửa hàng và 50 chuỗi.
- Người phụ trách ML chốt giữ hai ngưỡng 0,2 và 7 ngày cho MVP ngày 12/11/2026.

## 12/11/2026 · ML-09 · Thời gian và bộ nhớ một lượt `run_pipeline`

**Lệnh:** `cd FRESYN-ml && .venv/Scripts/python.exe scripts/measure_pipeline.py` (mặc định nhân bản 15 lần cho bảng lớn).

**Cấu hình:** LightGBM 4.6.0, 18 mức phân vị, 200 cây, learning_rate 0,05, num_leaves 15, min_data_in_leaf 20, `deterministic`, seed 0. Một lượt huấn luyện hai lần (backtest 7 ngày và ngày mai), tức 36 mô hình. Máy phát triển Windows, không giới hạn số luồng.

| Bảng | Dòng CSV | Mặt hàng | Thời gian một lượt | Bộ nhớ đỉnh | Trạng thái |
|---|---|---|---|---|---|
| Mẫu 50 chuỗi | 4.850 | 50 | khoảng 5,3 giây | khoảng 170 MB | 50 `available` |
| Mẫu nhân bản 15 lần | 72.750 | 750 | khoảng 36 giây | khoảng 584 MB | 750 `available` |

Bảng lớn chia theo bước: phục hồi 1,6 giây, backtest 19,6 giây, ngày mai 11,9 giây, kiểm hợp đồng 2,9 giây. Đọc CSV sang bảng làm việc thêm 1,4 giây.

**Cách đọc.**

- Một lượt cỡ cửa hàng 750 mặt hàng chạy dưới một phút và dưới 1 GB, nên huấn luyện trong ứng dụng mỗi lần tải tệp (QĐ-04, phương án 1) khả thi, nhưng phải chạy nền, không nằm trong một yêu cầu HTTP đồng bộ.
- Bảng nhân bản lặp lại cùng chuỗi, nên chỉ dùng cho thời gian và bộ nhớ, không nói gì về chất lượng dự báo.
- Phân vị bị chéo ở phần lớn dòng dự báo (mẫu 50 chuỗi: 338/350 dòng backtest, 46/50 dòng ngày mai). Đã sắp xếp lại như đặc tả, nhưng tỷ lệ cao cho thấy 18 mô hình độc lập với 200 cây chưa ổn định; xem lại ở ML-10.
- Số đo trên một máy, chưa đo trên nền tảng triển khai (QĐ-09).
