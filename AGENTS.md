# Badminton AI Coach

## Quy ước phát triển
- Đọc README.md, PRD.md, ROADMAP.md và mã liên quan trước khi sửa. Giữ nguyên Badminton_Training_Kit ở thư mục bên cạnh.
- Mã và chú thích bằng tiếng Anh, giải thích quyết định bằng tiếng Việt. Giữ đường chạy CPU. Không thêm dịch vụ trả phí khi chưa được duyệt.
- Tách logic thị giác khỏi HTTP. Không xử lý toàn bộ video trong request. Dùng biến môi trường cho bí mật. Không commit dữ liệu cá nhân, video, trọng số hay kết quả suy luận.
- Mọi thay đổi cần kiểm thử phù hợp, cập nhật checklist và nhật ký gồm lệnh chạy, kết quả, giới hạn. Không điền số đo không có bằng chứng.
- Chưa cho phép triển khai công khai khi thiếu phân quyền theo người dùng.

## 2026-12-24 · Tuần 1
- Windows, i7-12700H 20 luồng, RAM khoảng 16 GB, RTX 3050 Ti Laptop 4 GB, driver 572.16. Python 3.13.15, Node 22.21.1. Dùng PyTorch CPU. Máy thiếu Docker Engine và FFmpeg CLI nên dùng PyAV, SQLite và tác vụ nền cục bộ để kiểm thử.
- Tạo monorepo, tài liệu thiết kế, mẫu dữ liệu, YOLO11n-Pose CLI, FastAPI, Next.js, cấu hình Compose. Dùng PTS để đồng bộ thời gian và ghi kết quả tạm để tránh công bố tệp đang ghi.
- Chạy các lệnh mục Xác minh và build trong README. 9 bài pytest đạt, Ruff, TypeScript, Next production build và schema PGlite với pgvector đạt. Celery đã chạy với broker bộ nhớ. Compose v2.39.4 config --quiet đạt với 5 dịch vụ.
- Kiểm thử Chrome 1280 × 720 và 390 × 844. Upload clip tạo từ bus.jpg của Ultralytics, kiểm tra metadata, chạy pose, tải MP4 và CSV. Giải mã được 15 khung, CSV có 60 lượt phát hiện và 62 cột, mốc cuối khớp 0,933333 giây. Đây là ảnh lặp, không phải kết quả nghiên cứu cầu lông.
- Còn thiếu Docker Engine, kiểm thử Redis và PostgreSQL trong Compose, CUDA, video đơn có nhãn và đánh giá sai số. Chưa có tài khoản, tracking, homography, rally, so sánh hay RAG. Lệnh khởi chạy cục bộ và Compose nằm trong README.md.

## 2026-12-24 · Đối chiếu nghiên cứu và giao diện
- Đã đọc docs/Nghiên cứu.docx, cập nhật PRD và ROADMAP. Phân tích theo pha, thử clip ngắn trước một set. Mỗi nhận xét cần kiểm chứng qua video và chỉ số. Giữ lịch sử tiến bộ và RAG trong lộ trình mở rộng.
- Giao diện tham khảo V-SKOR với điều hướng dưới trên điện thoại, video là trọng tâm và tốc độ phát tùy chọn. Xem lại toàn bộ MP4 đã xử lý, chưa có ranh giới pha hay số liệu theo người. Khuyến nghị 720p, giữ giới hạn kỹ thuật của API.
- Đã chạy npm.cmd --prefix frontend test và kiểm tra Chrome 1280 × 720, 390 × 844 trên dữ liệu thử nghiệm riêng. Video tải thành công, đổi playbackRate sang 0,5 và đóng hộp thoại được. Xem README để chạy lại.

## 2026-12-24 · Kiểm kê dữ liệu
- Đọc CSV, đối chiếu script của kit, giải mã smoke.mp4, kiểm tra bảng videos ở chế độ chỉ đọc và đối chiếu SHA-256 của trọng số. Chưa có video cầu lông hay nhãn thực nghiệm. Xem docs/DATASET_AUDIT.md để thu và kiểm tra dữ liệu. Không thay đổi dữ liệu hoặc tải bộ ngoài.

