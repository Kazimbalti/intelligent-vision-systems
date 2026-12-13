"""Lab 9 · Station E · Luxonis OAK-D: detection AND stereo depth on the camera (Myriad X VPU). Host: laptop, Pi or Jetson.

    pip install depthai          # DepthAI v3 (2025+); v2 code from old tutorials does NOT run on v3
    python oak_detect.py

Prints each detection with its distance (x, y, z in metres) using spatial detection. Written for DepthAI v3's
pipeline API; v3 is young and names still move: if a call fails, compare with the "spatial detection" example in
the depthai-core repository (examples/python) for your installed version (`python -c "import depthai; print(depthai.__version__)"`).
"""
import depthai as dai

with dai.Pipeline() as p:
    cam = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
    left = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_B)
    right = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_C)
    stereo = p.create(dai.node.StereoDepth).build(left.requestOutput((640, 400)), right.requestOutput((640, 400)))
    nn = p.create(dai.node.SpatialDetectionNetwork).build(cam, stereo, dai.NNModelDescription("yolov6-nano"))
    q = nn.out.createOutputQueue()
    labels = nn.getClasses()
    p.start()
    while p.isRunning():
        for d in q.get().detections:
            c = d.spatialCoordinates                       # millimetres
            print(f"{labels[d.label]:12s} {d.confidence:.2f}  x {c.x / 1000:+.2f}  y {c.y / 1000:+.2f}  z {c.z / 1000:.2f} m")
