"""Generate an artificial 1 second clip from the installed Ultralytics example."""

from importlib.util import find_spec
from pathlib import Path

import cv2

source = Path(find_spec("ultralytics").origin).parent / "assets/bus.jpg"
target = Path("datasets/raw/smoke.mp4")
if target.exists():
    raise FileExistsError(target)
frame = cv2.resize(cv2.imread(str(source)), (480, 640))
writer = cv2.VideoWriter(str(target), cv2.VideoWriter_fourcc(*"mp4v"), 15, (480, 640))
if not writer.isOpened():
    raise RuntimeError("Could not open MPEG-4 encoder")
try:
    for _ in range(15):
        writer.write(frame)
finally:
    writer.release()
