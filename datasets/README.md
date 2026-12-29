# Dữ liệu

Lưu video được phép sử dụng trong raw/, bản dẫn xuất trong processed/. Không commit video, thông tin nhận diện hay giấy tờ cá nhân. Dùng mã ẩn danh trong annotations/sources.csv. Ghi nhận quyền, nguồn và thời hạn lưu. Bộ kit ở thư mục bên cạnh được giữ độc lập.

- clips.csv và rallies.csv dùng cùng tên cột với Badminton_Training_Kit. file là đường dẫn tương đối từ datasets/. Gán train, val hoặc test theo session_id, không tách cùng buổi vào nhiều tập. Chuẩn bị ít nhất ba buổi độc lập, mỗi tập có thời gian nghỉ và chơi.
- Mốc pha tính bằng giây từ khung đầu, đoạn [start_s, end_s), không chồng lấn. uncertain là 0 hoặc 1.
- Khung hình bắt đầu từ 0, pixel từ góc trên trái. courts.csv đi từ trái xa theo chiều kim đồng hồ trên sân đơn. player_side là near hoặc far.
- players.csv lưu ID người ổn định do người gán nhãn xác nhận, hộp bao, điểm tiếp đất và occluded 0/1. Để trống khi không quan sát được. Không dùng detection trong CSV dự đoán làm ID thật.
- smoke.mp4 chỉ là kiểm thử kỹ thuật từ ảnh ví dụ, loại khỏi mọi tập huấn luyện và đánh giá.
