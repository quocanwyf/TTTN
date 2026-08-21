#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include "esp_camera.h"
#include <ArduinoJson.h>

// ===========================
// CẤU HÌNH MẠNG & SERVER
// ===========================
const char* ssid = "Wifi chua";          // Thay tên WiFi của bạn
const char* password = "0903089329";  // Thay mật khẩu WiFi
String serverName = "http://192.168.1.8:8000/upload"; // URL Backend xử lý ảnh RAW

// ===========================
// CẤU HÌNH CHÂN GPIO (HARDWARE SETUP MỚI)
// ===========================
#define BUTTON_PIN 15    // Nút nhấn → GPIO15 (an toàn, tránh SD card CLK ở 14)
#define BUZZER_PIN 2     // Còi báo động → GPIO2 (tránh SD card strapping pin ở 13)
#define LED_PIN    4     // Đèn LED → GPIO4 = đèn Flash LED có sẵn trên board ESP32-CAM
// LƯU Ý ĐẤU DÂY MỚI:
//   Nút nhấn : 1 chân → GPIO15, chân còn lại → GND  (không cần điện trở, dùng INPUT_PULLUP)
//   Còi      : chân (+/S) → GPIO2,  chân (-) → GND
//   LED      : dùng đèn Flash trên board (GPIO4) — cực sáng, không cần LED ngoài
//              Nếu muốn LED ngoài: Anode → 220Ω → GPIO4, Cathode → GND

// ===========================
// CẤU HÌNH CAMERA (Board AI-Thinker)
// ===========================
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

bool camera_initialized = false;
unsigned long last_trigger_time = 0;
const unsigned long COOLDOWN_TIME = 5000; // Chờ tối thiểu 5s giữa 2 lần quét chuyển động để tránh spam server

void setupCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 10000000; // Giảm xuống 10MHz để tăng độ ổn định cho camera
  config.pixel_format = PIXFORMAT_JPEG;
  
  // Khởi tạo kích thước ảnh & bộ đệm
  if(psramFound()){
    config.frame_size = FRAMESIZE_VGA; 
    config.jpeg_quality = 12; // Tăng số này lên (giảm chất lượng) để nhẹ RAM hơn
    config.fb_count = 1;      // Đổi thành 1 để tiết kiệm RAM
  } else {
    config.frame_size = FRAMESIZE_VGA;
    config.jpeg_quality = 12;
    config.fb_count = 1;
  }

  // Khởi tạo camera
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Lỗi khởi tạo Camera: 0x%x\n", err);
    return;
  }
  
  // Tinh chỉnh cảm biến camera cho môi trường thiếu sáng/ngược sáng
  sensor_t * s = esp_camera_sensor_get();
  if (s) {
    s->set_brightness(s, 1);     // Tăng độ sáng cơ bản (từ -2 đến 2)
    s->set_contrast(s, 1);       // Tăng độ tương phản để làm rõ nét khuôn mặt
    s->set_saturation(s, 1);     // Tăng độ rực màu
    s->set_gainceiling(s, (gainceiling_t)128); // Cho phép Gain (ISO) tăng tối đa khi tối
    s->set_aec2(s, 1);           // Bật Auto Exposure (Đo sáng tự động)
    s->set_ae_level(s, 2);       // Tăng mức bù sáng cực đại (AE Level -2 đến 2)
    s->set_awb_gain(s, 1);       // Bật Auto White Balance
  }

  camera_initialized = true;
  Serial.println("Khởi tạo Camera thành công.");
}

