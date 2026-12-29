# Badminton AI Coach

**Bắt đầu tại đây** · [Bàn giao kỹ thuật](docs/BAN-GIAO.docx) · [Bản PDF](docs/BAN-GIAO.pdf) · [Danh sách tệp mô hình và SHA-256](docs/MODELS.sha256)

Trên máy dự án, mở results/assessment để xem bản mẫu đã duyệt. results/head28 chứa checkpoint thử, results/kit28 chứa thí nghiệm phụ, results/shuttle giữ đầu vào tái lập, results/logs và results/tools chứa nhật ký và tiện ích. Bản cũ và dữ liệu QA riêng nằm trong results/_archive/2026-12-29, có manifest.tsv ghi đường dẫn gốc. Tránh chia sẻ thư mục này.

[Đối chiếu 8 mô-đun mới nhất](docs/MVP-8-MODULES.md) · [Báo cáo tiến độ](docs/AB-TRACKING.md) · Tình huống đã kiểm tra (`results/assessment/report.json`)

[Thử nghiệm huấn luyện 28/12/2026](docs/TRAINING_PILOT.md) · Cách xem hai bản song song, kiểm tra nhãn khớp và bật mô hình thử qua POSE_CONFIG.

Ứng dụng phân tích cầu lông đơn trên máy cục bộ. Người dùng đăng nhập, chọn bốn góc sân, theo dõi hai người và cầu, xác nhận pha và điểm rơi, xem báo cáo và so sánh lịch sử. AI Coaching và RAG nằm ngoài phạm vi. Chỉ dùng video được phép sử dụng.

[Hướng dẫn kiểm chứng điểm rơi](docs/SHUTTLE.md) · Kết quả kiểm tra trên máy (`results/shuttle/alignment.json`)

[PRD](PRD.md) · [Checklist](ROADMAP.md) · [Kiến trúc và ERD](docs/ARCHITECTURE.md) · [Schema đích](docs/schema.sql) · [Dữ liệu](datasets/README.md) · [Nhật ký](AGENTS.md)

## Nhận mã từ GitHub

Lần đầu, chạy lệnh sau trong thư mục cha.

~~~powershell
git clone https://github.com/DungGiaIT/YUMMI-Movement-Badminton-Analysis.git badminton-ai-coach
Set-Location badminton-ai-coach
~~~

Đọc trang 12–16 của [tài liệu bàn giao 18 trang](docs/BAN-GIAO.pdf). Lần đầu dùng git clone. Những lần sau cập nhật nhánh main sạch bằng git pull --ff-only origin main. Tệp ZIP mã nguồn không có lịch sử Git.

Trên máy mới, cài Python, Node và thư viện theo mục Cài mới bên dưới đến hết bước npm ci. Nếu có gói mô hình khớp phiên bản, thay phần tải và huấn luyện trong mục đó bằng các lệnh sau từ thư mục gốc.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
$zip = Join-Path $HOME "Downloads\Badminton-Models.zip"
& $py experiments/model_bundle.py install $zip
& $py experiments/model_bundle.py verify
~~~

Chỉ sử dụng gói đáng tin cậy. Người giữ bộ mô hình có thể chạy py -3.13 experiments/model_bundle.py pack ..\Badminton-Models.zip để tạo ZIP mới. Gói ở máy bàn giao nằm tại results/transfer/Badminton-Models.zip. Chuyển riêng theo quyền sử dụng. Dữ liệu nghiên cứu và tài khoản cần bàn giao riêng nếu có quyền.

## Khởi chạy trên máy đã thiết lập

