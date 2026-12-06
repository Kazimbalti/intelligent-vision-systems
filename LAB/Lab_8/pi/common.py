"""Shared helpers for the Lab 8 Raspberry Pi 5 scripts.

Camera:  open_camera() returns an object with .read() -> BGR frame (or None) and .close().
         On the Pi it uses picamera2 (the Camera Module on the CSI port). Anywhere else, or with
         --source, it uses OpenCV: a USB webcam (0), a video file, or an IP-camera URL (rtsp://...).
         So every script can be tested on a laptop first:  python 02_first_detection.py --source demo.mp4
FPS:     FPSMeter().tick() returns a smoothed frames-per-second value.
Drawing: draw_box(), banner() for clean custom overlays.
"""
import argparse
import time

import cv2

# Picamera2 "RGB888" = 3 bytes per pixel stored B, G, R in memory: exactly what OpenCV and YOLO expect.
CAM_FORMAT = "RGB888"


class PiCamera:
    def __init__(self, width=640, height=480):
        from picamera2 import Picamera2   # only on Raspberry Pi OS (python3-picamera2)
        self.cam = Picamera2()
        cfg = self.cam.create_preview_configuration(main={"size": (width, height), "format": CAM_FORMAT})
        self.cam.configure(cfg)
        self.cam.start()
        time.sleep(0.5)                   # let auto-exposure settle

    def read(self):
        return self.cam.capture_array()

    def close(self):
        self.cam.stop()


class CvCamera:
    def __init__(self, source=0, width=640, height=480):
        self.cap = cv2.VideoCapture(int(source) if str(source).isdigit() else source)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)   # IP cameras: do not queue old frames
        if not self.cap.isOpened():
            raise RuntimeError(f"cannot open source {source!r}")

    def read(self):
        ok, frame = self.cap.read()
        return frame if ok else None

    def close(self):
        self.cap.release()


def open_camera(source=None, width=640, height=480):
    """picamera2 when source is None and we are on a Pi; else OpenCV (webcam index, file or URL)."""
    if source is None:
        try:
            return PiCamera(width, height)
        except Exception as e:  # noqa: BLE001  (not a Pi, or the camera is not connected)
            print(f"[camera] picamera2 not available ({e.__class__.__name__}): using OpenCV webcam 0")
            source = 0
    return CvCamera(source, width, height)


class FPSMeter:
    def __init__(self, alpha=0.1):
        self.alpha, self.fps, self.t = alpha, 0.0, time.perf_counter()

    def tick(self):
        now = time.perf_counter()
        inst = 1.0 / max(now - self.t, 1e-6)
        self.t = now
        self.fps = inst if self.fps == 0 else (1 - self.alpha) * self.fps + self.alpha * inst
        return self.fps


PALETTE = [(56, 56, 255), (151, 157, 255), (31, 112, 255), (29, 178, 255), (49, 210, 207),
           (10, 249, 72), (23, 204, 146), (134, 219, 61), (211, 188, 0), (209, 99, 0)]


def color_for(cls_id):
    return PALETTE[int(cls_id) % len(PALETTE)]


def draw_box(img, xyxy, text, color, corner=18, thickness=2):
    """A box with thick corners and a filled label: easier to read on a small screen than r.plot()."""
    x1, y1, x2, y2 = [int(v) for v in xyxy]
    cv2.rectangle(img, (x1, y1), (x2, y2), color, 1)
    for (x, y, dx, dy) in [(x1, y1, 1, 1), (x2, y1, -1, 1), (x1, y2, 1, -1), (x2, y2, -1, -1)]:
        cv2.line(img, (x, y), (x + dx * corner, y), color, thickness + 2)
        cv2.line(img, (x, y), (x, y + dy * corner), color, thickness + 2)
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
    y0 = max(y1, th + 8)
    cv2.rectangle(img, (x1, y0 - th - 8), (x1 + tw + 8, y0), color, -1)
    cv2.putText(img, text, (x1 + 4, y0 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)


def banner(img, text, fps=None):
    cv2.rectangle(img, (0, 0), (img.shape[1], 34), (30, 30, 30), -1)
    cv2.putText(img, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    if fps is not None:
        cv2.putText(img, f"{fps:4.1f} FPS", (img.shape[1] - 120, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2, cv2.LINE_AA)


def base_args(description, model="yolo26n.pt", imgsz=320):
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--model", default=model, help="a .pt file or an exported folder such as yolo26n_ncnn_model")
    p.add_argument("--source", default=None, help="empty = Pi camera; 0 = USB webcam; a video file; rtsp://... URL")
    p.add_argument("--imgsz", type=int, default=imgsz, help="inference size: 320 is a good start on the Pi 5")
    p.add_argument("--conf", type=float, default=0.4, help="confidence threshold")
    p.add_argument("--classes", type=int, nargs="*", default=None, help="only these COCO ids, e.g. --classes 0 for people")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--height", type=int, default=480)
    p.add_argument("--headless", action="store_true", help="no window (SSH): print results instead")
    return p


def show(win, frame, headless=False):
    """Show a frame; return False when the user pressed q or Esc."""
    if headless:
        return True
    cv2.imshow(win, frame)
    k = cv2.waitKey(1) & 0xFF
    return k not in (ord("q"), 27)
