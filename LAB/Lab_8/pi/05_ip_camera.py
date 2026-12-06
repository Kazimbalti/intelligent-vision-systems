"""Lab 8 · Pi step 5 · YOLO on an IP security camera (RTSP) or a phone camera app.

    python 05_ip_camera.py --source "rtsp://USER:PASSWORD@192.168.1.64:554/stream1"
    python 05_ip_camera.py --source "http://192.168.1.20:8080/video"     # 'IP Webcam' Android app

The URL format depends on the camera brand (look for 'RTSP URL' in its manual). Never commit a real
password to GitHub: pass it on the command line or read it from an environment variable.

Why a reader thread? A network camera sends frames all the time. If YOLO is slower than the camera,
OpenCV's buffer fills with OLD frames and the picture lags seconds behind. The thread keeps only the
newest frame, so detection always runs on 'now'.
"""
import threading
import time
import cv2
from ultralytics import YOLO
from common import FPSMeter, banner, show, base_args


class LatestFrame:
    def __init__(self, url):
        self.cap = cv2.VideoCapture(url)
        if not self.cap.isOpened():
            raise RuntimeError(f"cannot open {url}")
        self.frame, self.ok, self.running = None, True, True
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        while self.running:
            ok, f = self.cap.read()
            if not ok:
                self.ok = False
                time.sleep(0.5)
                continue
            self.frame, self.ok = f, True

    def read(self):
        return None if self.frame is None else self.frame.copy()

    def close(self):
        self.running = False
        self.cap.release()


args = base_args("IP camera detection", model="yolo26n_ncnn_model").parse_args()
if not args.source:
    raise SystemExit("give --source rtsp://... or http://...")
model = YOLO(args.model, task="detect")
cam = LatestFrame(args.source)
meter = FPSMeter()
try:
    while True:
        frame = cam.read()
        if frame is None:
            time.sleep(0.05)
            continue
        frame = cv2.resize(frame, (args.width, args.height))
        r = model.predict(frame, imgsz=args.imgsz, conf=args.conf, classes=args.classes, verbose=False)[0]
        out = r.plot()
        banner(out, "IP camera " + ("live" if cam.ok else "RECONNECTING..."), meter.tick())
        if not show("Lab 8 - IP camera", out, args.headless):
            break
finally:
    cam.close()
