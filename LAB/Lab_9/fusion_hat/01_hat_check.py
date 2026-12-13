"""Lab 9 · Station B · step 1: check the Fusion HAT+ before any vision code.

    python 01_hat_check.py              # servos on channels 2 (pan) and 3 (tilt), battery, button, speaker
    python 01_hat_check.py --dry-run    # no HAT: prints what it would do

Safety: battery INSERTED and CHARGED (the HAT does not work without it); servos never on the Pi's 5 V pin;
fingers out of the pan-tilt while it sweeps.
"""
import argparse
import time

from hat import Hat

p = argparse.ArgumentParser()
p.add_argument("--pan", type=int, default=2)
p.add_argument("--tilt", type=int, default=3)
p.add_argument("--dry-run", action="store_true")
a = p.parse_args()
hat = Hat(a.dry_run)

v = hat.battery_v()
print(f"battery: {v:.2f} V" if v else "battery: (not read)", "  <- charge it if below ~7.2 V" if v and v < 7.2 else "")
pan, tilt = hat.servo(a.pan), hat.servo(a.tilt)
print("servo sweep: pan -45..45, tilt -20..20, then centre")
for ang in (-45, 0, 45, 0):
    pan.angle(ang); time.sleep(0.6)
for ang in (-20, 0, 20, 0):
    tilt.angle(ang); time.sleep(0.6)
print("centre both servos now: fix the horns so the camera looks straight ahead at angle 0")
hat.led(True); hat.beep(); hat.say("Fusion hat ready"); time.sleep(1); hat.led(False)
print("press the USR button within 5 s ...")
t0 = time.time()
while time.time() - t0 < 5:
    if hat.button():
        print("button OK"); break
    time.sleep(0.05)
else:
    print("no button press seen (fine in --dry-run)")
print("Done when: both servos sweep smoothly, the battery reads 7-8.4 V and you heard the speaker.")
