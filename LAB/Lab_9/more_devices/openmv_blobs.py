# Lab 9 · Station E · OpenMV Cam / Arduino Nicla Vision: classical CV in MicroPython ON a microcontroller.
# Open in the OpenMV IDE, connect the board, press Run. Hold a red object in front of the camera.
# Tune the LAB thresholds with Tools -> Machine Vision -> Threshold Editor (write yours in the log).
import sensor
import time

RED = [(30, 100, 15, 127, 15, 127)]          # (L min, L max, A min, A max, B min, B max)
sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)            # 320 x 240
sensor.skip_frames(time=2000)
sensor.set_auto_gain(False)                  # colour tracking needs fixed gain and white balance
sensor.set_auto_whitebal(False)
clock = time.clock()
while True:
    clock.tick()
    img = sensor.snapshot()
    for b in img.find_blobs(RED, pixels_threshold=200, area_threshold=200, merge=True):
        img.draw_rectangle(b.rect())
        img.draw_cross(b.cx(), b.cy())
        print("blob", b.cx(), b.cy(), b.pixels())
    for t in img.find_apriltags():           # AprilTags work at QQVGA/QVGA on most boards
        img.draw_rectangle(t.rect(), color=(0, 255, 0))
        print("tag", t.id(), "rotation", round(t.rotation(), 2))
    print(round(clock.fps(), 1), "FPS")
