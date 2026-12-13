"""Lab 9 · Station E · Rockchip RK3588 boards (Orange Pi 5, Radxa ROCK 5B, ...): 6 TOPS, 3-core NPU.

    # 1) on an x86 Linux PC (RKNN-Toolkit2 is x86 / aarch64 Linux only):
    pip install ultralytics
    yolo export model=yolo26n.pt format=rknn name=rk3588 imgsz=640       # -> yolo26n_rknn_model/
    # 2) copy the folder to the board, then on the board:
    pip install ultralytics rknn-toolkit-lite2
    python rknn_detect.py --model yolo26n_rknn_model --source 0

Ultralytics runs .rknn through rknn-toolkit-lite2. The board's vendor OS image must ship the NPU driver
(cat /sys/kernel/debug/rknpu/version). Watch NPU load: sudo cat /sys/kernel/debug/rknpu/load
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import FPSMeter, banner, draw_det, make_detector, open_camera, show  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--model", default="yolo26n_rknn_model")
p.add_argument("--imgsz", type=int, default=640, help="must equal the export imgsz")
p.add_argument("--source", default="0")
p.add_argument("--headless", action="store_true")
a = p.parse_args()
det = make_detector("ultralytics", a.model, a.imgsz)
cam, meter = open_camera(a.source), FPSMeter()
while True:
    f = cam.read()
    if f is None:
        break
    for d in det(f):
        draw_det(f, d)
    banner(f, f"RK3588 NPU  infer {det.last_infer_ms:.1f} ms", meter.tick())
    if not show("Lab 9 - RK3588", f, a.headless):
        break
cam.close()
