# Station A · Raspberry Pi 5 + Hailo NPU (AI Kit / AI HAT+ / AI HAT+ 2)

**Kit:** Raspberry Pi 5 (8 GB), active cooler, Hailo board (AI Kit or AI HAT+ 13 TOPS = Hailo-8L · AI HAT+ 26 TOPS = Hailo-8 ·
AI HAT+ 2 = Hailo-10H), Camera Module 3 (22→15-pin cable), 27 W USB-C supply, **USB-C power meter**, monitor or VNC.

**Software (once, before the lab):** Raspberry Pi OS Bookworm 64-bit (or newer), then
```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y hailo-all            # Hailo-8 / 8L      (AI HAT+ 2: sudo apt install -y hailo-h10-all)
sudo reboot
python3 -m venv --system-site-packages ~/edge-env && source ~/edge-env/bin/activate
pip install ultralytics ncnn
```
PCIe Gen 3 makes the Hailo faster: `sudo raspi-config` → Advanced → PCIe Speed → Yes (the AI HAT+ enables it automatically on current OS images).

| Step | Run | Done when | Log |
|---|---|---|---|
| 0 | `bash 01_check_hailo.sh` | `lspci` shows Hailo, `identify` prints HAILO8L / HAILO8 / HAILO10H | architecture, OS, kernel |
| 1 | `bash 02_rpicam_ai_demos.sh` | detection, pose and segmentation ran | FPS of each demo |
| 2 | `python 03_picamera2_hailo_detect.py` | boxes + scores live; `detections.csv` written | FPS with drawing on / off (`d`) |
| 3 | `yolo export model=yolo26n.pt format=ncnn imgsz=320` then `python 04_cpu_vs_hailo.py` | table printed | inference and end-to-end speed-up: explain the gap (Amdahl) |
| 4 | `python 05_people_counter.py` | IN/OUT counts are right for 5 walks across the line | errors + why (occlusion, ID switches) |
| 5 | `bash 06_hailo_apps_tour.sh` | 3 apps ran; you found `app_callback` | FPS of hailo-detect vs your step 2 script |
| 6 | `python ../shootout/benchmark.py --device "pi5+hailo8l" --backend hailo --model yolov8s_h8l.hef --watts <meter> --price 150` | a row in `results.csv` | the row |
| ext | `07_compile_custom_hef.md` | your Lab 8E model as a `.hef` | accuracy before / after |

**Measure watts** on the USB-C meter *while* step 6 runs (and idle before it). Use `_h8.hef` files on a Hailo-8 and
models built for `hailo10h` on the AI HAT+ 2: a `.hef` for the wrong chip fails with `HAILO_INVALID_HEF`.

| Symptom | Fix |
|---|---|
| no Hailo in `lspci` | reseat the HAT / ribbon, `sudo apt full-upgrade`, reboot |
| `HAILO_INVALID_HEF` | `.hef` compiled for another chip: check `identify` |
| `Hailo device busy` | another program holds the NPU: close rpicam-hello / hailo-apps, or reboot |
| `No module named picamera2` in the venv | make the venv with `--system-site-packages` |
| FPS falls after a minute | cooler connected? `vcgencmd measure_temp`, `vcgencmd get_throttled` |
