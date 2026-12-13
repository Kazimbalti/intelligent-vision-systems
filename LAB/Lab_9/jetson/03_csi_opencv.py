"""Lab 9 · Station C · step 2: the CSI camera in OpenCV through the Jetson's hardware ISP (GStreamer), plus YOLO.

    python3 03_csi_opencv.py                               # CSI camera, YOLO26n PyTorch on the GPU
    python3 03_csi_opencv.py --model yolo26n.engine        # the TensorRT engine from step 3 (much faster)
    python3 03_csi_opencv.py --source /dev/video0          # USB webcam
    python3 03_csi_opencv.py --source 0                    # laptop test

Run inside the Ultralytics container (Nano: ultralytics/ultralytics:latest-jetson-jetpack4; Orin: ...-jetpack6)
started with --runtime=nvidia --ipc=host and the camera socket shared:  -v /tmp/argus_socket:/tmp/argus_socket
"""
import argparse
import time

import cv2


def gst(sensor=0, w=1280, h=720, fps=30, out_w=640, out_h=360, flip=0):
    # nvarguscamerasrc = Argus + hardware ISP · nvvidconv = hardware scaler/converter · appsink drop=1 = newest frame only
    return (f"nvarguscamerasrc sensor-id={sensor} ! video/x-raw(memory:NVMM),width={w},height={h},framerate={fps}/1 ! "
            f"nvvidconv flip-method={flip} ! video/x-raw,width={out_w},height={out_h},format=BGRx ! "
            "videoconvert ! video/x-raw,format=BGR ! appsink drop=1 max-buffers=1")


p = argparse.ArgumentParser()
p.add_argument("--source", default="csi", help="csi | /dev/video0 | 0 | file | rtsp://")
p.add_argument("--model", default="yolo26n.pt")
p.add_argument("--imgsz", type=int, default=320)
p.add_argument("--flip", type=int, default=0, help="nvvidconv flip-method (2 = rotate 180)")
p.add_argument("--headless", action="store_true")
p.add_argument("--max-frames", type=int, default=0)
a = p.parse_args()

if a.source == "csi":
    cap = cv2.VideoCapture(gst(flip=a.flip), cv2.CAP_GSTREAMER)
else:
    cap = cv2.VideoCapture(int(a.source) if a.source.isdigit() else a.source)
if not cap.isOpened():
    raise SystemExit("camera not opened. CSI: is OpenCV built with GStreamer?  "
                     "python3 -c \"import cv2; print(cv2.getBuildInformation())\" | grep GStreamer")

from ultralytics import YOLO  # noqa: E402  (after the camera check: a clear error first)
model = YOLO(a.model, task="detect")
n, t0, fps = 0, time.perf_counter(), 0.0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    r = model.predict(frame, imgsz=a.imgsz, verbose=False)[0]
    n += 1
    if n % 10 == 0:
        fps = 10 / (time.perf_counter() - t0); t0 = time.perf_counter()
    out = r.plot()
    sp = r.speed
    cv2.putText(out, f"{a.model} {fps:4.1f} FPS  pre {sp['preprocess']:.1f} inf {sp['inference']:.1f} post {sp['postprocess']:.1f} ms",
                (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    if a.headless:
        if n % 30 == 0:
            print(f"{fps:5.1f} FPS  inference {sp['inference']:.1f} ms  objects {len(r.boxes)}")
    else:
        cv2.imshow("Lab 9 - Jetson CSI + YOLO", out)
        if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
            break
    if a.max_frames and n >= a.max_frames:
        break
cap.release()
