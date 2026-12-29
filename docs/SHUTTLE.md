# Badminton AI Coach · Bàn giao 29/12/2026

## 01   Đọc pha cầu mẫu

Trong demo_kapal.mp4, người được chọn ở sân gần. Cầu chạm sàn khoảng 20,633 giây tại ô giữa bên trái, cách biên trái khoảng 1,88 m và cách cuối sân gần 2,47 m. Tọa độ toàn sân là (1,878 m, 10,930 m) tính từ góc trái xa. Đây là ước lượng theo bốn góc sân đơn.

Đối thủ đánh ở giây 20,333 theo nhãn BFMD. Trong 0,30 giây tiếp theo, khoảng cách từ chân người sân gần đến điểm rơi tăng từ 2,50 m lên 3,75 m. Người chơi tiếp tục tiến về lưới trong lúc cầu rơi phía sau bên trái. Chênh lệch khoảng 1,25 m cho thấy hướng di chuyển cuối pha khiến việc tiếp cận điểm rơi khó hơn.

Vị trí chân lúc cầu rơi được nội suy. Không thể xác định chắc chắn thời gian phản xạ, tầm với vợt, ý định hay lỗi kỹ thuật từ các số đo này. Video một góc không cho biết độ cao thật của cầu.

## 02   Cách kiểm tra trên ứng dụng

Mở http://localhost:3000 và đăng ký. Tải một clip đánh đơn quay cố định. Trong Lịch sử, chọn Phân tích sân. Tua đến khung thấy toàn bộ sân. Bấm góc trái xa, phải xa, phải gần, trái gần theo biên đơn. Chọn người sân gần hoặc xa và kiểm tra ngày quay.

Chọn Phân tích người và cầu. Trong báo cáo, bấm Kiểm tra ở mốc rơi gợi ý. Dấu đỏ cần kiểm tra, vòng vàng là phát hiện cầu. Tua từng hình đến lần chạm sàn đầu tiên rồi bấm chỉnh vị trí nếu cần. Có thể thêm điểm rơi thủ công khi không có gợi ý.

Chọn kết quả pha. Tua về lúc đối thủ đánh rồi dùng mốc đang xem. Nếu video mất dấu, xem lại đoạn trống. Chỉ đánh dấu cú đánh khi có bằng chứng. Xác nhận điểm rơi rồi Lưu và tính lại. Dấu xanh trên MP4 là điểm đã xác nhận.

Chỉnh ranh giới pha, thời điểm đổi sân và các lần mình đánh nếu muốn đo thời gian về vùng chuẩn bị. Chọn một pha để xem lại và đọc quỹ đạo. Trong Tiến độ, so sánh hai video theo mét mỗi phút đo được và nhóm thời lượng pha. Quãng đường tăng có thể do diễn biến trận.

## 03   Dữ liệu và kiểm thử

Đã tích hợp TrackNetV3 để theo dõi cầu, YOLO11n-Pose và ByteTrack để theo dõi hai người. Đã lấy 36 tệp JSON của 12 trận BFMD gồm quỹ đạo cầu dự đoán, mốc đánh và chạm sàn, hình học sân. Tọa độ cầu do máy tạo không phải nhãn chuẩn do người đo.

Đã huấn luyện ExtraTrees trên trận 02–07, chọn ngưỡng trên 08–09, kiểm tra trên 01 và 10–12. Ghép một đối một trong ±3 khung tại 30 Hz. Cú đánh khớp 3.348 trong 3.985 nhãn, có 3.783 đề xuất, F1 bằng 0,862. Chạm sàn khớp 269 trong 343 nhãn, có 316 đề xuất, F1 bằng 0,816. Các chỉ số này chỉ đo phân loại sự kiện trên quỹ đạo BFMD.

Trên clip mẫu, TrackNetV3 trả tọa độ ở 596/638 khung. Đây là tỷ lệ có kết quả. Có 18/24 cú đánh khớp. Mô hình bỏ sót cú cuối khi mất dấu ở khung 608–611. Mốc chạm sàn 619 khớp nhãn nhờ quy tắc giảm tốc cuối clip được bổ sung sau khi xem mẫu. Quy tắc này chưa được kiểm định độc lập.

Từ khung 15 đến 637, hộp người gần khớp 613/623 khung và người xa khớp 571/623 ở IoU từ 0,5. ID người gần thay đổi hai lần giữa các hộp khớp. Hai chân cột lưới BFMD lệch theo chiều dọc 0,054 m và 0,086 m so với đường giữa sân. Đây không phải sai số điểm rơi.

Đã chạy 22 kiểm thử Python, Ruff, TypeScript, Next.js build, kiểm tra schema và cấu hình Compose. Chrome đã thử tải tệp, hiệu chuẩn, xem pha, chỉnh mốc và so sánh. Hai bản cùng clip dùng kiểm tra phép tính, chưa chứng minh tiến bộ.

## 04   Việc còn lại và rủi ro

Ưu tiên 1 · Thu các buổi đánh đơn mới ở nhiều sân và ánh sáng. Video dọc đã có 907/1.215 khung trả tọa độ cầu nhưng có hai người cùng phía, không dùng để chấm đánh đơn. Cần tách theo buổi trước huấn luyện, tránh dùng các khung liền nhau ở cả tập học và kiểm tra.

Ưu tiên 2 · Duyệt thủ công điểm chạm vợt, chạm sàn, tọa độ cầu, người chơi, 17 điểm khớp và ranh giới pha. Ghi riêng cầu ngoài sân, chạm lưới, bị che, đổi góc và tình huống không đủ bằng chứng. Đo sai số mét tại điểm rơi, tỷ lệ bỏ sót, nhầm pha và đổi ID trên tập mới. Giữ YOLO gốc đến khi có kiểm chứng.

Ưu tiên 3 · Kiểm tra CUDA, PostgreSQL, Redis và worker thật trên Docker Engine. Bản đã thử dùng CPU và SQLite. Nếu tiến trình dừng đột ngột, hủy phân tích bị kẹt rồi gửi lại. Chưa tự tiếp tục từ khung dở dang. Chưa kiểm thử tải nhiều người hoặc video dài hai giờ.

Vận hành · Sao lưu đồng bộ coach.db, storage và cấu hình mô hình khi đã dừng các tác vụ. Phục hồi sang thư mục riêng, kiểm tra tài khoản, quyền đọc chéo, số lượng video và tệp báo cáo trước khi thay dữ liệu đang dùng. Không công khai máy chủ cục bộ.

## 05   Tái lập trên máy dự án

Xem [README](../README.md) để cài mới và nhận lại hai video. Các lệnh dưới đây chạy từ thư mục badminton-ai-coach. Ba lệnh đầu dùng khi cần cài lại hoặc huấn luyện lại, sẽ ghi tệp mô hình. Lệnh kiểm tra mẫu cần các tệp cục bộ results/kit28 và results/shuttle.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py experiments/get_tracknet.py
& $py -m ai.training.fetch_events
& $py -m ai.training.train_events
& $py -m experiments.check_demo
& $py -m pytest -q
npm.cmd --prefix frontend test
```

Nguồn [TrackNetV3](https://github.com/qaz812345/TrackNetV3) và [BFMD](https://github.com/Ning-D/BFMD). Xem models/events.json và results/shuttle/alignment.json để đối chiếu kết quả. Kiểm tra điều khoản nguồn trước khi phân phối.
