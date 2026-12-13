# Station D · ESP32-CAM (and other microcontrollers)

**Kit:** AI-Thinker ESP32-CAM with the ESP32-CAM-MB USB board (or an FTDI adapter: 5V, GND, TX→U0R, RX→U0T, IO0→GND while
flashing), a good USB cable / 5 V ≥ 1 A supply, a 2.4 GHz Wi-Fi network (phone hotspot works), a laptop with Arduino IDE 2.

**Arduino IDE:** Boards Manager → *esp32 by Espressif*. Board **AI Thinker ESP32-CAM**, PSRAM **Enabled**, Partition
**Huge APP (3MB No OTA)**, Serial Monitor **115200**.

| Step | Do | Done when | Log |
|---|---|---|---|
| 1 | *File → Examples → ESP32 → Camera → CameraWebServer*; select `CAMERA_MODEL_AI_THINKER` (in `board_config.h` on new cores); set Wi-Fi; upload | `http://<ip>/` shows the camera | IP, flash steps that tripped you |
| 2 | `python 01_stream_client.py --url http://<ip>:81/stream` | YOLO boxes on the ESP32 stream on your laptop | FPS + net/decode ms at QVGA, VGA, SVGA (table below) |
| 3 | open `02_motion_cam/02_motion_cam.ino`, upload, open the Serial Plotter | LED blinks when you wave, not when you stand still | THRESH / MIN_PIXELS you chose, false triggers |
| 4 | `03_edge_impulse_fomo.md` | FOMO centroids printed by the board | F1, RAM, ms per inference |

| Resolution | JPEG KB | net + decode ms | YOLO ms | FPS |
|---|---|---|---|---|
| QVGA 320×240 | | | | |
| VGA 640×480 | | | | |
| SVGA 800×600 | | | | |

`01_stream_client.py --demo` runs without an ESP32 (webcam or synthetic frames), to test the laptop side.
**ESP32-S3 boards** (XIAO ESP32S3 Sense, ESP32-S3-EYE): the same CameraWebServer example works (select your board);
ESP-WHO / ESP-DL face and pedestrian detection need ESP-IDF 5.x and an S3 or P4 (not the original ESP32).

| Symptom | Fix |
|---|---|
| `Failed to connect to ESP32: Timed out` | IO0 to GND, press RST, then upload (MB board: hold IO0, press RST) |
| `Brownout detector was triggered` | better cable / 5 V supply, not a laptop hub |
| `Camera init failed with error 0x105` | wrong board model, ribbon loose, PSRAM not enabled |
| stream works but very slow | lower the resolution / quality in the web UI; move closer to the access point |
