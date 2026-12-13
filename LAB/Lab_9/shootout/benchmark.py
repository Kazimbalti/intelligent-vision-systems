"""Lab 9 · Shoot-out harness: the SAME measurement on every device (Lecture 9, 'shoot-out protocol').

    # Pi 5 + Hailo-8L (AI Kit / AI HAT+ 13 TOPS)
    python benchmark.py --device "pi5+hailo8l" --backend hailo --model yolov8s_h8l.hef --minutes 5 --watts 8.7 --price 150
    # Pi 5 CPU with NCNN
    python benchmark.py --device "pi5-cpu" --backend ultralytics --model yolo26n_ncnn_model --imgsz 320 --watts 6.8 --price 80
    # Jetson (TensorRT engine built ON this Jetson)
    python benchmark.py --device "orin-nano-super" --backend ultralytics --model yolo26n.engine --imgsz 320 --watts 12 --price 249
    # laptop dry run: 20 seconds, no camera needed
    python benchmark.py --device laptop --backend ultralytics --source synthetic --minutes 0.33 --watts 0 --price 0

What it measures
  1. accuracy  : person precision / recall / F1 (IoU >= 0.5, conf >= 0.5) on the coco128 images (downloaded once, ~7 MB)
  2. speed     : warm-up 50 frames, then end-to-end (capture -> detections) and inference-only latency for --minutes
  3. setup     : temperature at the end, OS / Python, your --watts (read it on the USB-C meter WHILE it runs) and --price
One CSV row is appended to --out (default results.csv). Upload it to the class sheet; Lab 9E merges everyone's rows.
"""
import csv
import os
import platform
import sys
import time
import urllib.request
import zipfile

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "common"))
from edgecv import Timer, cpu_temp, make_detector, open_camera  # noqa: E402

COCO128 = "https://github.com/ultralytics/assets/releases/download/v0.0.0/coco128.zip"
COLUMNS = ["device", "family", "backend", "model", "imgsz", "precision", "fps", "p50_ms", "p95_ms", "fps_infer",
           "infer_p50_ms", "watts", "price", "temp_c", "person_p", "person_r", "person_f1", "frames", "os", "note"]


def get_testset(root="datasets"):
    img_dir = os.path.join(root, "coco128", "images", "train2017")
    if not os.path.isdir(img_dir):
        os.makedirs(root, exist_ok=True)
        z = os.path.join(root, "coco128.zip")
        print("[testset] downloading coco128 (~7 MB) ...")
        urllib.request.urlretrieve(COCO128, z)
        zipfile.ZipFile(z).extractall(root)
    return img_dir, img_dir.replace(os.sep + "images" + os.sep, os.sep + "labels" + os.sep)


def iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter + 1e-9)


def person_accuracy(det, img_dir, lbl_dir, limit=128):
    """Greedy matching of predicted and labelled persons (class 0) at IoU 0.5."""
    tp = fp = fn = 0
    for name in sorted(os.listdir(img_dir))[:limit]:
        img = cv2.imread(os.path.join(img_dir, name))
        if img is None:
            continue
        H, W = img.shape[:2]
        gt = []
        lf = os.path.join(lbl_dir, os.path.splitext(name)[0] + ".txt")
        if os.path.exists(lf):
            for line in open(lf):
                c, cx, cy, w, h = map(float, line.split()[:5])
                if int(c) == 0:
                    gt.append([(cx - w / 2) * W, (cy - h / 2) * H, (cx + w / 2) * W, (cy + h / 2) * H])
        preds = sorted([d for d in det(img) if d.cls == 0 and d.score >= 0.5], key=lambda d: -d.score)
        used = set()
        for d in preds:
            best, bj = 0.0, -1
            for j, g in enumerate(gt):
                if j not in used:
                    v = iou((d.x1, d.y1, d.x2, d.y2), g)
                    if v > best:
                        best, bj = v, j
            if best >= 0.5:
                tp += 1
                used.add(bj)
            else:
                fp += 1
        fn += len(gt) - len(used)
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def resolve_model(backend, model):
    if backend == "hailo" and model and not os.path.exists(model):
        cand = os.path.join("/usr/share/hailo-models", model)
        if os.path.exists(cand):
            return cand
    return model


