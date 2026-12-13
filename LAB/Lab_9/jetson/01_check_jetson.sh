#!/usr/bin/env bash
# Lab 9 · Station C · step 0: which Jetson, which JetPack, which power mode?
#   bash 01_check_jetson.sh
# Jetson Nano (2019, Maxwell GPU): JetPack 4.6.x (L4T R32.7) is the LAST release -> Ubuntu 18.04, Python 3.6:
#   use the jetson-inference container and the Ultralytics jetpack4 container (do not pip install on the host).
# Jetson Orin Nano / Orin Nano Super: JetPack 6.x (L4T R36) or newer.
set -u
echo "== model";        tr -d '\0' < /proc/device-tree/model; echo
echo "== L4T release";  head -1 /etc/nv_tegra_release 2>/dev/null || echo "not a Jetson?"
echo "== JetPack";      dpkg -l 2>/dev/null | grep -E "nvidia-jetpack |nvidia-l4t-core" | awk '{print $2, $3}'
echo "== CUDA";         (nvcc --version 2>/dev/null || /usr/local/cuda/bin/nvcc --version 2>/dev/null) | tail -1
echo "== TensorRT";     dpkg -l 2>/dev/null | grep -E "^ii +(libnvinfer[0-9]* |tensorrt )" | awk '{print $2, $3}'
echo "== power mode";   sudo nvpmodel -q 2>/dev/null
echo "== cameras";      ls /dev/video* 2>/dev/null || echo "no /dev/video* (CSI cameras are opened with nvarguscamerasrc)"
echo "== memory";       free -h | head -2
echo "== docker";       docker --version 2>/dev/null || echo "docker missing: sudo apt install docker.io"
echo "== 5 s of tegrastats (VDD_IN = board power in mW on many models)"
timeout 5 tegrastats --interval 1000 2>/dev/null || echo "tegrastats not available"
echo
echo "Max performance for benchmarks:  sudo nvpmodel -m 0 && sudo jetson_clocks   (Nano: mode 0 = MAXN 10 W)"
echo "Live monitor:  sudo pip3 install jetson-stats && jtop"
