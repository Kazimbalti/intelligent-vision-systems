# The class shoot-out (45 minutes, every group)

The same accuracy test and the same 5-minute speed test on every device: `benchmark.py` → one row in `results.csv`.

```bash
python benchmark.py --device "pi5+hailo8l" --backend hailo --model yolov8s_h8l.hef --watts 8.7 --price 150
python benchmark.py --device "pi5-cpu" --backend ultralytics --model yolo26n_ncnn_model --imgsz 320 --watts 6.8 --price 80
python benchmark.py --device "jetson-nano" --backend ultralytics --model yolo26n.engine --imgsz 320 --source 0 --watts 7.5 --price 99
python benchmark.py --device laptop --backend ultralytics --source synthetic --minutes 0.3 --watts 0     # try it first
```

| Column | Meaning |
|---|---|
| `fps`, `p50_ms`, `p95_ms` | **end-to-end**: camera read + detection, after 50 warm-up frames, for `--minutes` |
| `fps_infer`, `infer_p50_ms` | inference only (what vendors usually quote) |
| `person_p`, `person_r`, `person_f1` | person precision / recall / F1 on the coco128 images (IoU 0.5, conf 0.5) |
| `watts`, `price` | your meter reading under load; system price incl. the host it needs |
| `temp_c`, `os`, `note` | temperature at the end, software, anything unusual (power mode, fan off, ...) |

**Fair play:** same test images and conf for all · 5 minutes, temperature logged · end-to-end and inference-only both
reported · a different model is fine if you report its accuracy · numbers you did not measure are marked "vendor".
Devices without Python (ESP32, OpenMV, MaixCAM): measure FPS from the board's own print-out for 5 minutes, write the row
by hand in the same columns and say so in `note`.

Then open **Lab 9E** (`05-device-shootout-analysis.ipynb`), put the class CSVs in `class_results/`, and build the charts
for your report. `reference_results.csv` holds the lecture's *indicative* values for comparison.
