#!/usr/bin/env python3
"""
Fusion Hexa - gamepad winch controller with airborne / ground-clearance safety.

Uses the SAME Linux gamepad that QGroundControl can read. This program does
not grab the device exclusively, so QGC can continue using the sticks.

Winch transport:
  /model/fusion_hexa_0/winch/cmd_vel   gz.msgs.Double

Safety:
- RAISE is always allowed.
- LOWER is allowed only if:
    1) the drone world Z is above the configured airborne threshold, and
    2) the estimated bottom of the box has enough ground clearance.
- LOWER / RAISE / PAUSE are latched three-button controls.
- If telemetry / pose becomes unavailable, LOWER fails closed (blocked).
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import re
import select
import signal
import struct
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

MODEL_NAME = "fusion_hexa_0"
WORLD_NAME = "baylands"
CMD_TOPIC = f"/model/{MODEL_NAME}/winch/cmd_vel"
ROPE_LENGTH_TOPIC = f"/model/{MODEL_NAME}/winch/rope_length"
POSE_TOPIC = f"/world/{WORLD_NAME}/pose/info"

PX4_ROOT = Path(os.environ.get("PX4_ROOT", str(Path.home() / "src/PX4-Autopilot"))).expanduser()
MODEL_SDF = Path(os.environ.get(
    "FUSION_HEXA_MODEL_SDF",
    str(PX4_ROOT / "Tools/simulation/gz/models/fusion_hexa/model.sdf"),
)).expanduser()
CONFIG = Path.home() / ".config/fusion_hexa/winch_gamepad.json"

BRIDGE_EXECUTABLE = (
    Path(__file__).resolve().parent
    / "bridge"
    / "build"
    / "fusion_hexa_winch_pub"
)

# Conservative defaults. SDF values override these when available.
DEFAULT_ANCHOR_Z = -0.105
DEFAULT_INITIAL_LENGTH = 0.085
DEFAULT_MIN_LENGTH = 0.070
DEFAULT_MAX_LENGTH = 15.00
DEFAULT_BOX_BELOW_ATTACH = 0.259

# Smooth winch motion.
#
# The Gazebo winch plugin is configured for up to 0.15 m/s. The controller
# normally uses 0.12 m/s and ramps toward it instead of stepping instantly.
LOWER_MAX_SPEED = +0.120
RAISE_MAX_SPEED = -0.120

# Soft-start / soft-stop parameters.
ACCEL_M_S2 = 0.240
DECEL_M_S2 = 0.360
REVERSE_DECEL_M_S2 = 0.480

# As the cable approaches a hard limit, scale the target speed down smoothly.
LOWER_SOFT_ZONE_M = 0.75
RAISE_SOFT_ZONE_M = 0.50

# Stop reeling in at the startup / stowed cable length instead of trying to
# pull past the original box position.
STOW_TOLERANCE_M = 0.008

# Gazebo command heartbeat. The plugin command timeout is kept comfortably
# above this interval.
HEARTBEAT_S = 0.025

# A tiny immediate command on LOWER / RAISE selection removes the feeling of
# button lag, while the rest of the motion still ramps smoothly.
RESPONSIVE_START_SPEED = 0.018

# Main control loop period is about 10 ms.
CONTROL_POLL_S = 0.010

# Safety defaults.
#
# IMPORTANT: Baylands ground at the vehicle is not necessarily world Z = 0,
# and the model origin is already above the tire / skid contact plane.
# Therefore V2 calibrates the aircraft's ON-GROUND model Z at controller
# startup, then uses relative rise above that baseline.
MIN_AIRBORNE_RISE = 0.70   # drone must rise at least 70 cm above startup ground pose
MIN_BOX_CLEARANCE = 0.15   # keep estimated box bottom at least 15 cm above startup ground

# Linux joystick / evdev constants.
JS_EVENT_BUTTON = 0x01
JS_EVENT_INIT = 0x80
EV_KEY = 0x01
EV_FMT = "llHHi"
EV_SIZE = struct.calcsize(EV_FMT)


class SharedState:
    def __init__(self):
        self.lock = threading.Lock()
        self.model_z: Optional[float] = None
        self.rope_length: Optional[float] = None
        self.pose_time = 0.0
        self.rope_time = 0.0

    def set_pose_z(self, z: float):
        with self.lock:
            self.model_z = z
            self.pose_time = time.monotonic()

    def set_rope_length(self, length: float):
        with self.lock:
            self.rope_length = length
            self.rope_time = time.monotonic()

    def snapshot(self):
        with self.lock:
            return (
                self.model_z,
                self.rope_length,
                self.pose_time,
                self.rope_time,
            )


def run_capture(args: list[str], timeout: float = 4.0) -> str:
    try:
        p = subprocess.run(
            args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, timeout=timeout, check=False
        )
        return p.stdout
    except Exception:
        return ""


def topic_exists(topic: str) -> bool:
    return topic in run_capture(["gz", "topic", "-l"])


def winch_has_subscriber() -> tuple[bool, str]:
    out = run_capture(["gz", "topic", "-i", "-t", CMD_TOPIC])
    return ("Subscribers" in out and "No subscribers" not in out), out


class PersistentWinchPublisher:
    """One long-lived Gazebo Transport publisher.

    previous version started a new `gz topic` process for each velocity update. Process
    startup / transport discovery added noticeable button latency and command
    jitter. V5 starts one publisher once, then streams numbers to it over stdin.
    """

    def __init__(self, topic: str):
        if not BRIDGE_EXECUTABLE.exists():
            raise RuntimeError(
                "Low-latency publisher bridge is not built.\n"
                "Run install_design_approach_B_winch.sh first:\n"
                f"  {BRIDGE_EXECUTABLE}"
            )

        self.proc = subprocess.Popen(
            [str(BRIDGE_EXECUTABLE), topic],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
        )

        assert self.proc.stdout is not None

        deadline = time.monotonic() + 3.0
        ready = False

        while time.monotonic() < deadline:
            line = self.proc.stdout.readline()
            if not line:
                if self.proc.poll() is not None:
                    break
                continue

            if line.startswith("READY "):
                ready = True
                break

        if not ready:
            err = ""
            if self.proc.stderr is not None:
                try:
                    err = self.proc.stderr.read()
                except Exception:
                    pass

            self.close()
            raise RuntimeError(
                "Persistent Gazebo winch publisher failed to start.\n"
                + err
            )

        self.last_value = None

    def publish(self, value: float):
        if self.proc.poll() is not None:
            raise RuntimeError(
                "Gazebo winch publisher bridge stopped unexpectedly."
            )

        assert self.proc.stdin is not None
        self.proc.stdin.write(f"{value:.7f}\n")
        self.proc.stdin.flush()
        self.last_value = value

    def close(self):
        proc = getattr(self, "proc", None)
        if proc is None:
            return

        try:
            if proc.poll() is None and proc.stdin is not None:
                proc.stdin.write("0.0\n")
                proc.stdin.write("quit\n")
                proc.stdin.flush()
        except Exception:
            pass

        try:
            proc.wait(timeout=0.5)
        except Exception:
            try:
                proc.terminate()
            except Exception:
                pass


def publish_velocity(value: float):
    """Compatibility fallback used only by manual-test mode."""
    subprocess.run(
        [
            "gz", "topic",
            "-t", CMD_TOPIC,
            "-m", "gz.msgs.Double",
            "-p", f"data: {value:.6f}",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )

def read_sdf_config():
    cfg = {
        "anchor_z": DEFAULT_ANCHOR_Z,
        "initial_length": DEFAULT_INITIAL_LENGTH,
        "min_length": DEFAULT_MIN_LENGTH,
        "max_length": DEFAULT_MAX_LENGTH,
        "box_below_attach": DEFAULT_BOX_BELOW_ATTACH,
    }

    if not MODEL_SDF.exists():
        return cfg

    try:
        root = ET.parse(MODEL_SDF).getroot()
        model = root.find("model")
        if model is None:
            return cfg

        for plugin in model.findall("plugin"):
            if plugin.get("name") == "fusion_hexa::TensionWinch":
                anchor = plugin.findtext("anchor")
                if anchor:
                    parts = [float(x) for x in anchor.split()]
                    if len(parts) >= 3:
                        cfg["anchor_z"] = parts[2]

                for tag, key in [
                    ("initial_length", "initial_length"),
                    ("min_length", "min_length"),
                    ("max_length", "max_length"),
                ]:
                    txt = plugin.findtext(tag)
                    if txt:
                        cfg[key] = float(txt)
                break

        payload = None
        for link in model.findall("link"):
            if link.get("name") == "delivery_payload":
                payload = link
                break

        if payload is not None:
            collision = payload.find("collision")
            if collision is not None:
                pose_txt = collision.findtext("pose", "0 0 0 0 0 0")
                p = [float(x) for x in pose_txt.split()]
                center_z = p[2] if len(p) >= 3 else 0.0

                size_txt = collision.findtext("geometry/box/size")
                if size_txt:
                    size = [float(x) for x in size_txt.split()]
                    if len(size) >= 3:
                        # payload link origin is the top attachment point.
                        cfg["box_below_attach"] = abs(center_z) + size[2] / 2.0
    except Exception as e:
        print(f"[WARN] Could not fully parse model SDF: {e}")

    return cfg


def stream_rope_length(state: SharedState, stop: threading.Event):
    if not topic_exists(ROPE_LENGTH_TOPIC):
        print(f"[WARN] Rope-length topic not found: {ROPE_LENGTH_TOPIC}")
        return

    while not stop.is_set():
        proc = None
        try:
            proc = subprocess.Popen(
                ["gz", "topic", "-e", "-t", ROPE_LENGTH_TOPIC],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                if stop.is_set():
                    break
                m = re.search(r"\bdata:\s*([-+0-9.eE]+)", line)
                if m:
                    state.set_rope_length(float(m.group(1)))
        except Exception:
            pass
        finally:
            if proc is not None:
                try:
                    proc.terminate()
                except Exception:
                    pass
        if not stop.is_set():
            time.sleep(0.5)


def stream_model_z(state: SharedState, stop: threading.Event):
    if not topic_exists(POSE_TOPIC):
        print(f"[WARN] Pose topic not found: {POSE_TOPIC}")
        return

    while not stop.is_set():
        proc = None
        try:
            proc = subprocess.Popen(
                ["gz", "topic", "-e", "-t", POSE_TOPIC],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                bufsize=1,
            )
            assert proc.stdout is not None

            capture = False
            depth = 0
            block: list[str] = []

            for line in proc.stdout:
                if stop.is_set():
                    break

                stripped = line.strip()

                if not capture:
                    if stripped == "pose {":
                        capture = True
                        depth = 1
                        block = [line]
                    continue

                block.append(line)
                depth += line.count("{") - line.count("}")

                if depth <= 0:
                    text = "".join(block)
                    capture = False
                    block = []

                    name_match = re.search(
                        r'(?m)^\s*name:\s*"([^"]+)"', text
                    )
                    if not name_match or name_match.group(1) != MODEL_NAME:
                        continue

                    pos = re.search(
                        r"position\s*\{(.*?)\}", text, re.S
                    )
                    if not pos:
                        continue

                    z_match = re.search(
                        r"(?m)^\s*z:\s*([-+0-9.eE]+)", pos.group(1)
                    )
                    if z_match:
                        state.set_pose_z(float(z_match.group(1)))

        except Exception:
            pass
        finally:
            if proc is not None:
                try:
                    proc.terminate()
                except Exception:
                    pass
        if not stop.is_set():
            time.sleep(0.5)


def evdev_name(fd: int, n: int = 256) -> str:
    # EVIOCGNAME(len): _IOC(_IOC_READ, 'E', 0x06, len)
    req = 0x80000000 | (n << 16) | (ord("E") << 8) | 0x06
    buf = bytearray(n)
    try:
        fcntl.ioctl(fd, req, buf)
        return buf.split(b"\0", 1)[0].decode(errors="replace")
    except OSError:
        return ""


def enumerate_devices():
    result = []

    for p in sorted(Path("/dev/input").glob("js*")):
        result.append({"mode": "js", "path": str(p), "name": p.name})

    # Keep evdev as fallback. QGC / SDL can continue reading because we never
    # call EVIOCGRAB.
    for p in sorted(Path("/dev/input").glob("event*")):
        try:
            fd = os.open(str(p), os.O_RDONLY | os.O_NONBLOCK)
            try:
                name = evdev_name(fd) or p.name
            finally:
                os.close(fd)
            result.append({"mode": "evdev", "path": str(p), "name": name})
        except OSError:
            continue

    # Prefer Ipega / controller-like devices.
    result.sort(
        key=lambda d: (
            0 if any(
                k in d["name"].lower()
                for k in ("ipega", "9099", "gamepad", "joystick", "controller")
            ) else 1,
            0 if d["mode"] == "js" else 1,
            d["path"],
        )
    )
    return result


def choose_device():
    devices = enumerate_devices()
    if not devices:
        raise RuntimeError(
            "No readable gamepad found under /dev/input. "
            "Connect the Ipega controller first."
        )

    print("\nAvailable controller devices:")
    for i, d in enumerate(devices):
        print(f"  [{i}] {d['path']}  ({d['mode']})  {d['name']}")

    while True:
        raw = input("Select the Ipega/controller number: ").strip()
        try:
            idx = int(raw)
            return devices[idx]
        except (ValueError, IndexError):
            print("Invalid selection.")


def read_button_event(fd: int, mode: str):
    if mode == "js":
        data = os.read(fd, 8)
        if len(data) != 8:
            return None
        _, value, typ, number = struct.unpack("IhBB", data)
        typ &= ~JS_EVENT_INIT
        if typ == JS_EVENT_BUTTON:
            return int(number), int(value)
        return None

    data = os.read(fd, EV_SIZE)
    if len(data) != EV_SIZE:
        return None
    _, _, typ, code, value = struct.unpack(EV_FMT, data)
    if typ == EV_KEY:
        return int(code), int(value)
    return None


def wait_button(fd: int, mode: str, prompt: str):
    print(prompt)
    pressed = None

    while True:
        ready, _, _ = select.select([fd], [], [], 0.5)
        if not ready:
            continue

        event = read_button_event(fd, mode)
        if not event:
            continue

        code, value = event
        if value == 1:
            pressed = code
            print(f"  detected button code {code}; release it...")
        elif value == 0 and pressed == code:
            return code


def setup_controller():
    dev = choose_device()
    fd = os.open(dev["path"], os.O_RDONLY)
    try:
        print(
            "\nChoose THREE spare buttons which are NOT used by QGroundControl "
            "for Arm, Kill, flight mode, camera, RTL, or any critical function."
        )
        lower = wait_button(
            fd, dev["mode"],
            "\nPress and release the button you want for WINCH LOWER:"
        )
        raise_ = wait_button(
            fd, dev["mode"],
            "\nPress and release the button you want for WINCH RAISE:"
        )
        pause = wait_button(
            fd, dev["mode"],
            "\nPress and release the button you want for WINCH PAUSE / HOLD:"
        )
    finally:
        os.close(fd)

    if len({lower, raise_, pause}) != 3:
        raise RuntimeError(
            "LOWER, RAISE and PAUSE must use three different buttons."
        )

    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    cfg = {
        **dev,
        "lower_button": lower,
        "raise_button": raise_,
        "pause_button": pause,
        "control_mode": "latched_three_button",
    }
    CONFIG.write_text(json.dumps(cfg, indent=2))

    print(f"\nSaved controller configuration to:\n  {CONFIG}")
    print(f"LOWER button code: {lower}")
    print(f"RAISE button code: {raise_}")
    print(f"PAUSE button code: {pause}")
    print("")
    print("previous version behavior:")
    print("  Press LOWER once -> continuous smooth payout")
    print("  Press RAISE once -> continuous smooth reel-in")
    print("  Press PAUSE once -> smooth stop / HOLD")
    return cfg

def reopen_configured_device(cfg):
    path = Path(cfg["path"])
    if path.exists():
        return cfg

    # Device numbering can change after reconnect / reboot. Re-resolve by name.
    matches = [
        d for d in enumerate_devices()
        if d["name"] == cfg.get("name") and d["mode"] == cfg.get("mode")
    ]
    if matches:
        cfg.update(matches[0])
        CONFIG.write_text(json.dumps(cfg, indent=2))
        return cfg

    raise RuntimeError(
        "Configured controller is not currently available. "
        "Run with --setup again."
    )


def safety_snapshot(
    state: SharedState,
    sdf_cfg: dict,
    ground_model_z: float,
    min_airborne_rise: float,
    min_clearance: float,
):
    model_z, rope_len, pose_t, rope_t = state.snapshot()
    now = time.monotonic()

    pose_fresh = model_z is not None and (now - pose_t) < 1.5
    rope_fresh = rope_len is not None and (now - rope_t) < 1.5

    if rope_len is None:
        rope_len = sdf_cfg["initial_length"]

    rise = None
    clearance = None

    if model_z is not None:
        # Relative aircraft rise above the pose captured while the aircraft
        # was sitting on the ground when this controller started.
        rise = model_z - ground_model_z

        # At startup the box is already at / near ground level. When the drone
        # rises, the box gains the same clearance. Any additional rope payout
        # removes clearance by the same amount.
        extra_payout = max(
            0.0,
            rope_len - sdf_cfg["initial_length"],
        )
        clearance = rise - extra_payout

    airborne = (
        pose_fresh
        and rise is not None
        and rise >= min_airborne_rise
    )

    enough_clearance = (
        clearance is not None
        and clearance > min_clearance
    )

    lower_allowed = airborne and enough_clearance

    return {
        "model_z": model_z,
        "ground_model_z": ground_model_z,
        "rise": rise,
        "rope_length": rope_len,
        "pose_fresh": pose_fresh,
        "rope_fresh": rope_fresh,
        "clearance": clearance,
        "airborne": airborne,
        "lower_allowed": lower_allowed,
    }

def fmt(v, digits=3):
    return "?" if v is None else f"{v:.{digits}f}"



def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def move_toward(current: float, target: float, max_delta: float) -> float:
    if current < target:
        return min(current + max_delta, target)
    if current > target:
        return max(current - max_delta, target)
    return target


def endpoint_speed_scale(remaining_m: float, soft_zone_m: float) -> float:
    """Smoothly reduce speed near an endpoint.

    Uses a smoothstep curve:
        0 remaining -> 0 speed
        >= soft-zone -> full speed
    """
    if soft_zone_m <= 1e-6:
        return 1.0 if remaining_m > 0 else 0.0

    x = clamp(remaining_m / soft_zone_m, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def run_controller(args):
    ok, info = winch_has_subscriber()
    if not ok:
        print("ERROR: Gazebo winch controller is not subscribed.")
        print(f"Expected topic: {CMD_TOPIC}")
        print("\nGazebo reported:")
        print(info.strip())
        print(
            "\nLaunch the hexacopter first, wait for 'Ready for takeoff!', "
            "then start this controller."
        )
        return 2

    sdf_cfg = read_sdf_config()

    # Start ONE persistent Gazebo Transport publisher. From this point onward,
    # button commands no longer create short-lived shell processes.
    winch_pub = PersistentWinchPublisher(CMD_TOPIC)

    lower_max_speed = abs(args.lower_speed)
    raise_max_speed = -abs(args.raise_speed)

    cfg = json.loads(CONFIG.read_text()) if CONFIG.exists() else setup_controller()

    # Force reconfiguration when loading an old two-button config.
    if "pause_button" not in cfg:
        print(
            "\nYour saved configuration is from the old two-button version.\n"
            "previous version requires LOWER / RAISE / PAUSE.\n"
        )
        cfg = setup_controller()

    cfg = reopen_configured_device(cfg)

    print("\nWinch geometry / safety configuration:")
    print(f"  anchor Z relative to drone : {sdf_cfg['anchor_z']:+.3f} m")
    print(f"  initial / stowed rope      : {sdf_cfg['initial_length']:.3f} m")
    print(f"  rope range                 : {sdf_cfg['min_length']:.3f} .. {sdf_cfg['max_length']:.3f} m")
    print(f"  box below attachment       : {sdf_cfg['box_below_attach']:.3f} m")
    print(f"  LOWER max speed            : +{lower_max_speed:.3f} m/s")
    print(f"  RAISE max speed            : {raise_max_speed:.3f} m/s")
    print(f"  acceleration               : {args.accel:.3f} m/s^2")
    print(f"  deceleration               : {args.decel:.3f} m/s^2")
    print(f"  minimum airborne rise      : {args.min_airborne_rise:.3f} m")
    print(f"  minimum box clearance      : {args.min_clearance:.3f} m")

    state = SharedState()
    state.set_rope_length(sdf_cfg["initial_length"])

    stop = threading.Event()
    pose_thread = threading.Thread(
        target=stream_model_z, args=(state, stop), daemon=True
    )
    rope_thread = threading.Thread(
        target=stream_rope_length, args=(state, stop), daemon=True
    )
    pose_thread.start()
    rope_thread.start()

    print("\nCalibrating ground reference. Keep the drone stationary on the ground...")
    deadline = time.monotonic() + 5.0
    samples = []
    while time.monotonic() < deadline and len(samples) < 12:
        model_z, _, pose_t, _ = state.snapshot()
        if model_z is not None and (time.monotonic() - pose_t) < 1.0:
            samples.append(model_z)
        time.sleep(0.10)

    if not samples:
        stop.set()
        raise RuntimeError(
            "Could not read fusion_hexa_0 pose for ground calibration. "
            "Start this controller before takeoff while Gazebo is running."
        )

    samples.sort()
    ground_model_z = samples[len(samples) // 2]

    fd = os.open(cfg["path"], os.O_RDONLY | os.O_NONBLOCK)

    lower_code = int(cfg["lower_button"])
    raise_code = int(cfg["raise_button"])
    pause_code = int(cfg["pause_button"])

    # Edge detection: each button press selects a persistent mode.
    button_down = {}
    requested_mode = "PAUSE"

    command_velocity = 0.0
    last_published_velocity = None
    last_send = 0.0
    last_status = 0.0
    last_block_message = 0.0
    estimated_rope = sdf_cfg["initial_length"]
    last_loop = time.monotonic()

    def safe_hold():
        try:
            winch_pub.publish(0.0)
        except Exception:
            pass

    def sig_handler(signum, frame):
        stop.set()
        safe_hold()
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    print("\n========================================================")
    print("FUSION HEXA V5 — LOW-LATENCY SMOOTH WINCH ACTIVE")
    print("========================================================")
    print(f"Controller : {cfg['name']} ({cfg['path']})")
    print(f"LOWER      : button code {lower_code}")
    print(f"RAISE      : button code {raise_code}")
    print(f"PAUSE      : button code {pause_code}")
    print("")
    print("Press LOWER once -> continuous smooth payout")
    print("Press RAISE once -> continuous smooth reel-in")
    print("Press PAUSE once -> smooth stop / HOLD")
    print("")
    print("Safety:")
    print("  LOWER is blocked while on the ground.")
    print("  LOWER stops before the box reaches the ground.")
    print("  LOWER auto-pauses at maximum rope length.")
    print("  RAISE auto-pauses at the stowed position.")
    print("========================================================\n")

    print(f"Ground reference captured: model_z = {ground_model_z:.3f} m")
    safe_hold()

    try:
        while not stop.is_set():
            now = time.monotonic()
            dt = clamp(now - last_loop, 0.0, 0.20)
            last_loop = now

            ready, _, _ = select.select([fd], [], [], CONTROL_POLL_S)
            if ready:
                while True:
                    try:
                        event = read_button_event(fd, cfg["mode"])
                    except BlockingIOError:
                        break
                    except OSError as e:
                        raise RuntimeError(f"Gamepad disconnected: {e}")

                    if not event:
                        break

                    code, value = event
                    is_down = value != 0
                    was_down = button_down.get(code, False)
                    button_down[code] = is_down

                    # Act only on the press edge.
                    if is_down and not was_down:
                        if code == lower_code:
                            requested_mode = "LOWER"
                            # If currently stopped, give the ramp a small
                            # immediate starting velocity. Safety below can
                            # still cancel it before publication.
                            if abs(command_velocity) < 0.001:
                                command_velocity = +RESPONSIVE_START_SPEED
                            print("[BUTTON] LOWER selected")
                        elif code == raise_code:
                            requested_mode = "RAISE"
                            if abs(command_velocity) < 0.001:
                                command_velocity = -RESPONSIVE_START_SPEED
                            print("[BUTTON] RAISE selected")
                        elif code == pause_code:
                            requested_mode = "PAUSE"
                            print("[BUTTON] PAUSE selected")

            snap = safety_snapshot(
                state,
                sdf_cfg,
                ground_model_z,
                args.min_airborne_rise,
                args.min_clearance,
            )

            # Conservative rope estimate if telemetry goes stale.
            if not snap["rope_fresh"]:
                estimated_rope += command_velocity * dt
                estimated_rope = clamp(
                    estimated_rope,
                    sdf_cfg["min_length"],
                    sdf_cfg["max_length"],
                )

                model_z, _, pose_t, _ = state.snapshot()
                now2 = time.monotonic()
                pose_fresh = model_z is not None and (now2 - pose_t) < 1.5
                rise = None if model_z is None else model_z - ground_model_z

                extra_payout = max(
                    0.0,
                    estimated_rope - sdf_cfg["initial_length"],
                )
                clearance = None if rise is None else rise - extra_payout
                airborne = (
                    pose_fresh
                    and rise is not None
                    and rise >= args.min_airborne_rise
                )
                lower_allowed = (
                    airborne
                    and clearance is not None
                    and clearance > args.min_clearance
                )

                snap.update({
                    "model_z": model_z,
                    "rise": rise,
                    "rope_length": estimated_rope,
                    "clearance": clearance,
                    "airborne": airborne,
                    "lower_allowed": lower_allowed,
                })
            else:
                estimated_rope = snap["rope_length"]

            rope_len = snap["rope_length"]
            target_velocity = 0.0
            label = requested_mode
            hard_stop = False

            # ---------------------------------------------------------
            # Latched selected mode
            # ---------------------------------------------------------
            if requested_mode == "LOWER":
                if not snap["lower_allowed"]:
                    target_velocity = 0.0
                    label = "LOWER BLOCKED"
                    hard_stop = True
                    requested_mode = "PAUSE"

                    if now - last_block_message > 0.5:
                        print(
                            "[SAFETY] LOWER -> PAUSE | "
                            f"rise={fmt(snap['rise'])} m | "
                            f"rope={fmt(rope_len)} m | "
                            f"clearance={fmt(snap['clearance'])} m"
                        )
                        last_block_message = now
                else:
                    remaining_to_max = max(
                        0.0,
                        sdf_cfg["max_length"] - rope_len,
                    )
                    remaining_clearance = max(
                        0.0,
                        snap["clearance"] - args.min_clearance,
                    )

                    endpoint_factor = endpoint_speed_scale(
                        remaining_to_max,
                        args.lower_soft_zone,
                    )
                    clearance_factor = endpoint_speed_scale(
                        remaining_clearance,
                        args.lower_soft_zone,
                    )
                    factor = min(endpoint_factor, clearance_factor)

                    if remaining_to_max <= 0.005 or factor <= 0.001:
                        requested_mode = "PAUSE"
                        target_velocity = 0.0
                        label = "LOWER LIMIT"
                        print("[AUTO] LOWER limit reached -> PAUSE")
                    else:
                        target_velocity = lower_max_speed * factor
                        label = "LOWER"

            elif requested_mode == "RAISE":
                remaining_to_stow = max(
                    0.0,
                    rope_len - sdf_cfg["initial_length"],
                )

                if remaining_to_stow <= STOW_TOLERANCE_M:
                    requested_mode = "PAUSE"
                    target_velocity = 0.0
                    label = "STOWED"
                    print("[AUTO] Box returned to stowed position -> PAUSE")
                else:
                    factor = endpoint_speed_scale(
                        remaining_to_stow,
                        args.raise_soft_zone,
                    )
                    target_velocity = raise_max_speed * factor
                    label = "RAISE"

            else:
                target_velocity = 0.0
                label = "PAUSE"

            # ---------------------------------------------------------
            # Smooth acceleration / stopping / reversal
            # ---------------------------------------------------------
            if hard_stop:
                command_velocity = 0.0
            else:
                reversing = command_velocity * target_velocity < 0.0

                if reversing:
                    command_velocity = move_toward(
                        command_velocity,
                        0.0,
                        args.reverse_decel * dt,
                    )
                else:
                    speeding_up = abs(target_velocity) > abs(command_velocity)
                    rate = args.accel if speeding_up else args.decel
                    command_velocity = move_toward(
                        command_velocity,
                        target_velocity,
                        rate * dt,
                    )

                if (
                    abs(command_velocity) < 0.001
                    and abs(target_velocity) < 0.001
                ):
                    command_velocity = 0.0

            must_send = (
                last_published_velocity is None
                or now - last_send >= HEARTBEAT_S
                or (
                    hard_stop
                    and abs(last_published_velocity or 0.0) > 1e-9
                )
            )

            if must_send:
                winch_pub.publish(command_velocity)

                if (
                    last_published_velocity is None
                    or abs(command_velocity - last_published_velocity) >= 0.012
                    or (
                        command_velocity == 0.0
                        and last_published_velocity != 0.0
                    )
                ):
                    print(
                        f"[WINCH] {label:13s} "
                        f"target={target_velocity:+.3f} "
                        f"cmd={command_velocity:+.3f} m/s | "
                        f"rope={fmt(rope_len)} m | "
                        f"clearance={fmt(snap['clearance'])} m"
                    )

                last_published_velocity = command_velocity
                last_send = now

            if now - last_status >= 2.0:
                print(
                    "[STATE] "
                    f"mode={requested_mode:5s} | "
                    f"rise={fmt(snap['rise'])} m | "
                    f"rope={fmt(rope_len)} / {sdf_cfg['max_length']:.3f} m | "
                    f"clearance={fmt(snap['clearance'])} m | "
                    f"cmd={command_velocity:+.3f} m/s"
                )
                last_status = now

    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        for _ in range(3):
            safe_hold()
            time.sleep(0.05)
        try:
            os.close(fd)
        except Exception:
            pass
        try:
            winch_pub.close()
        except Exception:
            pass
        print("\n[WINCH] PAUSE / HOLD sent. Controller stopped.")

    return 0

def manual_test(direction: str, seconds: float):
    ok, info = winch_has_subscriber()
    if not ok:
        print(info)
        raise SystemExit("Winch topic has no subscriber. Launch Gazebo first.")

    value = LOWER_MAX_SPEED if direction == "lower" else RAISE_MAX_SPEED
    try:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            publish_velocity(value)
            time.sleep(HEARTBEAT_S)
    finally:
        publish_velocity(0.0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--setup", action="store_true",
        help="choose the controller and map LOWER / RAISE buttons"
    )
    parser.add_argument(
        "--status", action="store_true",
        help="show Gazebo winch topic / model configuration and exit"
    )
    parser.add_argument("--lower-test", type=float, metavar="SECONDS")
    parser.add_argument("--raise-test", type=float, metavar="SECONDS")
    parser.add_argument(
        "--min-airborne-rise", type=float, default=MIN_AIRBORNE_RISE,
        help="minimum rise above the ground pose captured at controller startup"
    )
    parser.add_argument(
        "--min-clearance", type=float, default=MIN_BOX_CLEARANCE,
        help="minimum estimated box-bottom ground clearance during LOWER"
    )
    parser.add_argument(
        "--lower-speed", type=float, default=LOWER_MAX_SPEED,
        help="maximum LOWER payout speed in m/s"
    )
    parser.add_argument(
        "--raise-speed", type=float, default=abs(RAISE_MAX_SPEED),
        help="maximum RAISE reel-in speed in m/s"
    )
    parser.add_argument(
        "--accel", type=float, default=ACCEL_M_S2,
        help="soft-start acceleration in m/s^2"
    )
    parser.add_argument(
        "--decel", type=float, default=DECEL_M_S2,
        help="soft-stop deceleration in m/s^2"
    )
    parser.add_argument(
        "--reverse-decel", type=float, default=REVERSE_DECEL_M_S2,
        help="deceleration used before reversing direction"
    )
    parser.add_argument(
        "--lower-soft-zone", type=float, default=LOWER_SOFT_ZONE_M,
        help="distance before a lower endpoint where automatic slowdown begins"
    )
    parser.add_argument(
        "--raise-soft-zone", type=float, default=RAISE_SOFT_ZONE_M,
        help="distance before stowed length where automatic slowdown begins"
    )
    args = parser.parse_args()

    if args.setup:
        setup_controller()
        return

    if args.status:
        ok, info = winch_has_subscriber()
        print(info)
        print("\nSDF configuration:")
        for k, v in read_sdf_config().items():
            print(f"  {k}: {v}")
        print(f"\nPose topic present: {topic_exists(POSE_TOPIC)}")
        print(f"Rope-length topic present: {topic_exists(ROPE_LENGTH_TOPIC)}")
        print(f"Winch subscriber present: {ok}")
        return

    if args.lower_test is not None:
        print(
            "WARNING: manual LOWER test bypasses the airborne safety gate. "
            "Use only while the aircraft is safely airborne."
        )
        manual_test("lower", args.lower_test)
        return

    if args.raise_test is not None:
        manual_test("raise", args.raise_test)
        return

    raise SystemExit(run_controller(args))


if __name__ == "__main__":
    main()
