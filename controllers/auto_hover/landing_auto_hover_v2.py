#!/usr/bin/env python3
import asyncio
import json
import math
import os
import signal
import threading
import time
from pathlib import Path

APPROACH = os.environ.get("PAYRA_APPROACH", "B").upper()

import cv2
import numpy as np

from gz.transport13 import Node
from gz.msgs10.image_pb2 import Image

from mavsdk import System
from mavsdk.offboard import VelocityBodyYawspeed, OffboardError

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "auto_hover_v2_config.json").read_text())

lock = threading.Lock()
latest_frame = None
latest_frame_time = -1e9
stop_flag = False

def image_cb(msg: Image):
    global latest_frame, latest_frame_time
    w, h = int(msg.width), int(msg.height)
    if w <= 0 or h <= 0:
        return
    raw = np.frombuffer(msg.data, dtype=np.uint8)
    pix = w * h
    channels = len(raw) // pix if pix else 0
    try:
        if channels == 3:
            rgb = raw[:pix*3].reshape((h, w, 3))
            frame = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        elif channels == 4:
            rgba = raw[:pix*4].reshape((h, w, 4))
            frame = cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGR)
        elif channels == 1:
            gray = raw[:pix].reshape((h, w))
            frame = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        else:
            return
    except Exception:
        return
    with lock:
        latest_frame = frame.copy()
        latest_frame_time = time.monotonic()

class ArucoCompat:
    def __init__(self):
        d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_7X7_50)
        if hasattr(cv2.aruco, "DetectorParameters_create"):
            p = cv2.aruco.DetectorParameters_create()
        else:
            p = cv2.aruco.DetectorParameters()
        self.d = d
        self.p = p
        self.modern = cv2.aruco.ArucoDetector(d, p) if hasattr(cv2.aruco, "ArucoDetector") else None

    def detect(self, gray):
        if self.modern is not None:
            return self.modern.detectMarkers(gray)
        return cv2.aruco.detectMarkers(gray, self.d, parameters=self.p)

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

def rate_limit(target, current, delta):
    return clamp(target, current-delta, current+delta)

def deadband(v, db):
    if abs(v) <= db:
        return 0.0
    return math.copysign((abs(v)-db)/(1.0-db), v)

def detect_target(frame, aruco):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    corners, ids, rejected = aruco.detect(gray)
    if ids is None:
        return None
    ids_flat = ids.flatten().tolist()
    target_id = int(CFG["target_marker_id"])
    if target_id not in ids_flat:
        return None

    idx = ids_flat.index(target_id)
    pts = corners[idx].reshape(4, 2)
    cx = float(np.mean(pts[:,0]))
    cy = float(np.mean(pts[:,1]))
    h, w = frame.shape[:2]

    ox = (cx - 0.5*w) / (0.5*w)
    oy = (cy - 0.5*h) / (0.5*h)

    side_px = np.mean([
        np.linalg.norm(pts[1]-pts[0]),
        np.linalg.norm(pts[2]-pts[1]),
        np.linalg.norm(pts[3]-pts[2]),
        np.linalg.norm(pts[0]-pts[3]),
    ])
    focal_px = (0.5*w) / math.tan(0.5*float(CFG["horizontal_fov_rad"]))
    distance = float(CFG["marker_size_m"]) * focal_px / max(1.0, side_px)

    return {"ox": ox, "oy": oy, "distance": distance,
            "cx": cx, "cy": cy, "pts": pts}

async def wait_connection(drone):
    async for s in drone.core.connection_state():
        if s.is_connected:
            return

async def get_armed(drone):
    async for v in drone.telemetry.armed():
        return bool(v)

async def get_in_air(drone):
    async for v in drone.telemetry.in_air():
        return bool(v)

