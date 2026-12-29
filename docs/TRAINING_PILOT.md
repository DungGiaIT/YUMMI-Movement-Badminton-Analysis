# Huấn luyện thử ngày 28/12/2026

## Phạm vi

Mục tiêu là kiểm tra khả năng phát hiện người ở nửa sân xa trong demo_kapal.mp4. Hai tệp người dùng cho phép huấn luyện đều có trong storage. Đã đối chiếu SHA-256 với tệp bên ngoài, không đếm bản sao là buổi độc lập. Chưa tìm thấy bộ nhãn 17 khớp do người xác nhận trong các thư mục dự án đã kiểm tra. Tài liệu tham chiếu là Badminton_MVP_Dataset_Training_Guide.docx ngày 28/12.

- Clip ngang 1280 × 720, 30 FPS, 638 khung. Dùng trận số 01 của bộ kit, game 1, pha đầu. Khung 0 trong clip tương ứng mốc 16192 trong metadata BFMD. Kiểm tra trực quan 40 khung rải trên clip, loại cảnh cận từ khung 0 đến hết 14. Hộp BFMD là nhãn đối chiếu, vẫn có thể lệch đôi chút khi video được mã hóa lại.
- Clip dọc 660 × 1192 có hai người cùng phía. Lấy 30 ảnh kiểm tra riêng, 59 lượt phát hiện của mô hình gợi ý ở kích thước 960 và ngưỡng 0,12. Không dùng làm mẫu đánh đơn và không giả định tất cả người trong ảnh là người chơi mục tiêu.
- Thư mục datasets/processed/pilot28 chứa manifest.csv, images/train, labels/train (chỉ hộp bao), review/ và tracks_bfmd.csv gồm 1.246 hộp trên 623 khung. Các tệp này, video, trọng số và kết quả chỉ lưu cục bộ.

## Hai bước huấn luyện CPU

1. Từ models/yolo11n-pose.pt, học riêng nhánh điểm phân loại người cv3 với 100 ảnh và 200 hộp bao BFMD. Bài toán là tìm hai vận động viên trên sân. Các trọng tài và người xem không được gán nhãn mục tiêu, nên mô hình có thể bỏ sót người ở bối cảnh khác. Cố định các lớp còn lại, dùng AdamW, 4 epoch, batch 4, seed 42, tốc độ học 0,00025. Lưu results/head28/pilot.pt.
2. Chạy YOLO11s-Pose trên từng vùng người để gợi ý 17 khớp. Có 200 bộ gợi ý cho người ở hai phía. Chỉ học nhánh cv4 từ tọa độ của mô hình lớn trong 2 epoch, Adam, batch 4, seed 42, tốc độ học 0,00005. Bỏ trọng số điểm ngoài hộp và dùng bình phương độ tin cậy làm trọng số sai lệch tọa độ. Không đổi điểm tin cậy thành nhãn nhìn thấy hay bị che. Bản thử này dùng nhãn máy thay cho huấn luyện có giám sát bằng nhãn người, chưa đủ để xác nhận độ chính xác khớp. Lưu results/head28/distilled.pt.

### Kết quả ghép hộp với BFMD

Cùng 100 khung đã học, ngưỡng phát hiện 0,35. Ghép một-một, IoU từ 0,5. Cột cuối đếm số hộp dự đoán không ghép được, có thể bao gồm người thật ngoài sân.

| Phiên bản | Khớp người xa | Khớp người gần | Khớp cả hai | Hộp dư |
|---|---:|---:|---:|---:|
| Gốc 640 | 0 | 92 | 0 | 1 |
| Gốc 960 | 18 | 98 | 18 | 17 |
| Gốc 1280 | 88 | 98 | 86 | 135 |
| Thử nghiệm 640, sau bước 1 | 95 | 100 | 95 | 0 |
| Thử nghiệm 640, sau bước 2 | 95 | 100 | 95 | 0 |

Trên 523 khung còn lại của cùng pha, bản gốc 640 khớp cả hai người ở 0 khung, bản thử sau bước 2 khớp ở 477 khung và có 5 hộp dư. Đây là kiểm tra trong cùng cảnh quay, không phải tập test độc lập. Khớp cả hai hộp không chứng minh khớp đúng 17 điểm, giữ đúng ID hay đo đúng số mét. Chưa có cơ sở chọn mô hình thay mặc định. Dữ liệu thô nằm trong results/head28/comparison.json, audit.json và frames.csv.

Trên 30 ảnh của video dọc, ở kích thước 640 và ngưỡng 0,35, bản gốc xuất đúng hai hộp trong 27 ảnh, bản thử trong 24 ảnh (other_counts.json). Đây là số hộp, chưa biết đúng người hay đúng khớp. Kết quả nhắc nhóm kiểm tra khả năng áp dụng ở góc máy khác.

## Duyệt nhãn

