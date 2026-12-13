"""Shared helpers for the Lab 9 device stations (Intelligent Vision Systems · Lecture 9).

Camera    open_camera(source)  -> object with .read() -> BGR frame (or None) and .close()
          source None = Raspberry Pi camera (picamera2); "0" = USB webcam; a file; an http:// or rtsp:// URL.
Detector  make_detector(backend, model, imgsz, conf) -> callable  det(frame_bgr) -> list of Detection
          backend "hailo"       : a .hef on the Hailo AI HAT+ / AI Kit (picamera2.devices.Hailo)
          backend "ultralytics" : any Ultralytics model or exported folder (.pt, _ncnn_model, .onnx, .engine, ...)
          So every script can be tested on a laptop first:  --backend ultralytics --source 0
Timing    FPSMeter, Timer (p50 / p95), cpu_temp()
Drawing   draw_det(), banner()
"""
import argparse
import os
import statistics
import time
from dataclasses import dataclass

import cv2
import numpy as np

COCO = ["person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat", "traffic light",
        "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog", "horse", "sheep", "cow",
        "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella", "handbag", "tie", "suitcase", "frisbee",
        "skis", "snowboard", "sports ball", "kite", "baseball bat", "baseball glove", "skateboard", "surfboard",
        "tennis racket", "bottle", "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple",
        "sandwich", "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch",
        "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse", "remote", "keyboard", "cell phone",
        "microwave", "oven", "toaster", "sink", "refrigerator", "book", "clock", "vase", "scissors", "teddy bear",
        "hair drier", "toothbrush"]

# Default HEF files installed by `sudo apt install hailo-all` (Hailo-8L AI Kit / AI HAT+ 13 TOPS).
# For a Hailo-8 (26 TOPS) use the *_h8.hef files; for the AI HAT+ 2 (Hailo-10H) use models built for hailo10h.
DEFAULT_HEF = "/usr/share/hailo-models/yolov8s_h8l.hef"


# ============================================================================================ camera
class PiCamera:
    def __init__(self, width=640, height=480):
        from picamera2 import Picamera2           # Raspberry Pi OS only (python3-picamera2)
        self.cam = Picamera2()
        # "RGB888" = 3 bytes per pixel stored B, G, R: exactly OpenCV's BGR order.
        self.cam.configure(self.cam.create_preview_configuration(main={"size": (width, height), "format": "RGB888"}))
        self.cam.start()
        time.sleep(0.5)

    def read(self):
        return self.cam.capture_array()

    def close(self):
        self.cam.stop()


class CvCamera:
    def __init__(self, source=0, width=640, height=480):
        self.cap = cv2.VideoCapture(int(source) if str(source).isdigit() else source)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not self.cap.isOpened():
            raise RuntimeError(f"cannot open source {source!r}")

    def read(self):
        ok, frame = self.cap.read()
        return frame if ok else None

    def close(self):
        self.cap.release()


