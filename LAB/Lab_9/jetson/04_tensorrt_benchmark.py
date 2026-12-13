"""Lab 9 · Station C · step 3: PyTorch vs TensorRT FP16 vs TensorRT INT8 on THIS Jetson.

    python3 04_tensorrt_benchmark.py                        # yolo26n at 320 and 640
    python3 04_tensorrt_benchmark.py --model yolo11n.pt --sizes 320
    python3 04_tensorrt_benchmark.py --cpu                  # laptop test: PyTorch vs ONNX on the CPU

An .engine is built for THIS GPU and THIS TensorRT version: build it here, never copy it between Jetsons.
INT8 needs calibration images (data=coco8.yaml here; use your own images for a real deployment).
On the original Jetson Nano INT8 brings little (Maxwell GPU has no INT8 tensor cores): FP16 is the sweet spot.
Prints one table and writes trt_results.csv (columns match the shoot-out).
"""
import argparse
import csv
import os
import time

import numpy as np
from ultralytics import YOLO
from ultralytics.utils import ASSETS

p = argparse.ArgumentParser()
p.add_argument("--model", default="yolo26n.pt")
p.add_argument("--sizes", type=int, nargs="+", default=[320, 640])
p.add_argument("--runs", type=int, default=200)
p.add_argument("--no-int8", action="store_true")
p.add_argument("--cpu", action="store_true", help="no GPU: compare PyTorch and ONNX (to test the script)")
a = p.parse_args()

img = str(ASSETS / "bus.jpg")


def bench(model, imgsz, runs):
    for _ in range(20):
        model.predict(img, imgsz=imgsz, verbose=False)
    t = []
    for _ in range(runs):
        t0 = time.perf_counter()
        model.predict(img, imgsz=imgsz, verbose=False)
        t.append((time.perf_counter() - t0) * 1000)
    t = np.array(t)
    return np.percentile(t, 50), np.percentile(t, 95), 1000 / t.mean()


rows = []
for s in a.sizes:
    variants = [("PyTorch", a.model, "fp32")]
    base = YOLO(a.model)
    if a.cpu:
        variants.append(("ONNX", base.export(format="onnx", imgsz=s), "fp32"))
    else:
        f16 = base.export(format="engine", half=True, imgsz=s)
        os.replace(f16, f16.replace(".engine", f"_{s}_fp16.engine")); variants.append(("TensorRT", f16.replace(".engine", f"_{s}_fp16.engine"), "fp16"))
        if not a.no_int8:
            try:
                i8 = YOLO(a.model).export(format="engine", int8=True, data="coco8.yaml", imgsz=s)
                os.replace(i8, i8.replace(".engine", f"_{s}_int8.engine")); variants.append(("TensorRT", i8.replace(".engine", f"_{s}_int8.engine"), "int8"))
            except Exception as e:  # noqa: BLE001
                print("INT8 export failed:", e)
    for name, path, prec in variants:
        m = YOLO(path, task="detect")
        p50, p95, fps = bench(m, s, a.runs)
        mp = m.val(data="coco8.yaml", imgsz=s, batch=1, verbose=False, plots=False).box.map50
        rows.append({"format": name, "precision": prec, "imgsz": s, "p50_ms": round(p50, 1), "p95_ms": round(p95, 1),
                     "fps": round(fps, 1), "mAP50_coco8": round(mp, 3), "file": os.path.basename(str(path))})
        print(rows[-1])
print(f"\n{'format':9s} {'prec':5s} {'imgsz':>5s} {'p50 ms':>7s} {'p95 ms':>7s} {'FPS':>6s} {'mAP50':>6s}")
for r in rows:
    print(f"{r['format']:9s} {r['precision']:5s} {r['imgsz']:5d} {r['p50_ms']:7.1f} {r['p95_ms']:7.1f} {r['fps']:6.1f} {r['mAP50_coco8']:6.3f}")
with open("trt_results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print("saved trt_results.csv · now run ../shootout/benchmark.py with the best engine for the class table")
