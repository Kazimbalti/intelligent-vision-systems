"""Lab 9 · Station A · step 5: a people counter with a virtual line (a real product in 90 lines).

    python 05_people_counter.py                           # Hailo, Pi camera, horizontal line in the middle
    python 05_people_counter.py --line 0.6 --vertical     # vertical line at 60 % of the width
    python 05_people_counter.py --backend ultralytics --source people.mp4

A tiny centroid tracker gives each person an ID (nearest centre in the next frame); when an ID's centre crosses the
line we count IN or OUT. Counts are appended to counts.csv once a minute. Ideas to extend: occupancy limit alarm
(Fusion HAT+ speaker), heat-map of positions, MQTT to a dashboard.
"""
import csv
import math
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import FPSMeter, banner, base_args, draw_det, make_detector, open_camera, show  # noqa: E402

p = base_args("people counter")
p.add_argument("--line", type=float, default=0.5, help="line position as a fraction of the height (or width)")
p.add_argument("--vertical", action="store_true")
p.add_argument("--max-dist", type=float, default=80, help="pixels: farther than this = a new person")
args = p.parse_args()

det = make_detector(args.backend, args.model, args.imgsz, args.conf)
cam = open_camera(args.source, args.width, args.height)
tracks, next_id, counts = {}, 0, {"in": 0, "out": 0}       # id -> (cx, cy, frames_missing)
meter, last_log, n = FPSMeter(), time.time(), 0
log = csv.writer(open("counts.csv", "a", newline=""))
try:
    while True:
        f = cam.read()
        if f is None:
            break
        n += 1
        H, W = f.shape[:2]
        L = int((W if args.vertical else H) * args.line)
        people = [d for d in det(f) if d.cls == 0]
        new = {}
        for d in people:
            cx, cy = d.centre
            best = min(tracks.items(), key=lambda kv: math.hypot(kv[1][0] - cx, kv[1][1] - cy), default=None)
            if best and math.hypot(best[1][0] - cx, best[1][1] - cy) < args.max_dist and best[0] not in new:
                tid, (px, py, _) = best[0], best[1]
                before, after = (px, cx) if args.vertical else (py, cy)
                if before < L <= after:
                    counts["in"] += 1
                elif before >= L > after:
                    counts["out"] += 1
            else:
                tid, next_id = next_id, next_id + 1
            new[tid] = (cx, cy, 0)
            draw_det(f, d)
            cv2.putText(f, f"#{tid}", (int(cx), int(cy)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        for tid, (x, y, miss) in tracks.items():                # keep lost tracks for 10 frames
            if tid not in new and miss < 10:
                new[tid] = (x, y, miss + 1)
        tracks = new
        a, b = ((L, 0), (L, H)) if args.vertical else ((0, L), (W, L))
        cv2.line(f, a, b, (0, 0, 255), 2)
        banner(f, f"IN {counts['in']}   OUT {counts['out']}   inside {counts['in'] - counts['out']}", meter.tick())
        if time.time() - last_log > 60:
            log.writerow([time.strftime("%Y-%m-%d %H:%M"), counts["in"], counts["out"]]); last_log = time.time()
        if args.headless and n % 30 == 0:
            print(f"{meter.fps:5.1f} FPS  in {counts['in']}  out {counts['out']}")
        if not show("Lab 9 - people counter", f, args.headless) or (args.max_frames and n >= args.max_frames):
            break
finally:
    cam.close()
    print("final counts:", counts)
