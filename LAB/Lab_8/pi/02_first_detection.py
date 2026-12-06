"""Lab 8 · Pi step 2 · Your first YOLO object detection on the Raspberry Pi 5.

    python 02_first_detection.py                    # YOLO26n (PyTorch) on the Pi camera, imgsz 320
    python 02_first_detection.py --model yolo11n.pt # compare with YOLO11n
    python 02_first_detection.py --classes 0        # people only

The first run downloads yolo26n.pt (about 5 MB). Expect a few FPS with PyTorch: step 4 makes it much faster.
"""
from ultralytics import YOLO
from common import open_camera, FPSMeter, banner, show, base_args

args = base_args("first detection").parse_args()
model = YOLO(args.model)
cam = open_camera(args.source, args.width, args.height)
meter = FPSMeter()
try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        results = model.predict(frame, imgsz=args.imgsz, conf=args.conf, classes=args.classes, verbose=False)
        annotated = results[0].plot()                  # Ultralytics' own drawing
        banner(annotated, f"{args.model}  imgsz={args.imgsz}  objects: {len(results[0].boxes)}", meter.tick())
        if args.headless:
            print(f"{meter.fps:4.1f} FPS  {[results[0].names[int(c)] for c in results[0].boxes.cls]}")
        if not show("Lab 8 - YOLO on Raspberry Pi 5", annotated, args.headless):
            break
finally:
    cam.close()
