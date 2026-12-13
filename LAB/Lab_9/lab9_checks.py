"""Lab 9 auto-checks and helpers: computer vision on embedded devices.

Intelligent Vision Systems · Lecture 9 · Dr. Muhammad Kazim, University of Lahore.

Every ``check_*`` function prints ✅ when your code is right, or a 💡 hint that tells you what to look at.
The checks never print the answer: read the hint, look at the lecture slide it names, and try again.
"""
import math

import numpy as np

_SCORE = {}


def _ok(msg, key):
    _SCORE[key] = True
    print("✅ " + msg)


def _hint(msg, key):
    _SCORE.setdefault(key, False)
    print("💡 " + msg)


def score():
    """How many checks of this notebook passed so far."""
    done = sum(_SCORE.values())
    print(f"Checks passed: {done} / {len(_SCORE)}")
    return done


def _close(a, b, rel=1e-3, abs_=1e-6):
    try:
        return math.isclose(float(a), float(b), rel_tol=rel, abs_tol=abs_)
    except (TypeError, ValueError):
        return False


# ============================================================ 9A · edge budgets
def check_frame_bytes(f):
    k = "frame_bytes"
    try:
        cases = [((640, 640, 3, 1), 1228800), ((160, 120, 2, 1), 38400), ((96, 96, 1, 4), 36864)]
        for args, want in cases:
            got = f(*args)
            if got is None or got is Ellipsis:
                return _hint("frame_bytes returns nothing yet: return width × height × channels × bytes_per_value.", k)
            if not _close(got, want):
                return _hint(f"frame_bytes{args} should be {want:,} bytes. Multiply all four numbers (Lecture 9, 'memory budget').", k)
    except Exception as e:  # noqa: BLE001
        return _hint(f"frame_bytes raised {e.__class__.__name__}: {e}", k)
    return _ok("frame_bytes is right: a 640 × 640 RGB frame is 1.2 MB, more than twice an ESP32's SRAM.", k)


def check_pipeline_fps(f):
    k = "pipeline_fps"
    st = [8, 6, 10, 7, 5]
    try:
        s = f(st, "sequential", camera_fps=60)
        p = f(st, "pipelined", camera_fps=60)
        p2 = f(st, "pipelined", camera_fps=1000)
    except Exception as e:  # noqa: BLE001
        return _hint(f"pipeline_fps raised {e.__class__.__name__}: {e}", k)
    if s is None or s is Ellipsis:
        return _hint("pipeline_fps returns nothing yet.", k)
    if not _close(s, 1000 / 36, 1e-2):
        return _hint("Sequential: one frame must pass through ALL stages before the next starts. FPS = 1000 / sum(stages).", k)
    if _close(p2, 1000 / 36, 1e-2):
        return _hint("Pipelined: every stage works on a different frame at the same time, so the SLOWEST stage sets the pace.", k)
    if not _close(p2, 100, 1e-2):
        return _hint("Pipelined with a very fast camera should give 1000 / max(stages) = 100 FPS.", k)
    if not _close(p, 60, 1e-2):
        return _hint("You can never be faster than the camera: limit the result to camera_fps.", k)
    return _ok("pipeline_fps is right: sequential 27.8 FPS, pipelined 100 FPS (camera-limited to 60).", k)


def check_amdahl(f):
    k = "amdahl"
    try:
        a, b = f(0.7, 15), f(0.5, 10)
    except Exception as e:  # noqa: BLE001
        return _hint(f"amdahl raised {e.__class__.__name__}: {e}", k)
    if a is None or a is Ellipsis:
        return _hint("amdahl returns nothing yet.", k)
    if not (_close(a, 1 / (0.3 + 0.7 / 15), 1e-3) and _close(b, 1 / (0.5 + 0.05), 1e-3)):
        return _hint("Speed-up = 1 / ((1 − f) + f / s). The part you did not accelerate (1 − f) still takes its full time.", k)
    return _ok(f"amdahl is right: a 15× faster NPU on 70 % of the loop gives only {a:.2f}×.", k)


