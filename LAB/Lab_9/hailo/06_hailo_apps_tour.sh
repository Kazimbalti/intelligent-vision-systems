#!/usr/bin/env bash
# Lab 9 · Station A · step 6: the hailo-apps GStreamer applications (replaces the older hailo-rpi5-examples)
# First time only (about 10 minutes; read install.sh before you run it, it uses sudo):
#   git clone https://github.com/hailo-ai/hailo-apps.git ~/hailo-apps
#   cd ~/hailo-apps && ./install.sh
# Every new terminal:
#   cd ~/hailo-apps && source setup_env.sh
# Then:  bash 06_hailo_apps_tour.sh          (each app runs until you close its window)
set -u
cd ~/hailo-apps 2>/dev/null || { echo "clone and install hailo-apps first (see the top of this file)"; exit 1; }
source setup_env.sh
for app in hailo-detect-simple hailo-detect hailo-pose hailo-seg hailo-depth; do
  echo; echo "== $app --input rpi --show-fps     (close the window to continue)"
  $app --input rpi --show-fps || echo "!! $app failed: run '$app --help' for the current flags"
done
echo
echo "Next: open the detection app's Python file, find the callback (app_callback) and print the label,"
echo "confidence and box of every person. That callback is where your own logic goes (count, alarm, servo)."
