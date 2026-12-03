#!/usr/bin/env python3
"""
Payra hexacopter — Vision Node (shared by Design Approaches A and B)

Input:
  Gazebo RGB camera topic /payra/camera/image

Detectors:
  1. Human detector: OpenCV HOG + default people SVM.
     This matches the detector architecture used by:
     https://github.com/Th12mugdho/Human_Detection
  2. Face detector: OpenCV Haar frontal-face detector.
     Detection only; this does NOT identify who a person is.
  3. Landing marker: OpenCV ArUco DICT_7X7_50, ID 33.

Outputs:
  Live annotated window.
  /payra/vision/status         gz.msgs.StringMsg (JSON)
  /payra/vision/marker_offset  gz.msgs.Vector3d
      x = normalized horizontal image error [-1, +1]
      y = normalized vertical image error   [-1, +1]
      z = marker range in metres

The marker-offset topic is intentionally separated from flight control.
It can later feed a PX4 precision-landing controller after detection is
validated.
"""

import argparse
import json
import os
import math
import sys
import threading
import time
from pathlib import Path

APPROACH = os.environ.get("PAYRA_APPROACH", "B").upper()

import cv2
import numpy as np

try:
    from gz.transport13 import Node
    from gz.msgs10.image_pb2 import Image
    from gz.msgs10.stringmsg_pb2 import StringMsg
    from gz.msgs10.vector3d_pb2 import Vector3d
except Exception as exc:
    print("ERROR: Gazebo Python Transport bindings are missing.", file=sys.stderr)
    print("Install: sudo apt install python3-gz-transport13", file=sys.stderr)
    print(f"Import error: {exc}", file=sys.stderr)
    raise SystemExit(2)

CAMERA_TOPIC = "/payra/camera/image"
STATUS_TOPIC = "/payra/vision/status"
MARKER_OFFSET_TOPIC = "/payra/vision/marker_offset"

HFOV_RAD = 1.919862177
TARGET_DICT = cv2.aruco.DICT_7X7_50
TARGET_ID = 33
DEFAULT_MARKER_SIZE_M = 1.0

latest_frame = None
frame_lock = threading.Lock()
last_rx = 0.0


def image_to_bgr(msg: Image):
    """Convert the configured R8G8B8 Gazebo image to OpenCV BGR."""
    width = int(msg.width)
    height = int(msg.height)
    if width <= 0 or height <= 0:
        return None

    raw = np.frombuffer(msg.data, dtype=np.uint8)

    expected = width * height * 3
    if raw.size < expected:
        return None

    # Camera is explicitly configured R8G8B8.
    rgb = raw[:expected].reshape((height, width, 3))
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def image_cb(msg: Image):
    global latest_frame, last_rx
    frame = image_to_bgr(msg)
    if frame is None:
        return

    with frame_lock:
        latest_frame = frame
        last_rx = time.monotonic()


def build_human_detector():
    hog = cv2.HOGDescriptor()
    hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())
    return hog


def detect_humans(hog, frame):
    # HOG is relatively expensive. Detect on 640px-wide copy, then scale boxes.
    h, w = frame.shape[:2]
    target_w = min(640, w)
    scale = target_w / float(w)
    small = cv2.resize(frame, (target_w, max(1, int(h * scale))))

    boxes, weights = hog.detectMultiScale(
        small,
        winStride=(8, 8),
        padding=(8, 8),
        scale=1.05,
    )

    inv = 1.0 / scale
    full_boxes = []
    for (x, y, bw, bh) in boxes:
        full_boxes.append((
            int(x * inv),
            int(y * inv),
            int(bw * inv),
            int(bh * inv),
        ))
    return full_boxes, weights


def build_face_detector():
    """
    Load the frontal-face Haar cascade without assuming cv2.data exists.

    Ubuntu / Debian python3-opencv builds may omit the cv2.data helper even
    though CascadeClassifier itself is available.  This project therefore
    ships its own copy of the cascade and also checks common system locations.
    """
    candidates = []

    # 1) Bundled with this repository (preferred).
    candidates.append(
        Path(__file__).resolve().parent
        / "assets"
        / "haarcascade_frontalface_default.xml"
    )

    # 2) pip / opencv-contrib builds normally expose cv2.data.
    cv2_data = getattr(cv2, "data", None)
    if cv2_data is not None:
        haar_dir = getattr(cv2_data, "haarcascades", None)
        if haar_dir:
            candidates.append(
                Path(haar_dir) / "haarcascade_frontalface_default.xml"
            )

    # 3) Common Ubuntu / Debian opencv-data locations.
    candidates.extend([
        Path("/usr/share/opencv4/haarcascades/haarcascade_frontalface_default.xml"),
        Path("/usr/share/opencv/haarcascades/haarcascade_frontalface_default.xml"),
    ])

    checked = []
    for cascade in candidates:
        checked.append(str(cascade))
        if not cascade.is_file():
            continue

        detector = cv2.CascadeClassifier(str(cascade))
        if not detector.empty():
            print(f"Face cascade : {cascade}")
            return detector

    raise RuntimeError(
        "Could not load haarcascade_frontalface_default.xml. Checked:\n  "
        + "\n  ".join(checked)
    )