class SyntheticCamera:
    """A moving test pattern: lets every script run with no camera at all (--source synthetic)."""
    def __init__(self, width=640, height=480):
        self.w, self.h, self.t = width, height, 0

    def read(self):
        self.t += 1
        img = np.full((self.h, self.w, 3), 60, np.uint8)
        x = int(self.w / 2 + self.w / 3 * np.sin(self.t / 25))
        cv2.circle(img, (x, self.h // 2), 40, (40, 40, 220), -1)
        return img

    def close(self):
        pass


def open_camera(source=None, width=640, height=480):
    if source == "synthetic":
        return SyntheticCamera(width, height)
    if source is None:
        try:
            return PiCamera(width, height)
        except Exception as e:  # noqa: BLE001  not a Pi, or no camera connected
            print(f"[camera] picamera2 not available ({e.__class__.__name__}): trying webcam 0")
            source = 0
    return CvCamera(source, width, height)


# ============================================================================================ detectors
@dataclass
class Detection:
    x1: float
    y1: float
    x2: float
    y2: float
    score: float
    cls: int

    @property
    def name(self):
        return COCO[self.cls] if self.cls < len(COCO) else str(self.cls)

    @property
    def centre(self):
        return (self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2


class HailoDetector:
    """A YOLO .hef compiled with NMS on the chip. Output: per class, rows [y0, x0, y1, x1, score] in 0..1."""
    def __init__(self, hef=DEFAULT_HEF, conf=0.4):
        from picamera2.devices import Hailo
        self.hailo = Hailo(hef)
        self.h, self.w, _ = self.hailo.get_input_shape()
        self.conf = conf
        self.last_infer_ms = 0.0

    def __call__(self, frame_bgr):
        H, W = frame_bgr.shape[:2]
        rgb = cv2.cvtColor(cv2.resize(frame_bgr, (self.w, self.h)), cv2.COLOR_BGR2RGB)
        t0 = time.perf_counter()
        out = self.hailo.run(rgb)
        self.last_infer_ms = (time.perf_counter() - t0) * 1000
        dets = []
        for cls, rows in enumerate(out):
            for r in rows:
                y0, x0, y1, x1, s = [float(v) for v in r[:5]]
                if s >= self.conf:
                    dets.append(Detection(x0 * W, y0 * H, x1 * W, y1 * H, s, cls))
        return dets

    def close(self):
        self.hailo.close()


class UltralyticsDetector:
    def __init__(self, model="yolo26n.pt", imgsz=320, conf=0.4):
        from ultralytics import YOLO
        self.model = YOLO(model, task="detect")
        self.imgsz, self.conf = imgsz, conf
        self.last_infer_ms = 0.0

    def __call__(self, frame_bgr):
        r = self.model.predict(frame_bgr, imgsz=self.imgsz, conf=self.conf, verbose=False)[0]
        self.last_infer_ms = float(r.speed.get("inference", 0.0))
        return [Detection(*b.xyxy[0].tolist(), float(b.conf), int(b.cls)) for b in r.boxes]

    def close(self):
        pass


def make_detector(backend, model=None, imgsz=320, conf=0.4):
    if backend == "hailo":
        return HailoDetector(model or DEFAULT_HEF, conf)
    return UltralyticsDetector(model or "yolo26n.pt", imgsz, conf)


# ============================================================================================ timing
class FPSMeter:
    def __init__(self, alpha=0.1):
        self.alpha, self.fps, self.t = alpha, 0.0, time.perf_counter()

    def tick(self):
        now = time.perf_counter()
        inst = 1.0 / max(now - self.t, 1e-6)
        self.t = now
        self.fps = inst if self.fps == 0 else (1 - self.alpha) * self.fps + self.alpha * inst
        return self.fps


class Timer:
    """Collect durations in ms; .summary() gives mean / p50 / p95."""
    def __init__(self):
        self.ms = []

    def add(self, ms):
        self.ms.append(ms)

    def summary(self):
        if not self.ms:
            return {"mean": 0, "p50": 0, "p95": 0}
        a = np.array(self.ms)
        return {"mean": float(a.mean()), "p50": float(np.percentile(a, 50)), "p95": float(np.percentile(a, 95))}


def cpu_temp():
    """SoC temperature in °C on Raspberry Pi / Jetson / most Linux boards; None elsewhere."""
    for p in ("/sys/class/thermal/thermal_zone0/temp", "/sys/devices/virtual/thermal/thermal_zone0/temp"):
        try:
            return int(open(p).read().strip()) / 1000
        except (OSError, ValueError):
            pass
    return None


# ============================================================================================ drawing
def draw_det(img, d, color=(0, 200, 0)):
    x1, y1, x2, y2 = int(d.x1), int(d.y1), int(d.x2), int(d.y2)
    cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
    label = f"{d.name} {d.score:.0%}"
    (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
    cv2.rectangle(img, (x1, max(0, y1 - th - 8)), (x1 + tw + 8, max(th + 8, y1)), color, -1)
    cv2.putText(img, label, (x1 + 4, max(th + 3, y1 - 5)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)


def banner(img, text, fps=None):
    cv2.rectangle(img, (0, 0), (img.shape[1], 34), (30, 30, 30), -1)
    cv2.putText(img, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA)
    if fps is not None:
        cv2.putText(img, f"{fps:5.1f} FPS", (img.shape[1] - 130, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2, cv2.LINE_AA)


def show(win, frame, headless=False):
    """Show a frame; False when q or Esc was pressed."""
    if headless:
        return True
    cv2.imshow(win, frame)
    return (cv2.waitKey(1) & 0xFF) not in (ord("q"), 27)


def base_args(description, backend="hailo"):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--backend", default=backend, choices=["hailo", "ultralytics"],
                   help="hailo = AI HAT+ / AI Kit; ultralytics = CPU/GPU (laptop test, Pi CPU, Jetson)")
    p.add_argument("--model", default=None, help=f"hailo: a .hef (default {DEFAULT_HEF}); ultralytics: yolo26n.pt, *_ncnn_model, *.engine")
    p.add_argument("--source", default=None, help="empty = Pi camera; 0 = webcam; video file; http/rtsp URL; synthetic")
    p.add_argument("--imgsz", type=int, default=320, help="ultralytics only (a .hef has a fixed input size)")
    p.add_argument("--conf", type=float, default=0.4)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--height", type=int, default=480)
    p.add_argument("--headless", action="store_true", help="no window (SSH): print instead")
    p.add_argument("--max-frames", type=int, default=0, help="stop after N frames (0 = run until q)")
    return p


def here(*parts):
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), *parts)


def median(xs):
    return statistics.median(xs) if xs else 0.0
