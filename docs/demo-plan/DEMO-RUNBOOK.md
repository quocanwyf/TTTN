# DEMO RUNBOOK

## Chuẩn bị trước buổi trình bày

- Laptop dùng nguồn điện, tắt ứng dụng đang chiếm webcam.
- PostgreSQL phải ở trạng thái `healthy`; backend `/health` phải trả `status=ok`,
  `database=ok`, `model_loaded=true`.
- Dữ liệu dự phòng phải có: user active, visitor còn hạn, visitor hết hạn,
  invitation chưa dùng và một khuôn mặt chưa đăng ký.
- Giữ video dự phòng tại `demo-artifacts/TTTN-demo-backup.mp4`.

## Lệnh khởi động theo terminal

### Terminal 1 — PostgreSQL

```powershell
cd C:\Programming\TTTN
docker compose up -d --wait
docker compose ps
```

### Terminal 2 — Backend

```powershell
cd C:\Programming\TTTN\backend
$env:DEMO_MODE='true'
conda run -n tttn --no-capture-output uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Backend chỉ được chạy Demo Mode khi `JWT_SECRET_KEY` đã được thay bằng secret dài,
không dùng giá trị mặc định hoặc placeholder.

### Terminal 3 — Frontend

```powershell
cd C:\Programming\TTTN\frontend
npm run dev -- --host 0.0.0.0
```

Mở `http://localhost:5173`. Webcam phải dùng `localhost` (hoặc HTTPS), không dùng
địa chỉ HTTP LAN vì trình duyệt có thể chặn `getUserMedia`.

### Terminal 4 — kiểm tra nhanh

```powershell
Invoke-RestMethod http://localhost:8000/health
```

## Kịch bản rehearsal 8–10 phút

1. Mở health và đăng nhập; chỉ ra role của tài khoản quản trị.
2. Đăng ký trực tiếp một user bằng ảnh thật.
3. Tạo invitation, mở QR/link self-service, chỉ ra identity bị khóa và token chỉ
   dùng một lần; gửi request rồi duyệt.
4. Tạo visitor có host active; mở thêm visitor hết hạn đã chuẩn bị.
5. Dashboard: Start, đưa user active vào khung hình đủ 3 frame. Chỉ ra `GRANTED`,
   AccessLog `IN`; đứng yên để chứng minh không spam.
6. Ra khỏi khung hình lâu hơn `t_absence_seconds`, quay lại sau cooldown demo để
   tạo `OUT`. Trả cấu hình cooldown về giá trị vận hành sau demo.
7. Đưa visitor còn hạn vào khung hình để nhận `GRANTED`; đưa visitor hết hạn vào
   để nhận `DENIED/VISITOR_EXPIRED`, không tạo UnknownLog.
8. Đưa người chưa đăng ký vào; chỉ ra đúng một UnknownLog trong cùng track.
9. Mở Access Log, tạo manual correction, rồi xem Dashboard/statistics và xuất Excel.
10. Stop → Start → Stop; xác nhận socket cũ đóng trước socket mới và camera về
    `OFFLINE`. Nếu webcam hoặc backend lỗi, phát video dự phòng và tiếp tục phần giải thích.

## Checklist vận hành ngay trước demo

- Không dọn bằng cách reset volume. Chỉ ẩn/xóa các log thử đã xác định rõ nếu cần.
- Kiểm tra invitation chưa dùng bằng màn quản lý invitation.
- Kiểm tra thời hạn visitor theo giờ Việt Nam.
- Mở sẵn Dashboard, Access Log, Unknown Log và file video dự phòng.
- Thử quyền webcam bằng nút Start rồi Stop trước khi bắt đầu trình bày.

## Trả lời phản biện

### Vì sao chưa có anti-spoof?

Phiên bản demo xác thực danh tính từ embedding khuôn mặt, chưa chứng minh liveness.
Ảnh/video phát lại vẫn là rủi ro đã biết. Anti-spoof được tách sang Phase 6 để không
làm sai tuyên bố an toàn của pipeline hiện tại; hướng tiếp theo là challenge-response
hoặc mô hình PAD, kèm đánh giá APCER/BPCER trên camera triển khai thật.

### FAR = 0 có nghĩa là tuyệt đối an toàn không?

Không. FAR = 0 chỉ có nghĩa không có false accept trong tập thử và ngưỡng đã dùng.
Với số mẫu hữu hạn, nó không chứng minh xác suất false accept ngoài thực tế bằng 0.
Cần báo cả kích thước tập impostor, khoảng tin cậy và dữ liệu ngoài phân phối.

### Direction có thể lệch không?

Có. Hệ thống suy ra `IN/OUT` bằng cách đảo chiều sự kiện gần nhất, nên mất một sự
kiện có thể làm chuỗi sau lệch. Ba guard giảm ghi nhiễu; manual correction là mốc
đồng bộ lại. Hướng production là cảm biến cửa hoặc hai vùng/camera để suy ra hướng.

### Bảo vệ dữ liệu sinh trắc học thế nào?

API media/recognition yêu cầu JWT, chức năng quản trị có RBAC, token invitation chỉ
lưu SHA-256 và dùng một lần, Unknown có retention xóa cả file và record. Production
còn cần mã hóa ổ đĩa/backup, audit log, rotation secret và quy trình đồng ý/xóa dữ liệu.

### Có tự huấn luyện toàn bộ mô hình không?

Không. Pipeline dùng backbone pretrained để trích embedding và đánh giá/điều chỉnh
pipeline trên dữ liệu thí nghiệm của đồ án. Cần phân biệt rõ pretrained inference,
fine-tuning/distillation và phần logic nghiệp vụ do hệ thống triển khai.

### Vì sao chưa dùng ESP32-CAM?

Webcam laptop là đường găng ổn định để chứng minh toàn bộ nghiệp vụ end-to-end.
ESP32-CAM phụ thuộc mạng, chất lượng JPEG và tài nguyên thiết bị, nên được xếp cuối
Phase 6. Giao diện WebSocket/camera_id đã tách để thay nguồn frame mà không đổi domain.
