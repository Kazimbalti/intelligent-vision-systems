"""Lab 9 · Station C · step 1: jetson-inference detectNet (TensorRT, zero-copy CUDA images). Works on every Jetson.

Run INSIDE the jetson-inference container (it matches your JetPack):
    git clone --recursive --depth=1 https://github.com/dusty-nv/jetson-inference
    cd jetson-inference && docker/run.sh --volume ~/Lab_9:/Lab_9
    python3 /Lab_9/jetson/02_detectnet.py                          # CSI camera, display
    python3 /Lab_9/jetson/02_detectnet.py /dev/video0              # USB webcam
    python3 /Lab_9/jetson/02_detectnet.py csi://0 rtp://<laptop-ip>:1234     # headless: stream to a laptop
The first run builds a TensorRT engine for this GPU (a few minutes); later runs load it from the cache.
Writes detectnet_log.csv (time, fps, people) so you can report FPS over 5 minutes and spot thermal throttling.
"""
import argparse
import csv
import time

from jetson_inference import detectNet
from jetson_utils import videoOutput, videoSource

p = argparse.ArgumentParser()
p.add_argument("input", nargs="?", default="csi://0")
p.add_argument("output", nargs="?", default="display://0")
p.add_argument("--network", default="ssd-mobilenet-v2", help="ssd-mobilenet-v2, ssd-inception-v2, peoplenet, ...")
p.add_argument("--threshold", type=float, default=0.5)
p.add_argument("--seconds", type=float, default=0, help="stop after N seconds (0 = until closed)")
a = p.parse_args()

net = detectNet(a.network, threshold=a.threshold)
cam, out = videoSource(a.input), videoOutput(a.output)
log = csv.writer(open("detectnet_log.csv", "w", newline=""))
log.writerow(["t", "network_fps", "people", "objects"])
t0, n = time.time(), 0
while out.IsStreaming():
    img = cam.Capture()
    if img is None:                     # timeout: no new frame yet
        continue
    dets = net.Detect(img)              # draws boxes + labels on img, on the GPU
    people = sum(1 for d in dets if net.GetClassDesc(d.ClassID) == "person")
    out.Render(img)
    fps = net.GetNetworkFPS()
    out.SetStatus(f"{a.network} | {fps:.0f} FPS | people {people}")
    n += 1
    if n % 30 == 0:
        log.writerow([f"{time.time() - t0:.1f}", f"{fps:.1f}", people, len(dets)])
        print(f"{fps:6.1f} FPS  " + ", ".join(f"{net.GetClassDesc(d.ClassID)} {d.Confidence:.2f}" for d in dets[:5]))
    if a.seconds and time.time() - t0 > a.seconds:
        break
net.PrintProfilerTimes()                # per-layer-group timing: pre-process, network, post-process, visualize
