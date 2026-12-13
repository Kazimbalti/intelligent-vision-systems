"""Lab 9 · Station B · step 4: the SAME tracker and gains, once with the CPU (NCNN), once with the Hailo NPU.

    python 04_cpu_vs_npu_tracking.py --seconds 30           # 30 s each; walk slowly left-right in front of it
    python 04_cpu_vs_npu_tracking.py --source 0 --dry-run --no-hailo

It writes track_cpu.csv and track_npu.csv and prints, for each run: FPS, mean |error| and how often the error
changed sign (oscillation). Lower FPS = a longer delay in the loop = the same gains now overshoot (Lecture 9:
latency destabilises control). Fix it for the CPU run by lowering Kp, then explain the trade-off in your log.
"""
import argparse
import csv
import importlib.util
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pantilt", os.path.join(HERE, "02_hailo_pan_tilt.py"))

p = argparse.ArgumentParser()
p.add_argument("--seconds", type=float, default=30)
p.add_argument("--cpu-model", default="yolo26n_ncnn_model")
p.add_argument("--source", default=None)
p.add_argument("--dry-run", action="store_true")
p.add_argument("--no-hailo", action="store_true")
p.add_argument("--headless", action="store_true")
a = p.parse_args()


def stats(path):
    rows = list(csv.DictReader(open(path)))
    if not rows:
        return 0, 0, 0
    ex = [float(r["err_x"]) for r in rows]
    t = float(rows[-1]["t"]) or 1
    flips = sum(1 for x, y in zip(ex, ex[1:]) if x * y < 0)
    fps = sorted(float(r["fps"]) for r in rows)[len(rows) // 2]          # median per-frame FPS (ignores model loading)
    return fps, sum(abs(x) for x in ex) / len(ex), flips / t


runs = [("cpu", "ultralytics", a.cpu_model if os.path.exists(a.cpu_model) else "yolo26n.pt")]
if not a.no_hailo:
    runs.append(("npu", "hailo", None))
for tag, backend, model in runs:
    sys.argv = ["02_hailo_pan_tilt.py", "--backend", backend] + (["--model", model] if model else []) \
        + (["--source", a.source] if a.source else []) + (["--dry-run"] if a.dry_run else []) \
        + (["--headless"] if a.headless else [])
    mod = importlib.util.module_from_spec(spec)
    mod.__name__ = "pantilt"
    spec.loader.exec_module(mod)                     # parses sys.argv -> mod.args
    print(f"\n== {tag}: {backend} {model or ''} for {a.seconds:.0f} s (press q to end early)")
    end = time.time() + a.seconds
    mod.args.max_frames = 10 ** 9
    import edgecv
    orig_show = edgecv.show
    mod.show = lambda w, f, h: orig_show(w, f, h) and time.time() < end
    mod.run(mod.args, log_name=f"track_{tag}.csv")
print(f"\n{'run':5s} {'FPS':>6s} {'mean |err| px':>14s} {'sign flips / s':>15s}")
for tag, _, _ in runs:
    fps, err, flips = stats(f"track_{tag}.csv")
    print(f"{tag:5s} {fps:6.1f} {err:14.1f} {flips:15.2f}")
