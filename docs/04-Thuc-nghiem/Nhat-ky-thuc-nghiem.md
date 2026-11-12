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

## 12/11/2026 · ML-10 · Chọn cấu hình trước, rồi so mô hình B với phương pháp cơ sở

**Lệnh:** `cd FRESYN-ml && .venv/Scripts/python.exe scripts/select_config.py`, sau đó `.venv/Scripts/python.exe scripts/run_comparison.py`. Bảng đầy đủ và bản ghi lần chạy (revision dữ liệu `08c1fab7…`, mã commit, nội dung cấu hình, hạt giống, phiên bản thư viện) ở `FRESYN-ml/reports/tables/comparison.md` và `comparison.json`; lần chạy cuối ở commit `cdc8b3e`, không có thay đổi mã chưa commit.

### 1. Chọn cấu hình (chỉ dùng ngày trước 7 ngày đánh giá cuối)

Ba tuần kiểm định cuối giai đoạn 28/03–25/06/2024 (05–11/06, 12–18/06, 19–25/06), mỗi tuần huấn luyện trên các ngày trước nó. Quy tắc viết trong `scripts/select_config.py` trước khi xem kết quả.

- **Siêu tham số LightGBM:** 12 ứng viên, pinball trung bình trên ngày còn hàng từ 0,1356 đến 0,1435 (khoảng 1% giữa các ứng viên tốt nhất). Chọn 400 cây, learning_rate 0,03, num_leaves 7, min_data_in_leaf 50 (0,13561). Chênh lệch với cấu hình ML-09 (0,13677) là 0,8%, nhỏ so với nhiễu của mẫu.
- **Lưới phân vị:** bước 0,10 kèm 0,95 (10 mô hình) tốn thêm 0,37% chi phí so với bước 0,05 (18 mô hình) trên α 0,30–0,90, trong ngưỡng 0,5% đặt trước, nên dùng lưới thô.
- **Số ngày sai số tối thiểu của hai phương pháp điểm:** quy tắc ban đầu không dùng được, vì trên các cặp chung thì ngưỡng không đổi dự báo, chỉ đổi cặp nào có kết quả. Chỉ còn số liệu mô tả: tuần kiểm định có 100% cặp có kết quả nếu ngưỡng 7, 96% nếu 14, 93,5% nếu 21, 82,4% nếu 28; các nhóm 7–20 ngày sai số chỉ có 20 dòng đo được nên không so được. **Giữ 14 theo phán đoán của người phụ trách ML, không phải theo số đo.**
- Phân vị chéo xảy ra ở 84% dòng kiểm định với cấu hình được chọn.

**Hạn chế của bước chọn.** Ngưỡng của mô-đun A (0,2 và 7 ngày) được chốt ở ML-06 sau khi quét trên cả mẫu, kể cả 7 ngày đánh giá cuối: các ngày giả lập có 23–30 cặp thuộc 26/06–02/07 tùy hạt giống. Quét lại chỉ trên ngày trước 26/06 cho cùng xu hướng (tỷ trọng 0,1/0,2/0,3/0,5 phục hồi được 90%/80%/75%/60% số ngày, WAPE 0,268/0,218/0,203/0,181), nên không có dấu hiệu quyết định đổi vì 7 ngày cuối, nhưng không thể khẳng định cấu hình A hoàn toàn chưa nhìn tập đánh giá.

### 2. So sánh trên 7 ngày đánh giá cuối (26/06–02/07/2024)

Năm phương pháp cùng 7 ngày đích, cùng lưới 10 mức, cùng bốn kịch bản chi phí, chấm trên 348 cặp mã hàng–ngày chung của 350 (hai cặp không có phương pháp điểm). Trong 348 cặp: 207 ngày còn hàng suốt 06–21, 131 ngày hết hàng mà mô-đun A phục hồi được, 10 ngày không tính (chưa biết trạng thái hoặc không phục hồi được). Mô hình B học một lần trước tuần đánh giá; hai phương pháp điểm cập nhật tập sai số tới trước từng ngày.

**Sai số trên 207 ngày còn hàng (đáp án là lượng bán thật):**

