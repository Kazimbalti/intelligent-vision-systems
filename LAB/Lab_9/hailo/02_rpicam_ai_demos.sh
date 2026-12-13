#!/usr/bin/env bash
# Lab 9 · Station A · step 1: zero-code AI with rpicam-hello (each demo runs 20 s; Ctrl+C to stop early)
#   bash 02_rpicam_ai_demos.sh            all demos
#   bash 02_rpicam_ai_demos.sh pose       just one: detect | yolov6 | yolox | pose | seg
# Write the FPS you see for each into your log (Station A table in README.md).
J=/usr/share/rpi-camera-assets
T=${T:-20000}
run () { echo; echo "== $1  ($2)"; rpicam-hello -t "$T" --post-process-file "$J/$2" ${3:-}; }
case "${1:-all}" in
  detect) run "YOLOv8 detection" hailo_yolov8_inference.json ;;
  yolov6) run "YOLOv6 detection" hailo_yolov6_inference.json ;;
  yolox)  run "YOLOX detection"  hailo_yolox_inference.json ;;
  pose)   run "YOLOv8 pose (17 key points)" hailo_yolov8_pose.json ;;
  seg)    run "YOLOv5 instance segmentation" hailo_yolov5_segmentation.json "--framerate 20" ;;
  all)
    run "YOLOv8 detection" hailo_yolov8_inference.json
    run "YOLOv6 detection" hailo_yolov6_inference.json
    run "YOLOX detection"  hailo_yolox_inference.json
    run "YOLOv8 pose (17 key points)" hailo_yolov8_pose.json
    run "YOLOv5 instance segmentation" hailo_yolov5_segmentation.json "--framerate 20" ;;
esac
echo
echo "Available post-process files:"; ls $J | grep -i hailo
# Record a clip for your report:
#   rpicam-vid -t 10000 --post-process-file $J/hailo_yolov8_inference.json -o detect.h264