void setup() {
  Serial.begin(115200);
  Serial.println("\n\n--- HỆ THỐNG SMART ACCESS CONTROL ---");

  // -------------------------------------------------------
  // FIX: Tắt SD card interface để giải phóng GPIO 2,13,14,15
  // ESP32-CAM mặc định bật SD_MMC, nó chiếm các chân này
  // và gây xung đột với buzzer/button/LED của chúng ta.
  // -------------------------------------------------------
  pinMode(2,  INPUT);
  pinMode(4,  INPUT);
  pinMode(12, INPUT);
  pinMode(13, INPUT);
  pinMode(14, INPUT);
  pinMode(15, INPUT);
  
  // 1. Setup phần cứng (GPIO)
  // BUTTON: INPUT_PULLUP → khi nhấn = LOW, khi nhả = HIGH
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  pinMode(LED_PIN,    OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  // Đảm bảo LED và Còi tắt ban đầu
  digitalWrite(LED_PIN, LOW);

  // Còi Active-LOW: HIGH = tắt còi, LOW = kêu
  // (Nếu còi của bạn là Active-HIGH: đổi HIGH ↔ LOW trong toàn bộ file)
  digitalWrite(BUZZER_PIN, HIGH);

  // --- DEBUG: In trạng thái GPIO ngay sau khi setup ---
  Serial.println("=== DEBUG: Kiểm tra GPIO sau khi setup ===");
  Serial.printf("  BUTTON_PIN (GPIO%d) = %d  (phải là 1 khi chưa nhấn)\n", BUTTON_PIN, digitalRead(BUTTON_PIN));
  Serial.printf("  BUZZER_PIN (GPIO%d) = HIGH (còi phải đang TẮT)\n",       BUZZER_PIN);
  Serial.printf("  LED_PIN    (GPIO%d) = LOW  (LED phải đang TẮT)\n",        LED_PIN);
  Serial.println("=========================================");

  // 2. Kết nối WiFi
  WiFi.begin(ssid, password);
  Serial.print("Đang kết nối WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi đã kết nối!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());

  // 3. Setup Camera
  setupCamera();

  Serial.println("\n✅ Hệ thống sẵn sàng. Nhấn nút để chụp ảnh...");
}

void openDoor() {
  Serial.println("-> Cấp quyền truy cập: HỢP LỆ!");
  digitalWrite(LED_PIN, HIGH); // Bật LED báo hiệu mở cửa
  delay(3000);                   // Đợi 3 giây
  digitalWrite(LED_PIN, LOW);  // Tắt LED
  Serial.println("-> Đã đóng cửa.");
}

void triggerAlarm() {
  Serial.println("-> Truy cập bị từ chối / Lỗi hệ thống: BÁO ĐỘNG!");
  // Nháy đèn LED và kêu còi 3 lần (pip pip pip)
  for (int i = 0; i < 3; i++) {
    digitalWrite(LED_PIN,    HIGH);
    digitalWrite(BUZZER_PIN, LOW);  // LOW để còi kêu (Active-LOW)
    delay(300);
    digitalWrite(LED_PIN,    LOW);
    digitalWrite(BUZZER_PIN, HIGH); // HIGH để tắt còi
    delay(300);
  }
}

void sendPhoto() {
  if (!camera_initialized) {
    Serial.println("Lỗi: Camera chưa sẵn sàng!");
    return;
  }

  // Thêm delay để cảm biến ổn định và phân tích ánh sáng môi trường
  delay(500);

  // Quan trọng: Bỏ qua 1-2 frame đầu tiên! 
  // Vì ESP32-CAM mất một chút thời gian để Auto Exposure (AE) và Auto White Balance (AWB) tự điều chỉnh.
  // Nếu lấy frame đầu ngay lập tức, ảnh sẽ bị tối thui (thiếu sáng) hoặc xanh lè.
  camera_fb_t * dummy_fb = esp_camera_fb_get();
  if (dummy_fb) {
    esp_camera_fb_return(dummy_fb);
  }
  delay(100); // Đợi xíu cho frame tiếp theo

  // Đây mới là ảnh thật đã được tự động đo sáng (Auto Exposure)
  camera_fb_t * fb = esp_camera_fb_get();

  if (!fb) {
    Serial.println("Lỗi: Không thể chụp ảnh");
    return;
  }

  Serial.printf("[DEBUG] Chụp ảnh thành công: %u bytes\n", fb->len);

  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(serverName);
    http.addHeader("Content-Type", "image/jpeg"); // Đảm bảo backend biết đây là file JPEG
    http.setTimeout(20000); // Tăng thời gian chờ (timeout) lên 20 giây để chờ server AI xử lý xong

    Serial.println("Đang gửi ảnh lên Server FastAPI...");
    // Gửi POST Request chứa buffer ảnh
    int httpResponseCode = http.POST(fb->buf, fb->len);

    if (httpResponseCode > 0) {
      Serial.print("Mã HTTP Response: ");
      Serial.println(httpResponseCode);
      
      String responseString = http.getString();
      Serial.println("Phản hồi từ Server: " + responseString);

      // Phân tích JSON trả về (Mong đợi: {"match": true, "user_id": "...", "action": "open"})
      StaticJsonDocument<200> doc;
      DeserializationError error = deserializeJson(doc, responseString);

      if (!error) {
        bool isMatch = doc["match"];
        if (isMatch) {
          openDoor();
        } else {
          triggerAlarm();
        }
      } else {
        Serial.print("Lỗi đọc JSON: ");
        Serial.println(error.c_str());
        triggerAlarm();
      }
    } else {
      Serial.print("Lỗi HTTP Request (Mã lỗi): ");
      Serial.println(httpResponseCode);
      triggerAlarm(); // Server sập hoặc mạng lỗi -> báo hiệu
    }
    http.end(); // Đóng kết nối
  } else {
    Serial.println("Lỗi: Mất kết nối WiFi!");
  }

  // Trả bộ đệm lại cho camera (quan trọng để tránh tràn RAM)
  esp_camera_fb_return(fb);
}

void loop() {
  // --- DEBUG: In trạng thái nút mỗi 2 giây để dễ theo dõi ---
  static unsigned long lastDebugPrint = 0;
  if (millis() - lastDebugPrint > 2000) {
    int btnVal = digitalRead(BUTTON_PIN);
    Serial.printf("[DEBUG] Button GPIO%d = %d (%s)\n",
                  BUTTON_PIN, btnVal,
                  btnVal == LOW ? "ĐANG NHẤN" : "Chưa nhấn");
    lastDebugPrint = millis();
  }

  // Đọc trạng thái Nút nhấn
  int buttonState = digitalRead(BUTTON_PIN);
  
  if (buttonState == LOW) { // INPUT_PULLUP: nhấn nút = LOW
    unsigned long current_time = millis();
    // Chống dội / Chỉ gửi ảnh khi đã qua thời gian Cooldown (5s)
    if (current_time - last_trigger_time > COOLDOWN_TIME) {
      Serial.println("\n*** NGƯỜI DÙNG VỪA BẤM NÚT! Đang chụp ảnh... ***");

      // Kêu bíp 1 cái báo hiệu đã nhận lệnh bấm
      digitalWrite(BUZZER_PIN, LOW); // LOW để còi kêu
      delay(150);
      digitalWrite(BUZZER_PIN, HIGH); // HIGH để tắt còi

      sendPhoto();
      last_trigger_time = millis(); // Cập nhật thời gian kích hoạt
    }
  }
  
  delay(50); // Nghỉ 50ms mỗi vòng lặp
}