def check_tops_to_fps(f):
    k = "tops_to_fps"
    try:
        a = f(13, 0.30, 5.5, 640)
        b = f(13, 0.30, 5.5, 320)
    except Exception as e:  # noqa: BLE001
        return _hint(f"tops_to_fps raised {e.__class__.__name__}: {e}", k)
    if a is None or a is Ellipsis:
        return _hint("tops_to_fps returns nothing yet.", k)
    want = 13e12 * 0.30 / 5.5e9
    if not _close(a, want, 1e-3):
        return _hint("FPS = TOPS × 1e12 × utilisation / (GFLOPs × 1e9). Check your powers of ten.", k)
    if not _close(b, want * 4, 1e-3):
        return _hint("Operations scale with imgsz²: at 320 a 640-model needs (320/640)² = ¼ of the work.", k)
    return _ok(f"tops_to_fps is right: {a:.0f} FPS for the chip alone at 640 (live FPS will be far lower: Amdahl).", k)


def check_battery_hours(f):
    k = "battery_hours"
    try:
        a = f(7.4, 0.8, 0.010, 0.05)
        b = f(7.4, 0.8, 0.010, 1.0)
    except Exception as e:  # noqa: BLE001
        return _hint(f"battery_hours raised {e.__class__.__name__}: {e}", k)
    if a is None or a is Ellipsis:
        return _hint("battery_hours returns nothing yet.", k)
    avg = 0.05 * 0.8 + 0.95 * 0.010
    if not _close(b, 7.4 / 0.8, 1e-3):
        return _hint("Always awake: hours = Wh / P_awake.", k)
    if not _close(a, 7.4 / avg, 1e-3):
        return _hint("Average power = duty × P_awake + (1 − duty) × P_sleep; hours = Wh / average power.", k)
    return _ok(f"battery_hours is right: {a:.0f} h at 5 % duty vs {b:.1f} h always on.", k)


def check_energy_mj(f):
    k = "energy_mj"
    try:
        a, b = f(4, 25), f(12, 5)
    except Exception as e:  # noqa: BLE001
        return _hint(f"energy_per_inference_mj raised {e.__class__.__name__}: {e}", k)
    if a is None or a is Ellipsis:
        return _hint("energy_per_inference_mj returns nothing yet.", k)
    if not (_close(a, 100) and _close(b, 60)):
        return _hint("W × ms = mJ (1 W for 1 ms is 1 mJ). 4 W × 25 ms should be 100 mJ.", k)
    return _ok("energy_per_inference_mj is right: the 12 W chip uses LESS energy per frame (race to sleep).", k)


# ============================================================ 9B · INT8 from scratch
def check_quantize_symmetric(f):
    k = "quant_sym"
    w = np.array([-0.62, -0.1, 0.0, 0.3, 0.48])
    try:
        q, s = f(w, 8)
    except Exception as e:  # noqa: BLE001
        return _hint(f"quantize_symmetric raised {e.__class__.__name__}: {e}", k)
    q = np.asarray(q)
    if not _close(s, 0.62 / 127, 1e-4):
        return _hint("Symmetric scale s = max(|w|) / (2^(bits−1) − 1) = max|w| / 127 for 8 bits.", k)
    if not np.issubdtype(q.dtype, np.integer):
        return _hint("q must be integers: round, clip, then .astype(np.int8) (or int32).", k)
    want = np.clip(np.round(w / s), -127, 127)
    if not np.array_equal(q.astype(int), want.astype(int)):
        return _hint("q = clip(round(w / s), −127, 127). Lecture worked example: 0.30 → 61.", k)
    q4, s4 = f(w, 4)
    if np.abs(np.asarray(q4)).max() > 7:
        return _hint("For 4 bits the integers must stay in [−7, 7]: use 2^(bits−1) − 1, not a fixed 127.", k)
    return _ok("quantize_symmetric is right: 0.30 → 61, and 4 bits stay in [−7, 7].", k)


