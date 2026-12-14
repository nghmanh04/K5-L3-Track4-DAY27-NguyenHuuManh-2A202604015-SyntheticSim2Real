# Phản tư và khai báo sử dụng AI · Lab Day 27

## 1. Khai báo sử dụng công cụ AI

- Công cụ: OpenAI Codex.
- Phạm vi hỗ trợ: đọc và phân tích mã nguồn; viết các hàm CP1–CP5, sửa B1–B4 và xây dựng `build_v2_recipe`; thực thi kiểm thử và soạn báo cáo theo kết quả chạy. Phần mã và báo cáo này có sử dụng nội dung do AI tạo.
- Số liệu lấy từ pipeline của bài lab với MSHV 2A202604015. Thư viện, bộ sinh dữ liệu, test và grader được giữ nguyên.

## 2. Kiểm chứng độc lập

Mã được đối chiếu bằng bộ test và grader có sẵn của bài lab. Hai ví dụ kiểm tra cụ thể:

- B2: hộp `[30, 50, 10, 20]` có chiều rộng và chiều cao âm nên diện tích phải bằng 0. Cần chặn từng chiều trước khi nhân để tránh kết quả sai 600.
- B4: với 9 mẫu y=1, p=0.85 và 1 mẫu y=1, p=0.05, ECE đúng là `0.9×0.15 + 0.1×0.95 = 0.23`. Trung bình đều hai bin cho 0.55 là sai vì bỏ qua số mẫu mỗi bin.

Các lệnh kiểm tra do Codex thực thi: 25 test công khai đạt; `evaluate.py` chạy lại mã trên P1/P2 và trả 70/70. Kết quả này chưa xác nhận khả năng tổng quát trên H1–H5 hoặc Release Pack E1–E5.

Bài học rút ra từ thí nghiệm là phải phân biệt số lượt mẫu với thông tin độc lập, kiểm tra riêng ca hiếm và nhóm bảo vệ, và chọn tham số trên dữ liệu thật. Trước khi triển khai vẫn cần tập test thật độc lập theo cảnh, kiểm thử vòng kín và theo dõi báo động giả.