async def main():
    global stop_flag

    node = Node()
    if not node.subscribe(Image, CFG["camera_topic"], image_cb):
        raise SystemExit("ERROR: could not subscribe to dedicated landing camera")

    aruco = ArucoCompat()

    drone = System()
    print("Connecting MAVSDK:", CFG["connection"])
    await drone.connect(system_address=CFG["connection"])
    await wait_connection(drone)

    print("")
    print("==============================================================")
    print(f"DESIGN APPROACH {APPROACH} — DEDICATED ARUCO AUTO-HOVER V2 ACTIVE")
    print("==============================================================")
    print("Camera       :", CFG["camera_topic"])
    print("Target       : DICT_7X7_50 / ID", CFG["target_marker_id"])
    print("Behavior     : detect -> center XY -> hover")
    print("Altitude     : SAME altitude; vertical command is always 0 m/s")
    print("Auto descent : DISABLED")
    print("Abort        : Ctrl+C -> exit Offboard / request HOLD")
    print("==============================================================")

    detected_since = None
    centered_since = None
    engaged = False
    offboard = False
    fx = fy = 0.0
    cmd_fwd = cmd_right = 0.0

    rate = float(CFG["control_rate_hz"])
    dt = 1.0 / rate
    last_log = 0.0

    while not stop_flag:
        now = time.monotonic()
        with lock:
            frame = None if latest_frame is None else latest_frame.copy()
            age = now - latest_frame_time

        target = detect_target(frame, aruco) if frame is not None and age < 0.35 else None

        if target is not None:
            if detected_since is None:
                detected_since = now
        else:
            detected_since = None

        if frame is not None and bool(CFG.get("display", True)):
            vis = frame.copy()
            h, w = vis.shape[:2]
            cv2.drawMarker(vis, (w//2, h//2), (255,255,0),
                           markerType=cv2.MARKER_CROSS, markerSize=30, thickness=2)
            if target is not None:
                pts = target["pts"].astype(int)
                cv2.polylines(vis, [pts], True, (0,255,0), 3)
                cv2.circle(vis, (int(target["cx"]), int(target["cy"])), 7, (0,0,255), -1)
                cv2.putText(vis,
                            f"ID 33 ACQUIRED off=({target['ox']:+.3f},{target['oy']:+.3f}) d~{target['distance']:.2f}m",
                            (20,40), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0,255,0), 2)
            else:
                cv2.putText(vis, "ID 33 SEARCHING", (20,40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0,0,255), 2)
            cv2.imshow("Payra - Dedicated ArUco Auto-Hover V2", vis)
            if (cv2.waitKey(1) & 0xFF) in (27, ord('q')):
                stop_flag = True

        if not engaged:
            if target is not None and detected_since is not None and \
               now - detected_since >= float(CFG["detection_confirm_s"]):

                armed = await get_armed(drone)
                in_air = await get_in_air(drone)
                if not (armed and in_air):
                    if now-last_log > 1.0:
                        print("[V2] ID 33 detected, waiting for ARMED + IN AIR.")
                        last_log = now
                    await asyncio.sleep(dt)
                    continue

                await drone.offboard.set_velocity_body(
                    VelocityBodyYawspeed(0.0,0.0,0.0,0.0)
                )
                try:
                    await drone.offboard.start()
                except OffboardError as e:
                    print("[V2] Offboard start failed:", e)
                    detected_since = None
                    await asyncio.sleep(0.5)
                    continue

                engaged = True
                offboard = True
                fx, fy = target["ox"], target["oy"]
                print("")
                print(">>> ID 33 CONFIRMED — AUTO-CENTER ENGAGED <<<")
                print(">>> Altitude hold active: DOWN velocity = 0 m/s <<<")
                print("")
        else:
            max_delta = float(CFG["max_accel_m_s2"]) * dt

            if target is not None:
                a = float(CFG["filter_alpha"])
                fx = a*target["ox"] + (1-a)*fx
                fy = a*target["oy"] + (1-a)*fy

                ex = deadband(fx, float(CFG["deadband_x"]))
                ey = deadband(fy, float(CFG["deadband_y"]))

                target_right = float(CFG["right_sign"]) * float(CFG["kp_x"]) * ex
                target_fwd   = float(CFG["forward_sign"]) * float(CFG["kp_y"]) * ey

                vmax = float(CFG["max_speed_m_s"])
                target_right = clamp(target_right, -vmax, vmax)
                target_fwd = clamp(target_fwd, -vmax, vmax)

                cmd_right = rate_limit(target_right, cmd_right, max_delta)
                cmd_fwd = rate_limit(target_fwd, cmd_fwd, max_delta)

                centered = abs(fx) <= float(CFG["center_tolerance_x"]) and \
                           abs(fy) <= float(CFG["center_tolerance_y"])

                if centered:
                    if centered_since is None:
                        centered_since = now
                else:
                    centered_since = None

                if centered_since is not None and \
                   now-centered_since >= float(CFG["center_confirm_s"]):
                    cmd_fwd = rate_limit(0.0, cmd_fwd, max_delta)
                    cmd_right = rate_limit(0.0, cmd_right, max_delta)

                await drone.offboard.set_velocity_body(
                    VelocityBodyYawspeed(cmd_fwd, cmd_right, 0.0, 0.0)
                )

                if now-last_log > 0.25:
                    state = "CENTERED / HOVER" if centered else "CENTERING"
                    print(f"[V2] {state:16s} offset=({fx:+.3f},{fy:+.3f}) "
                          f"cmd F/R=({cmd_fwd:+.2f},{cmd_right:+.2f}) "
                          f"range~{target['distance']:.2f}m")
                    last_log = now
            else:
                cmd_fwd = rate_limit(0.0, cmd_fwd, max_delta)
                cmd_right = rate_limit(0.0, cmd_right, max_delta)
                await drone.offboard.set_velocity_body(
                    VelocityBodyYawspeed(cmd_fwd, cmd_right, 0.0, 0.0)
                )
                centered_since = None
                if now-last_log > 0.5:
                    print("[V2] MARKER LOST — braking XY, altitude maintained.")
                    last_log = now

        await asyncio.sleep(dt)

    if offboard:
        try:
            await drone.offboard.set_velocity_body(
                VelocityBodyYawspeed(0.0,0.0,0.0,0.0)
            )
            await asyncio.sleep(0.1)
            await drone.offboard.stop()
        except Exception:
            pass

    try:
        await drone.action.hold()
    except Exception:
        pass

    cv2.destroyAllWindows()

def sig(*_):
    global stop_flag
    stop_flag = True

if __name__ == "__main__":
    signal.signal(signal.SIGINT, sig)
    signal.signal(signal.SIGTERM, sig)
    asyncio.run(main())
