\
#!/usr/bin/env python3
from pathlib import Path
import cv2

cascade = (
    Path(__file__).resolve().parent
    / "assets"
    / "haarcascade_frontalface_default.xml"
)

print("cv2 version :", cv2.__version__)
print("cv2.data    :", "present" if hasattr(cv2, "data") else "NOT present")
print("cascade     :", cascade)

if not cascade.is_file():
    raise SystemExit("ERROR: bundled cascade file missing")

detector = cv2.CascadeClassifier(str(cascade))
if detector.empty():
    raise SystemExit("ERROR: OpenCV failed to load bundled cascade")

print("Face cascade: OK")