## 2026-12-28 · Huấn luyện thử
- Hai video được phép huấn luyện. Đồng bộ khung 15–637 của demo_kapal với BFMD 01, tạo 200 hộp trên 100 ảnh học và nhãn khớp tự động. Tách riêng clip dọc có hai người cùng phía. Đã chạy lại hai Random Forest trong results/kit28.
- Học nhánh phân loại rồi tọa độ YOLO11n-Pose bằng CPU. Giữ bản gốc mặc định. Xem docs/TRAINING_PILOT.md để tái lập, chạy thử và đọc giới hạn. Cùng pha, 477/523 khung ngoài mẫu học khớp hai hộp ở IoU ≥ 0,5. Chưa có test pose độc lập hoặc nhãn khớp người duyệt.
- Chạy python -m pytest -q (13/13), ruff check ai backend tests experiments, thử API với POSE_CONFIG và cơ sở dữ liệu tạm. Chrome kiểm tra trình duyệt nhãn và xuất TXT hai dòng 56 trường. Video đối chiếu giải mã được 638 khung. Cần đo tracking, sai số mét và pha trước khi tích hợp nhận xét.

## 2026-12-29 · Tích hợp phân tích trận và đường cầu
- Đã triển khai xác thực, phân quyền, nhận video cũ qua backend.claim, hiệu chuẩn, theo dõi người và cầu, pha, điểm rơi có xác nhận, so sánh và tiến độ. Bỏ AI Coaching và RAG theo yêu cầu.
- Xem docs/SHUTTLE.md để tái lập thử nghiệm. Chạy python -m experiments.check_demo trên máy này. Kết quả khung 619 dựa vào quy tắc phụ cuối clip, khung 610 từ nhãn BFMD. Không đưa hai mốc này vào mã suy luận.
- Chạy python -m pytest -q đạt 22/22, ruff check ai backend tests experiments, npm.cmd --prefix frontend test và run build, node frontend/scripts/schema.mjs, compose config --quiet. Đã thử Chrome trên dữ liệu riêng, 390 px và desktop, phát lại, chọn sân, chỉnh mốc, hồ sơ và so sánh bằng hai bản cùng video.
- Kiểm tra 638 khung MP4 xuất lại với vị trí đã duyệt. Chạy start-local.ps1 hai lần, localhost:3000 và /health trả HTTP 200. Chưa có Docker Engine, kiểm thử CUDA hay đo sai số điểm rơi trên các buổi độc lập. Không công bố dữ liệu cá nhân, kết quả MP4, CSV hay báo cáo có ảnh khi chưa có quyền.

- Đã tạo Word và 7 slide trong results/shuttle, kiểm tra tệp và kích thước slide. Thử backend.snapshot trên QA, phục hồi 3 video, 2 báo cáo và 0 phiên đăng nhập, từ chối khi checksum sai.

## 2026-12-29 · Đối chiếu tám mô-đun theo yêu cầu thay thế
- Gỡ nhánh Detection E1 và mã thử của đoạn gửi nhầm. Giữ ShuttleSet để làm dữ liệu ngữ cảnh. Đã đối chiếu 100 ảnh, 200 nhãn đề xuất đủ 17 điểm, chờ người duyệt. Không dùng làm ground truth.
- Chạy python -m ai.training.train_rallies, experiments.tracking_audit, experiments.recovery_meters, experiments.review_session và experiments.expert_agreement. Xem docs/MVP-8-MODULES.md. Không nâng bản pose thử, không bật RF tách pha mặc định, chưa xây RAG.
- Thêm bằng chứng hồi vị và độ trễ, lịch sử bản phân tích, cảnh báo khi so sánh. Chạy python -m pytest -q đạt 26/26, Ruff, npm.cmd --prefix frontend test và run build. Kiểm tra Chrome 390 px trên cơ sở dữ liệu riêng, xem đoạn minh chứng, mở mốc mất dấu, chọn RF và kiểm tra cảnh báo. Dịch vụ localhost trả 200 và API video không đăng nhập trả 401.