def detect_faces(detector, frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)
    faces = detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(28, 28),
    )
    return list(faces)


class CompatibleArucoDetector:
    """
    OpenCV ArUco compatibility layer.

    Ubuntu 24.04 commonly ships OpenCV 4.6, which has the legacy
    cv2.aruco.detectMarkers(...) API but does not provide
    cv2.aruco.ArucoDetector (introduced in newer OpenCV versions).

    This wrapper supports both APIs without requiring a pip OpenCV upgrade.
    """

    def __init__(self, dictionary):
        self.dictionary = dictionary
        self.modern = None

        if hasattr(cv2.aruco, "DetectorParameters_create"):
            self.params = cv2.aruco.DetectorParameters_create()
        elif hasattr(cv2.aruco, "DetectorParameters"):
            self.params = cv2.aruco.DetectorParameters()
        else:
            raise RuntimeError(
                "OpenCV ArUco DetectorParameters API is unavailable."
            )

        if hasattr(cv2.aruco, "ArucoDetector"):
            self.modern = cv2.aruco.ArucoDetector(
                self.dictionary,
                self.params,
            )

    def detectMarkers(self, gray):
        if self.modern is not None:
            return self.modern.detectMarkers(gray)

        # OpenCV 4.6 / legacy API.
        return cv2.aruco.detectMarkers(
            gray,
            self.dictionary,
            parameters=self.params,
        )


def build_aruco_detector():
    dictionary = cv2.aruco.getPredefinedDictionary(TARGET_DICT)
    detector = CompatibleArucoDetector(dictionary)

    if detector.modern is not None:
        print("ArUco API    : modern ArucoDetector")
    else:
        print("ArUco API    : legacy detectMarkers compatibility mode")

    return detector


def camera_matrix_for(width, height):
    # From the exact simulated horizontal FoV; zero lens distortion in SDF.
    fx = width / (2.0 * math.tan(HFOV_RAD / 2.0))
    fy = fx
    cx = width / 2.0
    cy = height / 2.0
    K = np.array([
        [fx, 0.0, cx],
        [0.0, fy, cy],
        [0.0, 0.0, 1.0],
    ], dtype=np.float64)
    D = np.zeros((5, 1), dtype=np.float64)
    return K, D


def detect_target_aruco(detector, frame, marker_size_m):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    corners, ids, _ = detector.detectMarkers(gray)

    result = None
    if ids is None:
        return corners, ids, result

    half = marker_size_m / 2.0
    obj_points = np.array([
        [-half,  half, 0.0],
        [ half,  half, 0.0],
        [ half, -half, 0.0],
        [-half, -half, 0.0],
    ], dtype=np.float64)

    h, w = frame.shape[:2]
    K, D = camera_matrix_for(w, h)

    for i, marker_id in enumerate(ids.flatten()):
        if int(marker_id) != TARGET_ID:
            continue

        pts = corners[i][0].astype(np.float64)
        ok, rvec, tvec = cv2.solvePnP(
            obj_points,
            pts,
            K,
            D,
            flags=cv2.SOLVEPNP_IPPE_SQUARE,
        )
        if not ok:
            continue

        center = pts.mean(axis=0)
        nx = (float(center[0]) - w / 2.0) / (w / 2.0)
        ny = (float(center[1]) - h / 2.0) / (h / 2.0)
        distance = float(np.linalg.norm(tvec))

        result = {
            "id": int(marker_id),
            "center_px": [float(center[0]), float(center[1])],
            "offset_x": nx,
            "offset_y": ny,
            "distance_m": distance,
            "rvec": rvec,
            "tvec": tvec,
            "K": K,
            "D": D,
        }
        break

    return corners, ids, result


