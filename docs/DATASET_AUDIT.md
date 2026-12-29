> Bản lưu ngày 24/12. Xem [dữ liệu và kết quả hiện tại](SHUTTLE.md) trước khi lập kế hoạch thu thêm.

# Kiểm kê dữ liệu ngày 24/12/2026

**Kết luận** — Có thể thử YOLO11n-Pose ngay khi có một clip đánh đơn được phép sử dụng. Chưa đủ dữ liệu để huấn luyện bộ phân đoạn pha của kit, đo sai số di chuyển hoặc đánh giá tiến bộ cá nhân.

## Đã kiểm tra trên máy

| Hạng mục | Hiện trạng | Ý nghĩa |
|---|---|---|
| datasets/raw | Một smoke.mp4, 480 × 640, 15 khung, 1 giây | experiments/smoke.py lặp ảnh bus.jpg. Bản original trong results/browser trùng từng byte. Loại cả video kết quả và CSV suy luận khỏi tập nhãn chuẩn. |
| storage, coach.db, datasets/processed | Không có video tải lên, 0 bản ghi videos, chưa có dữ liệu dẫn xuất nghiên cứu | Chưa có buổi nào để so sánh. |
| datasets/annotations | clips, sources, courts, players, rallies đều chỉ có tiêu đề | 0 video đăng ký, 0 buổi, 0 pha, 0 nhãn người và sân. |
| models | yolo11n-pose.pt có SHA-256 khớp README | Có thể chạy suy luận trước khi cân nhắc tinh chỉnh. |
| Badminton_Training_Kit | data trống, clips.csv và rallies.csv trống. reference có 2 joblib, 2 CSV và 2 JSON | Mới có mô hình, bảng tổng hợp và cách chia tập tham chiếu. Chưa tái lập huấn luyện. |
| knowledge_base | Không có tài liệu đã nhập | Danh sách URL trong sources.txt cần được thẩm định riêng. |

## Làm theo thứ tự

### 1. Thử nghiệm một clip

- [ ] Quay thử một đoạn liên tục khoảng 2–5 phút, 720p/30 FPS nếu thiết bị hỗ trợ. Đây là đề xuất cho lần thử đầu. Quay cố định, thấy cả bốn góc sân đơn, chân hai người, vài pha nhanh và cả khoảng nghỉ. Giữ bản gốc, không ghép highlight.
- [ ] Đặt tệp ở datasets/raw/S01_C01.mp4. Ghi nguồn, mã quyền sử dụng và thời hạn lưu vào sources.csv. Dùng mã ẩn danh. Không ghi thông tin cá nhân hay tài liệu đồng ý vào Git. Các CSV annotations hiện được Git theo dõi nếu thêm vào commit.
- [ ] Ghi video_id, session_id, file tương đối từ datasets/ và split vào clips.csv. Ghi rõ nếu clip được cắt từ một bản dài, kèm mã bản gốc và thời điểm cắt trong sổ dữ liệu. Các bản 480p, 540p hoặc giảm FPS của cùng nguồn phải ở cùng tập.
- [ ] Chạy từ badminton-ai-coach sau khi có tệp, dùng thư mục kết quả mới.

```powershell
.\.venv\Scripts\python.exe -m ai.detection.pose datasets/raw/S01_C01.mp4 results/S01_C01 --device cpu --max-frames 150
```

Kiểm tra phát hiện người ở nửa sân xa, người ngoài sân và vị trí chân. Bỏ giới hạn khung để kiểm tra đầy đủ các pha. Nếu mất chân do khung hình hoặc góc quay, cần sửa cách quay trước khi thu thêm.

### 2. Gán nhãn theo mục tiêu

