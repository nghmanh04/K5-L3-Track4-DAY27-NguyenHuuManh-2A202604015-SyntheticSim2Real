# Báo cáo Lab Day 27 · Dữ liệu tổng hợp và Sim-to-Real cho ca hiếm

- **MSHV:** 2A202604015
- **Họ và tên:** Nguyễn Hữu Mạnh
- **Lớp (L3/L4):** L3

## 1. Dự đoán

Ghi trước khi chạy pipeline và xem số đo trên dữ liệu cá nhân.

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Chia theo khung thay vì cảnh? | Recall đêm mưa tăng giả vì model gặp đặc trưng của cùng cảnh ở train và val. |
| 2 | Trộn gen_pool chưa kiểm chứng? | Nhiễu nhãn khiến lợi ích đêm mưa nhỏ hoặc giảm; ban ngày có thể giảm precision/F1 do ngưỡng lệch. |
| 3 | Oversample 24 khung lên 15 lần? | Không tương đương 360 mẫu độc lập; trọng số lớn làm ESS thấp và không thêm cảnh mới. |
| 4 | DR rộng hay khớp log thật? | Targeted DR tốt hơn vì sửa đúng thang đo, dịch tâm và dropout; DR rộng phá tín hiệu phân lớp. |
| 5 | Tăng alpha lên 85%? | Cần theo dõi cả F1, precision và recall day_clear; recall riêng có thể che báo động giả. |

## 2. Kiểm toán ban đầu và rò rỉ cảnh (CP1)

- Chia đúng theo cảnh: Recall `day_clear` **97,22%**, `night_rain` **65,00%**, macro Recall **89,72%**. Overall Recall **91,18%** trên 612 mẫu che khuất ca hiếm; riêng day_clear đã chiếm 360 mẫu, night_rain chỉ có 120 mẫu.
- Chia sai theo khung: Recall đêm mưa **86,36%**, optimism gap **+21,36 điểm phần trăm**. Có 216 cảnh chung và toàn bộ 432 khung val thuộc cảnh đã xuất hiện ở train. Chia honest và `group_scene_split` đều có 0 cảnh chung.
- Các khung cùng cảnh có đặc trưng nền và điều kiện thu nhận tương tự. Model có thể tận dụng dấu hiệu cảnh, khiến phép đo không còn mô phỏng cảnh mới. Xem [biểu đồ CP1](../results/fig_cp1_slices.png).

## 3. Phễu làm sạch dữ liệu AI sinh và cỡ mẫu hiệu dụng (CP2–CP3)

| Giai đoạn | Số mẫu | Nhận xét |
|---|---:|---|
| gen_pool ban đầu | 640 | Chưa được xem là nguồn nhãn tin cậy. |
| Loại thiếu vật / lệch hộp / vật ma | 72 / 72 / 73 | Tổng loại 217, còn 423 (66,09%). Mỗi mẫu chỉ tính vào nguyên nhân đầu tiên. |
| Kiểm tay | Giữ 37 trong 60 mẫu audit | Precision sạch 100%, recall loại bẩn 100%, nhiễu dư 0% trên tập audit này. |
| Loại rò rỉ val / gần trùng nội bộ | 19 / 80 | Còn 324; chống rò rỉ trước rồi so tham lam với các mẫu đã giữ. |
| Chọn mẫu giàu thông tin | 140 | Dành quota tối thiểu mỗi lớp, sau đó ưu tiên xác suất gần 0,5. |
| Oversample đêm mưa ×15 | ESS **215,27** | So với 852 lượt danh nghĩa; 852 mẫu độc lập trọng số 1 có ESS 852. |

ESS chỉ khoảng 25,27% số lượt danh nghĩa: lặp mẫu không tạo cảnh mới và tổng bình phương trọng số tăng nhanh. Đây là chỉ số theo trọng số, chưa tính thêm tương quan giữa khung cùng cảnh, nên không diễn giải thành số cảnh độc lập đã được chứng minh. Đối chứng oversample vẫn tăng Recall đêm mưa lên 83,33%, nhưng thấp hơn trộn sạch ở cùng tổng trọng số.

Lưu ý triển khai: CP3 xuất thống kê tập 140 mẫu; CP5 của pipeline có sẵn dùng **toàn bộ 324 mẫu gen đã làm sạch**, ghép với 407 mẫu sim thích nghi. Không gán nhầm kết quả CP5 cho tập 140 mẫu. Xem [phễu CP3](../results/fig_cp3_funnel.png).

## 4. Thu hẹp khoảng cách Sim-to-Real (CP4)

Làm sạch 420 mẫu sim: loại 9 mẫu NaN/Inf, 4 mẫu outlier, giữ **407**. Ước lượng từ log thật chưa gán nhãn: `dropout_p = 0,219866` (21,99%), `mean_l2_gap = 9,328155`.

