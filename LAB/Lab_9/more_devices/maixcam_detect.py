# Lab 9 · Station E · Sipeed MaixCAM (SG2002, 1 TOPS NPU): copy this file to the board with MaixVision and press Run.
# MaixPy runs ON the camera; the model files ship with the firmware in /root/models/.
# Based on the MaixPy "YOLO11 / YOLOv8 object detection" example: if the API differs on your firmware, open that
# example in MaixVision (Examples -> vision -> ai_vision) and compare.
from maix import app, camera, display, image, nn, time

detector = nn.YOLO11(model="/root/models/yolo11n.mud", dual_buff=True)   # dual_buff: overlap capture and NPU
cam = camera.Camera(detector.input_width(), detector.input_height(), detector.input_format())
disp = display.Display()
t_last = time.ticks_ms()
while not app.need_exit():
    img = cam.read()
    objs = detector.detect(img, conf_th=0.5, iou_th=0.45)
    for o in objs:
        img.draw_rect(o.x, o.y, o.w, o.h, color=image.COLOR_RED)
        img.draw_string(o.x, o.y, f"{detector.labels[o.class_id]} {o.score:.2f}", color=image.COLOR_RED)
    now = time.ticks_ms()
    img.draw_string(4, 4, f"{1000 / max(1, now - t_last):.1f} FPS", color=image.COLOR_GREEN)
    t_last = now
    disp.show(img)
