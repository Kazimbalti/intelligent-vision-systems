"""Lab 8 · Pi step 1 · Is the camera working?  (no AI yet)

Run on the Pi desktop (or VNC):   python 01_camera_test.py
Before this, test the camera in a terminal:   rpicam-hello -t 5000
Press q to quit. The frame size and FPS are printed on the image.
"""
from common import open_camera, FPSMeter, banner, show, base_args

args = base_args("camera test").parse_args()
cam = open_camera(args.source, args.width, args.height)
meter = FPSMeter()
try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        h, w = frame.shape[:2]
        banner(frame, f"camera OK  {w}x{h}", meter.tick())
        if not show("Lab 8 - camera test", frame, args.headless):
            break
finally:
    cam.close()
