"""Lab 9 · Station B · step 2: the Hailo NPU finds a person, a PID loop drives the pan-tilt servos.

    python 02_hailo_pan_tilt.py                          # Hailo + Pi camera + Fusion HAT+
    python 02_hailo_pan_tilt.py --kp 0.05 --kd 0.006     # tune (write every try in your log)
    python 02_hailo_pan_tilt.py --backend ultralytics --source 0 --dry-run      # laptop: logic only

Tuning recipe (Lecture 9, control loop): Ki = Kd = 0; raise Kp until it oscillates, halve it; add Kd to damp the
overshoot; add a little Ki only if it stops short of the centre. If the camera turns AWAY, flip --pan-dir / --tilt-dir.
Logs t, error, angle to track_log.csv: plot it to show the step response in your report.
"""
import csv
import os
import sys
import time

import cv2

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import FPSMeter, banner, base_args, draw_det, make_detector, open_camera, show  # noqa: E402
from hat import PID, Hat, clamp  # noqa: E402

p = base_args("Hailo pan-tilt tracker")
p.add_argument("--target", type=int, default=0, help="COCO class id to follow (0 = person, 32 = sports ball)")
p.add_argument("--kp", type=float, default=0.035)
p.add_argument("--ki", type=float, default=0.002)
p.add_argument("--kd", type=float, default=0.004)
p.add_argument("--dead", type=int, default=30, help="dead zone in pixels")
p.add_argument("--pan-ch", type=int, default=2)
p.add_argument("--tilt-ch", type=int, default=3)
p.add_argument("--pan-dir", type=int, default=-1)
p.add_argument("--tilt-dir", type=int, default=1)
p.add_argument("--dry-run", action="store_true")
args = p.parse_args()


def run(args, log_name="track_log.csv"):
    hat = Hat(args.dry_run)
    pan, tilt = hat.servo(args.pan_ch), hat.servo(args.tilt_ch)
    pid_x, pid_y = PID(args.kp, args.ki, args.kd), PID(args.kp * 0.85, 0.0, args.kd)
    det = make_detector(args.backend, args.model, args.imgsz, args.conf)
    cam = open_camera(args.source, args.width, args.height)
    pa = ta = 0.0
    pan.angle(pa); tilt.angle(ta)
    meter, t_prev, t_start, n = FPSMeter(), time.perf_counter(), time.perf_counter(), 0
    log = csv.writer(open(log_name, "w", newline=""))
    log.writerow(["t", "err_x", "err_y", "pan", "tilt", "fps"])
    try:
        while True:
            f = cam.read()
            if f is None:
                break
            n += 1
            H, W = f.shape[:2]
            now = time.perf_counter(); dt = now - t_prev; t_prev = now
            targets = [d for d in det(f) if d.cls == args.target]
            ex = ey = 0.0
            if targets:
                d = max(targets, key=lambda d: (d.x2 - d.x1) * (d.y2 - d.y1))     # the biggest = the closest
                cx, cy = d.centre
                ex, ey = cx - W / 2, cy - H / 2
                if abs(ex) > args.dead:
                    pa = clamp(pa + args.pan_dir * pid_x.step(ex, dt), -90, 90)
                if abs(ey) > args.dead:
                    ta = clamp(ta + args.tilt_dir * pid_y.step(ey, dt), -45, 45)
                pan.angle(pa); tilt.angle(ta)
                draw_det(f, d)
                cv2.line(f, (W // 2, H // 2), (int(cx), int(cy)), (0, 255, 255), 2)
            else:
                pid_x.reset(); pid_y.reset()                                        # no target: no wind-up
            cv2.rectangle(f, (W // 2 - args.dead, H // 2 - args.dead), (W // 2 + args.dead, H // 2 + args.dead), (200, 200, 200), 1)
            fps = meter.tick()
            log.writerow([f"{now - t_start:.3f}", f"{ex:.1f}", f"{ey:.1f}", f"{pa:.2f}", f"{ta:.2f}", f"{fps:.1f}"])
            banner(f, f"{args.backend}  pan {pa:+5.1f}  tilt {ta:+5.1f}  err {ex:+4.0f},{ey:+4.0f}", fps)
            if args.headless and n % 30 == 0:
                print(f"{fps:5.1f} FPS  err ({ex:+.0f}, {ey:+.0f})  pan {pa:+.1f}  tilt {ta:+.1f}")
            if not show("Lab 9 - pan-tilt", f, args.headless) or (args.max_frames and n >= args.max_frames):
                break
    finally:
        cam.close()
        pan.angle(0); tilt.angle(0)
        print(f"{n} frames · log in {log_name}")


if __name__ == "__main__":
    run(args)