def check_per_channel(f):
    k = "per_channel"
    W = np.array([[2.0, -1.0, 0.5], [0.02, -0.01, 0.015]])     # rows = output channels
    try:
        q, s = f(W, 8)
    except Exception as e:  # noqa: BLE001
        return _hint(f"quantize_per_channel raised {e.__class__.__name__}: {e}", k)
    s = np.asarray(s).reshape(-1)
    if s.size != 2:
        return _hint("Per-channel: ONE scale per output channel (row) → s has shape (rows,) or (rows, 1).", k)
    if not (np.allclose(s, [2.0 / 127, 0.02 / 127], rtol=1e-4)):
        return _hint("Each row's scale is max(|row|) / 127. Use np.abs(W).max(axis=1, keepdims=True).", k)
    if np.abs(np.asarray(q))[1].max() != 127:
        return _hint("The small row should now use the full range: its largest weight maps to ±127.", k)
    return _ok("quantize_per_channel is right: the small filter keeps its resolution.", k)


def check_asym(f):
    k = "asym"
    x = np.array([0.0, 0.5, 3.0, 6.0])
    try:
        q, s, z = f(x, 0.0, 6.0)
    except Exception as e:  # noqa: BLE001
        return _hint(f"quantize_asymmetric raised {e.__class__.__name__}: {e}", k)
    if not _close(s, 6 / 255, 1e-4):
        return _hint("Asymmetric scale s = (max − min) / 255.", k)
    if int(z) != 0:
        return _hint("Zero-point z = round(−min / s); for min = 0 it is 0.", k)
    q = np.asarray(q)
    if q.min() < 0 or q.max() > 255 or int(q[-1]) != 255:
        return _hint("q = clip(round(x / s) + z, 0, 255): uint8 range.", k)
    q2, s2, z2 = f(np.array([-1.0, 0.0, 1.0]), -1.0, 1.0)
    if int(z2) not in (127, 128):
        return _hint("For range [−1, 1] the zero-point should be about 128 (where 0.0 lands).", k)
    return _ok("quantize_asymmetric is right: ReLU outputs use the full 0..255 range.", k)


def check_int8_accuracy(acc_fp32, acc_int8):
    k = "int8_acc"
    if acc_int8 is None or acc_int8 is Ellipsis:
        return _hint("Compute the accuracy of your integer forward pass first.", k)
    if acc_int8 < 0.5:
        return _hint("INT8 accuracy is very low: check that you dequantise the INT32 accumulator with s_x × s_w, and add the bias.", k)
    if acc_fp32 - acc_int8 > 0.03:
        return _hint(f"INT8 lost {100 * (acc_fp32 - acc_int8):.1f} points: per-channel weights and a good activation range should keep it within ~1-2.", k)
    return _ok(f"INT8 accuracy {acc_int8:.3f} vs FP32 {acc_fp32:.3f}: integer-only inference works.", k)


# ============================================================ 9C · export and benchmark
def check_bench(f):
    k = "bench"
    import time

    def fake(_):
        time.sleep(0.002)
    try:
        r = f(fake, None, n=30, warmup=5)
    except TypeError:
        return _hint("bench(predict, frame, n, warmup) must accept these four arguments.", k)
    except Exception as e:  # noqa: BLE001
        return _hint(f"bench raised {e.__class__.__name__}: {e}", k)
    if not isinstance(r, dict) or not {"p50_ms", "p95_ms", "fps"} <= set(r):
        return _hint("bench must return a dict with keys p50_ms, p95_ms, fps.", k)
    if not (1.5 < r["p50_ms"] < 15 and r["p95_ms"] >= r["p50_ms"] and 60 < r["fps"] < 700):
        return _hint("Times must be in milliseconds (× 1000) and FPS = 1000 / mean_ms. p95 ≥ p50.", k)
    return _ok(f"bench is right (fake model: p50 {r['p50_ms']:.1f} ms, {r['fps']:.0f} FPS).", k)


