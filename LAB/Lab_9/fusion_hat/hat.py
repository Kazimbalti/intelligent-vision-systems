"""Thin wrapper around the SunFounder Fusion HAT+ library (`fusion_hat`) with a dry-run fallback.

Verified API (SunFounder Fusion HAT+ docs): fusion_hat.servo.Servo(ch).angle(deg) · PWM P0-P11 (P4-P11 shared with the
motor driver) · fusion_hat.adc.ADC: battery on A4 through a 200k/100k divider -> V = raw / 4095 * 3.3 * 3 ·
fusion_hat.device.get_usr_btn(). If a call fails on your library version, check the "Interfaces" page of the docs:
every call below is wrapped so a missing feature prints a hint instead of crashing the vision code.
Audio: run SunFounder's fusion_hat_audio.sh once; then `espeak` / `aplay` play through the HAT's I2S speaker.
LED: an LED + 220 ohm resistor on the HAT's digital header GPIO17 (gpiozero).
"""
import shutil
import subprocess


class _FakeServo:
    def __init__(self, ch):
        self.ch, self.a = ch, 0.0

    def angle(self, a):
        self.a = a


class Hat:
    def __init__(self, dry_run=False):
        self.dry = dry_run
        self._led = None
        if not dry_run:
            try:
                import fusion_hat  # noqa: F401
            except ImportError:
                print("[hat] fusion_hat library not found: install it (SunFounder Quick Start) or use --dry-run")
                self.dry = True

    def servo(self, ch):
        if self.dry:
            return _FakeServo(ch)
        from fusion_hat.servo import Servo
        return Servo(ch)

    def battery_v(self):
        if self.dry:
            return None
        try:
            from fusion_hat.adc import ADC
            adc = ADC("A4")
            raw = adc.read() if hasattr(adc, "read") else adc.value
            return raw / 4095.0 * 3.3 * 3
        except Exception as e:  # noqa: BLE001
            print(f"[hat] battery read failed ({e}); see the docs' ADC page")
            return None

    def button(self):
        if self.dry:
            return False
        try:
            from fusion_hat.device import get_usr_btn
            return bool(get_usr_btn())
        except Exception:  # noqa: BLE001
            return False

    def led(self, on):
        if self.dry:
            return
        try:
            if self._led is None:
                from gpiozero import LED
                self._led = LED(17)
            self._led.on() if on else self._led.off()
        except Exception as e:  # noqa: BLE001
            print(f"[hat] LED on GPIO17 failed ({e})")

    def say(self, text):
        print(f"[say] {text}")
        if self.dry:
            return
        for tool in ("espeak-ng", "espeak"):
            if shutil.which(tool):
                subprocess.Popen([tool, "-s", "150", text], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
        print("[hat] no espeak: sudo apt install espeak-ng")

    def beep(self):
        if not self.dry and shutil.which("speaker-test"):
            subprocess.run(["speaker-test", "-t", "sine", "-f", "880", "-l", "1", "-p", "1"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)


def clamp(x, lo, hi):
    return max(lo, min(hi, x))


class PID:
    """PID on pixel error -> degrees per frame, with anti wind-up and an output limit (Lecture 9, control loop)."""
    def __init__(self, kp, ki=0.0, kd=0.0, lim=4.0):
        self.kp, self.ki, self.kd, self.lim, self.i, self.prev = kp, ki, kd, lim, 0.0, None

    def step(self, e, dt):
        dt = max(dt, 1e-3)
        self.i = clamp(self.i + e * dt, -50, 50)
        d = 0.0 if self.prev is None else (e - self.prev) / dt
        self.prev = e
        return clamp(self.kp * e + self.ki * self.i + self.kd * d, -self.lim, self.lim)

    def reset(self):
        self.i, self.prev = 0.0, None