## 2026-12-29 · Giao diện di động và theo dõi hai người
- Cập nhật đăng nhập, tổng quan, tải video có tên, chọn sân, trạng thái, hồ sơ tay thuận, so phiên, báo cáo A/B, bản đồ và tra cứu theo từ khóa. Giữ cấu hình đổi sân thủ công. Loại 15 khung cận đầu của bản mẫu.
- Ruff, pytest 26/26, TypeScript, Next build đạt. Chrome 390×844 và 1280×800 trên SQLite tách biệt. Thử chọn sân, khởi chạy và hủy, xem báo cáo đã tính, so hai bản sao mẫu, chuyển B, tra cứu và lưu tay thuận. Không dùng hai bản sao để đánh giá tiến bộ. Local 3000 HTTP 200, 8000 /videos trả 401 khi chưa đăng nhập. Lệnh và giới hạn ở docs/AB-TRACKING.md.

## 29/12/2026 · Dọn tệp và bàn giao kỹ thuật
- Đã chuyển 42 mục cũ về results/_archive/2026-12-29 theo manifest.tsv. Đây là kho riêng của máy phát triển. Giữ storage, coach.db, dữ liệu, hai checkpoint thử, model đang dùng và bộ kit ngoài dự án. Đã gom nhật ký huấn luyện và công cụ về results/logs và results/tools.
- Đã dọn 17 thư mục cache hoặc thư viện báo cáo cài trùng và bản TrackNet giải nén khớp SHA-256 với mục trong results/shuttle/weights.zip. Đã thu hồi 149.942.748 byte. Giữ hai thư mục trống output và results/shuttle/ckpts.
- Bàn giao qua docs/BAN-GIAO.docx, docs/BAN-GIAO.pdf và docs/MODELS.sha256. Gói mã nguồn trong results/transfer không chứa trọng số nhị phân, bộ kit, dữ liệu phiên hoặc kho lưu trữ.
- Sau dọn, pytest -p no:cacheprovider -q đạt 26/26, ruff check --no-cache ai backend tests experiments và npm.cmd --prefix frontend test đạt. Chạy start-local.ps1, API xác nhận SQLite, web HTTP 200. Chưa thử cài sạch trên máy khác.

## Bàn giao kỹ thuật mở rộng · phiên bản 2
- Cập nhật docs/BAN-GIAO.docx và PDF 18 trang. Trang 12–16 mô tả push, clone, pull, cài mô hình và phục hồi dữ liệu. Bản cũ ở results/_archive/2026-12-29/docs.
- experiments/model_bundle.py hỗ trợ pack, install, verify theo docs/MODELS.sha256. Đã kiểm tra cài trên thư mục mới, cài lặp, từ chối tệp cục bộ khác hash và ZIP chứa đường dẫn ngoài danh sách. Không ghi đè trọng số cũ.
- Mã nguồn và mô hình nằm trong hai ZIP riêng tại results/transfer. Chưa commit, tạo remote hoặc gửi tệp lên GitHub. Không chia sẻ dữ liệu riêng theo mặc định.

## Dọn log và chuẩn bị GitHub
- Dọn 27 tệp .log cũ. Giữ dữ liệu huấn luyện, checkpoint, metadata, kết quả JSON và dữ liệu tài khoản tại máy. Các log cũ trong manifest lưu trữ đã được dọn.
- Chạy start-local.ps1 mặc định không xuất log ra đĩa. Khi cần, dừng dịch vụ rồi chạy powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start-local.ps1 -SaveLogs để lưu đầu ra và lỗi theo cổng tại results/logs.
- Đã thử cả hai chế độ. SQLite phản hồi, web HTTP 200, không còn tệp .log sau khi kiểm tra mặc định. pytest 26/26, Ruff, TypeScript và xác minh gói mô hình đạt. Giữ nguyên byte JSON của mô hình khi Git chuyển đổi kết thúc dòng để không sai SHA-256.