| Cấu hình | Recall night_rain | Recall day_clear | F1 day_clear |
|---|---:|---:|---:|
| real_only | 65,00% | 97,22% | 96,42% |
| raw_sim (đã bỏ glitch, chưa DR) | 68,33% | 48,33% | 55,59% |
| wide_dr | 76,67% | 95,56% | 95,82% |
| targeted_dr | 96,67% | 94,44% | 92,39% |

Sim có nhãn đúng nhưng sai thang đo và dịch tâm, làm head học trọng số/ngưỡng khó chuyển sang log thật, thể hiện rõ ở suy giảm ban ngày của raw_sim. Targeted DR chuẩn hóa từng kênh, căn chỉnh mean/std của phần tín hiệu còn hoạt động, rồi mới áp dropout. Nếu thống kê cả các số 0 trước khi dropout, phương sai bị thu hẹp hai lần.

Targeted DR tăng Recall đêm mưa **28,33 điểm phần trăm** so với raw_sim trong thí nghiệm này. Wide DR dùng dropout 78% và jitter 3,4 nên làm mất tín hiệu phân lớp: kém targeted DR 20 điểm phần trăm ở ca mục tiêu. Đổi lại targeted DR đơn nguồn làm F1 ban ngày giảm 4,03 điểm phần trăm, cho thấy vẫn phải chọn tỷ lệ và kiểm tra nhóm bảo vệ. Xem [ablation CP4](../results/fig_cp4_sim_dr.png).

## 5. Quyết định tỷ lệ trộn, hiệu chuẩn ngưỡng và bàn giao det-v2 (CP5)

Tổng ngân sách trọng số luôn bằng số mẫu train thật. Với alpha > 0, nguồn thật có tổng trọng số `(1-alpha)B`, nguồn tổng hợp có `alpha B`, tránh lợi thế giả do tăng ngân sách.

| Alpha | Recall night_rain | Recall day_clear | F1 day_clear | Hợp lệ tại ngưỡng 0,5 |
|---|---:|---:|---:|---|
| 0 | 65,00% | 97,22% | 96,42% | Có |
| 0,10 | 93,33% | 95,56% | 94,77% | Có |
| 0,20 | 96,67% | 95,00% | 93,70% | Có, được chọn |
| 0,30 | 96,67% | 95,00% | 93,70% | Có |
| 0,45 | 96,67% | 91,67% | 90,66% | Không |
| 0,65 | 98,33% | 89,44% | 87,74% | Không |
| 0,85 | 100,00% | 83,89% | 81,40% | Không |

Chọn **alpha* = 0,20**; hòa Recall với 0,30 thì ưu tiên alpha nhỏ. Ngưỡng bảo vệ F1 là **92,4187%**, Recall là **93,2222%** (baseline trừ 4 điểm phần trăm). Loại 0,45; 0,65; 0,85 do vi phạm cả hai ràng buộc.

| Đối chứng cùng ngân sách (ngưỡng 0,5) | Recall night_rain | F1 day_clear |
|---|---:|---:|
| v1, alpha = 0 | 65,00% | 96,42% |
| Trộn bừa chưa lọc, alpha = 0,30 | 63,33% | 75,14% |
| Oversample thật ×15 | 83,33% | 96,44% |
| Lọc + targeted DR, alpha = 0,20 | 96,67% | 93,70% |

Hiệu chuẩn chọn ngưỡng **0,65**: FPR ban ngày **4,44%**, F1 đêm mưa **97,44%**, Recall đêm mưa **95,00%**. ECE **0,041008**, đo trên xác suất nên không thay đổi chỉ vì dịch ngưỡng quyết định.

**Giới hạn quan trọng của ứng viên bàn giao:** `candidate_v2.json` lưu chỉ số sau hiệu chuẩn: precision day_clear 95,24%, Recall 88,89%, F1 91,95%. So với v1, Recall giảm **8,33** và F1 giảm **4,46 điểm phần trăm**, vượt mức bảo vệ 4 điểm. `select_mix_ratio` bảo vệ ở ngưỡng 0,5, còn `calibrate_decision_threshold` chỉ ràng buộc FPR, nên việc chọn alpha hợp lệ không bảo đảm ứng viên sau hiệu chuẩn hợp lệ. Giữ kết quả pipeline nguyên bản, bàn giao như ứng viên cần kiểm định; chưa đề xuất phát hành. Bước sau phải chọn alpha/ngưỡng đồng thời với đầy đủ ràng buộc F1, Recall và FPR trên dữ liệu thật độc lập.

