# Badminton AI Coach · Đối chiếu 8 mô-đun ngày 29/12/2026

## Kết luận trên một tình huống

Trong demo_kapal.mp4, chọn sân gần và xem từ giây 19,733 đến 20,633. Ở cú đánh của người gần tại 19,733 s, vị trí chân ước lượng nằm trong vùng chuẩn bị. Tại cú đánh của đối thủ ở 20,333 s, chân cách tâm vùng 1,387 m, ngoài bán kính cấu hình 0,75 m. Cầu rơi lúc 20,633 s bên trái, giữa sân. Khoảng cách chân đến điểm rơi tăng từ 2,499 lên 3,748 m. Có nội suy chân ở mốc rơi.

Vùng chuẩn bị do người dùng đặt. Chưa biết đó có phải vị trí chiến thuật phù hợp hay không. Khoảng 0,30 s là thời gian từ cú đối thủ đến chạm sàn. Chưa xác định mốc bắt đầu di chuyển nên không suy ra phản ứng chậm. Hai cú đánh dùng nhãn BFMD, mốc chạm sàn có kiểm tra lại. Chưa có nhận xét độc lập của chuyên gia.

Video (`results/shuttle/tracked.mp4`) · Khung 592 (`results/assessment/hit592.jpg`) · Khung 619 (`results/shuttle/reviewed/contact.jpg`) · Báo cáo (`results/assessment/report.json`)

## Trạng thái theo mã nguồn

| Mô-đun | Đã có | Cần kiểm chứng |
|---|---|---|
| 1. Pose | YOLO11n-Pose gốc và mô hình thử đã học hộp, tọa độ nhãn máy. 100 ảnh, 200 hộp gần/xa và đề xuất 17 khớp | Duyệt từng khớp, xác minh độ che khuất, đo mAP50–95 và sai số khớp trên video phong trào độc lập |
| 2. Tracking | ByteTrack, lọc theo sân, đổi bên theo mốc, xuất ID và khoảng mất dấu, kiểm thử chồng hình và người ngoài sân | Đo IDF1 chuẩn với nhãn ID xuyên suốt khi đổi bên. Mốc đổi sân do người dùng chọn |
| 3. Tọa độ | 4 góc thủ công, Homography, Savitzky–Golay, nội suy khoảng ngắn, tách làm mượt khi đổi sân | Quay bài đứng yên, đường đi và tốc độ chuẩn. Chưa có dò biên sân tự động đáng tin cậy |
| 4. Cầu và pha | TrackNetV3, ExtraTrees, chỉnh mốc thủ công, Random Forest thử nghiệm | Kiểm tra trên video liên tục có thời gian nghỉ và tình huống cầu bị che |
| 5. Chỉ số | Quãng đường, tốc độ, phân bố, độ phủ, hồi vị, độ trễ đánh dấu, độ trực tiếp đoạn di chuyển | Đổi hướng, độ ổn định và kỹ thuật nâng cao để sau khi có đối chứng |
| 6. Đánh giá | Đối chiếu vị trí với vùng chuẩn bị theo mốc của hai người, lưu bằng chứng, công cụ đo đồng thuận | Chưa có nhãn chuyên gia để học phân loại hoặc xác nhận nhận xét. Chưa có Macro-F1 của mô hình kỹ năng |
| 7. RAG | Hoãn theo yêu cầu | Chỉ xem xét sau khi kiểm chứng chuyển động |
| 8. Lịch sử | Phân quyền, bảng training_sessions lưu phiên bản, cấu hình, mã băm trọng số, bằng chứng, điều kiện quay, kiểm tra trước so sánh | SQLite đã chạy. PostgreSQL + pgvector cấu hình trong Compose, chưa thử Docker Engine thực |

## Kiểm tra tư thế và tracking

Cùng 623 khung sau cảnh cận, cùng crop, imgsz 960, ngưỡng phát hiện 0,12 và ByteTrack. Khớp hộp của đúng nửa sân nếu IoU ≥ 0,5. Nguồn kết quả kiểm tra (`results/assessment/tracking.json`).

| Chỉ số | Gốc | Bản thử |
|---|---:|---:|
| Khớp người gần | 613/623 | 174/623 |
| Khớp người xa | 571/623 | 509/623 |
| Mất vị trí gần / xa | 10 / 27 | 445 / 92 |
| Hộp chồng nhau, khớp gần / xa trên 90 khung | 89 / 76 | 34 / 58 |
| Đổi ID giữa các hộp khớp | 2 | 17 |
| IDF1 giới hạn theo bên sân | 0,9548 | 0,2967 |

IDF1 trên dùng ghép ID một đối một, ràng buộc theo sân và tính cả dự đoán thiếu ID vào mẫu số. Hộp chồng chỉ là chỉ báo thay cho nhãn che khuất. Cùng một pha đã dùng để học bản thử nên không coi đây là kiểm thử độc lập. Kết quả cũ trong TRAINING_PILOT dùng cách suy luận khác. Giữ YOLO gốc, chưa cấp tên badminton-pose-best.pt.

