# Lab 8H · YOLO on the Raspberry Pi 5 (+ SunFounder Fusion HAT+)

Companion to **Lecture 8 — YOLO & Object Detection on the Edge**, Level 7.
Eleven short scripts, one new idea each. Run them **in order** on the Pi desktop (monitor or VNC).
Every script also runs on a laptop for testing: add `--source 0` (webcam) or `--source video.mp4`, and `--headless` over SSH.

| # | Script | New idea | Done when |
|---|---|---|---|
| 1 | `01_camera_test.py` | picamera2 frames in OpenCV | live picture + FPS |
| 2 | `02_first_detection.py` | `YOLO("yolo26n.pt")`, `results[0].plot()` | boxes on the camera, note the FPS |
| 3 | `03_export_ncnn.py` | export to **NCNN** at the size you run | `yolo26n_ncnn_model/` exists |
| 4 | `04_fast_ncnn.py` | NCNN + per-stage timing | FPS several times higher than step 2 |
| 5 | `05_ip_camera.py` | RTSP / HTTP camera, newest-frame thread | detection on a network camera |
| 6 | `06_data_structure.py` | `boxes.xyxy / xywhn / conf / cls`, `names`, `speed`; JSON log | press `d`, explain every number |
| 7 | `07_custom_boxes.py` | your own OpenCV drawing, people counter, feet point | clean overlay |
| 8 | `08_threaded_fps.py` | camera thread + YOLO thread, frame skipping | smooth video at camera speed |
| 9 | `09_pan_tilt_tracker.py` | **Fusion HAT+** servos follow a target (P-controller + dead zone) | the camera follows you |
| 10 | `10_custom_model.py` | your Lab 8E model (e.g. potholes), CSV log | your detector live on the Pi |
| 11 | `11_yoloe_text_prompt.py` | YOLOE-26 open vocabulary: type what to find | finds "red cup" without training |

## 1 · Hardware (SunFounder AI Fusion Lab Kit)

Raspberry Pi 5 (4 or 8 GB) · official active cooler · Raspberry Pi Camera Module (Pi 5 needs the **22-pin → 15-pin** camera cable) ·
SunFounder **Fusion HAT+** with its battery · pan-tilt servo kit (optional, step 9) · microSD 32 GB+ · 5 V 3 A USB-C supply.

Assembly, in this order (SunFounder *Quick Start → Assemble the Fusion HAT+*):
1. Build the base, stick the battery to it, fix the Pi on its standoffs.
2. Connect the camera ribbon (FPC) cable to the Pi **before** the HAT covers the connector (contacts facing the right way, latch closed).
3. Press the Fusion HAT+ onto the 40-pin header; insert the battery. **The HAT does not work without the battery.**
4. **Charge the battery fully before first use** (USB-C into the HAT, ~2 h; both battery LEDs on = above 7.4 V).
   The HAT powers the Pi: press its power button briefly to switch on. You can keep USB-C plugged in while you work.
5. Pan-tilt: pan servo → channel **2**, tilt servo → channel **3**. Centre the servos (angle 0) before fixing the horns.

## 2 · Software

Raspberry Pi OS **Bookworm 64-bit** (see [Tutorial 01 · Raspberry Pi 5 setup](https://kazimbalti.github.io/intelligent-vision-systems/tutorials/01_raspberry_pi.html)).
SunFounder's image *"Raspberry Pi OS with AI Fusion Lab Kit"* comes with everything pre-installed.

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y python3-picamera2 python3-opencv libopenblas-dev
rpicam-hello -t 5000                      # camera test: you should see a 5-second preview

# a virtual environment that can still see the system picamera2
python3 -m venv --system-site-packages ~/yolo-env
source ~/yolo-env/bin/activate
pip install -U pip
pip install ultralytics ncnn               # pulls a CPU build of PyTorch for ARM
```
Fusion HAT+ library (step 9 only): install it as described in SunFounder's AI Lab Kit documentation
(*Quick Start*), then test with `python -c "from fusion_hat.servo import Servo; Servo(2).angle(0)"`.

Get the scripts:
```bash
git clone --depth 1 https://github.com/Kazimbalti/intelligent-vision-systems.git
cd intelligent-vision-systems/LAB/Lab_8/pi
python 01_camera_test.py
```

## 3 · Troubleshooting

| Symptom | Fix |
|---|---|
| `Camera __init__ sequence did not complete` / no camera | ribbon cable reversed or loose; `rpicam-hello --list-cameras` |
| `numpy.dtype size changed` | `pip install "numpy<2"` inside the venv |
| `libopenblas.so.0: cannot open` | `sudo apt install libopenblas-dev` |
| Pi freezes during export | add swap: set `CONF_SWAPSIZE=2048` in `/etc/dphys-swapfile`, then `sudo dphys-swapfile setup && sudo dphys-swapfile swapon` |
| Servos do not move | battery in and charged? HAT library installed? correct channel (2 / 3)? |
| Camera turns away from the target | flip `PAN_DIR` / `TILT_DIR` in `09_pan_tilt_tracker.py` |
| Very low FPS | use the NCNN model (step 3–4), `--imgsz 320`, `--classes 0`; keep the active cooler on |
| Blue faces | colour order: picamera2 `RGB888` is already OpenCV's BGR; do not convert it again |

## 4 · What to hand in (Lab 8H)

A table of **FPS** for: PyTorch 320, NCNN 320, NCNN 640, threaded NCNN 320 (steps 2, 4, 8) · a 20-second screen video of
step 7 or 9 · the output of step 6 (`d`) with every field explained in one line each · one paragraph: which model, format and
image size would you deploy for the restaurant project, and why?
