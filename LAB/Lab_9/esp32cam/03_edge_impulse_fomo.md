# Station D · step 4: a FOMO object detector running ON the ESP32 (Edge Impulse)

FOMO ("Faster Objects, More Objects") outputs object **centroids** on a coarse grid (1/8 of the input), not boxes.
At 96 × 96 greyscale INT8 it needs ~100-250 KB of RAM and runs at a few FPS on an ESP32-CAM.

1. **Project.** Sign in at [studio.edgeimpulse.com](https://studio.edgeimpulse.com), create a project (free plan).
2. **Data.** Collect 60-150 photos of ONE object class you can bring to the bench (a cup, a bottle cap, a toy car)
   on varied backgrounds, from the height the camera will see it. Phone photos are fine; the ESP32-CAM
   `/capture` URL (`http://<ip>/capture`) gives camera-true images, which is better.
3. **Label.** *Data acquisition → Labelling queue*: draw a box around every object (FOMO uses the box centres).
4. **Impulse.** Image data 96 × 96, *Resize: fit shortest axis* · Processing block **Image** (Grayscale) ·
   Learning block **Object Detection (Images)** → choose **FOMO (MobileNetV2 0.35)**.
5. **Train.** 60 cycles, learning rate 0.001. Read the F1 score and the confusion matrix. Write them in your log.
6. **Deploy.** *Deployment → Arduino library → Quantized (int8) → Build*. In the Arduino IDE:
   *Sketch → Include Library → Add .ZIP Library*, then *File → Examples → <your project> → esp32 → esp32_camera*.
   Board "AI Thinker ESP32-CAM", PSRAM enabled. Many Edge Impulse examples are tested with **esp32 core 2.0.x**:
   if the build fails on core 3.x, install 2.0.17 in the Boards Manager.
7. **Run.** Serial Monitor 115200 prints each centroid (`x, y, value`) and the timing (DSP ms, classification ms).

**Done when** the board prints your object's centroid when you hold it in front of the camera, and your log has
F1 (Studio), RAM / flash used (Studio's on-device estimate), and the measured classification ms on the board.

**Think:** why can FOMO count bottles on a conveyor but not tell you how big each bottle is? When would you choose
the Grove Vision AI V2 (Ethos-U55 NPU, ~30 FPS FOMO / YOLOv8n-class) instead of the ESP32-CAM?