| Phương pháp | MAE | WAPE | bias | pinball |
|---|---|---|---|---|
| Mô hình B (LightGBM, nhu cầu phục hồi) | 0,4424 | 0,3065 | +0,037 | 0,1695 |
| LightGBM trên lượng bán | 0,4257 | 0,2949 | −0,107 | 0,1738 |
| Trung bình 7 ngày | 0,4568 | 0,3165 | −0,008 | 0,1709 |
| Cùng ngày tuần trước | 0,5063 | 0,3508 | +0,024 | 0,1889 |
| Dự phòng (`fallback_baseline`) | 0,5242 | 0,3632 | −0,032 | 0,1949 |

**Mô hình B so với từng phương pháp, ngày còn hàng** (thay đổi tương đối, khoảng tin cậy 95% bootstrap theo mặt hàng):

| So với | Sai số tuyệt đối | Pinball | Chi phí α 0,7 | Kết luận |
|---|---|---|---|---|
| Trung bình 7 ngày | −3,2% (−10,4%…+5,4%) | −0,9% (−6,9%…+7,6%) | +1,1% (−5,6%…+11,3%) | **Chưa đủ bằng chứng** ở mọi chỉ số và mọi α |
| LightGBM trên lượng bán | +3,9% (−3,8%…+13,7%) | −2,5% (−11,2%…+11,6%) | +2,1% (−7,7%…+17,7%) | **Chưa đủ bằng chứng** |
| Dự phòng | −15,6% (−28,2%…−2,0%) | −13,1% (−22,6%…−2,2%) | −15,1% (−27,4%…−1,9%) | B thấp hơn, trừ α 0,9 |

**Ngày hết hàng** (131 ngày, chi phí đo so với nhu cầu phục hồi). Bằng chứng này **không độc lập**, vì mô hình B học từ chính ước lượng đó; phương pháp trên lượng bán không thấy phần bị che khuất nên bị phạt nặng hơn theo cách đo này. B rẻ hơn trung bình 7 ngày 15% ở α 0,7 (−26%…−4%) và 32% ở α 0,9 (−43%…−20%), không phân biệt được ở α 0,3 và 0,5. So với LightGBM trên lượng bán, B rẻ hơn 11–41% ở mọi α.

**Hiệu chỉnh phân vị** (ngày còn hàng, tỷ lệ lượng bán không vượt phân vị): ở mức 0,5, mô hình B cho 0,68, trung bình 7 ngày 0,55, LightGBM trên lượng bán 0,49. Ở mức 0,9: 0,94, 0,86, 0,86. Mô hình B dự báo cao hơn nhu cầu thật trên ngày còn hàng (bias +3,7%, tỷ lệ phủ cao hơn mức danh định), trong khi đối chứng trên lượng bán thấp hơn (bias −10,7%) đúng theo hướng mà lý thuyết nhu cầu bị che khuất dự đoán.

**Theo nhóm** (B so với trung bình 7 ngày, pinball; tám nhóm kiểm cùng lúc nên một nhóm lệch có thể ngẫu nhiên): nhóm hàng 16 (12 mặt hàng, 51 ngày) B kém hơn, +14% (+0,3%…+28,7%), vì dự báo cao (bias +0,25); mọi nhóm còn lại, gồm ba mức hết hàng thấp/vừa/cao, không phân biệt được.

**Cách đọc và giới hạn.**

- Trên ngày còn hàng, **chưa có bằng chứng** mô hình B tốt hơn trung bình 7 ngày hay LightGBM trên lượng bán. B chỉ rõ ràng tốt hơn phương pháp dự phòng hiện đang dùng khi chưa có mô hình.
- Chưa thể kết luận "phục hồi giúp dự báo tốt hơn": đối chứng trên lượng bán khác B ở cả nhãn lẫn số dòng huấn luyện (4.500 so với 4.237, vì ngày hết hàng không phục hồi được bị bỏ khỏi B), và dùng cùng siêu tham số chọn theo nhãn phục hồi. Chênh lệch trên ngày hết hàng đo bằng chính ước lượng của A nên không phải bằng chứng.
- Mẫu chỉ có một cửa hàng, 50 chuỗi và 7 ngày. Khoảng tin cậy phản ánh biến thiên giữa mặt hàng trong mẫu này, không phản ánh biến thiên giữa cửa hàng hay giữa tuần.
- Chi phí là trọng số kịch bản trên lượng bán đã chuẩn hóa, không phải tiền.
- Kết quả cho chính sách "B học một lần trước tuần đánh giá, đặc trưng cập nhật hằng ngày"; ứng dụng huấn luyện lại mỗi lần tải tệp, chưa mô phỏng huấn luyện lại hằng ngày.

