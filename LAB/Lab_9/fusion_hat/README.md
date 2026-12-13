# Station B · Raspberry Pi 5 + SunFounder Fusion HAT+ (vision → control)

**Kit:** the Station A Pi 5 (with Hailo, or CPU only) + **Fusion HAT+** (battery inserted and **charged**), pan-tilt kit with
the camera (pan servo → channel **2**, tilt servo → channel **3**), optional LED + 220 Ω on GPIO17, the HAT's speaker.

**Software:** install the `fusion_hat` library as in SunFounder's *Fusion HAT+ → Quick Start*, then run SunFounder's
`fusion_hat_audio.sh` once for the speaker, and `sudo apt install -y espeak-ng`. Test:
`python -c "from fusion_hat.servo import Servo; Servo(2).angle(0)"`.

| Step | Run | Done when | Log |
|---|---|---|---|
| 1 | `python 01_hat_check.py` | servos sweep, battery 7-8.4 V, speaker talks | battery V, any jitter |
| 2 | `python 02_hailo_pan_tilt.py` | the camera follows you smoothly | Kp / Ki / Kd you tried, which one worked, plot `track_log.csv` |
| 3 | `python 03_vision_alarm.py` | entering the zone triggers voice + LED + snapshot once | false alarms in 2 min, how you fixed them |
| 4 | `python 04_cpu_vs_npu_tracking.py --seconds 30` | table for CPU and NPU | FPS, mean error, sign flips/s; why the CPU run oscillates |

All scripts run on a laptop with `--backend ultralytics --source 0 --dry-run` (no HAT, no Hailo).
**Safety:** servos stall at > 1 A: never power them from the Pi's 5 V pin; keep fingers out of the pan-tilt.
If the camera turns *away* from you, flip `--pan-dir` / `--tilt-dir`.

**Think:** at 8 FPS (CPU) the loop delay is ~125 ms, at 30 FPS ~33 ms. Use the PID demo in the lecture to explain why the
same gains are stable in one case and oscillate in the other, and what you would change.
