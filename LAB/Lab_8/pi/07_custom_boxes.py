"""Lab 8 · Pi step 7 · Draw your own boxes in OpenCV (a cleaner look than r.plot()).

Corner-style boxes, one colour per class, a people counter and a dot at each person's feet: the point
a restaurant or padel analysis uses to decide WHERE someone is standing.

    python 07_custom_boxes.py --model yolo26n_ncnn_model --classes 0
"""
import cv2
from ultralytics import YOLO
from common import open_camera, FPSMeter, banner, draw_box, color_for, show, base_args

args = base_args("custom boxes", model="yolo26n_ncnn_model").parse_args()
model = YOLO(args.model, task="detect")
cam = open_camera(args.source, args.width, args.height)
meter = FPSMeter()
try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        r = model.predict(frame, imgsz=args.imgsz, conf=args.conf, classes=args.classes, verbose=False)[0]
        people = 0
        for xyxy, conf, cls in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), r.boxes.cls.tolist()):
            name = r.names[int(cls)]
            draw_box(frame, xyxy, f"{name} {conf:.0%}", color_for(cls))
            if name == "person":
                people += 1
                x1, y1, x2, y2 = map(int, xyxy)
                cv2.circle(frame, ((x1 + x2) // 2, y2), 6, (0, 0, 255), -1)   # feet point
        banner(frame, f"People: {people}   objects: {len(r.boxes)}", meter.tick())
        if not show("Lab 8 - custom boxes", frame, args.headless):
            break
finally:
    cam.close()
