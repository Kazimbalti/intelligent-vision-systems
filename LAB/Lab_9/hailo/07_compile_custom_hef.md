# Station A · step 7 (extension): compile your own model to a `.hef`

The Hailo **Dataflow Compiler (DFC)** runs on an **x86-64 Linux PC** (Ubuntu 22.04/24.04, 16 GB+ RAM; a GPU helps for
optimisation), **not on the Pi**. Register at the Hailo Developer Zone and download the DFC and the Model Zoo wheels that
match your HailoRT version (`hailortcli --version` on the Pi). Check the versions in the current Hailo docs: they change often.

## Option A · Hailo Model Zoo (easiest: one command)

```bash
# on the x86 PC, inside the DFC virtual environment
yolo export model=best.pt format=onnx imgsz=640 opset=11     # your Lab 8E model
hailomz compile yolov8n --ckpt best.onnx --hw-arch hailo8l \
        --calib-path calib_images/ --classes 3                  # 300-1000 real images from YOUR camera
# --hw-arch: hailo8l (13 TOPS) · hailo8 (26 TOPS) · hailo10h (AI HAT+ 2)
# -> yolov8n.hef ; copy it to the Pi:  scp yolov8n.hef pi@<ip>:~/
```

## Option B · the three DFC steps by hand (what Option A does for you)

```bash
hailo parser onnx best.onnx --hw-arch hailo8l            # ONNX -> .har (Hailo archive)
hailo optimize best.har --calib-set-path calib.npy        # INT8 quantisation with calibration data
hailo compiler best_optimized.har                         # -> best.hef (allocates the model onto the chip)
```

## Run it on the Pi

```bash
python 03_picamera2_hailo_detect.py --model ~/yolov8n.hef --labels my_classes.txt
python ../shootout/benchmark.py --device "pi5+hailo8l" --backend hailo --model ~/yolov8n.hef --skip-accuracy --watts 8.7
```

## Checklist (each item has cost a group an hour)

- `--hw-arch` must match the chip in `hailortcli fw-control identify`, or you get `HAILO_INVALID_HEF`.
- Calibration images must look like the camera's images (light, angle, distance), not random internet photos.
- Measure accuracy **after** compiling (compare with your Lab 8E mAP). A big drop usually means a poor calibration set.
- Model Zoo YOLO configs expect the standard head; exotic layers may fall back or fail to parse. Start from YOLOv8n/s.
