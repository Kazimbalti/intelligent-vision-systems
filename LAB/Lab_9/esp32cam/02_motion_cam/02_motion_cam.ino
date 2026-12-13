/*  Lab 9 · Station D · step 3: motion detection ON the ESP32-CAM (no network, no neural network).

    Board: "AI Thinker ESP32-CAM" (esp32 by Espressif, core 2.0.x or 3.x) · PSRAM: Enabled · Partition: Huge APP.
    Flash: IO0 -> GND, press RST, Upload; remove the wire, press RST. Serial Monitor at 115200.

    Every frame: 160 x 120 greyscale (19 200 bytes). We compare a 1-in-4 subsample (every 2nd pixel of every 2nd row
    = 4 800 pixels) with the previous frame. If more than MIN_PIXELS changed by more than THRESH grey levels for
    TRIGGER_FRAMES frames in a row -> "MOTION": the flash LED blinks and a line is printed (extend: save a JPEG to
    the SD card, send an HTTP request, wake a Pi + Hailo). Tune THRESH / MIN_PIXELS in your log.
*/
#include "esp_camera.h"

// ---- AI-Thinker ESP32-CAM pins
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
#define FLASH_LED 4

const int W = 160, H = 120;
const int THRESH = 25;          // grey levels: smaller = more sensitive (and more noise)
const int MIN_PIXELS = 150;     // of the 4 800 compared pixels
const int TRIGGER_FRAMES = 2;   // debounce: frames in a row
uint8_t prev[(W / 2) * (H / 2)];
bool havePrev = false;
int streak = 0;
uint32_t events = 0;

bool initCamera() {
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = Y2_GPIO_NUM; c.pin_d1 = Y3_GPIO_NUM; c.pin_d2 = Y4_GPIO_NUM; c.pin_d3 = Y5_GPIO_NUM;
  c.pin_d4 = Y6_GPIO_NUM; c.pin_d5 = Y7_GPIO_NUM; c.pin_d6 = Y8_GPIO_NUM; c.pin_d7 = Y9_GPIO_NUM;
  c.pin_xclk = XCLK_GPIO_NUM; c.pin_pclk = PCLK_GPIO_NUM; c.pin_vsync = VSYNC_GPIO_NUM; c.pin_href = HREF_GPIO_NUM;
  c.pin_sccb_sda = SIOD_GPIO_NUM; c.pin_sccb_scl = SIOC_GPIO_NUM;
  c.pin_pwdn = PWDN_GPIO_NUM; c.pin_reset = RESET_GPIO_NUM;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_GRAYSCALE;   // 1 byte per pixel
  c.frame_size = FRAMESIZE_QQVGA;         // 160 x 120
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;       // always the newest frame
  return esp_camera_init(&c) == ESP_OK;
}

void alarm() {
  events++;
  Serial.printf("MOTION #%lu at %lu ms\n", (unsigned long)events, (unsigned long)millis());
  for (int i = 0; i < 2; i++) { digitalWrite(FLASH_LED, HIGH); delay(40); digitalWrite(FLASH_LED, LOW); delay(60); }
}

void setup() {
  Serial.begin(115200);
  pinMode(FLASH_LED, OUTPUT);
  if (!initCamera()) { Serial.println("Camera init failed: check the board type, PSRAM enabled, 5 V >= 1 A"); while (true) delay(1000); }
  Serial.println("motion cam ready: changed_pixels,fps (open the Serial Plotter to see it)");
}

void loop() {
  uint32_t t0 = millis();
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) { Serial.println("frame failed"); return; }
  uint32_t changed = 0;
  int k = 0;
  for (int y = 0; y < H; y += 2) {
    for (int x = 0; x < W; x += 2, k++) {
      uint8_t v = fb->buf[y * W + x];
      if (havePrev && abs((int)v - (int)prev[k]) > THRESH) changed++;
      prev[k] = v;
    }
  }
  esp_camera_fb_return(fb);
  havePrev = true;
  streak = (changed > MIN_PIXELS) ? streak + 1 : 0;
  if (streak == TRIGGER_FRAMES) alarm();
  float fps = 1000.0f / max<uint32_t>(1, millis() - t0);
  Serial.printf("%lu,%.1f\n", (unsigned long)changed, fps);   // Serial Plotter friendly
}
