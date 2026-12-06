# Lab 8 — YOLO & Object Detection on the Edge

Companion to **[Lecture 8 — YOLO & Object Detection on the Edge](https://kazimbalti.github.io/intelligent-vision-systems/lectures/08_YOLO_Edge.html)**.
All parts and Colab links: **[labs page → Lab 8](https://kazimbalti.github.io/intelligent-vision-systems/labs.html#lab-8-yolo)**.

| Part | Notebook / folder | You build |
|---|---|---|
| 8A | `01-yolo-ideas-from-scratch.ipynb` | target vector, S × S grid, IoU and NMS in NumPy |
| 8B | `02-ultralytics-tour-v8-v11-v26.ipynb` | YOLOv8 vs YOLO11 vs YOLO26; detect, segment, pose, OBB, classify; YOLOE-26 |
| 8C | `03-results-and-custom-drawing.ipynb` | the Results object, counting, filtering, custom OpenCV drawing, video loop, tracking |
| 8D | `04-labels-and-datasets.ipynb` | YOLO label format, VOC XML → YOLO, train/val/test split, `data.yaml`, Roboflow |
| 8E | `05-train-yolo26-potholes.ipynb` | fine-tune YOLO26n on potholes; losses, P, R, F1, mAP, threshold choice |
| 8F | `06-export-and-benchmark-for-the-pi.ipynb` | ONNX / NCNN export, size and speed, FPS budget |
| 8G | `07-yolo-bug-hunt.ipynb` | eight real YOLO bugs (pairs) |
| 8H | `pi/` | eleven scripts for the Raspberry Pi 5 + SunFounder Fusion HAT+ (see `pi/README.md`) |

`lab8_checks.py` holds the ✅ auto-checks; the notebooks download it automatically in Colab.
Locally: `python -m venv .venv`, activate it, `pip install -r requirements.txt`, open the notebooks in VS Code.
AI assistants: see `AGENTS.md` (tutor mode).
