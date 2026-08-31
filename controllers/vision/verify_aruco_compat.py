#!/usr/bin/env python3
from pathlib import Path
import os
import cv2

print("cv2 version      :", cv2.__version__)
print("cv2.aruco        :", "present" if hasattr(cv2, "aruco") else "MISSING")
print("ArucoDetector    :", "present" if hasattr(cv2.aruco, "ArucoDetector") else "NOT present")
print("legacy detectMarkers:", "present" if hasattr(cv2.aruco, "detectMarkers") else "MISSING")

d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_7X7_50)

if hasattr(cv2.aruco, "DetectorParameters_create"):
    params = cv2.aruco.DetectorParameters_create()
else:
    params = cv2.aruco.DetectorParameters()

px4_root = Path(os.environ.get("PX4_ROOT", str(Path.home() / "src/PX4-Autopilot"))).expanduser()
img_path = (
    px4_root
    / "Tools/simulation/gz/models"
    / "fusion_hexa_landing_pad/materials/textures"
    / "aruco_landing_pad_id33.png"
)

img = cv2.imread(str(img_path))
if img is None:
    raise SystemExit(f"ERROR: landing marker texture not found: {img_path}")

gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

if hasattr(cv2.aruco, "ArucoDetector"):
    det = cv2.aruco.ArucoDetector(d, params)
    corners, ids, rejected = det.detectMarkers(gray)
    api = "modern"
else:
    corners, ids, rejected = cv2.aruco.detectMarkers(
        gray, d, parameters=params
    )
    api = "legacy"

ids_list = None if ids is None else ids.flatten().tolist()

print("API selected     :", api)
print("Detected IDs     :", ids_list)

if ids_list is None or 33 not in ids_list:
    raise SystemExit("ERROR: target ArUco ID 33 was not detected")

print("ArUco ID 33      : OK")