Trong PowerShell tại thư mục badminton-ai-coach, chạy lệnh sau để bật cả hai dịch vụ dưới nền. Lệnh dùng bản build hiện có. Chạy lại build sau khi sửa frontend và dừng máy chủ Next.js trước khi build.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\start-local.ps1
```

Khởi chạy mặc định không lưu log máy chủ. Khi cần chẩn đoán, dừng hai dịch vụ rồi chạy lại lệnh trên kèm `-SaveLogs`. Xem đầu ra và lỗi trong results/logs/. Mỗi lần khởi động có ghi log sẽ dùng lại tên tệp theo cổng. Các đường dẫn trong results/ chỉ có trên máy tạo kết quả.

Mở http://localhost:3000 và đăng ký. Chỉ khi quản trị viên đã xác minh quyền sở hữu, có thể gán video cũ bằng mã UUID của tệp trên máy đó. Lệnh chỉ gán các UUID chưa có chủ. Nó kiểm tra SHA-256 trước khi nhập báo cáo mẫu. Ngày mặc định là ngày tải lên, hãy chỉnh theo buổi quay thực tế.

```powershell
$email = Read-Host "Email"
.\.venv\Scripts\python.exe -m backend.claim --demo $email VIDEO_UUID
```

Tải lại trang **Lịch sử**. Không chia sẻ tài khoản hoặc dùng lệnh gán cho người chưa xác minh. Nếu muốn chạy thủ công, dùng PowerShell trong thư mục badminton-ai-coach. Nếu cả hai dịch vụ đã chạy, mở http://localhost:3000 trực tiếp. Nếu đã tắt, chạy ở hai cửa sổ.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

```powershell
npm.cmd --prefix frontend run dev -- -H 127.0.0.1
```

Mở http://localhost:3000 bằng đúng tên localhost để khớp WEB_ORIGIN. Xem http://localhost:8000/health và http://localhost:8000/docs. Chọn **Tải video → Chọn tệp → Lịch sử → Phân tích sân**. Sau khi hoàn tất, chọn **Xem báo cáo** để phát video có khung xương, thay đổi tốc độ hoặc tải MP4 và CSV. Chọn pha để phát lại hoặc chỉnh các mốc rồi lưu. Nhấn Ctrl+C ở từng cửa sổ để dừng. Khi dùng bản dựng production, thay lệnh dev bằng hai lệnh sau.

```powershell
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend start -- -H 127.0.0.1
```

## Cài mới trên Windows x64

Dùng Python 3.13, Node 22, chạy từ gốc repo. PyAV sử dụng thư viện FFmpeg trong wheel, không cần ffmpeg.exe cho CLI này. Chỉ nạp trọng số tin cậy.

```powershell
py -3.13 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install torch==2.16.0 torchvision==0.29.2 --index-url https://download.pytorch.org/whl/cpu
& $py -m pip install -r requirements.txt -c constraints-windows.txt
npm.cmd --prefix frontend ci
$model = "models/yolo11n-pose.pt"
if (!(Test-Path $model)) {
  curl.exe -fL https://github.com/ultralytics/assets/releases/download/v8.3.0/yolo11n-pose.pt -o $model
}
if ((Get-FileHash $model).Hash -ne "869E83FCDFFDC7371FA4E34CD8E51C838CC729571D1635E5141E3075E9319DC0") { throw "Check model download" }
& $py experiments/get_tracknet.py
& $py -m ai.training.fetch_events
& $py -m ai.training.train_events
```

Không đặt DATABASE_URL hoặc REDIS_URL khi dùng SQLite và tác vụ nền một tiến trình. Video lưu trong storage/, metadata trong coach.db. Có thể cấu hình MAX_UPLOAD_MB, mặc định 1024 MiB. Chấp nhận MP4/MOV/MKV/AVI có cạnh ngắn ít nhất 360 px, cạnh dài tối đa 4096 px, tối đa 4096 × 2160 pixel, 10–120 FPS, 0,5 giây–2 giờ. Chuẩn hóa video có metadata xoay trước khi tải. Kiểm tra ban đầu chỉ giải mã khung đầu, lỗi giữa tệp có thể xuất hiện khi chạy pose.

## YOLO-Pose độc lập

```powershell
$py = ".\.venv\Scripts\python.exe"
if (!(Test-Path datasets/raw/smoke.mp4)) { & $py experiments/smoke.py }
& $py -m ai.detection.pose datasets/raw/smoke.mp4 ("results/run-" + [guid]::NewGuid().ToString("N"))
# Replace S01.mp4 with an authorized recording
& $py -m ai.detection.pose datasets/raw/S01.mp4 results/S01 --max-frames 150 --device cpu
```

Chọn thư mục đầu ra mới mỗi lần. Bỏ --max-frames để chạy hết. Cấu hình mặc định ở experiments/pose.toml. Muốn dùng CUDA, cài cặp torch/torchvision tương thích driver trong môi trường riêng, kiểm tra bằng lệnh dưới rồi dùng --device 0 hoặc POSE_DEVICE=0 cho API cục bộ. Compose hiện dùng CPU.

```powershell
python -c "import torch; print(torch.cuda.is_available())"
```

- annotated.mp4 chứa khung hình có hộp bao và khớp xương, không âm thanh.
- coordinates.csv dùng frame từ 0 và time_s theo PTS tương đối. detection chỉ đánh số trong khung, bao gồm cả người ngoài sân. Mỗi hàng lưu hộp bao, độ tin cậy, 17 bộ x/y/confidence theo thứ tự COCO và trung bình mắt cá có confidence ≥ 0,5. Nếu thiếu cả hai thì dùng giữa đáy hộp. Mọi tọa độ đều ở pixel. Khung không phát hiện người có các trường quan sát trống.
- run.json lưu tham số, số khung và tổng lượt phát hiện. Không dùng số lượt làm số người hoặc chỉ số chất lượng.

## Docker Compose

Cần Docker Engine chạy Linux containers, Docker Compose v2 và trọng số trong models/ như trên. Dừng dịch vụ cục bộ trước để giải phóng cổng. Tạo .env một lần với mật khẩu ngẫu nhiên, tránh ghi đè cấu hình đã có. Nếu tự đặt mật khẩu, dùng chuỗi an toàn trong URL.

```powershell
if (!(Test-Path .env)) {
  (Get-Content .env.example) -replace '^POSTGRES_PASSWORD=$', ("POSTGRES_PASSWORD=" + [guid]::NewGuid().ToString("N")) | Set-Content .env -Encoding ascii
}
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose logs -f worker
```

Kiểm tra /health có database postgresql và phiên bản vector. Sau đó tải clip và kiểm tra MP4/CSV. Dừng bằng `docker compose down`. PostgreSQL dùng volume riêng, không tự nhập coach.db. Dịch vụ web, API, Celery, Redis và PostgreSQL chạy trong Compose. Chỉ hai cổng web và API được ánh xạ về loopback.

## Xác minh

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check ai backend tests experiments
npm.cmd --prefix frontend test
node frontend/scripts/schema.mjs
```

