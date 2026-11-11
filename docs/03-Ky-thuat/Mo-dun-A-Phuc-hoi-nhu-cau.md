# Mô-đun A: Phục hồi nhu cầu của ngày đã qua

> **Trạng thái:** thiết kế. `FRESYN-ml/src/fresyn_ml/recovery/__init__.py` rỗng. Việc so sánh ba phương pháp, ràng buộc "kết quả ≥ lượng đã bán" và cách kiểm chứng bằng giả lập hết hàng là **[Kế hoạch]** của nhóm. Công thức tổng quát, cách xử lý trường hợp đặc biệt và quy tắc thời gian cụ thể là **[Đề xuất]**.

## 1. Mô-đun này làm gì

Khi một mặt hàng hết giữa ngày, sổ bán hàng chỉ ghi được phần đã bán trước lúc hết. Mô-đun A ước lượng **cả ngày hôm đó khách muốn mua bao nhiêu**, gồm cả phần bị bỏ lỡ.

Vì sao cần: nếu coi lượng bán là toàn bộ nhu cầu, mô hình dự báo sẽ học từ những con số thấp hơn thực tế, đề xuất nhập ít, hàng lại hết sớm, và dữ liệu kỳ sau tiếp tục thấp. Hiện tượng lượng bán chỉ cho biết mức thấp nhất của nhu cầu gọi là **nhu cầu bị che khuất** (*censored demand*):

```
lượng bán = min(nhu cầu, lượng hàng có thể bán)
```

