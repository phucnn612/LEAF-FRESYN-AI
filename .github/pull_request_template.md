## Thay đổi gì

<!-- Một hai câu. PR này làm gì? -->

## Vì sao

<!-- Việc nào trong lộ trình, lỗi nào, hay quyết định nào dẫn tới thay đổi này? Ghi phase hoặc mã QĐ nếu có. -->

## Đã kiểm tra thế nào

<!-- Ghi lệnh đã chạy và kết quả, ví dụ: `python -m pytest` trong FRESYN-ml: 6 passed.
     Phần nào chưa kiểm tra được thì nói rõ là chưa. Không ghi "đã test". -->

## Ảnh hưởng tới mảng khác

<!-- Có đổi hợp đồng CSV, hợp đồng dữ liệu Backend–ML, API, hay cấu trúc bảng không? Nếu có, ai cần duyệt? -->

- [ ] Không đổi hợp đồng nào
- [ ] Có đổi, đã ghi rõ ở trên

## Tự kiểm

- [ ] Không có `.env`, secret, dữ liệu, mô hình, tệp nén hay `.DS_Store` trong PR
- [ ] Có bài kiểm thử cho thay đổi về logic, hoặc đã nêu lý do không có
- [ ] Nếu đụng tới phục hồi, đặc trưng, huấn luyện, backtest: không dùng dữ liệu tương lai
- [ ] Tài liệu liên quan đã được sửa trong cùng PR
- [ ] Tài liệu không ghi "đã xong" hay "đã kiểm chứng" cho thứ chưa có bằng chứng
