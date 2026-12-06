"""Lab 8 auto-checks and helpers: YOLO, from the idea to the Raspberry Pi 5.

Intelligent Vision Systems · Lecture 8 · Dr. Muhammad Kazim, University of Lahore.

Every ``check_*`` function prints ✅ when your code is right, or a 💡 hint telling you what to look
at. The checks never print the answer: read the hint, look at the lecture slide it names, try again.

Boxes in this lab:
  xyxy  = [x1, y1, x2, y2]  pixel corners (top-left, bottom-right)      -> what OpenCV draws
  xywh  = [cx, cy, w, h]    pixel centre + size                          -> what YOLO predicts
  yolo  = [cx/W, cy/H, w/W, h/H]  centre + size divided by the image size -> what a YOLO label .txt stores

Helpers you may use freely: ``sample_image``, ``draw``, ``show``, ``make_demo_video``, ``fps``.
"""
import os
import urllib.request

import numpy as np

ASSETS = "https://raw.githubusercontent.com/Kazimbalti/intelligent-vision-systems/main/lectures/assets/08_yolo_edge"
ULTRA = "https://ultralytics.com/images"
_SCORE = {}


# ----------------------------------------------------------------------------------------------- printing
def _ok(msg, key=None):
    if key:
        _SCORE[key] = True
    print("✅ " + msg)
    return True


def _hint(msg, key=None):
    if key:
        _SCORE.setdefault(key, False)
    print("💡 " + msg)
    return False


def score():
    """How many checks of this notebook passed so far."""
    done = sum(_SCORE.values())
    print(f"Checks passed: {done} / {len(_SCORE)}")
    return done


# ----------------------------------------------------------------------------------------------- helpers
def sample_image(name="bus.jpg"):
    """Download an Ultralytics sample image (bus.jpg, zidane.jpg, boats.jpg) once; return the BGR image."""
    import cv2
    if not os.path.exists(name):
        urllib.request.urlretrieve(f"{ULTRA}/{name}", name)
    return cv2.imread(name)


def show(img_bgr, title="", size=7):
    """Show a BGR image (OpenCV order) with matplotlib."""
    import matplotlib.pyplot as plt
    h, w = img_bgr.shape[:2]
    plt.figure(figsize=(size, size * h / w))
    plt.imshow(img_bgr[..., ::-1])
    plt.title(title)
    plt.axis("off")
    plt.show()


