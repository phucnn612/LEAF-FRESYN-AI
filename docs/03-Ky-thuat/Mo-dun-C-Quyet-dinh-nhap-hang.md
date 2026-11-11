# Mô-đun C: Chọn lượng nhập theo chi phí

> **Trạng thái:** thiết kế. `FRESYN-ml/src/fresyn_ml/decision/__init__.py` rỗng. Mô hình tồn kho một kỳ (newsvendor), công thức α và việc người dùng tự đặt chi phí là **[Kế hoạch]** của nhóm. Cách tra trong dãy phân vị, các điều kiện kiểm tra và cách xử lý biên là **[Đề xuất]**. Quy tắc về tồn kho, giao hàng và quy cách đặt là **[Chưa quyết định]**.

## 1. Mô-đun này làm gì

Mô-đun C nhận dãy phân vị nhu cầu ngày mai từ [Mô-đun B](Mo-dun-B-Du-bao-nhu-cau.md) và hai chi phí do chủ cửa hàng đặt, rồi trả về **mức hàng nên có cho ngày mai**.

Đây là phép tính số học, không có mô hình học máy. Nó chạy mỗi lần người dùng xem hoặc đổi chi phí và phải trả kết quả tức thì.

Vị trí mã dự kiến: `FRESYN-ml/src/fresyn_ml/decision/`. Backend gọi mô-đun này ở endpoint gợi ý nhập và so sánh kịch bản (xem [Backend và API](Backend-va-API.md#44-gợi-ý-nhập)).

## 2. Đầu vào và đầu ra

**Đầu vào:**

| Tên | Kiểu | Đơn vị | Ý nghĩa |
|---|---|---|---|
| Dãy phân vị | Danh sách cặp (mức, giá trị), mức tăng dần | Giá trị cùng đơn vị với lượng bán | Dự báo nhu cầu ngày mai của một mặt hàng. |
| `c_d` | Số > 0 | Tiền trên một đơn vị bán | Chi phí cho một đơn vị **dư**: nhập về mà không bán được. |
| `c_t` | Số > 0 | Tiền trên một đơn vị bán | Chi phí cho một đơn vị **thiếu**: khách muốn mua mà không có hàng. |

**Đầu ra:**

| Tên | Kiểu | Ý nghĩa |
|---|---|---|
| α | Số trong khoảng 0 đến 1 | Mức phân vị được chọn. |
| Lượng nhập | Số ≥ 0, cùng đơn vị với lượng bán | Mức hàng nên có cho ngày mai. |
| Cảnh báo | Danh sách mã | Ví dụ `alpha_clamped` khi α nằm ngoài dãy phân vị. |

## 3. Công thức và vì sao đúng

### Bài toán

Gọi `q` là lượng nhập và `D` là nhu cầu ngày mai (chưa biết).

- Nếu nhập dư: số đơn vị dư là `max(q − D, 0)`, mỗi đơn vị tốn `c_d`.
- Nếu nhập thiếu: số đơn vị thiếu là `max(D − q, 0)`, mỗi đơn vị tốn `c_t`.

Mục tiêu là chọn `q` để chi phí kỳ vọng nhỏ nhất:

```
E[ c_d × max(q − D, 0) + c_t × max(D − q, 0) ]
```

Đây là bài toán tồn kho một kỳ, thường gọi là *newsvendor*: hàng nhập cho một ngày, bán không hết thì mất giá trị.

### Lời giải

Với hai chi phí dương, `q` tối ưu là phân vị của nhu cầu ở mức:

```
α = c_t / (c_t + c_d)
```

**Vì sao:** xét việc nhập thêm một đơn vị nữa khi đang ở mức `q`. Đơn vị đó bán được nếu nhu cầu vượt `q`, và khi đó tránh được một lần thiếu, lợi `c_t`. Nó bị dư nếu nhu cầu không tới `q`, và khi đó mất `c_d`. Nên nhập thêm chừng nào lợi kỳ vọng còn lớn hơn thiệt kỳ vọng. Điểm cân bằng là khi xác suất nhu cầu không vượt `q` bằng đúng `c_t / (c_t + c_d)`, tức `q` là phân vị ở mức α.

| Tình huống | α | Ý nghĩa |
|---|---|---|
| Thiếu đắt gấp ba dư (`c_t = 3 × c_d`) | 0,75 | Nhập nhiều hơn mức giữa, chấp nhận dư để ít hết hàng. |
| Hai chi phí bằng nhau | 0,50 | Nhập đúng mức giữa. |
| Dư đắt gấp ba thiếu (`c_d = 3 × c_t`) | 0,25 | Nhập ít hơn mức giữa, chấp nhận hết hàng để ít bỏ hàng. |

> **Lưu ý tránh nhầm:** 75% ở đây là mức phân vị để quyết định nhập. Con số 75% trong ví dụ túi rau là tỷ trọng lượng mua trước 16 giờ. Hai con số không liên quan đến nhau.

Hai nhận xét hữu ích khi lập trình và khi giải thích cho người dùng:

- **Lượng nhập chỉ phụ thuộc tỷ lệ giữa hai chi phí.** `c_d = 2.000, c_t = 6.000` cho cùng lượng nhập với `c_d = 1, c_t = 3`. Giá trị tuyệt đối chỉ ảnh hưởng tới tổng chi phí mô phỏng.
- **Đổi chi phí không đổi dự báo.** Dãy phân vị giữ nguyên, chỉ vị trí tra trong dãy thay đổi. Vì vậy không cần chạy lại mô-đun A hay B.

### Tra α trong dãy phân vị

Mô-đun B chỉ dự báo một số mức cố định (lưới phân vị), còn α có thể là số bất kỳ. **[Đề xuất]** nội suy tuyến tính giữa hai mức liền kề.

Ví dụ với số giả định. Dãy phân vị của một mặt hàng có: mức 0,65 là 37 túi, mức 0,70 là 38 túi, mức 0,75 là 40 túi.

- `c_d = 2.000, c_t = 6.000` → α = 6.000 ÷ 8.000 = 0,75 → trùng một mức trong lưới → **40 túi**.
- `c_d = 2.000, c_t = 4.000` → α = 4.000 ÷ 6.000 ≈ 0,667 → nằm giữa 0,65 và 0,70 → 37 + (0,667 − 0,65) ÷ 0,05 × (38 − 37) ≈ **37,3 túi**.

Nếu α thấp hơn mức nhỏ nhất hoặc cao hơn mức lớn nhất của lưới, lấy giá trị ở mức gần nhất và trả cảnh báo `alpha_clamped`. Không ngoại suy ra ngoài lưới, vì mô hình không dự báo vùng đó.

### Chi phí mô phỏng

Với màn hình so sánh kịch bản, mỗi ngày lịch sử có lượng nhập `q` (tính như trên từ phân vị backtest của ngày đó) và nhu cầu `D` của ngày đó. Chi phí của ngày là:

```
c_d × max(q − D, 0) + c_t × max(D − q, 0)
```

`D` là lượng bán nếu ngày đó còn hàng cả ngày, và là nhu cầu phục hồi nếu ngày đó có hết hàng. Hai nhóm ngày được cộng và báo cáo **riêng**, vì nhóm sau dựa trên ước lượng (xem [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md)). Hàm tính đặt ở `fresyn_ml.evaluation` để dùng chung cho nghiên cứu và ứng dụng.

Đây là chi phí **mô phỏng trên lịch sử**. Nó không phải số tiền tiết kiệm thật, và trên dữ liệu FreshRetailNet-50K nó không phải tiền thật theo bất kỳ nghĩa nào (xem [Pipeline học máy, mục 10](Pipeline-hoc-may.md#10-giới-hạn-khi-diễn-giải-dữ-liệu-chuẩn-hóa)).

## 4. Điều kiện phải kiểm tra

| Điều kiện | Vì sao | Khi vi phạm |
|---|---|---|
| `c_d > 0` và `c_t > 0`, đều là số hữu hạn | Nếu `c_t = 0` thì α = 0: thiếu hàng không tốn gì, nên không nhập gì. Nếu `c_d = 0` thì α = 1: dư không tốn gì, nên nhập vô hạn. Cả hai đều vô nghĩa với cửa hàng thật. Công thức chỉ đúng khi hai chi phí dương. | Từ chối, báo lỗi `cost_invalid`. Kiểm tra ở cả biểu mẫu, API và trong mô-đun. |
| Hai chi phí cùng đơn vị tiền và cùng tính trên một đơn vị bán | α là tỷ lệ, chỉ có nghĩa khi tử và mẫu cùng đơn vị. | Không kiểm tra tự động được. Giao diện phải ghi rõ đơn vị bên cạnh ô nhập. |
| Dãy phân vị không rỗng, mức tăng dần, giá trị không giảm và không âm | Nội suy cần dãy đơn điệu. | Lỗi nội bộ: mô-đun B phải bảo đảm điều này (xem [Mô-đun B, mục 6](Mo-dun-B-Du-bao-nhu-cau.md#6-suy-luận)). |
| α nằm trong khoảng của lưới | Không ngoại suy. | Lấy mức gần nhất, cảnh báo `alpha_clamped`. |
| Lượng nhập ≥ 0 | | Bảo đảm bởi điều kiện giá trị không âm. |
| Các phân vị được hiệu chỉnh | Công thức giả định "phân vị 75%" thật sự là mức mà 75% trường hợp không vượt. Nếu mô hình lệch, lượng nhập lệch theo. | Không kiểm tra được lúc chạy. Kiểm tra trong đánh giá mô hình (xem [Mô-đun B, mục 7](Mo-dun-B-Du-bao-nhu-cau.md#7-cách-kiểm-chứng)). |

**Bài kiểm thử phần mềm tối thiểu:**

- `c_t = 3 × c_d` cho α = 0,75. Hai chi phí bằng nhau cho α = 0,5.
- Hai ví dụ nội suy ở mục 3 ra 40 và khoảng 37,3.
- Nhân cả hai chi phí với cùng một số không đổi lượng nhập.
- Tăng `c_t` (giữ `c_d`) không bao giờ làm giảm lượng nhập.
- Chi phí bằng 0, âm hoặc không phải số bị từ chối.
- α ngoài lưới trả giá trị ở biên kèm cảnh báo.

## 5. Từ "mức hàng nên có" tới "lượng phải đặt"

Con số mô-đun C trả về là **mức hàng nên có trên kệ cho ngày mai**, trong mô hình một kỳ: mỗi sáng kệ trống, hàng nhập về bán trong một ngày. Cửa hàng thật có thể khác ở ba điểm. Cả ba **chưa được nhóm chốt** và **chưa được áp dụng** trong thiết kế:

| Điểm | Thực tế có thể là | Ảnh hưởng tới lượng đặt | Cần gì để xử lý |
|---|---|---|---|
| **Tồn kho hôm trước** | Một phần hàng hôm nay còn bán được ngày mai. | Lượng phải đặt thêm thấp hơn mức hàng nên có. | Số lượng tồn còn dùng được (đầu vào mới), và quy tắc hàng nào còn bán được sau mấy ngày. |
| **Thời gian giao hàng** | Đặt hôm nay, hai ngày sau mới có hàng. | Phải dự báo cho ngày hàng về chứ không phải ngày mai. | Thời gian giao theo mặt hàng hoặc nhà cung cấp, và dự báo xa hơn một ngày ở mô-đun B. |
| **Quy cách đặt hàng** | Chỉ đặt được theo thùng 10 kg hoặc theo bó. | Lượng đặt phải làm tròn theo quy cách. | Quy cách theo mặt hàng, và quy tắc làm tròn lên hay xuống. |

Không lập trình ba điểm này theo phỏng đoán. Cho tới khi nhóm chốt, API trả kèm trường `assumptions` nói rõ chúng chưa được áp dụng, và giao diện hiển thị điều đó (xem [Giao diện người dùng, mục 4.4](Giao-dien-nguoi-dung.md#44-gợi-ý-nhập)).

Khi thêm, cả ba nên là các bước riêng **sau** phép tra phân vị, để công thức lõi ở mục 3 không đổi.

## 6. Vấn đề còn bỏ ngỏ

- Ba điểm ở mục 5. Cũng có trong [Vấn đề còn bỏ ngỏ](../06-Lo-trinh/Van-de-con-bo-ngo.md).
- **Chủ cửa hàng ước tính `c_d` và `c_t` thế nào.** Hồ sơ chỉ nói người dùng tự đặt hoặc thử các kịch bản. Một cách hiểu thường gặp của bài toán newsvendor là: chi phí dư bằng giá vốn trừ đi số tiền thu hồi được khi bán giảm giá, chi phí thiếu bằng phần lãi mất đi (giá bán trừ giá vốn). Cách hiểu này **chưa được nhóm chốt** và cần kiểm tra với cửa hàng thật trong [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md), vì chi phí thiếu còn có thể gồm việc mất khách về lâu dài.
- Có hiển thị chi phí kỳ vọng của lượng nhập đề xuất không. Tính được gần đúng từ dãy phân vị, nhưng chưa có trong kế hoạch.
- Nội suy tuyến tính hay cách tra khác giữa các mức.
- Giá trị chi phí mặc định cho các kịch bản backtest trong `FRESYN-ml/configs/cost.yaml`. Kế hoạch đánh giá thử α từ 0,3 đến 0,9.
