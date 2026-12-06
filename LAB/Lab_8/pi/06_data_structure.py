"""Lab 8 · Pi step 6 · Master the YOLO results data structure.

Prints, for the current frame, every number YOLO gives you, and keeps a per-class count.
Press  d  to dump the current frame's results,  s  to save them to detections.jsonl,  q  to quit.

    python 06_data_structure.py --model yolo26n_ncnn_model
"""
import json
import time
import cv2
from ultralytics import YOLO
from common import open_camera, FPSMeter, banner, base_args

args = base_args("results data structure", model="yolo26n_ncnn_model").parse_args()
model = YOLO(args.model, task="detect")
cam = open_camera(args.source, args.width, args.height)
meter = FPSMeter()


def describe(r):
    b = r.boxes
    rows = []
    for xyxy, xywhn, conf, cls in zip(b.xyxy.tolist(), b.xywhn.tolist(), b.conf.tolist(), b.cls.tolist()):
        rows.append({"name": r.names[int(cls)], "class_id": int(cls), "conf": round(conf, 3),
                     "xyxy_px": [round(v, 1) for v in xyxy], "xywhn": [round(v, 4) for v in xywhn]})
    return rows


try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        r = model.predict(frame, imgsz=args.imgsz, conf=args.conf, classes=args.classes, verbose=False)[0]
        rows = describe(r)
        counts = {}
        for d in rows:
            counts[d["name"]] = counts.get(d["name"], 0) + 1
        out = r.plot()
        banner(out, "  ".join(f"{k}:{v}" for k, v in counts.items()) or "nothing", meter.tick())
        if args.headless:
            print(counts)
            continue
        cv2.imshow("Lab 8 - data structure", out)
        k = cv2.waitKey(1) & 0xFF
        if k in (ord("q"), 27):
            break
        if k == ord("d"):
            print(f"\norig_shape={r.orig_shape}  speed(ms)={ {k: round(v, 1) for k, v in r.speed.items()} }")
            print(f"boxes.xyxy {tuple(r.boxes.xyxy.shape)}  boxes.conf {tuple(r.boxes.conf.shape)}  boxes.cls {tuple(r.boxes.cls.shape)}")
            for d in rows:
                print("  ", d)
        if k == ord("s"):
            with open("detections.jsonl", "a") as f:
                f.write(json.dumps({"time": time.time(), "objects": rows}) + "\n")
            print("saved to detections.jsonl")
finally:
    cam.close()
