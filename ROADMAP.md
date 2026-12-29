# Checklist 8 tuần

## Tuần 1 · Nền tảng
- [x] Khảo sát phần cứng, giữ nguyên kit, tạo monorepo, môi trường Python và Node.
- [x] PRD, kiến trúc, ERD, schema đích, cấu hình Compose và pgvector.
- [x] Tổng quan, upload, metadata, thư viện, trạng thái, xuất MP4/CSV.
- [x] CLI YOLO11n-Pose CPU, cấu hình, mẫu nhãn, kiểm thử clip kỹ thuật.
- [ ] Chạy toàn bộ Compose trên Docker Engine và kiểm tra Redis thực.
- [x] Kiểm tra phát hiện trên một clip đơn đã được phép dùng.
- [ ] Thu thêm các buổi tự quay độc lập, có cả thời gian chơi và nghỉ.

## Tuần 2 · Người dùng và video
- [x] Thử huấn luyện YOLO11n-Pose trên 100 ảnh của một pha, xuất nhãn máy và công cụ duyệt.
- [ ] Xác nhận nhãn khớp và đo kết quả ngoài buổi huấn luyện trước khi thay mặc định.
- [x] Landing, đăng ký, đăng nhập, đăng xuất, hồ sơ, băm mật khẩu, phiên và bảo vệ CSRF.
- [x] Bảng ownership, công cụ gán dữ liệu cũ và kiểm thử truy cập chéo.
- [ ] Migration có phiên bản và kiểm tra nâng cấp PostgreSQL.
- [x] Tải theo luồng, trần dung lượng, hủy, xóa, tiến độ, cho chạy lại phân tích.
- [ ] Tự khôi phục tác vụ khi tiến trình bị dừng.
- [ ] Đánh giá detection và pose gần/xa trên tập validation.

## Tuần 3 · Hình học và lịch sử
- [x] Lịch sử video cục bộ và xem lại MP4 có khung xương, đổi tốc độ phát.
- [x] Chọn 4 góc, chọn người, lưu hiệu chuẩn và xử lý đổi sân.
- [x] Homography, kiểm tra chiếu ngược và độ lệch trục dọc tại hai chân cột lưới BFMD 01.
- [x] Lịch sử có phân trang, xem lại bản gốc và kết quả.

## Tuần 4 · Chuyển động
- [x] Lọc người ngoài sân, tracking hai người, ghi khoảng mất dấu và ID, đếm đổi ID trên pha mẫu.
- [x] Làm mượt theo timestamp, quy tắc khoảng trống, tổng quãng đường và tốc độ.
- [x] Quỹ đạo, nhiệt, độ phủ, phân bố và thời gian về vùng cơ sở.

## Tuần 5 · Phân tích trận
- [x] Gợi ý pha, sửa mốc, phát lại từng pha, xem bản đồ riêng từng pha.
- [x] So sánh hai buổi theo thời gian chơi và nhóm thời lượng pha.
- [x] Tiến độ tuần/tháng, xử lý thiếu dữ liệu, mô tả thay đổi trung lập.

## Tuần 6 · Đường cầu và điểm rơi
- [x] Tải TrackNetV3, xuất CSV và vệt cầu trên video.
- [x] Thu 36 tệp BFMD, huấn luyện và kiểm tra gợi ý cú đánh và chạm sàn.
- [x] Chỉnh mốc, sơ đồ điểm rơi và khoảng cách chân theo hai mốc.
- [ ] Đánh giá toàn bộ chuỗi trên video mới với nhãn điểm rơi do người duyệt.

## Tuần 7 · Đánh giá
- [x] Đối chiếu 8 mô-đun, chuyển trạng thái sang docs/MVP-8-MODULES.md.
- [x] So sánh theo cùng cấu hình tracking gần, xa và hộp chồng nhau. Giữ bản Pose gốc.
- [x] Huấn luyện RF tách pha trên BFMD, thử trên clip thật, giữ tùy chọn thử nghiệm.
- [x] Lưu phiên bản, chất lượng tracking, điều kiện quay và mốc phản ứng. Kiểm tra hồi vị và giới hạn khi thiếu dữ liệu.
- [x] Xuất hai phiếu độc lập và công cụ đồng thuận. Chưa có nhãn chuyên môn.
- [ ] So sánh vị trí từ đáy hộp bao và mắt cá YOLO-Pose trên cùng khung hình có nhãn. Đo sai số vị trí, quãng đường và tốc độ theo pha.
- [ ] Chọn baseline và thay đổi từng yếu tố. Thử 720p, 540p, 480p và 30, 15, 10, 5 FPS nếu phù hợp. Ghi cả kích thước tensor và số khung thật sự suy luận. 5 FPS là mức lấy mẫu thử nghiệm sau nhập video.
- [ ] Đánh giá mức phù hợp của nhận xét với người chơi hoặc huấn luyện viên và khả năng kiểm chứng qua video.
- [ ] Khóa tập test theo buổi, đo detection, keypoint, ID switches và sai số tọa độ.
- [ ] Đo F1 ranh giới pha theo dung sai công bố, kiểm tra ảnh hưởng của mất dấu.
- [ ] Đo CPU/CUDA, RAM/VRAM, thời gian xử lý, tối ưu và kiểm thử tích hợp.

## Tuần 8 · Bàn giao
- [x] Thử API, trình duyệt, phân quyền, báo cáo Word, lệnh khởi động và kiểm tra cấu hình Compose.
- [x] Phục hồi SQLite và tệp sang thư mục mới, phát hiện bản sao lỗi trên dữ liệu QA.
- [ ] E2E mới bằng Compose, kiểm thử PostgreSQL, Redis và phục hồi trên máy đích.
- [x] Chốt tài liệu, giới hạn, hướng dẫn vận hành, demo và slide bảo vệ.

## Kiểm chứng A/B · 29/12/2026
- [x] Giao diện theo mẫu, báo cáo và video A/B, thử đổi bên, tra cứu dữ liệu phiên.
- [ ] Đánh giá chéo sân và sai số điểm rơi, nhận dạng khi đổi sân, phát hiện cảnh cắt. Xem [checklist](docs/AB-TRACKING.md).
