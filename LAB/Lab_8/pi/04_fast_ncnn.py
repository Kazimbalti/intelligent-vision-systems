"""Lab 8 · Pi step 4 · YOLO optimised for the Pi 5: the NCNN model + an FPS counter.

    python 04_fast_ncnn.py --model yolo26n_ncnn_model --imgsz 320

Ultralytics' Raspberry Pi 5 benchmark (YOLO26n, 640): PyTorch 299 ms -> NCNN 67 ms per image.
Try: --imgsz 640 vs 320, --model yolo26s_ncnn_model, --classes 0. Write your FPS in the lab sheet.
"""
import time
from ultralytics import YOLO
from common import open_camera, FPSMeter, banner, show, base_args

args = base_args("NCNN detection", model="yolo26n_ncnn_model").parse_args()
model = YOLO(args.model, task="detect")
cam = open_camera(args.source, args.width, args.height)
meter = FPSMeter()
stats = []
try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        r = model.predict(frame, imgsz=args.imgsz, conf=args.conf, classes=args.classes, verbose=False)[0]
        stats.append(r.speed)
        out = r.plot()
        sp = r.speed
        banner(out, f"pre {sp['preprocess']:.0f} | infer {sp['inference']:.0f} | post {sp['postprocess']:.0f} ms", meter.tick())
        if not show("Lab 8 - NCNN on Raspberry Pi 5", out, args.headless):
            break
finally:
    cam.close()
    if stats:
        n = len(stats)
        avg = {k: sum(s[k] for s in stats) / n for k in stats[0]}
        print(f"{n} frames · mean ms: " + ", ".join(f"{k} {v:.1f}" for k, v in avg.items()) + f" · loop {meter.fps:.1f} FPS")
