"""Lab 9 · Station A · step 4: the same camera, the same task: Pi 5 CPU (NCNN) vs the Hailo NPU.

    python 04_cpu_vs_hailo.py                                        # 300 frames each
    python 04_cpu_vs_hailo.py --cpu-model yolo26n_ncnn_model --hef /usr/share/hailo-models/yolov8s_h8l.hef
    python 04_cpu_vs_hailo.py --no-hailo --source 0                  # laptop: CPU only

Prints a table you copy into your log: end-to-end FPS, inference ms, p95, people found, temperature.
Export the CPU model once first (on the Pi):  yolo export model=yolo26n.pt format=ncnn imgsz=320
Read Amdahl in the result: the NPU makes inference ~10x faster, but end-to-end FPS rises much less. Why?
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import DEFAULT_HEF, Timer, cpu_temp, make_detector, open_camera  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--cpu-model", default="yolo26n_ncnn_model")
p.add_argument("--hef", default=DEFAULT_HEF)
p.add_argument("--imgsz", type=int, default=320)
p.add_argument("--frames", type=int, default=300)
p.add_argument("--source", default=None)
p.add_argument("--no-hailo", action="store_true")
a = p.parse_args()

if not os.path.exists(a.cpu_model) and a.cpu_model.endswith("_ncnn_model"):
    print(f"[cpu] {a.cpu_model} not found: using yolo26n.pt (export NCNN for the fair test)")
    a.cpu_model = "yolo26n.pt"
runs = [("CPU " + os.path.basename(a.cpu_model), make_detector("ultralytics", a.cpu_model, a.imgsz))]
if not a.no_hailo:
    runs.append(("Hailo " + os.path.basename(a.hef), make_detector("hailo", a.hef)))

cam = open_camera(a.source)
rows = []
for name, det in runs:
    for _ in range(30):
        det(cam.read())                                   # warm-up
    e2e, inf, people = Timer(), Timer(), 0
    for _ in range(a.frames):
        t0 = time.perf_counter()
        dets = det(cam.read())
        e2e.add((time.perf_counter() - t0) * 1000)
        inf.add(det.last_infer_ms)
        people += sum(d.cls == 0 for d in dets)
    s, si = e2e.summary(), inf.summary()
    rows.append((name, 1000 / s["mean"], si["mean"], s["p95"], people / a.frames, cpu_temp()))
    print(f"done: {name}")
cam.close()
print(f"\n{'backend':34s} {'FPS e2e':>8s} {'infer ms':>9s} {'p95 ms':>7s} {'people/frame':>13s} {'temp °C':>8s}")
for r in rows:
    print(f"{r[0]:34s} {r[1]:8.1f} {r[2]:9.1f} {r[3]:7.1f} {r[4]:13.2f} {str(r[5] or '-'):>8s}")
if len(rows) == 2:
    print(f"\ninference speed-up {rows[0][2] / max(rows[1][2], 1e-6):.1f}x · end-to-end speed-up {rows[1][1] / rows[0][1]:.1f}x")