def draw(img_bgr, boxes_xyxy, labels=None, color=(0, 200, 255), thickness=2):
    """Return a copy of the image with xyxy boxes (and optional text labels) drawn on it."""
    import cv2
    out = img_bgr.copy()
    for i, b in enumerate(np.asarray(boxes_xyxy, dtype=float).reshape(-1, 4)):
        x1, y1, x2, y2 = [int(round(v)) for v in b]
        cv2.rectangle(out, (x1, y1), (x2, y2), color, thickness)
        if labels is not None:
            t = str(labels[i])
            (tw, th), _ = cv2.getTextSize(t, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
            cv2.rectangle(out, (x1, max(0, y1 - th - 8)), (x1 + tw + 6, y1), color, -1)
            cv2.putText(out, t, (x1 + 3, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    return out


def make_demo_video(path="demo.mp4", image="bus.jpg", seconds=4, fps_out=15, size=(640, 480)):
    """Make a short 'camera pans across the street' video from one sample image (no download needed
    beyond the image). Good for testing video loops without a camera."""
    import cv2
    img = sample_image(image)
    H, W = img.shape[:2]
    w, h = size
    scale = max(w / W, h / H) * 1.25
    big = cv2.resize(img, (int(W * scale) + 1, int(H * scale) + 1))
    n = seconds * fps_out
    vw = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps_out, (w, h))
    for i in range(n):
        t = i / max(1, n - 1)
        x = int(t * (big.shape[1] - w))
        y = int((big.shape[0] - h) * (0.5 + 0.3 * np.sin(2 * np.pi * t)) * 0.9)
        vw.write(big[y:y + h, x:x + w])
    vw.release()
    return path


def make_synthetic_potholes(root="datasets/potholes_synth", n=120, seed=0, W=640, H=480):
    """Write a small YOLO dataset of generated road images with dark 'potholes' (70/20/10 split) and
    return the path of its data.yaml. For testing the training pipeline on a CPU in a few minutes; the
    real lab uses your own Roboflow export of the Kaggle pothole photos."""
    import cv2
    root = os.path.abspath(root)
    rng = np.random.default_rng(seed)
    order = rng.permutation(n)
    parts = {"train": order[:int(.7 * n)], "val": order[int(.7 * n):int(.9 * n)], "test": order[int(.9 * n):]}
    for part, idx in parts.items():
        os.makedirs(f"{root}/images/{part}", exist_ok=True)
        os.makedirs(f"{root}/labels/{part}", exist_ok=True)
        for i in idx:
            r = np.random.default_rng(int(i) + 1000 * seed)
            img = np.full((H, W, 3), 110, np.uint8) + r.integers(0, 50, (H, W, 1)).astype(np.uint8)
            img = cv2.GaussianBlur(img, (5, 5), 0)
            cv2.line(img, (W // 2 + int(r.integers(-80, 80)), 0), (W // 2, H), (205, 205, 205), 6)
            lines = []
            for _ in range(int(r.integers(1, 4))):
                ax, ay = int(r.integers(18, 85)), int(r.integers(12, 48))
                cx, cy = int(r.integers(ax, W - ax)), int(r.integers(H // 4, H - ay))
                cv2.ellipse(img, (cx, cy), (ax, ay), float(r.uniform(-20, 20)), 0, 360, (40, 42, 48), -1)
                cv2.ellipse(img, (cx, cy), (ax, ay), 0, 0, 360, (85, 85, 90), 3)
                lines.append(f"0 {cx / W:.6f} {cy / H:.6f} {2 * ax / W:.6f} {2 * ay / H:.6f}")
            cv2.imwrite(f"{root}/images/{part}/road_{i:04d}.jpg", img)
            open(f"{root}/labels/{part}/road_{i:04d}.txt", "w").write("\n".join(lines) + "\n")
    with open(f"{root}/data.yaml", "w") as f:
        f.write(f"path: {root}\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: pothole\n")
    return f"{root}/data.yaml"


def fps(ms_per_frame):
    """Frames per second from milliseconds per frame."""
    return 1000.0 / ms_per_frame


# reference implementations (used by the checks; read them only AFTER you have tried yourself)
def _iou_ref(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def _nms_ref(boxes, scores, thr):
    order = list(np.argsort(-np.asarray(scores, float)))
    keep = []
    while order:
        i = order.pop(0)
        keep.append(int(i))
        order = [j for j in order if _iou_ref(boxes[i], boxes[j]) <= thr]
    return keep


# ----------------------------------------------------------------------------------------------- Lab 8A
def check_target(fn):
    """fn(box_xyxy, cls, W, H, n_classes=2) -> [pc, bx, by, bw, bh, c1, ..., cK] (bx..bh divided by W, H)."""
    try:
        v = np.asarray(fn([100, 50, 300, 250], 0, 400, 400), float)
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "target")
    if v.shape != (7,):
        return _hint(f"expected 7 numbers (pc, bx, by, bw, bh, c1, c2), got shape {v.shape}", "target")
    if v[0] != 1:
        return _hint("pc must be 1 when there IS an object", "target")
    if not np.allclose(v[1:3], [0.5, 0.375]):
        return _hint("bx, by are the CENTRE of the box divided by the image width / height: ((x1+x2)/2)/W", "target")
    if not np.allclose(v[3:5], [0.5, 0.5]):
        return _hint("bw, bh are the box width / height divided by the image width / height", "target")
    if not np.allclose(v[5:], [1, 0]):
        return _hint("c1, c2 is a one-hot vector: class 0 -> [1, 0], class 1 -> [0, 1]", "target")
    v2 = np.asarray(fn([0, 0, 80, 40], 1, 160, 160), float)
    if not np.allclose(v2, [1, 0.25, 0.125, 0.5, 0.25, 0, 1]):
        return _hint("works for one box but not for class 1 / another image size: avoid hard-coded numbers", "target")
    return _ok("target vector correct: [pc, bx, by, bw, bh, c1, c2] exactly as on the slide", "target")


def check_grid(fn):
    """fn(boxes_xyxy, classes, W, H, S=4, n_classes=2) -> array (S, S, 5 + n_classes)."""
    boxes = [[40, 60, 120, 220], [250, 100, 390, 380]]
    try:
        y = np.asarray(fn(boxes, [1, 0], 400, 400, S=4), float)
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "grid")
    if y.shape != (4, 4, 7):
        return _hint(f"the output must be S x S x (5 + classes) = (4, 4, 7); got {y.shape}", "grid")
    if y[..., 0].sum() != 2:
        return _hint(f"exactly 2 cells should have pc = 1 (one per object centre); you have {y[..., 0].sum():.0f}", "grid")
    # box 1: centre (80, 140) -> col 0, row 1 ; box 2: centre (320, 240) -> col 3, row 2
    if y[1, 0, 0] != 1 or y[2, 3, 0] != 1:
        return _hint("the cell is [row, col] = [int(cy / cell_h), int(cx / cell_w)]: row comes from y, column from x", "grid")
    if not np.allclose(y[1, 0, 1:3], [0.8, 0.4]):
        return _hint("bx, by are the centre's position INSIDE its cell, from 0 to 1: cx / cell_w - col", "grid")
    if not np.allclose(y[1, 0, 3:5], [0.8, 1.6]):
        return _hint("bw, bh are measured in CELLS (YOLO v1 slide): box_w / cell_w, so they can be > 1", "grid")
    if not np.allclose(y[1, 0, 5:], [0, 1]) or not np.allclose(y[2, 3, 5:], [1, 0]):
        return _hint("the class part is one-hot: class 1 -> [0, 1]", "grid")
    return _ok("grid target correct: 4 x 4 x 7 = 112 numbers describe the whole image", "grid")


def check_iou(fn):
    """fn(a_xyxy, b_xyxy) -> intersection over union, a float in [0, 1]."""
    cases = [([0, 0, 10, 10], [0, 0, 10, 10], 1.0), ([0, 0, 10, 10], [5, 0, 15, 10], 50 / 150),
             ([0, 0, 10, 10], [20, 20, 30, 30], 0.0), ([0, 0, 10, 10], [10, 0, 20, 10], 0.0),
             ([0, 0, 4, 4], [1, 1, 3, 3], 4 / 16), ([2, 2, 6, 8], [4, 0, 10, 4], 4 / 44)]
    for a, b, want in cases:
        try:
            got = float(fn(a, b))
        except Exception as e:  # noqa: BLE001
            return _hint(f"iou({a}, {b}) raised {type(e).__name__}: {e}", "iou")
        if not np.isclose(got, want, atol=1e-6):
            if want == 0.0:
                return _hint(f"iou({a}, {b}) should be 0 (no overlap). Clip the intersection width and height at 0: max(0, x2 - x1)", "iou")
            return _hint(f"iou({a}, {b}) = {got:.4f}, expected {want:.4f}. Union = area A + area B - intersection (do not count the overlap twice)", "iou")
    return _ok("IoU correct on 6 cases (identical, half, apart, touching, inside, corner)", "iou")


def check_nms(fn):
    """fn(boxes_xyxy, scores, iou_thr) -> list of kept indices, highest score first."""
    rng = np.random.default_rng(3)
    base = np.array([[50, 50, 150, 200], [300, 80, 420, 260], [160, 300, 260, 380]], float)
    boxes, scores = [], []
    for b in base:
        for _ in range(4):
            boxes.append(b + rng.normal(0, 6, 4))
            scores.append(rng.uniform(0.3, 0.95))
    boxes, scores = np.array(boxes), np.array(scores)
    try:
        keep = [int(i) for i in fn(boxes, scores, 0.5)]
    except Exception as e:  # noqa: BLE001
        return _hint(f"your nms raised {type(e).__name__}: {e}", "nms")
    want = _nms_ref(boxes, scores, 0.5)
    if sorted(keep) == sorted(want) and keep != want:
        return _hint("right boxes, wrong order: return them highest score first", "nms")
    if keep != want:
        if len(keep) > len(want):
            return _hint(f"you kept {len(keep)} boxes, expected {len(want)}: remove every box whose IoU with the kept box is ABOVE the threshold", "nms")
        if len(keep) < len(want):
            return _hint(f"you kept {len(keep)} boxes, expected {len(want)}: only remove boxes that overlap the box you just KEPT", "nms")
        return _hint("different boxes kept: always start from the box with the highest score that is still left", "nms")
    keep2 = [int(i) for i in fn(boxes, scores, 0.95)]
    if keep2 != _nms_ref(boxes, scores, 0.95):
        return _hint("works at 0.5 but not at 0.95: use the iou_thr argument, not a fixed number", "nms")
    return _ok(f"NMS correct: 12 noisy boxes -> {len(want)} objects", "nms")


# ----------------------------------------------------------------------------------------------- Lab 8C
def check_count(fn, result):
    """fn(result) -> dict {class name: count} for one Ultralytics Results object."""
    names = result.names
    want = {}
    for c in result.boxes.cls.tolist():
        want[names[int(c)]] = want.get(names[int(c)], 0) + 1
    try:
        got = dict(fn(result))
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "count")
    if got == want:
        return _ok(f"counts correct: {want}", "count")
    if set(got) == set(int(k) for k in want) or all(isinstance(k, (int, float)) for k in got):
        return _hint("use the class NAMES as keys: result.names[int(c)]", "count")
    return _hint(f"expected {sum(want.values())} boxes in total, you counted {sum(got.values())}: loop over result.boxes.cls", "count")


def check_filter(fn, result):
    """fn(result, name, min_conf) -> numpy array (N, 4) of xyxy boxes of that class with conf >= min_conf."""
    names = result.names
    cls = result.boxes.cls.cpu().numpy().astype(int)
    conf = result.boxes.conf.cpu().numpy()
    xyxy = result.boxes.xyxy.cpu().numpy()
    want = xyxy[(np.array([names[c] for c in cls]) == "person") & (conf >= 0.5)]
    try:
        got = np.asarray(fn(result, "person", 0.5), float).reshape(-1, 4)
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "filter")
    if got.shape == want.shape and np.allclose(np.sort(got, 0), np.sort(want, 0), atol=1e-3):
        return _ok(f"{len(want)} confident people found", "filter")
    if len(got) == (np.array([names[c] for c in cls]) == "person").sum():
        return _hint("you kept every person: also test conf >= min_conf", "filter")
    return _hint("combine two masks with &: (class name == name) & (conf >= min_conf); then index boxes.xyxy", "filter")


# ----------------------------------------------------------------------------------------------- Lab 8D
def check_to_yolo(fn):
    """fn(box_xyxy, W, H) -> [cx, cy, w, h] normalised to 0..1."""
    try:
        got = np.asarray(fn([100, 200, 300, 400], 640, 480), float)
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "to_yolo")
    want = np.array([200 / 640, 300 / 480, 200 / 640, 200 / 480])
    if np.allclose(got, want, atol=1e-6):
        return _ok("xyxy -> YOLO correct (centre and size, divided by the image size)", "to_yolo")
    if np.allclose(got, [100 / 640, 200 / 480, 300 / 640, 400 / 480]):
        return _hint("you normalised the CORNERS. YOLO stores the CENTRE and the SIZE: cx = (x1 + x2) / 2", "to_yolo")
    if np.allclose(got, [200 / 480, 300 / 640, 200 / 480, 200 / 640]):
        return _hint("x and width are divided by the image WIDTH W, y and height by the HEIGHT H", "to_yolo")
    if np.allclose(got, [200, 300, 200, 200]):
        return _hint("right centre and size, but in pixels: divide by W and H", "to_yolo")
    return _hint("cx = (x1+x2)/2/W, cy = (y1+y2)/2/H, w = (x2-x1)/W, h = (y2-y1)/H", "to_yolo")


def check_from_yolo(fn):
    """fn(yolo_box, W, H) -> [x1, y1, x2, y2] in pixels."""
    try:
        got = np.asarray(fn([0.5, 0.5, 0.25, 0.5], 640, 480), float)
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "from_yolo")
    if np.allclose(got, [240, 120, 400, 360], atol=1e-6):
        return _ok("YOLO -> xyxy correct", "from_yolo")
    return _hint("first go back to pixels (cx * W, w * W ...), then x1 = cx - w / 2, x2 = cx + w / 2", "from_yolo")


def check_voc(fn, xml_path, want_lines):
    """fn(xml_path, class_names) -> list of YOLO label lines 'cls cx cy w h'."""
    try:
        got = fn(xml_path, ["pothole"])
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "voc")
    if not isinstance(got, (list, tuple)) or not all(isinstance(s, str) for s in got):
        return _hint("return a LIST of strings, one 'cls cx cy w h' line per object", "voc")
    if len(got) != len(want_lines):
        return _hint(f"the file has {len(want_lines)} <object> entries; you returned {len(got)} lines (use findall('object'))", "voc")
    for g, w in zip(got, want_lines):
        gv, wv = g.split(), w.split()
        if len(gv) != 5:
            return _hint(f"each line needs 5 values, got: '{g}'", "voc")
        if gv[0] != wv[0]:
            return _hint("the first value is the class INDEX (0 for pothole), not its name", "voc")
        if not np.allclose([float(x) for x in gv[1:]], [float(x) for x in wv[1:]], atol=1e-4):
            return _hint("read the image size from <size><width>/<height>, then reuse your xyxy -> YOLO function", "voc")
    return _ok(f"VOC XML -> {len(got)} YOLO label lines correct", "voc")


