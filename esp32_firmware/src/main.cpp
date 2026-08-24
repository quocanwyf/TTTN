#include <Arduino.h>
#include <ArduinoJson.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include "esp_camera.h"
#include "secrets.h"

#define BUTTON_PIN 15
#define BUZZER_PIN 2
#define LED_PIN 4
#define PWDN_GPIO_NUM 32
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM 0
#define SIOD_GPIO_NUM 26
#define SIOC_GPIO_NUM 27
#define Y9_GPIO_NUM 35
#define Y8_GPIO_NUM 34
#define Y7_GPIO_NUM 39
#define Y6_GPIO_NUM 36
#define Y5_GPIO_NUM 21
#define Y4_GPIO_NUM 19
#define Y3_GPIO_NUM 18
#define Y2_GPIO_NUM 5
#define VSYNC_GPIO_NUM 25
#define HREF_GPIO_NUM 23
#define PCLK_GPIO_NUM 22

constexpr unsigned long WIFI_TIMEOUT_MS = 15000;
constexpr unsigned long WIFI_RETRY_INTERVAL_MS = 10000;
constexpr unsigned long COOLDOWN_MS = 5000;
constexpr int BURST_FRAMES = 3;
bool cameraReady = false;
unsigned long lastTrigger = 0;
unsigned long lastWifiAttempt = 0;

bool connectWifi() {
  if (WiFi.status() == WL_CONNECTED) return true;
  WiFi.disconnect();
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  const unsigned long started = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - started < WIFI_TIMEOUT_MS) delay(250);
  lastWifiAttempt = millis();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.printf("Wi-Fi connected: %s\n", WiFi.localIP().toString().c_str());
    return true;
  }
  Serial.println("Wi-Fi timeout; continuing offline and retrying later.");
  return false;
}

void setupCamera() {
  camera_config_t c{};
  c.ledc_channel = LEDC_CHANNEL_0; c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = Y2_GPIO_NUM; c.pin_d1 = Y3_GPIO_NUM; c.pin_d2 = Y4_GPIO_NUM; c.pin_d3 = Y5_GPIO_NUM;
  c.pin_d4 = Y6_GPIO_NUM; c.pin_d5 = Y7_GPIO_NUM; c.pin_d6 = Y8_GPIO_NUM; c.pin_d7 = Y9_GPIO_NUM;
  c.pin_xclk = XCLK_GPIO_NUM; c.pin_pclk = PCLK_GPIO_NUM; c.pin_vsync = VSYNC_GPIO_NUM;
  c.pin_href = HREF_GPIO_NUM; c.pin_sccb_sda = SIOD_GPIO_NUM; c.pin_sccb_scl = SIOC_GPIO_NUM;
  c.pin_pwdn = PWDN_GPIO_NUM; c.pin_reset = RESET_GPIO_NUM; c.xclk_freq_hz = 10000000;
  c.pixel_format = PIXFORMAT_JPEG; c.frame_size = FRAMESIZE_VGA; c.jpeg_quality = 12; c.fb_count = 1;
  if (esp_camera_init(&c) != ESP_OK) { Serial.println("Camera init failed."); return; }
  sensor_t *s = esp_camera_sensor_get();
  if (s) { s->set_brightness(s, 1); s->set_contrast(s, 1); s->set_gainceiling(s, GAINCEILING_128X); s->set_aec2(s, 1); }
  cameraReady = true;
}

void signalGranted() { digitalWrite(LED_PIN, HIGH); delay(1500); digitalWrite(LED_PIN, LOW); }
void signalDenied() {
  for (int i = 0; i < 3; ++i) { digitalWrite(LED_PIN, HIGH); digitalWrite(BUZZER_PIN, LOW); delay(200); digitalWrite(LED_PIN, LOW); digitalWrite(BUZZER_PIN, HIGH); delay(200); }
}

bool postFrame(camera_fb_t *fb, bool &authorized) {
  HTTPClient http;
  http.begin(SERVER_URL);
  http.addHeader("Content-Type", "image/jpeg");
  http.addHeader("X-Device-Token", DEVICE_TOKEN);
  http.setTimeout(20000);
  const int code = http.POST(fb->buf, fb->len);
  if (code != 200) { Serial.printf("Upload failed: HTTP %d\n", code); http.end(); return false; }
  const String body = http.getString();
  http.end();
  StaticJsonDocument<256> doc;
  const DeserializationError error = deserializeJson(doc, body);
  if (error) { Serial.printf("Invalid response JSON: %s\n", error.c_str()); return false; }
  authorized = doc["match"] | false;
  Serial.printf("Decision: match=%s reason=%s\n", authorized ? "true" : "false", doc["reason"] | "none");
  return true;
}

void captureBurst() {
  if (!cameraReady || !connectWifi()) { signalDenied(); return; }
  camera_fb_t *warmup = esp_camera_fb_get(); if (warmup) esp_camera_fb_return(warmup);
  bool hadResponse = false;
  for (int i = 0; i < BURST_FRAMES; ++i) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) continue;
    bool authorized = false;
    const bool responded = postFrame(fb, authorized);
    esp_camera_fb_return(fb);
    hadResponse = hadResponse || responded;
    if (authorized) { signalGranted(); return; }
    delay(150);
  }
  Serial.println(hadResponse ? "Burst denied." : "No valid server response.");
  signalDenied();
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP); pinMode(LED_PIN, OUTPUT); pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW); digitalWrite(BUZZER_PIN, HIGH);
  connectWifi();
  setupCamera();
  Serial.println("ESP32-CAM ready.");
}

void loop() {
  if (WiFi.status() != WL_CONNECTED && millis() - lastWifiAttempt >= WIFI_RETRY_INTERVAL_MS) connectWifi();
  if (digitalRead(BUTTON_PIN) == LOW && millis() - lastTrigger >= COOLDOWN_MS) {
    lastTrigger = millis();
    digitalWrite(BUZZER_PIN, LOW); delay(100); digitalWrite(BUZZER_PIN, HIGH);
    captureBurst();
  }
  delay(50);
}