Vị trí mã dự kiến: `FRESYN-ml/src/fresyn_ml/recovery/`. Kết quả của A là đầu vào của [Mô-đun B](Mo-dun-B-Du-bao-nhu-cau.md) và là dữ liệu của màn hình [Phân tích hết hàng](Giao-dien-nguoi-dung.md#43-phân-tích-hết-hàng).

## 2. Đầu vào và đầu ra

**Đầu vào:** với mỗi mặt hàng và mỗi ngày, 24 giá trị theo giờ của hai đại lượng.

| Đại lượng | Trường trong FreshRetailNet-50K | Kiểu | Ghi chú |
|---|---|---|---|
| Lượng bán theo giờ | `hours_sale` | 24 số thực | Đã chuẩn hóa, xem [Pipeline học máy, mục 10](Pipeline-hoc-may.md#10-giới-hạn-khi-diễn-giải-dữ-liệu-chuẩn-hóa). |
| Trạng thái hết hàng theo giờ | `hours_stock_status` | 24 số nguyên 0 hoặc 1 | `1` là hết hàng (đã xác minh, xem bên dưới). **Chỉ tin cờ trong khung giờ bán 6 đến 21.** |
| Số giờ hết hàng, khung `[6,22)` (chỉ số giờ 6 đến 21) | `stock_hour6_22_cnt` | Số nguyên | Dùng để nhận ra ngày còn hàng cả khung giờ bán. |

> **Đã xác minh ngày 11/11/2026 trên mẫu 50 chuỗi của một cửa hàng:** `1` là hết hàng. Tổng cờ `1` ở chỉ số giờ 6 đến 21 khớp `stock_hour6_22_cnt` ở 4.850/4.850 dòng; hiểu ngược lại (`0` là hết hàng) chỉ khớp 158 dòng. Kết quả chỉ chắc cho snapshot và mẫu này, chưa chắc cho POS khác. Xem [Kiểm tra chất lượng dữ liệu](../02-Du-lieu/Kiem-tra-chat-luong-du-lieu.md).
>
> **Chỉ dùng cờ trong khung giờ bán.** Khoảng 45% dòng có cờ `1` ở giờ 22, và trên tệp mẫu hai chuỗi, cờ `1` cũng nhiều ở 0 đến 5 giờ trong khi lượng bán ở các giờ đó gần như bằng không. Nhiều khả năng đó là giờ đóng cửa hoặc không theo dõi, không phải hết hàng thật. Nếu A đọc cả 24 cờ, nó sẽ phục hồi nhu cầu cho các giờ không bán. Cần kiểm lại trên cả mẫu 50 chuỗi; xem [Rà soát hợp đồng dữ liệu](../02-Du-lieu/Ra-soat-hop-dong-du-lieu.md#5-phản-biện-và-đề-xuất-sửa).

Với tệp CSV của cửa hàng, các cột tương ứng theo [Đặc tả CSV đầu vào](../02-Du-lieu/Dac-ta-CSV-dau-vao.md) (đề xuất 0.1, chưa duyệt).

**Đầu ra:** một dòng cho mỗi mặt hàng và mỗi ngày.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| Lượng quan sát | Số ≥ 0 | Tổng lượng bán cả ngày, giữ nguyên từ dữ liệu. |
| Lượng phục hồi | Số ≥ lượng quan sát, hoặc thiếu | Ước lượng nhu cầu cả ngày. Cùng đơn vị với lượng bán. |
| Có bị che khuất | Đúng/sai | Ngày đó có giờ hết hàng không. |
| Phương pháp | Chuỗi | Cách đã dùng, gồm cả cách dự phòng. |

Ngày không có giờ hết hàng nào: lượng phục hồi bằng lượng quan sát.

## 3. Ba phương pháp

Nhóm dự kiến so sánh ba cách rồi chọn một cho ứng dụng.

### 3.1. Tỷ lệ tích lũy theo giờ

Đây là cách trong ví dụ túi rau, và là phương pháp nên viết đầu tiên vì đơn giản, dễ kiểm tra bằng tay.

**Ý tưởng:** mỗi mặt hàng có một **nhịp mua trong ngày**: giờ nào chiếm bao nhiêu phần lượng mua cả ngày. Nhịp này học từ những ngày còn hàng cả ngày. Với một ngày bị hết hàng, ta biết lượng bán trong các giờ còn hàng và biết các giờ đó thường chiếm bao nhiêu phần của cả ngày, từ đó suy ra cả ngày.

**Công thức [Đề xuất]:**

```
lượng phục hồi = (lượng bán trong các giờ còn hàng) ÷ (tổng tỷ trọng của các giờ còn hàng)
```

**Ví dụ 1, hết hàng từ một giờ trở đi.** Bán được 30 túi rồi hết lúc 16 giờ. Theo nhịp mua, các giờ trước 16 giờ chiếm 75% cả ngày.

```
30 ÷ 0,75 = 40 túi
```

Lượng quan sát là 30, phần ước lượng bị bỏ lỡ là 10, lượng phục hồi là 40.

**Ví dụ 2, hết hàng ngắt quãng.** Hết hàng từ 10 đến 12 giờ, có hàng lại, rồi hết hẳn từ 19 giờ. Các giờ còn hàng bán được 32 túi. Theo nhịp mua, 10 đến 12 giờ chiếm 8% và từ 19 giờ chiếm 12%, nên các giờ còn hàng chiếm 80%.

```
32 ÷ 0,80 = 40 túi
```

*(Các con số là giả định để minh họa.)*

Công thức tổng quát ở trên xử lý được cả hai trường hợp, không cần giả định hàng chỉ hết một lần vào cuối ngày.

### 3.2. LightGBM theo giờ

Huấn luyện một mô hình dự đoán lượng bán của một giờ từ các đặc điểm của giờ đó (giờ trong ngày, thứ trong tuần, mặt hàng, lượng bán các giờ còn hàng lân cận), chỉ học trên các **giờ còn hàng**. Sau đó dùng mô hình ước lượng lượng bán cho các giờ hết hàng. Lượng phục hồi cả ngày là tổng lượng bán thật ở giờ còn hàng và lượng ước lượng ở giờ hết hàng.

So với cách 3.1, cách này có thể phản ánh nhịp mua thay đổi theo thứ, khuyến mãi hay mặt hàng, nhưng khó kiểm tra bằng tay hơn. Danh sách đặc trưng cụ thể chưa chốt.

### 3.3. Phương pháp đối chứng của tác giả bộ dữ liệu

Dùng phương pháp phục hồi trong bài báo và kho mã của tác giả FreshRetailNet-50K làm mốc so sánh. Xem [Tài liệu tham khảo](../99-Ghi-chu/Tai-lieu-tham-khao.md). Kho mã đó có giấy phép riêng cần kiểm tra trước khi dùng lại mã.

## 4. Ràng buộc và trường hợp đặc biệt

| Quy tắc hoặc trường hợp | Xử lý |
|---|---|
| **Lượng phục hồi ≥ lượng quan sát.** [Kế hoạch] | Sau khi tính, lấy giá trị lớn hơn giữa kết quả và lượng quan sát. Đây là ràng buộc cứng, phải có bài kiểm thử. |
| Có lượng bán trong một giờ được đánh dấu hết hàng | Có thể xảy ra khi hàng hết giữa giờ. Vẫn tính lượng bán đó vào lượng quan sát. Ràng buộc trên bảo đảm kết quả không thấp hơn. |
| Giờ có lượng bán bằng 0 nhưng còn hàng | **Không** coi là hết hàng. Lượng bán bằng 0 tự nó không chứng minh kệ trống. Chỉ tin trạng thái hết hàng. |
| Các giờ còn hàng chiếm tỷ trọng rất nhỏ | Phép chia cho một số gần 0 cho kết quả phóng đại. Dưới một ngưỡng tỷ trọng (chưa chốt), không phục hồi ngày đó. Xem mục 7. |
| Ngoài giờ mở cửa | Bộ dữ liệu đếm giờ hết hàng trong khoảng 6 đến 22 giờ. Giờ mở cửa của cửa hàng Việt Nam chưa biết. Tạm chỉ xét các giờ có trong khoảng mà dữ liệu coi là giờ bán. |

## 5. Quy tắc thời gian

Nhịp mua theo giờ là một thống kê tính từ nhiều ngày. Nếu tính nó từ toàn bộ lịch sử, nhu cầu phục hồi của một ngày sẽ phụ thuộc vào những ngày **sau** ngày đó, tức là vi phạm [quy tắc thời gian](Pipeline-hoc-may.md#4-quy-tắc-thời-gian) khi con số này được dùng trong backtest.

**[Đề xuất]** Khi phục hồi ngày D, nhịp mua chỉ tính từ các ngày **trước D**. Lợi ích của quy tắc đơn giản này: nhu cầu phục hồi của một ngày không đổi dù sau này có thêm dữ liệu, nên một bảng nhu cầu phục hồi dùng được cho mọi mốc giả lập mà không lo rò rỉ.

Hệ quả: những ngày đầu của lịch sử có ít hoặc không có ngày trước đó để học nhịp mua. Chúng dùng cách dự phòng ở mục 7.

Quy tắc tương tự áp dụng cho cách 3.2: mô hình theo giờ dùng để phục hồi ngày D chỉ được học từ dữ liệu trước D. Huấn luyện lại cho từng ngày thì tốn, nên có thể huấn luyện theo từng mốc (ví dụ mỗi tuần một lần), miễn là mô hình dùng cho ngày D không thấy dữ liệu từ D trở đi.

## 6. Độ bất định và cách kiểm chứng

**Nhu cầu phục hồi là ước lượng, không phải số đo.** Những lượt mua bị bỏ lỡ không để lại giao dịch, nên trên ngày hết hàng thật không có đáp án để đối chiếu. Mọi nơi dùng con số này (biểu đồ, nhãn huấn luyện, chi phí mô phỏng) phải giữ được thông tin "đây là ước lượng" qua cột "có bị che khuất".

**Cách kiểm chứng [Kế hoạch]**, chi tiết ở [Kế hoạch đánh giá](../04-Thuc-nghiem/Ke-hoach-danh-gia.md): lấy những ngày còn hàng cả ngày, giả vờ hết hàng từ một giờ nào đó, giấu phần bán sau giờ đó, rồi xem mô-đun A phục hồi sát lượng bán thật đến đâu. Mã giả lập đặt ở `fresyn_ml.evaluation`.

Giới hạn của cách kiểm chứng này, đã được nhóm ghi nhận: kết quả có thể lạc quan, vì ngày hết hàng thật có thể có sức mua khác ngày thường (hàng hết chính vì hôm đó đông khách hơn).

**Bài kiểm thử phần mềm tối thiểu** (khác với đánh giá mô hình):

- Ví dụ 1 và ví dụ 2 ở mục 3.1 ra đúng 40.
- Ngày không hết hàng: lượng phục hồi bằng lượng quan sát.
- Mọi dòng đầu ra có lượng phục hồi ≥ lượng quan sát.
- Bài "cắt tương lai": xóa dữ liệu từ ngày D trở đi không làm đổi nhu cầu phục hồi của các ngày trước D.

## 7. Khi không đủ dữ liệu

| Tình huống | Cách dự phòng [Đề xuất] |
|---|---|
| Mặt hàng chưa có ngày nào còn hàng cả ngày trước ngày D | Dùng nhịp mua chung của cả cửa hàng (hoặc của nhóm hàng nếu dữ liệu có nhóm). |
| Cửa hàng cũng chưa có ngày nào như vậy | Không phục hồi. Lượng phục hồi bằng lượng quan sát, đánh dấu phương pháp là "không phục hồi". |
| Ngày hết hàng gần như cả ngày | Không phục hồi, để trống lượng phục hồi. Ngày này không dùng làm nhãn huấn luyện cho B. |
| **Tệp không có trạng thái hàng theo giờ** | **[Đề xuất]** Giữ ba trạng thái hết hàng: có, không, chưa biết. Khi không có tín hiệu, ngày đó là "chưa biết", **không** xếp ngầm vào nhóm không che khuất. A không phục hồi được ngày đó: lượng phục hồi để trống và cờ che khuất để trống, kèm cảnh báo `missing_stockout_signal`. B vẫn chạy được trên lượng bán quan sát, và giao diện báo rõ rằng gợi ý chưa tính phần nhu cầu bị bỏ lỡ. Không tự suy ra hết hàng từ các giờ bán bằng 0. Cách này theo ERD đề xuất và Data Contract; thay cho cách tạm trước đây (coi mọi ngày là không che khuất), vì cách đó che giấu việc thiếu tín hiệu. Chờ nhóm duyệt ([quyết định 4](../02-Du-lieu/Ra-soat-hop-dong-du-lieu.md#3-mười-quyết-định-backend-và-ml-cần-thống-nhất)). |
| Tệp chỉ có lượng bán theo ngày, không có theo giờ | Như trên: không chạy được A, cảnh báo `missing_hourly_sales`. |

## 8. Vấn đề còn bỏ ngỏ

- Ý nghĩa giá trị 1 của `hours_stock_status` (kiểm tra ở tuần 1).
- "Ngày tương đồng" để học nhịp mua là những ngày nào: mọi ngày còn hàng trước đó, hay chỉ những ngày cùng thứ, cùng loại ngày (thường, cuối tuần, lễ). Bắt đầu với mọi ngày, tách nhỏ hơn nếu dữ liệu đủ.
- Ngưỡng tỷ trọng tối thiểu để còn phục hồi.
- Phương pháp nào trong ba cách được chọn cho ứng dụng. Phụ thuộc kết quả thực nghiệm.
- Cửa hàng Việt Nam ghi nhận hết hàng thế nào. Phụ thuộc [Khảo sát cửa hàng](../06-Lo-trinh/Khao-sat-cua-hang.md).
- Có báo khoảng bất định cho nhu cầu phục hồi không (hiện chỉ trả một con số).