# ============================================================ 9D · classical CV
def check_frame_diff(f):
    k = "frame_diff"
    a = np.full((120, 160), 100, np.uint8)
    b = a.copy()
    b[40:60, 50:70] = 180
    b[0, 0] = 110                                 # small noise: must not count
    try:
        m = f(a, b, 25)
    except Exception as e:  # noqa: BLE001
        return _hint(f"frame_diff raised {e.__class__.__name__}: {e}", k)
    m = np.asarray(m)
    if m.shape != a.shape:
        return _hint("Return a mask with the same height × width as the frame.", k)
    on = (m > 0).sum()
    if on == 0:
        return _hint("Nothing detected: use cv2.absdiff (or np.abs on int16) — uint8 subtraction wraps around.", k)
    if m[0, 0] > 0:
        return _hint("A difference of 10 is below the threshold 25 and must be 0 in the mask.", k)
    if on != 400:
        return _hint(f"Expected 400 changed pixels (20 × 20 square), got {on}. Threshold with  diff > T.", k)
    return _ok("frame_diff is right: 400 changed pixels, noise ignored.", k)


def check_running_bg(f):
    k = "running_bg"
    bg = np.full((4, 4), 100.0)
    fr = np.full((4, 4), 200, np.uint8)
    try:
        nb = f(bg.copy(), fr, 0.1)
    except Exception as e:  # noqa: BLE001
        return _hint(f"update_background raised {e.__class__.__name__}: {e}", k)
    if not np.allclose(nb, 110.0):
        return _hint("B ← (1 − α)·B + α·I. With B = 100, I = 200, α = 0.1 the new B is 110.", k)
    return _ok("update_background is right: the background moves 10 % towards each new frame.", k)


def check_centroid(f):
    k = "centroid"
    import cv2
    img = np.zeros((120, 160, 3), np.uint8)
    img[:] = (40, 120, 40)
    cv2.circle(img, (100, 50), 12, (30, 30, 220), -1)   # red ball (BGR)
    try:
        c = f(img)
    except Exception as e:  # noqa: BLE001
        return _hint(f"red_centroid raised {e.__class__.__name__}: {e}", k)
    if c is None:
        return _hint("No red found: red hue wraps around (0-10 AND 170-180 in OpenCV HSV). Combine two masks.", k)
    if abs(c[0] - 100) > 2 or abs(c[1] - 50) > 2:
        return _hint(f"Centroid {c} should be near (100, 50): use the moments m10/m00, m01/m00 of the mask.", k)
    return _ok("red_centroid is right: the ball is found at (100, 50) with no neural network.", k)


# ============================================================ 9E · shoot-out analysis
def check_pareto(f):
    k = "pareto"
    import pandas as pd
    df = pd.DataFrame({"device": list("ABCDE"), "fps": [10, 30, 25, 60, 5], "price": [20, 50, 80, 150, 30]})
    try:
        r = f(df)
    except Exception as e:  # noqa: BLE001
        return _hint(f"pareto_front raised {e.__class__.__name__}: {e}", k)
    got = set(r["device"] if hasattr(r, "columns") else r)
    if got != {"A", "B", "D"}:
        return _hint("A device is dominated if another is at least as fast AND at least as cheap, and strictly better in one. Expected A, B, D.", k)
    return _ok("pareto_front is right: C (slower and dearer than B) and E (slower and dearer than A) are dominated.", k)


def check_weighted(f):
    k = "weighted"
    import pandas as pd
    df = pd.DataFrame({"fps": [10, 100], "price": [20, 200], "watts": [1, 10]})
    try:
        s1 = np.asarray(f(df, {"fps": 1.0, "price": 0.0, "watts": 0.0}))
        s2 = np.asarray(f(df, {"fps": 0.0, "price": 1.0, "watts": 0.0}))
    except Exception as e:  # noqa: BLE001
        return _hint(f"weighted_score raised {e.__class__.__name__}: {e}", k)
    if not (np.allclose(s1, [0, 1]) and np.allclose(s2, [1, 0])):
        return _hint("Normalise each column to 0..1 (min → 0, max → 1); for price and watts use 1 − x so cheaper / lower is better; divide by the weight sum.", k)
    return _ok("weighted_score is right: normalised, cost criteria flipped, weights applied.", k)
