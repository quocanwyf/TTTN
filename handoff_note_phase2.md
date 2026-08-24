# Bàn Giao Tiến Độ (Handoff Note - Phase 2)

## 1. Trạng Thái Hiện Tại (Current State)
- **Mục tiêu:** Xây dựng hệ thống Smart Access Control dùng ESP32-CAM và FastAPI (Nhận diện khuôn mặt).
- **Vấn đề vừa giải quyết:** 
  - Ảnh chụp từ ESP32-CAM bị tối mờ, AI không nhận diện được (`no_face_detected`).
  - Lỗi logic nút bấm phần cứng (còi hú liên tục do sai logic Active Low / Active High).

## 2. Công Việc Đã Hoàn Thành (Accomplished)
- **Backend (Python/FastAPI):** Đã nhúng chuỗi thuật toán xử lý ảnh nâng cao vào `app/routers/hardware.py` (Bilateral Filter khử nhiễu -> Gamma Correction kéo sáng -> CLAHE tăng tương phản -> Gaussian Sharpening làm nét). Ảnh sau xử lý được truyền thẳng vào model AI InsightFace.
- **Hardware (Breadboard):** User đã build một layout xuất sắc cắm trực tiếp ESP32-CAM lên Mini Breadboard. Sơ đồ chân (Pinout) đã được verify 100% chính xác:
  - `IO14` -> Nút bấm (Mạch có trở Pull-up 5V vật lý).
  - `IO13` -> Còi Buzzer (Active High).
  - `IO12` -> Đèn LED báo hiệu (Active High).
- **Firmware (C++):** Đã sửa file `esp32_firmware/src/main.cpp` để khai báo `pinMode(BUTTON_PIN, INPUT_PULLUP)` và chuyển điều kiện kích hoạt thành `if (buttonState == LOW)`.

## 3. Vấn Đề Đang Tồn Đọng (Current Blocker)
- **Hardware không phản hồi:** User phản ánh mạch sau khi cắm lại không hú còi khởi động hay sáng đèn khi bấm nút.
- **Nguyên nhân tiềm năng (Cần debug ở Session sau):**
  1. **Thiếu nguồn 5V:** Do cắm ESP32 trực tiếp xuống breadboard nên mất cổng micro-USB, có thể User quên cắm chồng đế nạp (ESP32-CAM-MB) lên để cấp nguồn.
  2. **Kẹt WiFi:** Firmware được code để chặn (blocking) tại vòng lặp `while (WiFi.status() != WL_CONNECTED)`. Nếu WiFi rớt hoặc nguồn điện yếu làm chết module WiFi, board sẽ treo im lìm, không phát tiếng "Bíp bíp" khởi động.
  3. **Chưa nạp Firmware mới:** User có thể chưa nạp lại code mới qua PlatformIO sau khi đổi logic Nút bấm.

## 4. Bước Tiếp Theo (Next Steps)
- Hướng dẫn User kiểm tra nguồn điện cấp cho mạch (qua đế nạp MB hoặc nguồn ngoài).
- Yêu cầu User mở **Serial Monitor (115200 baud)** để xem Log khởi động của ESP32.
- Thử nghiệm tính năng nhận diện ảnh sau khi đã qua thuật toán khử nhiễu bù sáng.
- Triển khai tính năng Đăng ký khuôn mặt (Enroll User) để kết nối Backend thành một chu trình hoàn chỉnh.
