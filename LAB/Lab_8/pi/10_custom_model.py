"""Lab 8 · Pi step 10 · Run YOUR trained model (e.g. the pothole detector from Lab 8E) on the Pi.

1. In Colab (Lab 8F):  YOLO("pothole_yolo26n.pt").export(format="ncnn", imgsz=320)
2. Copy the folder pothole_yolo26n_ncnn_model/ to the Pi (USB stick, scp or FileZilla).
3. python 10_custom_model.py --model pothole_yolo26n_ncnn_model --imgsz 320 --conf 0.36

Every detection is appended to detections.csv (time, class, confidence, box) so you can report how
many potholes were seen on a drive or a walk.
"""
import csv
import os
import time
from ultralytics import YOLO
from common import open_camera, FPSMeter, banner, draw_box, color_for, show, base_args

args = base_args("custom model", model="pothole_yolo26n_ncnn_model").parse_args()
model = YOLO(args.model, task="detect")
print("classes of this model:", model.names)
cam = open_camera(args.source, args.width, args.height)
meter = FPSMeter()
new_file = not os.path.exists("detections.csv")
log = open("detections.csv", "a", newline="")
writer = csv.writer(log)
if new_file:
    writer.writerow(["time", "class", "conf", "x1", "y1", "x2", "y2"])
total = 0
try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        r = model.predict(frame, imgsz=args.imgsz, conf=args.conf, verbose=False)[0]
        for xyxy, conf, cls in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), r.boxes.cls.tolist()):
            draw_box(frame, xyxy, f"{r.names[int(cls)]} {conf:.0%}", color_for(cls))
            writer.writerow([f"{time.time():.2f}", r.names[int(cls)], f"{conf:.3f}"] + [f"{v:.0f}" for v in xyxy])
        total += len(r.boxes)
        banner(frame, f"{os.path.basename(args.model)}: {len(r.boxes)} now, {total} logged", meter.tick())
        if not show("Lab 8 - my model", frame, args.headless):
            break
finally:
    log.close()
    cam.close()
