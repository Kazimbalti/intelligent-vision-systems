"""Lab 8 · Pi step 8 · Smoother video: a camera thread + an inference thread, and frame skipping.

The single loop (steps 2-7) waits for YOLO before it grabs the next frame, so the picture moves at
YOLO's speed. Here the camera thread shows every frame at full speed, and YOLO runs on the newest frame
it can take; the last boxes are drawn on the frames in between.

    python 08_threaded_fps.py --model yolo26n_ncnn_model --imgsz 320
    python 08_threaded_fps.py --every 3            # simpler alternative: run YOLO on every 3rd frame only
"""
import queue
import threading
from ultralytics import YOLO
from common import open_camera, FPSMeter, banner, draw_box, color_for, show, base_args

p = base_args("threaded detection", model="yolo26n_ncnn_model")
p.add_argument("--every", type=int, default=0, help="0 = threaded mode; N = single loop, YOLO on every N-th frame")
args = p.parse_args()
model = YOLO(args.model, task="detect")
cam = open_camera(args.source, args.width, args.height)
show_meter, yolo_meter = FPSMeter(), FPSMeter()
latest = []            # the most recent detections: list of (xyxy, text, colour)
lock = threading.Lock()
jobs = queue.Queue(maxsize=1)
running = True


def detect(frame):
    r = model.predict(frame, imgsz=args.imgsz, conf=args.conf, classes=args.classes, verbose=False)[0]
    return [(xyxy, f"{r.names[int(c)]} {p:.0%}", color_for(c))
            for xyxy, p, c in zip(r.boxes.xyxy.tolist(), r.boxes.conf.tolist(), r.boxes.cls.tolist())]


def worker():
    global latest
    while running:
        try:
            frame = jobs.get(timeout=0.5)
        except queue.Empty:
            continue
        dets = detect(frame)
        yolo_meter.tick()
        with lock:
            latest = dets


if not args.every:
    threading.Thread(target=worker, daemon=True).start()
n = 0
try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        n += 1
        if args.every:
            if n % args.every == 1 or args.every == 1:
                latest = detect(frame)
                yolo_meter.tick()
        elif jobs.empty():
            jobs.put(frame.copy())          # only hand over a frame when YOLO is free
        with lock:
            dets = list(latest)
        for xyxy, text, col in dets:
            draw_box(frame, xyxy, text, col)
        banner(frame, f"video {show_meter.tick():4.1f} FPS | YOLO {yolo_meter.fps:4.1f} FPS")
        if not show("Lab 8 - threaded", frame, args.headless):
            break
finally:
    running = False
    cam.close()
