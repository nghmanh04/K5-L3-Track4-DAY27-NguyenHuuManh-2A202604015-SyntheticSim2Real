# Phản tư và khai báo sử dụng AI · Lab Day 27

## 1. Khai báo sử dụng công cụ AI

- Công cụ: OpenAI Codex trong workspace dự án.
- AI đã đọc tài liệu và mã nguồn (bỏ qua RULES.md theo yêu cầu), cài đặt các hàm CP1–CP5, sửa B1–B4, thiết kế `build_v2_recipe`, chạy lệnh kiểm tra và soạn báo cáo từ kết quả thực nghiệm. Đây là bài làm có hỗ trợ AI đáng kể, không khai báo là tự làm hoàn toàn.
- Các số đo trong báo cáo lấy từ pipeline có sẵn và dữ liệu sinh theo MSHV 2A202604015; không sửa thư viện, test, bộ sinh hay grader. Không có Release Pack E1–E5 trong workspace nên không khẳng định điểm chính thức trên bộ đó.

## 2. Kiểm chứng độc lập

Kiểm chứng bằng bộ test và grader được cung cấp sẵn, độc lập với mã AI viết trong `starter/`. Ví dụ: hộp `[30, 50, 10, 20]` phải có diện tích 0, không phải 600; IoU hai hộp rời nhau phải bằng 0. Test B2 giúp phát hiện lỗi nhân hai chiều âm thành diện tích dương. Với B4, 9 mẫu có y=1, p=0.85 và 1 mẫu có y=1, p=0.05 cho ECE = 0.9×0.15 + 0.1×0.95 = 0.23; lấy trung bình đều hai bin sẽ sai thành 0.55.

`evaluate.py` chạy lại các hàm trên P1/P2 và trả 70/70 điểm công khai, thay vì đọc các JSON kết quả để chấm. Điều này kiểm tra được mã chạy thật nhưng chưa chứng minh tổng quát trên dữ liệu ẩn. Các phép kiểm tra được Codex thực thi; tài liệu này không khẳng định học viên đã tự thực hiện chúng bằng tay.

Bài học rút ra từ thí nghiệm là phải phân biệt số lượt mẫu với thông tin độc lập, kiểm tra riêng ca hiếm và nhóm bảo vệ, và chọn tham số trên dữ liệu thật. Trước khi triển khai vẫn cần tập test thật độc lập theo cảnh, kiểm thử vòng kín và theo dõi báo động giả.