# ----------------------------------------------------------------------------------------------- Lab 8E
def check_prf(fn):
    """fn(tp, fp, fn_) -> (precision, recall, f1)."""
    try:
        p, r, f = [float(v) for v in fn(240, 80, 90)]
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "prf")
    if not np.isclose(p, 240 / 320, atol=1e-4):
        return _hint("precision = TP / (TP + FP): of everything the model CALLED a pothole, how much was right?", "prf")
    if not np.isclose(r, 240 / 330, atol=1e-4):
        return _hint("recall = TP / (TP + FN): of all REAL potholes, how many did the model find?", "prf")
    want_f = 2 * p * r / (p + r)
    if not np.isclose(f, want_f, atol=1e-4):
        return _hint("F1 = 2 · P · R / (P + R), the harmonic mean (slide: P = 0.8, R = 0.2 gives 0.32, not 0.5)", "prf")
    p2, r2, f2 = [float(v) for v in fn(0, 0, 5)]
    if not (p2 == 0 and r2 == 0 and f2 == 0):
        return _hint("guard against division by zero: with no detections at all, return 0 for P, R and F1", "prf")
    return _ok(f"P = {p:.3f}, R = {r:.3f}, F1 = {f:.3f} for the pothole model (TP 240, FP 80, FN 90)", "prf")


