# Station C · NVIDIA Jetson (Nano or Orin Nano Super)

**Kit:** Jetson Nano 4 GB (JetPack **4.6.x**, the last release for the Nano) or Jetson Orin Nano / Orin Nano Super
(JetPack **6.x**), IMX219 CSI camera or USB webcam, its own power supply (Nano: 5 V 4 A barrel jack, jumper J48 on),
monitor or SSH, `docker` installed. Power: `tegrastats` (VDD_IN) or a meter on the supply.

The Nano runs Ubuntu 18.04 / Python 3.6: do **not** `pip install ultralytics` on the host. Use containers:
```bash
# jetson-inference (steps 1)
git clone --recursive --depth=1 https://github.com/dusty-nv/jetson-inference && cd jetson-inference
docker/run.sh --volume ~/Lab_9:/Lab_9
# Ultralytics (steps 2-4): Nano -> jetpack4 · Orin -> jetpack6
t=ultralytics/ultralytics:latest-jetson-jetpack4
sudo docker run -it --ipc=host --runtime=nvidia -v ~/Lab_9:/Lab_9 -v /tmp/argus_socket:/tmp/argus_socket $t
```

| Step | Run | Done when | Log |
|---|---|---|---|
| 0 | `bash 01_check_jetson.sh`, then `sudo nvpmodel -m 0 && sudo jetson_clocks` | model, L4T, power mode known | JetPack, power mode |
| 1 | `python3 02_detectnet.py` (in the jetson-inference container) | boxes on the CSI camera | network FPS, `PrintProfilerTimes` |
| 2 | `python3 03_csi_opencv.py` (Ultralytics container) | YOLO on the CSI camera in OpenCV | pre / inference / post ms |
| 3 | `python3 04_tensorrt_benchmark.py` | table PyTorch vs TensorRT FP16 (vs INT8) | speed-up and mAP change |
| 4 | `python3 03_csi_opencv.py --model <best .engine>` and `python3 ../shootout/benchmark.py --device jetson-nano --backend ultralytics --model <engine> --source 0 --watts <W> --price 99` | a row in `results.csv` | the row + watts from tegrastats |

**Think:** detectNet keeps images in GPU memory from capture to display (zero copy). Which stages of the Ultralytics
loop copy data between CPU and GPU, and how does that show in the per-stage times?