Tập test trộn ảnh sinh là thước đo lệch: alpha 0,65 có Recall trên tập bẫy **96,30%**, cao hơn **90,12%** tại alpha 0,20, nhưng F1 ban ngày thật giảm từ 93,70% xuống 87,74%. Tập bẫy còn dùng lại mẫu thuộc kho huấn luyện tổng hợp và không đại diện môi trường vận hành. Dùng nó làm cổng phát hành sẽ khuyến khích tỷ lệ quá cao. Xem [đường cong CP5](../results/fig_cp5_mixing.png).

| Lỗi | Vị trí và sửa | Hậu quả nếu giữ nguyên |
|---|---|---|
| B1 | `audit.optimism_gap`: leaky trừ honest | Đảo dấu mức thổi phồng, đọc sai rò rỉ. |
| B2 | `label_trust.box_area`: chặn từng chiều về >= 0 | Hai chiều âm tạo diện tích dương, sai IoU và giữ nhãn lỗi. |
| B3 | `sim_adapt.channel_mean_std`: mean/std theo axis=0, chặn std >= 1e-6 | Thống kê chung mọi kênh phá căn chỉnh miền. |
| B4 | `mixing.expected_calibration_error`: trọng số n_bin/N | Bin thưa bị coi ngang bin đông, báo sai ECE. |

Thử thách mở `build_v2_recipe` đã cài: làm sạch gen, khử rò rỉ/gần trùng, làm sạch sim và targeted DR, thử riêng từng nguồn và nguồn ghép, chọn alpha/ngưỡng bằng real val với bảo vệ F1 và Recall day_clear sau khi áp ngưỡng. Hàm trả trọng số, bias và threshold; dùng mục tiêu F1 đêm mưa có phạt ECE nhẹ. Đây là công thức riêng được grader gọi, không thay thế luồng `run.py all` có sẵn và không dùng dữ liệu test để chọn tham số.

## 6. Đối chiếu dự đoán và đề xuất cho Buổi 13

1. Đúng: frame split thổi Recall đêm mưa từ 65,00% lên 86,36%, cùng bằng chứng 216 cảnh bị chia qua hai tập.
2. Đúng về hướng rủi ro: trộn bừa đưa Recall đêm mưa xuống 63,33%, F1 ban ngày xuống 75,14%. Đối chứng này ghép cả gen chưa lọc và sim chưa DR nên chưa cô lập được riêng tác động nhiễu nhãn gen; cần ablation riêng nếu kết luận nhân quả cho từng nguồn.
3. Đúng: ESS 215,27 so với 852 lượt, không có lượng thông tin tương đương mẫu mới. Thí nghiệm nhân trọng số cho toàn bộ khung night_rain train, không mặc định số lượng luôn đúng 24 như câu hỏi minh họa.
4. Đúng: targeted DR đạt Recall đêm mưa 96,67%, wide DR 76,67%. Kết quả cá nhân real_only 65,00% cao hơn khoảng 18–42% mô tả tham chiếu; báo số đo thực tế, không thay bằng con số tham khảo.
5. Đúng: alpha 0,85 đạt Recall đêm mưa 100% nhưng F1 ban ngày chỉ 81,40%, Recall 83,89%. Ngoài tỷ lệ trộn, hiệu chuẩn ngưỡng cũng cần kiểm tra lại nhóm bảo vệ.

Buổi 13: replay log thật mới theo cảnh, tách tập test chưa dùng chọn tham số; đo precision/Recall/F1/FPR/ECE theo từng lát cắt và khoảng tin cậy theo cảnh. Kiểm tra vòng kín trong đêm mưa về bỏ sót vật cản, báo động giả và tác động phanh/dừng; kiểm định đồng thời nhóm ban ngày ở ngưỡng phát hành. Chỉ qua cổng khi cả hiệu năng ca hiếm và bảo vệ nhóm cũ đều đạt, sau đó shadow/canary và chuẩn bị rollback về v1.

## 7. Tái lập và xác minh

- Python 3.12.10, numpy 2.4.6, matplotlib 3.11.2, pytest 8.4.2; cài từ requirements.lock với kiểm tra hash.
- `python run.py gen-data`, `python run.py check CP0`, `python run.py test`, `python run.py all`, `python evaluate.py`, `python run.py submit-check` là các lệnh tái lập; trên máy hiện tại dùng `.venv/Scripts/python.exe`.
- 25 test công khai đạt; pipeline CP1–CP5 đạt; grader công khai **70/70** trên P1/P2, gồm thử thách mở. Đây không phải điểm chính thức H1–H5/E1–E5. Chưa có Release Pack để xác minh E1–E5; không làm thêm phần bonus stretch.
- Mã, 7 JSON bắt buộc, 4 PNG và báo cáo được nộp; dữ liệu cá nhân, môi trường ảo và score_public.json không đưa lên Git theo SUBMISSION.md.
