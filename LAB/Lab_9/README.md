# Lab 9 — Computer Vision on Embedded Devices (workshop)

Companion to **[Lecture 9 — Computer Vision on Embedded Devices](https://kazimbalti.github.io/intelligent-vision-systems/lectures/09_Embedded_CV.html)**.
All parts and Colab links: **[labs page → Lab 9](https://kazimbalti.github.io/intelligent-vision-systems/labs.html#lab-9-embedded)**.

## Part 1 · Colab notebooks (any laptop, free CPU runtime)

| Part | Notebook | You build | ⏱ |
|---|---|---|---|
| 9A | `01-edge-budgets.ipynb` | frame memory, sequential vs pipelined FPS, Amdahl, TOPS → FPS, energy and battery life | 40 min |
| 9B | `02-int8-quantization-from-scratch.ipynb` | symmetric / asymmetric / per-channel INT8, calibration, an integer-only forward pass, 8 → 2 bits | 50 min |
| 9C | `03-export-and-benchmark-every-format.ipynb` | YOLO26n → ONNX, OpenVINO FP32/INT8, NCNN; honest p50/p95 benchmark; accuracy after conversion | 45 min |
| 9D | `04-classical-cv-for-microcontrollers.ipynb` | frame differencing, running background, colour centroid, op counting, a motion gate | 40 min |
| 9E | `05-device-shootout-analysis.ipynb` | FPS/W, FPS/$, landscape, Pareto front, weighted decision + sensitivity, TOPSIS, radar | 45 min |

`lab9_checks.py` holds the ✅ auto-checks (the notebooks download it in Colab).

## Part 2 · Device stations (workshop day)

Groups of 3: **driver** (types), **navigator** (reads the README, watches the clock), **scientist** (logs every number).
Four stations × 35 minutes, then the 45-minute **shoot-out**. Each folder has a README with *kit · steps · done when · measure*.

| Station | Folder | Device | Highlights |
|---|---|---|---|
| A | `hailo/` | Raspberry Pi 5 + AI Kit / AI HAT+ / AI HAT+ 2 (Hailo-8L / 8 / 10H) | rpicam demos, Picamera2 + Hailo loop, CPU vs NPU, people counter, hailo-apps, custom `.hef` |
| B | `fusion_hat/` | Raspberry Pi 5 + SunFounder Fusion HAT+ (+ Hailo) | servo check, NPU pan-tilt with PID, vision alarm, CPU vs NPU tracking stability |
| C | `jetson/` | Jetson Nano (JetPack 4.6) or Orin Nano Super (JetPack 6) | jetson-inference detectNet, CSI camera via GStreamer, TensorRT FP16/INT8 |
| D | `esp32cam/` | AI-Thinker ESP32-CAM (+ ESP32-S3 if you have one) | CameraWebServer, split computing, on-chip motion, Edge Impulse FOMO |
| E | `more_devices/` | Pi AI Camera (IMX500), Coral, OAK-D, RK3588, MaixCAM, OpenMV | one starter script each |
| ★ | `shootout/` | every device | `benchmark.py`: the same accuracy + 5-minute speed test everywhere → one CSV row |

`common/edgecv.py` is shared by the station scripts: camera (Pi camera, webcam, file, URL, `synthetic`), detectors
(`hailo` or `ultralytics`), timing and drawing. **Every Python station script can be tried on a laptop first**:
`--backend ultralytics --source 0` (or `--source synthetic`), plus `--dry-run` for the servo scripts.

## Setup

```bash
git clone --depth 1 https://github.com/Kazimbalti/intelligent-vision-systems.git
cd intelligent-vision-systems/LAB/Lab_9
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
On the Raspberry Pi use `python3 -m venv --system-site-packages ~/edge-env` so picamera2 and the Hailo bindings stay visible.

## Hand-in (Lab 9)

1. 9A-9E with all ✅ and the questions answered.
2. Your **station log** (one page per station: commands, FPS, ms, watts, temperature, problems and fixes).
3. Your group's `results.csv` row(s) from the shoot-out.
4. The **2-page comparative report** (Lecture 9 *class shoot-out* slide; marking 20).
5. An AI-use declaration.
