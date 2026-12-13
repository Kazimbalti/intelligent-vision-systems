"""Lab 9 · Station A · step 3: your own detection loop with Picamera2 + the Hailo NPU.

    python 03_picamera2_hailo_detect.py                              # default yolov8s_h8l.hef, Pi camera
    python 03_picamera2_hailo_detect.py --model /usr/share/hailo-models/yolov8s_h8.hef   # on a Hailo-8
    python 03_picamera2_hailo_detect.py --model my.hef --labels my_classes.txt          # your own model (step 7)
    python 03_picamera2_hailo_detect.py --backend ultralytics --source 0                # laptop test, no Hailo

Keys: d = drawing on/off (measure its cost) · s = save a snapshot · q = quit. Every detection is logged to detections.csv.

Two camera streams: 'main' (1280 x 960) for display and 'lores' (exactly the model's input size) for the NPU. The ISP
scales in hardware, so the CPU never resizes (Lecture 9, Level 1). Box order from the .hef is (y0, x0, y1, x1), 0..1.
"""
import csv
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import COCO, DEFAULT_HEF, Detection, FPSMeter, banner, base_args, draw_det, make_detector, open_camera, show  # noqa: E402

p = base_args("Picamera2 + Hailo detection")
p.add_argument("--labels", default=None, help="text file, one class name per line (custom models)")
args = p.parse_args()
names = [l.strip() for l in open(args.labels)] if args.labels else COCO
DISPLAY = (1280, 960)


def pi_hailo_frames(hef):
    """Generator of (display_frame_bgr, detections, infer_ms) using the two-stream Picamera2 set-up."""
    from picamera2 import Picamera2
    from picamera2.devices import Hailo
    with Hailo(hef) as hailo:
        mh, mw, _ = hailo.get_input_shape()
        cam = Picamera2()
        cam.configure(cam.create_preview_configuration(
            main={"size": DISPLAY, "format": "RGB888"},          # RGB888 = B,G,R bytes = OpenCV order
            lores={"size": (mw, mh), "format": "RGB888"}))
        cam.start()
        time.sleep(0.5)
        print(f"[hailo] {os.path.basename(hef)} input {mw}x{mh}")
        try:
            while True:
                small = cam.capture_array("lores")
                big = cam.capture_array("main")
                t0 = time.perf_counter()
                out = hailo.run(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
                ms = (time.perf_counter() - t0) * 1000
                W, H = DISPLAY
                dets = [Detection(x0 * W, y0 * H, x1 * W, y1 * H, float(s), c)
                        for c, rows in enumerate(out) for y0, x0, y1, x1, s in rows if s >= args.conf]
                yield big, dets, ms
        finally:
            cam.stop()


def generic_frames():
    det = make_detector(args.backend, args.model, args.imgsz, args.conf)
    cam = open_camera(args.source, args.width, args.height)
    try:
        while True:
            f = cam.read()
            if f is None:
                return
            dets = det(f)
            yield f, dets, det.last_infer_ms
    finally:
        cam.close()


frames = pi_hailo_frames(args.model or DEFAULT_HEF) if (args.backend == "hailo" and args.source is None) else generic_frames()
meter, drawing, n = FPSMeter(), True, 0
log = csv.writer(open("detections.csv", "w", newline=""))
log.writerow(["time", "frame", "class", "score", "x1", "y1", "x2", "y2", "infer_ms"])
for frame, dets, infer_ms in frames:
    n += 1
    for d in dets:
        log.writerow([f"{time.time():.3f}", n, names[d.cls] if d.cls < len(names) else d.cls, f"{d.score:.3f}",
                      int(d.x1), int(d.y1), int(d.x2), int(d.y2), f"{infer_ms:.1f}"])
    fps = meter.tick()
    if drawing:
        for d in dets:
            draw_det(frame, d, (0, 200, 0) if d.cls == 0 else (255, 140, 0))
    banner(frame, f"{args.backend}  objects {len(dets)}  NPU/infer {infer_ms:4.1f} ms  draw {'on' if drawing else 'off'}", fps)
    if args.headless and n % 30 == 0:
        print(f"{fps:5.1f} FPS  infer {infer_ms:4.1f} ms  " + ", ".join(f"{names[d.cls]} {d.score:.2f}" for d in dets[:6]))
    if not args.headless:
        cv2.imshow("Lab 9 - Picamera2 + Hailo", frame)
        k = cv2.waitKey(1) & 0xFF
        if k in (ord("q"), 27):
            break
        if k == ord("d"):
            drawing = not drawing
        if k == ord("s"):
            cv2.imwrite(f"snap_{n}.jpg", frame); print("saved", f"snap_{n}.jpg")
    if args.max_frames and n >= args.max_frames:
        break
print(f"{n} frames, last FPS {meter.fps:.1f}; detections in detections.csv")
