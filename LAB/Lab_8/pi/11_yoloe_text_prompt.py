"""Lab 8 · Pi step 11 · Open-vocabulary detection with YOLOE-26: type what to look for.

    python 11_yoloe_text_prompt.py --prompts "red cup" "phone" "person wearing glasses"

Keys: 1 / 2 / 3 switch to preset prompt lists, q quits. Changing the prompts costs a second (the text
encoder runs once), detection then runs at normal YOLO speed. On a Pi 5 expect a few FPS at imgsz 320:
YOLOE is bigger than YOLO26n. For one fixed object, a small custom model (Lab 8E) is faster.
First run: pip install "git+https://github.com/ultralytics/CLIP.git" (the text encoder).
"""
import cv2
from ultralytics import YOLOE
from common import open_camera, FPSMeter, banner, show, base_args

p = base_args("YOLOE text prompts", model="yoloe-26s-seg.pt")
p.add_argument("--prompts", nargs="+", default=["person", "cup", "phone"])
args = p.parse_args()
PRESETS = {ord("1"): args.prompts, ord("2"): ["bottle", "book", "glasses"], ord("3"): ["banana", "orange", "apple"]}

model = YOLOE(args.model)


def set_prompts(names):
    model.set_classes(names, model.get_text_pe(names))
    print("looking for:", names)


set_prompts(args.prompts)
cam = open_camera(args.source, args.width, args.height)
meter = FPSMeter()
current = args.prompts
try:
    while True:
        frame = cam.read()
        if frame is None:
            break
        r = model.predict(frame, imgsz=args.imgsz, conf=args.conf, verbose=False)[0]
        out = r.plot()
        banner(out, "prompts: " + ", ".join(current), meter.tick())
        if args.headless:
            print([r.names[int(c)] for c in r.boxes.cls])
            continue
        cv2.imshow("Lab 8 - YOLOE", out)
        k = cv2.waitKey(1) & 0xFF
        if k in (ord("q"), 27):
            break
        if k in PRESETS:
            current = PRESETS[k]
            set_prompts(current)
finally:
    cam.close()
