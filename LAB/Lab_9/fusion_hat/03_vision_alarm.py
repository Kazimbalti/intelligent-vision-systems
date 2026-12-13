"""Lab 9 · Station B · step 3: a vision alarm. A person inside a zone for > N frames -> spoken warning, LED, snapshot.

    python 03_vision_alarm.py                                     # zone = the right half of the image
    python 03_vision_alarm.py --zone 0.1 0.5 0.6 1.0              # x1 y1 x2 y2 as fractions of the image
    python 03_vision_alarm.py --backend ultralytics --source 0 --dry-run

Why "N frames"? One false detection must not trigger the alarm (debouncing). Why a cool-down? So it does not
repeat every frame. The feet point (bottom centre of the box) decides "inside": a head over the line is not a person
in the zone. Snapshots go to alarms/.
"""
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import FPSMeter, banner, base_args, draw_det, make_detector, open_camera, show  # noqa: E402
from hat import Hat  # noqa: E402

p = base_args("vision alarm")
p.add_argument("--zone", type=float, nargs=4, default=[0.5, 0.0, 1.0, 1.0])
p.add_argument("--frames", type=int, default=8, help="frames in a row before the alarm")
p.add_argument("--cooldown", type=float, default=15, help="seconds between alarms")
p.add_argument("--message", default="Warning. Restricted area.")
p.add_argument("--dry-run", action="store_true")
args = p.parse_args()

hat = Hat(args.dry_run)
det = make_detector(args.backend, args.model, args.imgsz, args.conf)
cam = open_camera(args.source, args.width, args.height)
os.makedirs("alarms", exist_ok=True)
streak, last_alarm, meter, n = 0, 0.0, FPSMeter(), 0
try:
    while True:
        f = cam.read()
        if f is None:
            break
        n += 1
        H, W = f.shape[:2]
        zx1, zy1, zx2, zy2 = int(args.zone[0] * W), int(args.zone[1] * H), int(args.zone[2] * W), int(args.zone[3] * H)
        inside = []
        for d in det(f):
            if d.cls != 0:
                continue
            fx, fy = (d.x1 + d.x2) / 2, d.y2                     # feet point
            hit = zx1 <= fx <= zx2 and zy1 <= fy <= zy2
            draw_det(f, d, (0, 0, 255) if hit else (0, 200, 0))
            if hit:
                inside.append(d)
        streak = streak + 1 if inside else 0
        alarm = streak >= args.frames and time.time() - last_alarm > args.cooldown
        cv2.rectangle(f, (zx1, zy1), (zx2, zy2), (0, 0, 255) if inside else (0, 200, 255), 2)
        if alarm:
            last_alarm = time.time()
            name = time.strftime("alarms/%Y%m%d_%H%M%S.jpg")
            cv2.imwrite(name, f)
            hat.led(True); hat.say(args.message)
            print(f"ALARM: {len(inside)} person(s) in the zone -> {name}")
        elif time.time() - last_alarm > 3:
            hat.led(False)
        banner(f, f"in zone: {len(inside)}  streak {streak}/{args.frames}", meter.tick())
        if not show("Lab 9 - vision alarm", f, args.headless) or (args.max_frames and n >= args.max_frames):
            break
finally:
    cam.close(); hat.led(False)
