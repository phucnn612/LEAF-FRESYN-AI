# Mô-đun B: Dự báo nhu cầu của ngày mai

Từ nhu cầu đã phục hồi (kết quả của [mô-đun A](Mo-dun-A-Phuc-hoi-nhu-cau.md)), ngày trong tuần, lịch lễ, khuyến mãi và đặc điểm mặt hàng, hệ thống dự báo nhu cầu ngày mai bằng **LightGBM hồi quy phân vị**.

Thay vì đưa ra một con số duy nhất, mô hình đưa ra nhiều mức. Ví dụ "phân vị 80%" là mức mà nhu cầu thực tế dự kiến không vượt quá trong khoảng 80% trường hợp tương tự. Nhờ vậy mỗi mặt hàng có thể chọn mức nhập thận trọng hay mạnh tay tùy chi phí.
