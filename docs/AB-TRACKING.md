# Theo dõi A/B và cầu · 29/12/2026

## Xem kết quả

Mở video đã gắn nhãn (`results/assessment/tracked.mp4`), bảng tọa độ (`results/assessment/trajectory.csv`) hoặc báo cáo (`results/assessment/report.json`). Các tệp kết quả nằm trên máy phát triển. Mẫu dùng lại dự đoán đã lưu của clip demo_kapal.mp4, 1280 × 720, 30 fps. Đã loại 15 khung cận cảnh đầu khỏi dữ liệu người chơi của bản mẫu trước khi làm mượt và xuất lại 638 khung. Đây là bước duyệt riêng cho mẫu. Với video mới, hãy cắt cảnh quay ngoài sân trước khi tải.

1. Chọn Video mới, nhập tên, chọn khung thấy đủ sân. Bấm góc sân đơn theo thứ tự trái xa, phải xa, phải gần, trái gần.
2. A xanh bắt đầu gần máy, B cam bắt đầu xa. Chọn người đại diện cho tài khoản để theo dõi tiến bộ. Khi đổi sân, thêm mốc đổi giữa hai pha rồi lưu và tính lại. Chưa có nhận dạng lại tự động qua cảnh cắt. Báo cáo cũ cần lưu và tính lại để có hai bộ số liệu.
3. Mở kết quả, chuyển A/B, chọn pha hoặc toàn phiên. Bản đồ xoay nửa sân xa về cùng hướng nhìn với người gần. CSV A_x_m đến B_y_m giữ tọa độ sân cố định. Cờ observed, interpolated và missing phân biệt quan sát, nội suy và mất dấu.
4. Mở phần chi tiết để rà mốc đánh, bắt đầu di chuyển, điểm chạm sàn và các khoảng thiếu. Tỷ lệ dữ liệu hợp lệ tính theo thời gian sử dụng được trong pha, có thể gồm nội suy. Dấu gạch ngang nghĩa là chưa có số đo.
5. Chọn hai phiên đã xong để đối chiếu. Cần so cùng người, bài tập và độ dài pha tương đương. AI Coach tra cứu theo từ khóa trong báo cáo cá nhân. Chưa tích hợp LLM, RAG hoặc giáo án.

## Bằng chứng và giới hạn

| Phép kiểm | Kết quả | Phạm vi |
|---|---|---|
| YOLO11n-Pose và ByteTrack, IoU ≥ 0,5 với khung BFMD | Gần 613/623 (98,4%), xa 571/623 (91,7%) | Một clip, đo tỷ lệ khung tham chiếu khớp, chưa đo độ chính xác 17 khớp |
| Tình huống khung hai người chồng nhau | Gần 89/90, xa 76/90 | Dấu hiệu người xa dễ bị che |
| Theo dõi ID | IDF1 ràng buộc theo nửa sân 0,9548, 2 lần đổi ID thô | Chưa kiểm chứng đổi sân tự động |
| TrackNetV3 | 596/638 khung có tọa độ (93,4%) | Chưa có nhãn tâm cầu thủ công để đo sai số pixel |
| Mốc đánh trên clip | 18/24 khớp trong ±3 khung | Mất cầu khung 608–611, bỏ sót cú cuối |
| ExtraTrees trên quỹ đạo BFMD trận 01, 10–12 | F1 đánh 0,862 và chạm sàn 0,816 | Chỉ đo sự kiện theo thời gian, chưa đo sai số tọa độ của toàn hệ thống |

Đối chiếu kiểm tra tracking (`results/assessment/tracking.json`), mốc khớp (`results/shuttle/alignment.json`), [chia tập và F1](../models/events.json) và [nguồn dữ liệu](SHUTTLE.md). Clip đã được dùng khi phát triển quy tắc giảm tốc cuối pha. Không suy rộng một lần khớp khung 619 thành tỷ lệ chính xác trên trận mới.

Trong pha 0,533–20,667 giây, A đi 48,10 m với tốc độ 2,421 m/s, B đi 44,984 m với tốc độ 2,272 m/s. Thời gian hợp lệ lần lượt 98,7% và 98,3%. Trước khi loại cảnh cận, bộ lọc đã kéo lệch vị trí đầu pha của B và cho 45,612 m. Chưa có quãng đường chuẩn độc lập.

Ở 20,633 giây, điểm rơi đã duyệt được chiếu xuống (1,878 m, 10,930 m), phía trái giữa sân A. Mốc đánh cuối 20,333 giây lấy từ nhãn tham chiếu. Trong 0,300 giây, khoảng cách từ chân A tới điểm rơi ước tính tăng từ 2,50 lên 3,75 m. Vị trí chân có nội suy. Nên xem lại hướng di chuyển trước cú đánh. Chưa đủ bằng chứng để kết luận phản ứng chậm, sai kỹ thuật hay ngoài tầm với.

## Ưu tiên tiếp theo

- [ ] Quay nhiều trận đơn ở sân, ánh sáng và góc máy khác nhau. Tách tập theo trận và người trước khi tinh chỉnh. Video dọc hai người cùng phía chỉ phù hợp kiểm tra phát hiện người.
- [ ] Gán nhãn tâm cầu, trạng thái khuất, cú đánh, khung chạm sàn và tọa độ thật. Đo tỷ lệ phát hiện trong ngưỡng pixel, sai số điểm rơi theo mét và tỷ lệ bỏ sót theo tốc độ.
- [ ] Gán ID xuyên suốt, 17 khớp và chân trụ ở các đoạn che khuất, đổi sân. Đo IDF1 không ràng buộc, số đổi ID, sai số chân và quãng đường theo đoạn chuẩn.
- [ ] Phát hiện cắt cảnh tự động, ngắt làm mượt ở biên cảnh và thử xử lý vùng người xa ở độ phân giải cao. So với bản hiện tại trên tập giữ riêng.

## Chạy lại trên máy này

Từ thư mục badminton-ai-coach, chạy trong PowerShell. Lệnh review_session ghi lại bản mẫu trong results/assessment từ dữ liệu dự đoán đã lưu và video gốc.

~~~powershell
.\.venv\Scripts\python.exe -m experiments.check_demo
.\.venv\Scripts\python.exe -m experiments.review_session
.\.venv\Scripts\python.exe -m pytest -q
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start-local.ps1
~~~

Nếu muốn đưa bản mẫu chưa có chủ vào tài khoản cục bộ, đăng ký trước rồi thay EMAIL và VIDEO_UUID bằng thông tin đã xác minh. Lệnh này gán quyền sở hữu một lần.

~~~powershell
.\.venv\Scripts\python.exe -m backend.claim --demo "EMAIL" VIDEO_UUID
~~~
