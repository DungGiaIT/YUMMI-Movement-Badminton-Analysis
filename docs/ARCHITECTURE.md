# Kiến trúc và ERD

```mermaid
flowchart LR
 UI[Next.js] -->|HTTP| API[FastAPI]
 API -->|SQLAlchemy| DB[(PostgreSQL + pgvector)]
 API -->|stream| Files[(Local storage)]
 API --> Q[Redis]
 Q --> W[Celery worker]
 W --> DB
 W --> Files
 W --> CV[TrackNetV3 / YOLO11-Pose / ByteTrack / ExtraTrees]
```

Bản cục bộ dùng SQLite và tác vụ nền FastAPI, một tiến trình. Compose dùng PostgreSQL, pgvector và Redis. Mỗi tác vụ mang UUID video và mã phiên bản riêng. Cập nhật SQL có điều kiện để ngăn nhận hai lần. Tệp gốc nằm trong storage/{id}/original. Báo cáo đầy đủ nằm trong storage/{id}/{token}/. Chỉ chuyển active khi đã xuất xong. Chỉnh mốc sử dụng lại CSV, thay góc sân cần chạy lại theo dõi người. Mã băm trọng số được kiểm tra khi tính lại. Nếu phiên bản cũ thiếu mã băm thì chạy lại bước suy luận tương ứng. Mỗi lần thành công ghi một hàng training_sessions chứa cấu hình, tóm tắt và bằng chứng. Quỹ đạo và chỉ số từng pha nằm trong tệp theo token. API GET /videos/{id}/sessions chỉ trả các phiên bản của chủ sở hữu. Biểu đồ dùng bản thành công đang hoạt động cho mỗi video.

## ERD đang chạy

```mermaid
erDiagram
 ACCOUNTS ||--o{ LOGINS : opens
 ACCOUNTS ||--o{ OWNERSHIP : owns
 VIDEOS ||--o| OWNERSHIP : assigned
 VIDEOS ||--o| MATCH_ANALYSIS : tracks
 VIDEOS ||--o{ TRAINING_SESSIONS : revisions
```

SQLAlchemy trong backend/db.py là nguồn schema đang chạy. Login lưu mã băm phiên có hạn, mật khẩu băm Argon2. Trình duyệt dùng cookie HttpOnly và SameSite Strict. API kiểm tra origin của yêu cầu ghi từ trình duyệt. Các tuyến video truy vấn qua ownership. Trường settings và summary ở dạng JSON. Các tệp báo cáo lưu phiên bản cấu hình và mốc chỉnh. Tệp schema.sql là thiết kế mở rộng cũ, không chạy trực tiếp lên cơ sở dữ liệu này.

## API hiện tại

|Phương thức|Đường dẫn|Chức năng|
|---|---|---|
|POST|/auth/register, /auth/login, /auth/logout, /auth/profile|Tài khoản và phiên|
|GET|/auth/me|Hồ sơ hiện tại|
|POST|/videos/{id}/analysis|Kiểm tra hiệu chuẩn và xếp tác vụ|
|POST|/videos/{id}/cancel|Hủy theo mã tác vụ|
|GET|/videos/{id}/analysis/{name}|report.json, players.csv, shuttle.csv, trajectory.csv hoặc tracked.mp4|
|GET|/videos/{id}/frame?t=0, /videos/{id}/original|Ảnh JPEG theo giây hoặc bản gốc|
|GET|/progress?period=week|Đổi week thành month để xem theo tháng|
|DELETE|/videos/{id}|Xóa video và các phiên bản đã lưu|
|GET|/health|Loại database và phiên bản vector nếu có|
|POST|/videos?name=clip.mp4|Body là byte của tệp, trả 201 và metadata|
|GET|/videos|Danh sách giảm dần theo ngày tạo|
|POST|/videos/{id}/pose|202 khi đã nhận, 409 nếu trùng, 404 nếu không có quyền|
|GET|/videos/{id}/files/{filename}|Chỉ annotated.mp4, coordinates.csv hoặc run.json khi hoàn tất|

Riêng tuyến pose có chuỗi trạng thái uploaded → queued → running → complete. Lỗi gửi hàng đợi hoặc suy luận chuyển sang failed và cho gửi lại. Nếu worker bị dừng đột ngột, job có thể kẹt ở queued hoặc running. Cần cơ chế timeout và phục hồi trước khi triển khai.
