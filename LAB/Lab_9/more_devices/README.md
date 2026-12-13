# Station E · More accelerators (one starter each)

Use whatever the lab has; every script prints FPS so the device can join the shoot-out. These vendors' APIs change
quickly: each script names the official example it follows. **If a call fails, compare with that example first.**

| Device | Script | Where it runs | Setup in one line |
|---|---|---|---|
| Raspberry Pi AI Camera (IMX500) | `imx500_detect.py` | Pi (any model) | `sudo apt install imx500-all && sudo reboot` |
| Google Coral USB (Edge TPU) | `coral_detect.py` | Pi 5 / laptop | export `format=edgetpu` on x86 or Colab, install `libedgetpu` on the host |
| Luxonis OAK-D | `oak_detect.py` | laptop / Pi / Jetson host | `pip install depthai` (v3) |
| RK3588 board | `rknn_detect.py` | Orange Pi 5, ROCK 5B, ... | export `format=rknn name=rk3588` on x86; `pip install rknn-toolkit-lite2` on the board |
| Sipeed MaixCAM | `maixcam_detect.py` | on the camera (MaixPy) | open in MaixVision, Run |
| OpenMV Cam / Nicla Vision | `openmv_blobs.py` | on the camera (MicroPython) | open in OpenMV IDE, Run |

**Done when** the device detects (or tracks) live and you have logged: FPS, how hot the host gets, the host's CPU load
(`top`: is the accelerator really doing the work?), and the setup time from box to first detection (the "easy start" axis).

**Think:** fill one row of the Lecture 9 comparison table for your device with *measured* values, and mark every number
you could not measure as "vendor".
