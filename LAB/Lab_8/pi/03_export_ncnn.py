"""Lab 8 · Pi step 3 · Export a model to NCNN, the fastest CPU format on the Raspberry Pi.

    python 03_export_ncnn.py                          # yolo26n.pt -> yolo26n_ncnn_model/ at imgsz 320
    python 03_export_ncnn.py --model best.pt --imgsz 320
    yolo export model=yolo26n.pt format=ncnn imgsz=320  # the same from the command line

An exported model has a FIXED input size: export at the imgsz you will run at.
You can export on the Pi itself (about a minute) or on a laptop/Colab and copy the folder.
"""
import argparse
import time
from ultralytics import YOLO

p = argparse.ArgumentParser()
p.add_argument("--model", default="yolo26n.pt")
p.add_argument("--imgsz", type=int, default=320)
p.add_argument("--half", action="store_true", help="FP16 weights: half the file size")
a = p.parse_args()

t0 = time.time()
out = YOLO(a.model).export(format="ncnn", imgsz=a.imgsz, half=a.half)
print(f"exported in {time.time() - t0:.0f} s -> {out}")
print(f"next:  python 04_fast_ncnn.py --model {out} --imgsz {a.imgsz}")