def main():
    import argparse
    p = argparse.ArgumentParser(description="Lab 9 shoot-out benchmark")
    p.add_argument("--device", required=True, help='short name, e.g. "pi5+hailo8l", "pi5-cpu", "jetson-nano"')
    p.add_argument("--family", default="", help="MCU, SBC, SBC+NPU, GPU module, ... (optional)")
    p.add_argument("--backend", default="ultralytics", choices=["hailo", "ultralytics"])
    p.add_argument("--model", default=None, help="hailo: .hef (name or path); ultralytics: .pt / _ncnn_model / .engine / .onnx")
    p.add_argument("--imgsz", type=int, default=320)
    p.add_argument("--precision", default="", help="fp32 / fp16 / int8 (what the model really runs in)")
    p.add_argument("--source", default=None, help="camera (empty = Pi camera), 0 = webcam, file, URL, synthetic")
    p.add_argument("--minutes", type=float, default=5.0)
    p.add_argument("--warmup", type=int, default=50)
    p.add_argument("--watts", type=float, required=True, help="loaded power from your USB-C meter / tegrastats")
    p.add_argument("--price", type=float, default=0.0, help="system price in USD incl. the host it needs")
    p.add_argument("--skip-accuracy", action="store_true")
    p.add_argument("--note", default="")
    p.add_argument("--out", default="results.csv")
    a = p.parse_args()

    a.model = resolve_model(a.backend, a.model)
    det = make_detector(a.backend, a.model, a.imgsz, conf=0.25)
    model_name = os.path.basename(str(a.model or ("default .hef" if a.backend == "hailo" else "yolo26n.pt")).rstrip("/\\"))

    pr = rc = f1 = ""
    if not a.skip_accuracy:
        img_dir, lbl_dir = get_testset()
        pr, rc, f1 = person_accuracy(det, img_dir, lbl_dir)
        print(f"[accuracy] person P {pr:.3f}  R {rc:.3f}  F1 {f1:.3f}")

    cam = open_camera(a.source)
    e2e, inf = Timer(), Timer()
    for _ in range(a.warmup):
        f = cam.read()
        if f is None:
            raise SystemExit("camera returned no frame")
        det(f)
    print(f"[speed] warm-up done; measuring for {a.minutes} min ...")
    t_end, n, t0 = time.time() + 60 * a.minutes, 0, time.time()
    while time.time() < t_end:
        ts = time.perf_counter()
        f = cam.read()
        if f is None:
            break
        det(f)
        e2e.add((time.perf_counter() - ts) * 1000)
        inf.add(det.last_infer_ms)
        n += 1
        if n % 200 == 0:
            print(f"  {n} frames · {n / (time.time() - t0):.1f} FPS · {cpu_temp() or '-'} °C")
    cam.close()
    s, si = e2e.summary(), inf.summary()
    row = {"device": a.device, "family": a.family, "backend": a.backend, "model": model_name, "imgsz": a.imgsz,
           "precision": a.precision, "fps": round(1000 / s["mean"], 2) if s["mean"] else 0, "p50_ms": round(s["p50"], 2),
           "p95_ms": round(s["p95"], 2), "fps_infer": round(1000 / si["mean"], 1) if si["mean"] else "",
           "infer_p50_ms": round(si["p50"], 2), "watts": a.watts, "price": a.price, "temp_c": cpu_temp() or "",
           "person_p": round(pr, 3) if pr != "" else "", "person_r": round(rc, 3) if rc != "" else "",
           "person_f1": round(f1, 3) if f1 != "" else "", "frames": n,
           "os": f"{platform.system()} {platform.release()} · Python {platform.python_version()}", "note": a.note}
    new = not os.path.exists(a.out)
    with open(a.out, "a", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        if new:
            w.writeheader()
        w.writerow(row)
    print("\n".join(f"  {k:13s} {v}" for k, v in row.items()))
    print(f"appended to {a.out}")


if __name__ == "__main__":
    np.set_printoptions(precision=3)
    main()