# ----------------------------------------------------------------------------------------------- Lab 8F
def check_budget(fn):
    """fn(pre_ms, infer_ms, post_ms) -> frames per second of the whole loop."""
    try:
        got = float(fn(5, 60, 2))
    except Exception as e:  # noqa: BLE001
        return _hint(f"your function raised {type(e).__name__}: {e}", "budget")
    if np.isclose(got, 1000 / 67, atol=1e-3):
        return _ok(f"{got:.1f} FPS: the whole loop counts, not only inference", "budget")
    if np.isclose(got, 1000 / 60, atol=1e-3):
        return _hint("you only used the inference time; the camera frame also needs pre- and post-processing", "budget")
    return _hint("FPS = 1000 / (total milliseconds per frame)", "budget")


# ----------------------------------------------------------------------------------------------- Lab 8G (bug hunt)
def check_bug(n, fn):
    """Check a fixed function from the bug hunt (n = 1..8)."""
    key = f"bug{n}"
    try:
        if n == 1:   # draw: xywh given to a function that expects xyxy
            ok = np.allclose(fn([100, 100, 40, 20]), [80, 90, 120, 110])
        elif n == 2:   # label line: normalised by the wrong image side
            ok = fn([0, 0, 320, 240], 640, 480) == "0 0.250000 0.250000 0.500000 0.500000"
        elif n == 3:   # BGR / RGB
            img = np.zeros((2, 2, 3), np.uint8); img[..., 0] = 255
            ok = fn(img)[0, 0, 2] == 255 and fn(img)[0, 0, 0] == 0
        elif n == 4:   # class id off by one
            ok = fn({0: "person", 1: "bicycle", 2: "car"}, [2.0, 0.0]) == ["car", "person"]
        elif n == 5:   # fps uses only inference time
            ok = np.isclose(fn({"preprocess": 4.0, "inference": 40.0, "postprocess": 6.0}), 20.0)
        elif n == 6:   # iou without clipping
            ok = np.isclose(fn([0, 0, 10, 10], [20, 20, 30, 30]), 0.0) and np.isclose(fn([0, 0, 10, 10], [5, 0, 15, 10]), 1 / 3)
        elif n == 7:   # label file name does not match image name
            ok = fn("data/images/train/road_017.jpg") == "data/labels/train/road_017.txt"
        elif n == 8:   # servo moves the wrong way
            ok = fn(500, 320, 0.0) < 0 and fn(140, 320, 0.0) > 0 and fn(330, 320, 10.0) == 10.0
        else:
            return _hint("bugs are numbered 1 to 8")
    except Exception as e:  # noqa: BLE001
        return _hint(f"bug {n}: your fix raised {type(e).__name__}: {e}", key)
    if ok:
        return _ok(f"bug {n} fixed", key)
    return _hint(f"bug {n} is still there: re-read the 'symptom' text and test with one tiny example", key)
