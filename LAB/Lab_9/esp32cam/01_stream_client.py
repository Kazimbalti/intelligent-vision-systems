"""Lab 9 · Station D · step 2: split computing. The ESP32-CAM streams MJPEG over Wi-Fi; YOLO runs on a laptop or Pi 5.

    python 01_stream_client.py --url http://192.168.1.50:81/stream             # CameraWebServer stream
    python 01_stream_client.py --url http://192.168.1.50/capture --capture     # poll single JPEGs instead
    python 01_stream_client.py --url http://192.168.1.50:81/stream --backend hailo   # on a Pi 5 + Hailo
    python 01_stream_client.py --demo                                         # no ESP32: fake MJPEG from a webcam/synthetic

The script splits the time of every frame into network+decode and inference, and logs stream_log.csv.
Measure at QVGA, VGA and SVGA (change "Resolution" in the ESP32 web UI at http://<ip>/) and fill the table in README.md.
"""
import argparse
import csv
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import FPSMeter, banner, draw_det, make_detector, open_camera  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--url", default="http://192.168.1.50:81/stream")
p.add_argument("--capture", action="store_true", help="poll /capture (one JPEG per request) instead of the stream")
p.add_argument("--backend", default="ultralytics", choices=["ultralytics", "hailo"])
p.add_argument("--model", default=None)
p.add_argument("--imgsz", type=int, default=320)
p.add_argument("--conf", type=float, default=0.4)
p.add_argument("--demo", action="store_true", help="no ESP32: JPEG-encode frames from a webcam / synthetic source")
p.add_argument("--source", default="synthetic", help="--demo only: 0 = webcam")
p.add_argument("--headless", action="store_true")
p.add_argument("--max-frames", type=int, default=0)
a = p.parse_args()


def mjpeg_frames(url):
    """Yield JPEG bytes from a multipart MJPEG stream: find the JPEG start (FFD8) and end (FFD9) markers."""
    import requests
    with requests.get(url, stream=True, timeout=10) as r:
        r.raise_for_status()
        buf = b""
        for chunk in r.iter_content(4096):
            buf += chunk
            s = buf.find(b"\xff\xd8")
            e = buf.find(b"\xff\xd9", s + 2)
            if s != -1 and e != -1:
                yield buf[s:e + 2]
                buf = buf[e + 2:]


def capture_frames(url):
    import requests
    s = requests.Session()
    while True:
        yield s.get(url, timeout=5).content


def demo_frames():
    cam = open_camera(a.source)
    while True:
        f = cam.read()
        if f is None:
            return
        time.sleep(0.03)                                         # pretend Wi-Fi
        yield cv2.imencode(".jpg", cv2.resize(f, (640, 480)), [cv2.IMWRITE_JPEG_QUALITY, 70])[1].tobytes()


src = demo_frames() if a.demo else (capture_frames(a.url) if a.capture else mjpeg_frames(a.url))
det = make_detector(a.backend, a.model, a.imgsz, a.conf)
meter, n = FPSMeter(), 0
log = csv.writer(open("stream_log.csv", "w", newline=""))
log.writerow(["t", "width", "height", "jpeg_kb", "net_decode_ms", "infer_ms", "fps"])
t_last = time.perf_counter()
for jpg in src:
    t_got = time.perf_counter()
    frame = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
    if frame is None:
        continue
    net_ms = (time.perf_counter() - t_last) * 1000                 # waiting for the frame + decoding it
    t0 = time.perf_counter()
    dets = det(frame)
    inf_ms = (time.perf_counter() - t0) * 1000
    t_last = time.perf_counter()
    n += 1
    fps = meter.tick()
    H, W = frame.shape[:2]
    log.writerow([f"{time.time():.3f}", W, H, round(len(jpg) / 1024, 1), round(net_ms, 1), round(inf_ms, 1), round(fps, 1)])
    for d in dets:
        draw_det(frame, d)
    banner(frame, f"{W}x{H} {len(jpg) // 1024} KB  net {net_ms:4.0f} ms  YOLO {inf_ms:4.0f} ms", fps)
    if a.headless:
        if n % 20 == 0:
            print(f"{W}x{H}  {fps:4.1f} FPS  net+decode {net_ms:5.1f} ms  infer {inf_ms:5.1f} ms  objects {len(dets)}")
    else:
        cv2.imshow("Lab 9 - ESP32-CAM + YOLO", frame)
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            break
    if a.max_frames and n >= a.max_frames:
        break
print(f"{n} frames · stream_log.csv")
