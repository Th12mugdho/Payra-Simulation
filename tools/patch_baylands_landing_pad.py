#!/usr/bin/env python3
from pathlib import Path
import argparse, shutil
from datetime import datetime

BEGIN = "<!-- FUSION_HEXA_ARUCO_LANDING_PAD_BEGIN -->"
END = "<!-- FUSION_HEXA_ARUCO_LANDING_PAD_END -->"

def block(x, y, z, yaw):
    return f"""
    {BEGIN}
    <include>
      <uri>model://fusion_hexa_landing_pad</uri>
      <name>fusion_hexa_landing_pad</name>
      <pose>{x} {y} {z} 0 0 {yaw}</pose>
    </include>
    {END}
"""

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--world', required=True)
    ap.add_argument('--x', type=float, default=8.0)
    ap.add_argument('--y', type=float, default=0.0)
    ap.add_argument('--z', type=float, default=0.02)
    ap.add_argument('--yaw', type=float, default=0.0)
    args=ap.parse_args()
    path=Path(args.world).expanduser().resolve()
    if not path.is_file(): raise SystemExit(f"World not found: {path}")
    text=path.read_text()
    if BEGIN in text and END in text:
        a=text.index(BEGIN); b=text.index(END,a)+len(END); text=text[:a]+text[b:]
    idx=text.rfind('</world>')
    if idx<0: raise SystemExit(f"No </world> found in {path}")
    backup=path.with_name(path.name+f".fusion_hexa_backup_{datetime.now():%Y%m%d_%H%M%S}")
    shutil.copy2(path, backup)
    path.write_text(text[:idx] + block(args.x, args.y, args.z, args.yaw) + "\n" + text[idx:])
    print(f"Patched: {path}")
    print(f"Backup : {backup}")
if __name__=='__main__': main()
