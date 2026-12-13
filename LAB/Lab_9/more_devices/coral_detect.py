"""Lab 9 · Station E · Google Coral USB Accelerator (Edge TPU, 4 TOPS INT8) on a Pi 5 or laptop.

    # 1) on an x86 Linux PC or in Colab (the Edge TPU compiler is x86 only):
    yolo export model=yolo26n.pt format=edgetpu imgsz=320      # -> yolo26n_saved_model/yolo26n_full_integer_quant_edgetpu.tflite
    # 2) on the Pi: install the Edge TPU runtime (libedgetpu1-std) as in the Ultralytics "Coral Edge TPU on a Raspberry Pi" guide
    python coral_detect.py --model yolo26n_full_integer_quant_edgetpu.tflite

Honest status (2026): the hardware works, but Google's own software stack is not maintained for new Python / OS
versions; the Ultralytics route (TFLite runtime + libedgetpu) is the practical one. Check the compiler report:
"operations that will run on Edge TPU" vs "on CPU": every CPU op slows you down.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import FPSMeter, banner, draw_det, make_detector, open_camera, show  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--model", default="yolo26n_full_integer_quant_edgetpu.tflite")
p.add_argument("--imgsz", type=int, default=320)
p.add_argument("--source", default=None)
p.add_argument("--headless", action="store_true")
a = p.parse_args()
det = make_detector("ultralytics", a.model, a.imgsz)       # Ultralytics picks the Edge TPU delegate for *_edgetpu.tflite
cam, meter = open_camera(a.source), FPSMeter()
while True:
    f = cam.read()
    if f is None:
        break
    dets = det(f)
    for d in dets:
        draw_det(f, d)
    banner(f, f"Edge TPU  infer {det.last_infer_ms:.1f} ms", meter.tick())
    if not show("Lab 9 - Coral", f, a.headless):
        break
cam.close()
