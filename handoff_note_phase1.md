# Bàn giao tiến độ: Hệ thống Smart Access Control (Phase 1)

## Những gì đã hoàn thành (Phase 1 - Phần 1)
- Đã kiểm tra và phân tích xong phần cứng ESP32-CAM hiện tại của dự án.
- **Phát hiện quan trọng:** Mạch ESP32-CAM hiện tại không có cổng USB và user không có "Đế nạp" để chép code mới. Tuy nhiên, mạch đang chạy một firmware cũ (`rtosv10.ino`) cực kỳ ổn định.
- Firmware cũ có các đặc điểm:
  - Tự động bắt WiFi qua giao diện WiFiManager.
  - Có Nút bấm (chuông) ở GPIO 14, Còi ở GPIO 13, LED ở GPIO 12.
  - Khi bấm nút, mạch chụp ảnh và gửi HTTP POST request (dạng `multipart/form-data` chứa file ảnh) lên chính xác tên miền: `https://isolecithal-vito-stalagmitically.ngrok-free.dev/upload`.

## Quyết định chốt hạ cho Phase 1
- **KHÔNG NẠP CODE PHẦN CỨNG NỮA:** Tận dụng 100% firmware đang chạy sẵn trên thiết bị để tiết kiệm công sức phần cứng. User đã test thành công lệnh mở ngrok với domain tĩnh này.
- User chỉ cần chạy lệnh: `ngrok http --domain=isolecithal-vito-stalagmitically.ngrok-free.dev 8000`.

## Nhiệm vụ cho Session tiếp theo (Phase 1 - Phần 2: Backend)
Khi mở session mới, AI cần tập trung vào việc viết FastAPI Backend với yêu cầu sau:
1. **Khởi chạy Backend:** Chạy uvicorn ở cổng 8000.
2. **Tạo Endpoint:** Viết API endpoint `POST /upload` để hứng file ảnh gửi từ ESP32-CAM.
3. **Luồng xử lý (Logic):**
   - Đưa ảnh vào AI Engine (SCRFD + ArcFace) để nhận diện.
   - Kiểm tra Database xem có đúng người không.
4. **Cơ chế phản hồi cho mạch (Rất quan trọng):** Do dùng firmware cũ, ESP32 không đọc file JSON trả về mà **chỉ đọc Mã trạng thái HTTP (HTTP Status Code)**:
   - Nếu AI nhận diện đúng (Cho phép mở cửa): Trả về `HTTP 200 OK`. Khi đó ESP32 sẽ tự động kêu 2 tiếng bíp (Báo hiệu thành công).
   - Nếu AI nhận diện sai người lạ hoặc lỗi (Từ chối mở cửa): Trả về `HTTP 403 Forbidden` (hoặc mã lỗi bất kỳ khác 200). Khi đó ESP32 sẽ kêu 3 tiếng bíp (Báo động).

*Ghi chú: User vui lòng đưa file này cho Agent ở session mới xem để hiểu ngay ngữ cảnh!*