def draw_overlay(frame, human_boxes, faces, corners, ids, marker):
    out = frame.copy()

    # Humans.
    for (x, y, w, h) in human_boxes:
        cv2.rectangle(out, (x, y), (x+w, y+h), (0, 220, 0), 2)
        cv2.putText(out, "HUMAN", (x, max(18, y-7)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 220, 0), 2)

    # Faces. Detection only, no identity.
    for (x, y, w, h) in faces:
        cv2.rectangle(out, (x, y), (x+w, y+h), (255, 160, 0), 2)
        cv2.putText(out, "FACE", (x, max(18, y-7)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 160, 0), 2)

    # All valid 7x7_50 markers.
    if ids is not None:
        cv2.aruco.drawDetectedMarkers(out, corners, ids)

    h, w = out.shape[:2]
    cv2.drawMarker(out, (w//2, h//2), (255,255,0),
                   markerType=cv2.MARKER_CROSS, markerSize=28, thickness=2)

    if marker:
        cx, cy = map(int, marker["center_px"])
        cv2.line(out, (w//2, h//2), (cx, cy), (0,255,255), 2)

        cv2.putText(
            out,
            f"LAND ID {marker['id']}  range={marker['distance_m']:.2f} m  "
            f"offset=({marker['offset_x']:+.3f},{marker['offset_y']:+.3f})",
            (18, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2,
        )
        cv2.drawFrameAxes(
            out, marker["K"], marker["D"],
            marker["rvec"], marker["tvec"], 0.30, 2
        )

    cv2.putText(
        out,
        f"Humans: {len(human_boxes)} | Faces: {len(faces)} | "
        f"Landing target: {'ACQUIRED' if marker else 'SEARCHING'}",
        (18, 34),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.72,
        (255, 255, 255),
        2,
    )

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--camera-topic", default=CAMERA_TOPIC)
    ap.add_argument("--marker-size", type=float, default=DEFAULT_MARKER_SIZE_M)
    ap.add_argument("--process-rate", type=float, default=8.0)
    ap.add_argument("--no-window", action="store_true")
    ap.add_argument("--save-dir", default="vision_captures")
    args = ap.parse_args()

    if not hasattr(cv2, "aruco"):
        raise SystemExit(
            "ERROR: cv2.aruco is unavailable. "
            "Run ./setup_vision_dependencies.sh"
        )

    save_dir = Path(args.save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)

    node = Node()

    status_pub = node.advertise(STATUS_TOPIC, StringMsg)
    marker_pub = node.advertise(MARKER_OFFSET_TOPIC, Vector3d)

    if not node.subscribe(Image, args.camera_topic, image_cb):
        raise SystemExit(f"ERROR: failed to subscribe to {args.camera_topic}")

    hog = build_human_detector()
    face_detector = build_face_detector()
    aruco_detector = build_aruco_detector()

    print("============================================================")
    print(f"PAYRA — DESIGN APPROACH {APPROACH} VISION ACTIVE")
    print("============================================================")
    print(f"Camera topic : {args.camera_topic}")
    print("Human       : OpenCV HOG + default people SVM")
    print("Face        : Haar frontal-face detection (NO identity)")
    print("ArUco       : DICT_7X7_50, target ID 33")
    print(f"Marker size : {args.marker_size:.3f} m")
    print(f"Process rate: {args.process_rate:.1f} Hz")
    print("")
    print("Vision outputs:")
    print(f"  {STATUS_TOPIC}")
    print(f"  {MARKER_OFFSET_TOPIC}")
    print("")
    print("Keys: s = save annotated frame, q / ESC = quit")
    print("============================================================")

    period = 1.0 / max(1.0, args.process_rate)
    last_processed = 0.0

    try:
        while True:
            now = time.monotonic()
            if now - last_processed < period:
                time.sleep(0.002)
                continue

            with frame_lock:
                frame = None if latest_frame is None else latest_frame.copy()
                age = now - last_rx if latest_frame is not None else 999.0

            if frame is None:
                if int(now) % 3 == 0:
                    print(f"Waiting for camera frames on {args.camera_topic} ...")
                time.sleep(0.1)
                continue

            if age > 1.0:
                print(f"WARNING: camera frame is stale ({age:.2f}s)")

            last_processed = now

            humans, _ = detect_humans(hog, frame)
            faces = detect_faces(face_detector, frame)
            corners, ids, marker = detect_target_aruco(
                aruco_detector, frame, args.marker_size
            )

            annotated = draw_overlay(
                frame, humans, faces, corners, ids, marker
            )

            status = {
                "human_detected": bool(humans),
                "human_count": len(humans),
                "face_detected": bool(faces),
                "face_count": len(faces),
                "aruco_target_id": TARGET_ID,
                "aruco_detected": marker is not None,
                "aruco_distance_m": marker["distance_m"] if marker else None,
                "aruco_offset_x": marker["offset_x"] if marker else None,
                "aruco_offset_y": marker["offset_y"] if marker else None,
                "frame_age_s": age,
            }

            msg = StringMsg()
            msg.data = json.dumps(status, separators=(",", ":"))
            status_pub.publish(msg)

            if marker is not None:
                offset = Vector3d()
                offset.x = float(marker["offset_x"])
                offset.y = float(marker["offset_y"])
                offset.z = float(marker["distance_m"])
                marker_pub.publish(offset)

            if not args.no_window:
                cv2.imshow("Payra - Human / Face / ArUco Vision", annotated)
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
                if key == ord("s"):
                    stamp = time.strftime("%Y%m%d_%H%M%S")
                    path = save_dir / f"vision_{stamp}.jpg"
                    cv2.imwrite(str(path), annotated)
                    print(f"Saved: {path}")

    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