## Khôi phục và phân pha

Trên 8.698 mẫu các trận 10–12 của Training Kit, dự báo đáy hộp sau 0,2 giây. Quy đổi theo bốn góc ngoài sân 6,10 × 13,40 m của BFMD. Kiểm tra giả định góc và mặt phẳng sân trước khi áp dụng ở camera khác.

| Sai lệch Euclid trung bình | Gần | Xa |
|---|---:|---:|
| Giữ vị trí | 0,405 m | 0,464 m |
| Ngoại suy vận tốc | 0,453 m | 0,578 m |
| Random Forest | 0,341 m | 0,434 m |

Chi tiết và RMSE (`results/assessment/forecast.csv`). Đây là độ lệch với đáy hộp tham chiếu, không đo sai số bàn chân thật. Kit dùng ngoại suy từ hai thời điểm trước. Khác với nội suy hai đầu khi xử lý video đã ghi. Trên các cặp khung có cùng quan sát, lọc Savitzky–Golay thay quãng đường gần từ 64,190 thành 49,039 m và xa từ 62,279 thành 45,402 m. Chưa biết giá trị nào gần thực tế hơn.

Random Forest tách pha dùng đặc trưng cầu ở 10 Hz. Học trận 02–07, chỉnh ngưỡng ở 08–09, thử ở 01 và 10–12. Ghép đoạn một đối một với IoU thời gian ≥ 0,5, đạt 379/380 pha, precision 1,000, recall 0,9974, F1 0,9987. Trong từng trận kiểm tra, dưới 0,5% mẫu ngoài pha có dấu cầu trong cửa sổ 5 mẫu. Có nguy cơ mô hình học cách bộ dữ liệu bỏ trống nhãn. Trên clip thực, RF đề xuất 0–21,267 s kể cả cảnh cận. Giữ quy tắc hiện tại làm mặc định. [Báo cáo RF](../models/rally_bfmd.json).

Dữ liệu [ShuttleSet](https://github.com/wywyWang/CoachAI-Projects/tree/main/ShuttleSet) giữ riêng theo tình huống. Bản tải có 44 trận, 104 set, 36.484 dòng và 3.683 nhóm trận–set–pha. Trong đó 35.311 dòng có cả hai vị trí, mốc khung và loại cú đánh. Không dùng để gán nhãn kỹ năng hoặc pose.

## Quy trình đánh giá chuyên môn

Trong báo cáo, chọn ba mốc đối thủ đánh, khởi động di chuyển nếu nhìn rõ, kết thúc đoạn. Đánh dấu lần bạn đánh trước đó để kiểm tra hồi vị. Mốc phải cùng pha, không vượt qua đổi sân hay cú đánh trả. Lưu và tính lại. Độ trực tiếp tính bằng độ dài đường thẳng nối hai vị trí chân chia tổng quãng đường quan sát trong đoạn. Bỏ kết quả nếu mất quan sát, có bước nhảy quá 13 m/s, quãng đường dưới 0,2 m hoặc dưới 3 khung. Mốc trễ thủ công chỉ mô tả thời gian quan sát. Không dùng làm chuẩn phản xạ sinh lý.

Hai người có chuyên môn xem độc lập video gốc, ghi giây minh chứng, lý do và tiêu chí cụ thể. Dùng Good nếu chuyển động phù hợp với tình huống, Acceptable nếu đáp ứng nhưng còn hạn chế, Needs Improvement nếu chỉ ra được điểm yếu rõ ràng, Uncertain nếu bị che, thiếu bối cảnh hoặc không xác định được mục tiêu. Không suy ra chất lượng từ thắng thua, tốc độ hay tổng quãng đường. Đây là tiêu chí dự thảo, cần chuyên gia thống nhất trước thử nghiệm.

Phiếu A (`results/assessment/ratings_A.csv`) · Phiếu B (`results/assessment/ratings_B.csv`) · Duyệt 100 ảnh (`datasets/processed/pilot28/review.html`). Ghép hai phiếu sau khi duyệt vào bản sao ratings.csv, chỉ giữ một dòng tiêu đề. Công cụ đồng thuận tách phiếu chưa rõ khỏi các cặp quyết định. Chỉ số giữa hai người đánh giá không thay cho đánh giá mô hình.

## Lệnh kiểm tra trên máy dự án

Chạy trong badminton-ai-coach. Các phép đo mẫu phụ thuộc tệp local tại results/kit28, results/shuttle, results/assessment và datasets/processed. Hai lệnh huấn luyện và tải dữ liệu có thể ghi lại kết quả dẫn xuất.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m ai.training.shuttleset
& $py -m ai.training.train_rallies
& $py -m experiments.tracking_audit
& $py -m experiments.recovery_meters
& $py -m experiments.review_session
& $py -m experiments.expert_agreement
& $py -m pytest -q
npm.cmd --prefix frontend test
```