| Mục tiêu | Nhãn hiện có cần điền | Phần nên bổ sung |
|---|---|---|
| Hiệu chuẩn | courts.csv theo thứ tự trái xa → phải xa → phải gần → trái gần, chọn near/far | Ghi các giao điểm vạch sân độc lập có tọa độ thực để kiểm tra phép chiếu. Không dùng lại bốn điểm vừa khớp để báo sai số. |
| Theo dõi | players.csv chứa hai ID cố định, hộp bao, điểm chân, cờ che khuất | Thống nhất quy tắc điểm tiếp đất, xử lý bật nhảy, mờ và mất dấu. Gán dày trên một số pha trọn vẹn, giữ timestamp gốc. Dùng cùng khung để so sánh đáy hộp với mắt cá. |
| Pha cầu | rallies.csv chứa toàn bộ khoảng chơi [start_s, end_s) tính từ đầu clip | Chốt quy ước bắt đầu khi vợt chạm cầu giao và kết thúc khi cầu chết quan sát được. Đánh dấu uncertain=1 khi không chắc. Không bỏ sót pha vì kit xem phần còn lại là nghỉ. |
| Quãng đường, tốc độ | Quỹ đạo đã kiểm tra thủ công | Bổ sung tọa độ chuẩn theo mét, cách đo và khoảng thời gian hợp lệ. Kiểm tra bằng đường đi có mốc đo độc lập. Nếu chỉ có nhãn 2D và cùng phép chiếu, phải công bố giới hạn sai số hiệu chuẩn. |
| Hồi vị, thắng/thua, pose | Chưa có mẫu riêng | Chỉ khi đánh giá các mục này mới cần vùng cơ sở, mốc bắt đầu và trở lại, nhãn kết quả pha hoặc khớp tay chân và độ nhìn thấy. Không suy ra kỹ thuật từ pose 2D. |

### 3. Chuẩn bị huấn luyện và đánh giá

- [ ] Thu ít nhất 3 buổi độc lập cho train, val, test theo điều kiện của train_rally.py. Đây là mức tối thiểu để chạy mã. Mỗi tập cần còn cả cửa sổ chơi và nghỉ sau khi lọc đoạn không chắc chắn. Mỗi clip cần ít nhất một pha. Khi có thêm dữ liệu, đa dạng hóa sân, ánh sáng, người chơi và mức che khuất. Để riêng một set chưa dùng điều chỉnh tham số để kiểm tra chạy dài.
- [ ] Kiểm tra ID duy nhất, tệp tồn tại, không trùng nguồn giữa các tập, mốc trong thời lượng clip, không chồng lấn, hộp và tọa độ trong ảnh. Cho hai người gán độc lập một phần rồi đối chiếu bất đồng trước khi khóa bộ kiểm thử.
- [ ] Chọn datasets/annotations làm bản nhãn chính. Kit đọc CSV theo thư mục chạy. Khi xuất sang kit, chuyển đường dẫn file cho đúng vị trí video. Không ghi đè nhãn chính. train_rally.py cần ffmpeg.exe trong PATH, hiện máy chỉ có thư viện dùng qua PyAV. Tạo môi trường riêng theo requirements.txt của kit do phiên bản NumPy, pandas, scikit-learn và joblib đều khác môi trường ứng dụng.
- [ ] Báo cáo số buổi, clip, số pha, phút chơi/nghỉ và tỷ lệ mất dấu theo tập. Tách F1 phân loại cửa sổ của kit khỏi F1 ghép mốc đầu/cuối theo dung sai thời gian đã chốt trước. Đo sai số thời gian, vị trí, quãng đường và tốc độ theo pha. Không dùng tập test để chọn tham số.

### 4. Dữ liệu tham chiếu và mở rộng

- BFMD — fetch_bfmd.py yêu cầu 12 cặp meta/box, hiện có 0/24 JSON. reference/matches.csv tổng hợp 12 trận, 1.058 pha, 32.838 mẫu. Các số này thuộc bản tham chiếu. train_gap.py dự đoán dịch chuyển ngắn theo hộp bao và báo sai số pixel, chưa đánh giá quãng đường theo mét.
- ShuttleSet — chưa có shuttle.zip. reference/shuttle_split.csv liệt kê 44 trận chia 30/7/7. train_zone.py kỳ vọng 104 set để dự đoán vùng tiếp theo từ sự kiện đánh cầu. Chỉ cần tải khi tái lập thí nghiệm này, sau khi kiểm tra điều kiện sử dụng.
- Lịch sử — lưu mã người chơi ẩn danh ổn định qua nhiều buổi, ngày quay, phía sân, thời gian chơi hợp lệ, phiên bản nhãn và cấu hình phân tích. Cần ít nhất hai buổi của cùng người để thử so sánh, nên có nhiều tuần để kiểm tra xu hướng.
- RAG — chuẩn bị tài liệu huấn luyện đã kiểm chứng có tác giả, phiên bản, trang, quyền sử dụng. Tạo bộ câu hỏi Việt/Anh kèm bằng chứng dự kiến, trường hợp thiếu dữ liệu và kiểm thử cách ly người dùng. Không dùng số liệu tham chiếu của kit làm thành tích cá nhân.
