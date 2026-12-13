"""Lab 9 · Station E · Raspberry Pi AI Camera (Sony IMX500): the network runs INSIDE the camera sensor.

    sudo apt install imx500-all && sudo reboot
    python imx500_detect.py                                   # MobileNet-SSD (bundled)
    python imx500_detect.py --model /usr/share/imx500-models/imx500_network_yolo11n_pp.rpk   # if installed

The Pi only receives the image AND the output tensors in each frame's metadata, so the CPU stays almost idle:
compare `top` with Station A. Based on Picamera2's IMX500 examples (imx500_object_detection_demo.py): if an argument
or output layout differs on your version, open that example (/usr/share/doc or the picamera2 GitHub) and compare.
Output layout for the bundled SSD: boxes (N, 4) as y0, x0, y1, x1 normalised · scores (N,) · classes (N,).
"""
import argparse
import time

p = argparse.ArgumentParser()
p.add_argument("--model", default="/usr/share/imx500-models/imx500_network_ssd_mobilenetv2_fpnlite_320x320_pp.rpk")
p.add_argument("--conf", type=float, default=0.5)
p.add_argument("--seconds", type=float, default=60)
a = p.parse_args()

from picamera2 import Picamera2  # noqa: E402
from picamera2.devices import IMX500  # noqa: E402

imx = IMX500(a.model)                         # uploads the network to the sensor (first time: ~1 minute)
cam = Picamera2(imx.camera_num)
cam.start(cam.create_preview_configuration(controls={"FrameRate": 30}, buffer_count=12), show_preview=True)
labels = getattr(imx.network_intrinsics, "labels", None) if getattr(imx, "network_intrinsics", None) else None
t0, n = time.time(), 0
while time.time() - t0 < a.seconds:
    md = cam.capture_metadata()
    out = imx.get_outputs(md, add_batch=True)
    if out is None:
        continue
    n += 1
    boxes, scores, classes = out[0][0], out[1][0], out[2][0]
    found = [(labels[int(c)] if labels else int(c), round(float(s), 2)) for s, c in zip(scores, classes) if s >= a.conf]
    if n % 15 == 0:
        print(f"{n / (time.time() - t0):5.1f} results/s  {found[:6]}")
cam.stop()
