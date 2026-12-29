# Badminton AI Coach · Yêu cầu sản phẩm

## Người dùng và mục tiêu
Người chơi đơn quay bằng máy cố định muốn xem lại di chuyển của chính mình, tìm các pha cần tập và theo dõi thay đổi giữa các buổi. Người dùng chọn người chơi gần hoặc xa, xác nhận bốn góc sân đơn và chỉnh ranh giới pha. Khi đổi sân cần xác nhận lại phía người chơi.

## Luồng và tiêu chí nghiệm thu
1. Trang giới thiệu dẫn đến đăng ký, đăng nhập, hồ sơ và đăng xuất. Người dùng B không thể đọc, sửa hay tải video và kết quả của A, kể cả khi biết ID.
2. Tổng quan và tải lên hiển thị dữ liệu đã lưu. Video sai định dạng, độ phân giải, FPS hoặc thời lượng bị từ chối và dọn tệp. Trang trạng thái thể hiện chờ, chạy, hoàn tất hoặc lỗi. Có thể thử lại khi lỗi.
3. Hiệu chuẩn sân nhận bốn góc theo thứ tự, từ chối tứ giác suy biến, kiểm tra phép chiếu tại các điểm chuẩn độc lập. Cho phép xem và chỉnh người chơi. Phân tích trận và phát lại pha đồng bộ với timestamp gốc.
4. Tính quãng đường, tốc độ trung bình theo thời gian hợp lệ, quãng đường từng pha, quỹ đạo, độ phủ, bản đồ nhiệt, tỷ lệ trái/phải và trước/sau theo góc nhìn người chơi, thời gian về vùng cơ sở. Công bố kích thước lưới, định nghĩa vùng, bộ lọc, tỷ lệ mất dấu và đơn vị. Khoảng thiếu dài được loại và báo rõ.
5. Lịch sử phát lại trận và từng pha. So sánh hai buổi theo mét/phút thi đấu, phân phối thời lượng pha và chỉ số theo nhóm pha tương đương. Tiến độ tuần/tháng có cỡ mẫu và thời lượng. Không suy ra tiến bộ chỉ từ mức tăng, không chia cho 0.
6. Theo dõi cầu theo PTS, lưu pixel và điểm tin cậy, cho phép sửa vị trí chạm sàn và xác nhận pha hụt. Đo chênh lệch khoảng cách từ chân đến điểm rơi giữa hai mốc được xác nhận. Ghi rõ nội suy và thiếu dữ liệu.

7. Lưu phiên bản mô hình, chất lượng theo dõi và điều kiện quay cho từng lần phân tích. Cảnh báo khi hai buổi không tương đương.
8. Đánh giá theo mốc đối thủ đánh và thời điểm bắt đầu di chuyển do người dùng xác nhận. Chỉ tính độ trực tiếp khi không mất dấu. Giữ nhãn Uncertain khi chưa đủ bằng chứng chuyên môn.

## Phạm vi và dữ liệu
Theo tài liệu nghiên cứu nội bộ, đầu vào mục tiêu là một set đơn quay cố định nhìn rõ toàn sân. Bắt đầu với clip ngắn vài pha ở 720p. Đơn vị phân tích là một pha cầu. Hệ thống đề xuất ranh giới để người dùng xác nhận hoặc sửa. Ngoài MVP có trận nhiều set, chấm kỹ thuật từ pose 2D và lấy mẫu thích ứng. Chỉ phân nhóm thắng/thua khi có nhãn tin cậy.

Mỗi nhận xét phải dẫn về pha cầu, khoảng thời gian và số đo gốc. Chỉ báo thời gian trở lại vùng chuẩn bị khi đã định nghĩa vùng và mốc bắt đầu tin cậy. Không mặc định tâm sân luôn là vị trí tối ưu. Lịch sử cá nhân thuộc phạm vi bàn giao. AI Coaching và RAG được loại theo yêu cầu. Lưu phiên bản cấu hình, cách tính chỉ số và các mốc pha đã sửa để so sánh các buổi tương thích và dẫn nguồn đúng phiên bản.

Giao diện tham khảo [V-SKOR](https://apps.apple.com/vn/app/v-skor/id6844883483?l=vi). Ưu tiên video, thao tác xem chậm, thẻ số liệu và điều hướng dưới trên điện thoại. Không đưa tính năng cộng đồng hoặc tính điểm trực tiếp vào MVP.

Bản cục bộ phục vụ nghiên cứu. Chưa hỗ trợ đôi, camera di động, phân loại kỹ thuật hoặc chẩn đoán chấn thương. Tệp cũ chỉ được gán qua công cụ quản trị cục bộ.

## Phân tích A/B · 29/12/2026
A và B cố định theo vị trí ban đầu. Chủ tài khoản chọn bên riêng. Khi đổi sân, cập nhật video, CSV và chỉ số theo mốc. Mỗi người có mốc đánh và phản ứng riêng. Xem [quy ước và giới hạn](docs/AB-TRACKING.md).
