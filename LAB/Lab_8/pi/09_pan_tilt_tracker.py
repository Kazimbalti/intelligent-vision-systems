"""Lab 8 · Pi step 9 · Follow an object with the pan-tilt camera on the SunFounder Fusion HAT+.

Hardware: Raspberry Pi 5 + Fusion HAT+ (battery inserted and charged!) + the pan-tilt kit with the
camera; pan servo on channel 2, tilt servo on channel 3 (as in SunFounder's AI Lab Kit guide).
Software: the Fusion HAT+ Python library (`fusion_hat`), installed as in SunFounder's Quick Start.

    python 09_pan_tilt_tracker.py --target person
    python 09_pan_tilt_tracker.py --target "sports ball" --imgsz 320
    python 09_pan_tilt_tracker.py --dry-run --source 0       # test the logic with a webcam, no servos

Control idea (a proportional controller with a dead zone):
    error = target centre - image centre                       (pixels)
    inside the dead zone      -> do nothing (no shaking)
    outside                   -> move by  KP * error  degrees, at most MAX_STEP per frame
If the camera turns AWAY from the target, your servo is mounted the other way: flip PAN_DIR or TILT_DIR.
"""
import cv2
from ultralytics import YOLO
from common import open_camera, FPSMeter, banner, draw_box, show, base_args

PAN_CH, TILT_CH = 2, 3
PAN_LIMITS, TILT_LIMITS = (-90, 90), (-45, 45)
DEADZONE = 40          # pixels
KP = 0.04              # degrees per pixel of error
MAX_STEP = 4.0         # degrees per frame
PAN_DIR, TILT_DIR = -1, 1

p = base_args("pan-tilt tracker", model="yolo26n_ncnn_model")
p.add_argument("--target", default="person", help="COCO class name to follow")
p.add_argument("--dry-run", action="store_true", help="do not move servos (no Fusion HAT+ needed)")
args = p.parse_args()


class FakeServo:
    def __init__(self, ch):
        self.ch = ch

    def angle(self, a):
        pass


if args.dry_run:
    pan, tilt = FakeServo(PAN_CH), FakeServo(TILT_CH)
else:
    from fusion_hat.servo import Servo
    pan, tilt = Servo(PAN_CH), Servo(TILT_CH)


def step(error, angle, direction, limits):
    """New servo angle for one axis."""
    if abs(error) <= DEADZONE:
        return angle
    move = max(-MAX_STEP, min(MAX_STEP, KP * error))
    return max(limits[0], min(limits[1], angle + direction * move))


model = YOLO(args.model, task="detect")
target_id = [k for k, v in model.names.items() if v == args.target]
if not target_id:
    raise SystemExit(f"'{args.target}' is not a class of this model: {list(model.names.values())[:10]} ...")
cam = open_camera(args.source, args.width, args.height)
meter = FPSMeter()
pan_angle = tilt_angle = 0.0
pan.angle(pan_angle); tilt.angle(tilt_angle)
try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        h, w = frame.shape[:2]
        r = model.predict(frame, imgsz=args.imgsz, conf=args.conf, classes=target_id, verbose=False)[0]
        cv2.rectangle(frame, (w // 2 - DEADZONE, h // 2 - DEADZONE), (w // 2 + DEADZONE, h // 2 + DEADZONE), (200, 200, 200), 1)
        if len(r.boxes):
            i = int(r.boxes.conf.argmax())                     # follow the most confident one
            x1, y1, x2, y2 = r.boxes.xyxy[i].tolist()
            cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
            pan_angle = step(cx - w / 2, pan_angle, PAN_DIR, PAN_LIMITS)
            tilt_angle = step(cy - h / 2, tilt_angle, TILT_DIR, TILT_LIMITS)
            pan.angle(pan_angle); tilt.angle(tilt_angle)
            draw_box(frame, (x1, y1, x2, y2), f"{args.target} {float(r.boxes.conf[i]):.0%}", (0, 200, 0))
            cv2.line(frame, (w // 2, h // 2), (int(cx), int(cy)), (0, 0, 255), 2)
        banner(frame, f"pan {pan_angle:+5.1f}  tilt {tilt_angle:+5.1f}", meter.tick())
        if not show("Lab 8 - pan-tilt tracker", frame, args.headless):
            break
finally:
    pan.angle(0); tilt.angle(0)                                # park the camera
    cam.close()