Kiểm tra build khi đã dừng Next.js. Script schema dùng PGlite tạm trong bộ nhớ. Kiểm thử hàng đợi dùng Celery với broker bộ nhớ. Cần kiểm thử riêng trên Docker trước triển khai. Xem điều kiện sử dụng của Ultralytics, trọng số và nguồn video trước khi phân phối.

## Sao lưu SQLite mặc định

Dừng các dịch vụ và hoàn tất tác vụ trước khi sao lưu. Chọn thư mục mới, bảo vệ nội dung vì bản sao chứa video và dữ liệu tài khoản. Sao lưu riêng cấu hình và trọng số dùng khi phân tích.

```powershell
.\.venv\Scripts\python.exe -m backend.snapshot results/backup-01
.\.venv\Scripts\python.exe -m backend.snapshot results/restored-01 --restore results/backup-01
```

Lệnh thứ hai kiểm tra tệp, khóa ngoại và dữ liệu video trước khi phục hồi vào thư mục mới. Phiên đăng nhập bị loại khỏi bản sao. Để kiểm tra riêng, đặt DATABASE_URL thành sqlite:///results/restored-01/coach.db và STORAGE_DIR thành results/restored-01/storage trong cửa sổ PowerShell chạy API. Không dùng công cụ này cho PostgreSQL.

## Bàn giao trên máy này

Báo cáo Word trên máy dự án (`docs/Badminton-AI-Coach-Bao-cao-29-12-2026.docx`) · Slide bảo vệ (`results/shuttle/Badminton-AI-Coach-29-12.pptx`) · Video A/B (`results/assessment/tracked.mp4`). Các tệp chứa ảnh hoặc dữ liệu video được giữ ngoài Git.

## Giao diện và kiểm chứng A/B · 29/12/2026
[Xem kết quả, cách dùng và giới hạn](docs/AB-TRACKING.md) · Video A/B (`results/assessment/tracked.mp4`).