Mở datasets/processed/pilot28/review.html bằng Chrome. Ảnh đã nhúng trong tệp, không gửi ra ngoài. Kiểm tra từng người và từng khớp theo bên trái/phải của chính họ. Bấm ảnh để sửa điểm, chọn 2 nếu nhìn thấy, 1 nếu bị che nhưng xác định được vị trí, 0 nếu không xác định. Tải bản nháp trước khi đóng trang, có thể mở lại JSON đó. Chỉ xuất TXT khi đủ 34 xác nhận mỗi khung. Lưu TXT riêng với cùng tên ảnh và không ghi đè nhãn hộp bao. Ảnh khung có hộp sai cần sửa hộp trước. Gợi ý gốc và ảnh vẽ sẵn ở proposals/singles.json, proposals/other.json và proposals/*.jpg. Mỗi điểm gợi ý là x, y theo pixel và điểm tin cậy.

## Chạy thử mà không thay bản gốc

Từ gốc badminton-ai-coach, mở video results/head28/side-by-side.mp4 hoặc chạy với tệp mới ở thư mục kết quả chưa tồn tại.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m ai.detection.pose "D:\demo_kapal.mp4" results/new_run --config experiments/pose_pilot.toml
```

Để chạy qua web cục bộ, dừng API cũ, đặt biến môi trường trong cửa sổ khởi chạy API. Tải lại tệp thành một bản ghi mới. Các kết quả có sẵn giữ nguyên.

```powershell
$env:POSE_CONFIG = "experiments/pose_pilot.toml"
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Để quay lại mô hình gốc, dừng API, chạy `Remove-Item Env:POSE_CONFIG` trong cùng cửa sổ rồi khởi động lại. Giao diện dùng `npm.cmd --prefix frontend run dev -- -H 127.0.0.1`. Bản Compose chưa gắn thư mục kết quả thử nghiệm.

## Tái lập

Dùng phiên bản đã thử Python 3.13, PyTorch 2.16.0 CPU, ultralytics 8.4.254. Hai script học dùng API nội bộ của Ultralytics. Mô hình gợi ý yolo11s-pose.pt từ [Ultralytics](https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11s-pose.pt), SHA-256 1060BDA4A27012060ECA246F9B2ADEEA22EABB045A1E58F8D229BE29B7EBC2BA. Chỉ nạp checkpoint đáng tin cậy. Scripts pilot nhận diện đúng hai video hiện tại bằng SHA-256, không tự áp dụng mốc đồng bộ cho tệp khác. Các lệnh chuẩn bị ghi lại dữ liệu dẫn xuất tại pilot28, giữ bản nháp thủ công ở nơi khác.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m ai.training.pilot
& $py -m ai.training.proposals
& $py -m ai.training.review
& $py -m ai.training.head results/repeat28
& $py -m ai.training.distill results/repeat28
& $py -m ai.training.compare results/repeat28
```

Để kiểm tra lại kết quả đã lưu, dùng `& $py -m ai.training.audit results/head28`. Khi đánh giá lần chạy khác, sao chép cấu hình thử, sửa weights sang đường dẫn checkpoint tương ứng rồi chạy AI xuất vào thư mục demo của lần đó trước khi audit. Cần giữ nguyên kết quả gốc trong storage.

## Thí nghiệm phụ

Đã chạy bản kit có sẵn trong thư mục làm việc riêng results/kit28 bằng môi trường dự án, phiên bản thư viện khác bộ kit gốc. Dùng fetch_bfmd.py để tải 24 JSON, train_gap.py cho 12 trận và train_zone.py cho bộ 104 set. Đầu ra ở results/kit28/results. Nguồn [BFMD](https://github.com/Ning-D/BFMD) và [ShuttleSet](https://github.com/wywyWang/CoachAI-Projects/tree/45517f7d4cb936b03f3eabf939cc7959d39226fe/ShuttleSet).

- Dự đoán dịch chuyển sau 6 khung ở 30 FPS trên tập kiểm thử của kit. Random Forest 15,33 px, giữ nguyên 19,93 px, tuyến tính 18,91 px. Chưa đo sai số mét.
- Dự đoán vùng kế tiếp trên ShuttleSet. Bản tải gồm 44 trận, 104 set, 3.683 nhóm pha và 36.484 dòng. Macro-F1 trên tập kiểm thử của kit là 0,2502. Không phải điểm chất lượng di chuyển. Chưa đưa hai mô hình này vào dịch vụ.

## Đợt kế tiếp

Thu thêm ít nhất hai buổi đơn riêng biệt để có tập chọn mô hình và tập kiểm thử ngoài buổi đã dùng. Ưu tiên nhiều clip phong trào cố định, đủ cả chơi và nghỉ. Không chia ngẫu nhiên khung cùng buổi. Gán nhãn chuẩn độc lập để đo OKS, sai số chân, ID, sai số phép chiếu tại điểm đã đo và sai số quãng đường. Sau đó mới quyết định chọn checkpoint. Tách pha, hồi vị, vị trí theo mét và đánh giá chuyên môn cần các mô-đun và nhãn khác. Chưa thể học các chức năng đó từ hai tệp hiện có.