### 3. Đo lại thời gian và bộ nhớ với cấu hình đã chọn (10 mức phân vị, 400 cây)

| Bảng | Thời gian một lượt (hai lần chạy) | Bộ nhớ đỉnh |
|---|---|---|
| 50 chuỗi, 4.850 dòng | 4,3 và 4,6 giây | khoảng 174 MB |
| 750 mặt hàng, 72.750 dòng | 49,7 và 55,2 giây | khoảng 575 MB |

Thời gian dao động giữa các lần chạy (lần đo trước với 18 mức cho 36 giây, một lần khác cho 73 giây), vì máy phát triển không cô lập; dùng như thứ tự độ lớn, không phải số chính xác. Số mô hình giảm từ 36 xuống 20 nhưng mỗi mô hình nhiều cây hơn.


## ML-11. Mở rộng so sánh lên 164 chuỗi

Chạy từ `FRESYN-ml` trên snapshot FreshRetailNet-50K đã ghim.

```powershell
python scripts/run_comparison.py --series 164
python scripts/plot_ml11.py
```

Dùng toàn bộ 164 chuỗi của cửa hàng 18, cửa hàng có nhiều chuỗi nhất trong snapshot. Mẫu này bao gồm 50 chuỗi ML-10 và dùng cùng tuần đánh giá. Giữ cấu hình ML-10, gồm `min_error_days = 14`, vì phép chọn ngưỡng trước đó chưa phân biệt được các ứng viên.

Trên 648 cặp mặt hàng–ngày còn hàng chung, pinball của B cao hơn trung bình 7 ngày 4,9% (KTC 95% từ +0,7% đến +9,4%). Kết quả trên ngày hết hàng dựa vào ước lượng của A và chỉ mô tả chi phí trong mô phỏng. Chưa có số liệu vận hành.

[Bảng số](Ket-qua/ml-11-164-chuoi.md) · [Bản ghi lần chạy](../../FRESYN-ml/reports/tables/ml-11-164-chuoi.json) · [Hình pinball](../../FRESYN-ml/reports/ml-11-164-chuoi.svg)


## ML-12. So sánh ba cách phục hồi

Chạy `python scripts/compare_recovery.py` từ `FRESYN-ml`, dùng mẫu 50 chuỗi của ML-05, seed 0 và tỷ lệ cắt 10%. Giữ cấu hình tỷ lệ theo giờ đã dùng ở ML-06. Mỗi mô hình thử nghiệm học theo tuần, từ các giờ xác nhận còn hàng trước thứ Hai. Đặc trưng của LightGBM gồm mặt hàng, thứ, giờ, số giờ quan sát được, lượng bán trung bình và lượng bán ở các giờ còn hàng gần nhất. Khi huấn luyện, tạo các lần cắt nhân tạo trên lịch sử để có nhãn ở phần bị che. DLinear dùng xu hướng trung bình trượt, phần dư và mặt nạ giờ có dữ liệu, với hồi quy ridge theo từng giờ đầu ra. Đây là biến thể của đối chứng trong danh sách của Dingdong, dùng cửa sổ một ngày và cách huấn luyện khác mã PyPOTS công bố. [Kho đối chứng và giấy phép](https://github.com/Dingdong-Inc/frn-50k-baseline/blob/main/LICENSE).

Trên 206 cặp chung, WAPE lần lượt là 0,2147 (tỷ lệ theo giờ), 0,1966 (LightGBM) và 0,2304 (DLinear). Sai số tuyệt đối của LightGBM thấp hơn 8,4% theo ước lượng điểm, với KTC 95% từ −19,8% đến +5,2%. DLinear cao hơn 7,3%, với KTC từ −2,6% đến +18,9%. LightGBM và DLinear cùng phục hồi 246/254 ca, tỷ lệ theo giờ phục hồi 208/254 ca. Khi dùng lượng bán quan sát cho ca thiếu kết quả, WAPE trên toàn bộ 254 ca lần lượt là 0,3246, 0,2221 và 0,2754.

Giữ tỷ lệ theo giờ trong pipeline. Độ phủ cao hơn của hai mô hình cần được đọc cùng thiết kế giả lập và chênh lệch chính sách trả kết quả. Các ngày giả lập vốn còn hàng, trong một cửa hàng. Kết quả đo khả năng phục hồi lượng bán bị giấu. [Bảng kết quả và bản ghi lần chạy](Ket-qua/ml-12-phuc-hoi.md).
