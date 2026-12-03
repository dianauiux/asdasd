#!/usr/bin/env python3
"""Grid of timestamped frames so you can *look* at an edit (Claude can read the image).

Usage:
  python contact_sheet.py draft.mp4                    # 12 frames across the whole video
  python contact_sheet.py draft.mp4 --hook             # dense frames over the first 3 seconds
  python contact_sheet.py draft.mp4 --every 2          # one frame every 2 seconds
  python contact_sheet.py draft.mp4 --times 0,1.5,7.2  # exact moments
  python contact_sheet.py final.mp4 --safe-zones tiktok   # shade the areas platform UI covers

Writes <video>.sheet.jpg (or -o).
"""
from __future__ import annotations

import argparse
import math
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def pick_times(args, duration: float):
    end = max(0.0, duration - 0.05)
    if args.times:
        times = [float(x) for x in args.times.split(",") if x.strip()]
    elif args.hook:
        times = [0.0, 0.4, 0.8, 1.2, 1.6, 2.0, 2.5, 3.0]
    elif args.every:
        n = int(duration // args.every) + 1
        times = [i * args.every for i in range(min(n, 60))]
    else:
        n = max(1, args.frames)
        times = [duration * (i + 0.5) / n for i in range(n)]
    return sorted({round(min(max(t, 0.0), end), 3) for t in times})


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--frames", type=int, default=12, help="evenly spaced frames (default 12)")
    group.add_argument("--every", type=float, help="one frame every N seconds")
    group.add_argument("--times", help="comma-separated timestamps in seconds")
    group.add_argument("--hook", action="store_true", help="8 frames over the first 3 seconds")
    ap.add_argument("--safe-zones", nargs="?", const="universal", choices=sorted(c.UI_ZONES),
                    help="shade platform UI areas (vertical videos only); default set: universal")
    ap.add_argument("--tile-width", type=int, default=0, help="width of each frame in px (auto)")
    args = ap.parse_args()

    c.require_ffmpeg()
    info = c.media_info(args.input)
    if not info["has_video"]:
        c.die("no video stream found")
    width, height = info["width"], info["height"]
    vertical = height > width
    tile_w = args.tile_width or (270 if vertical else 400)
    tile_h = int(round(tile_w * height / width / 2) * 2)
    times = pick_times(args, info["duration"])
    cols = min(len(times), 6 if vertical else 4)
    rows = math.ceil(len(times) / cols)
    out = c.guard_output(args.input, args.output or c.default_output(args.input, "sheet", ".jpg"))

    work = Path(tempfile.mkdtemp(prefix="reel_sheet_"))
    try:
        font = c.font_file("DejaVu Sans") or c.font_file("Arial")
        if font:
            shutil.copy(font, work / "label.ttf")
        else:
            c.warn("no font found for timestamps; frames will be unlabeled")
        overlay = ""
        if args.safe_zones:
            if c.is_vertical_916(width, height, 0.03):
                z = c.UI_ZONES[args.safe_zones]
                sy, sx = tile_h / c.CANVAS_H, tile_w / c.CANVAS_W
                boxes = [(0, 0, tile_w, z["top"] * sy), (0, tile_h - z["bottom"] * sy, tile_w, z["bottom"] * sy),
                         (tile_w - z["right"] * sx, z["top"] * sy, z["right"] * sx, tile_h - (z["top"] + z["bottom"]) * sy),
                         (0, z["top"] * sy, z["left"] * sx, tile_h - (z["top"] + z["bottom"]) * sy)]
                overlay = "".join(f",drawbox=x={x:.0f}:y={y:.0f}:w={w:.0f}:h={h:.0f}:color=red@0.28:t=fill"
                                  for x, y, w, h in boxes)
            else:
                c.warn("safe-zone shading only applies to 9:16 video; skipped")
        for i, t in enumerate(times):
            vf = f"scale={tile_w}:{tile_h}:flags=bicubic,setsar=1{overlay}"
            if font:
                (work / f"t{i}.txt").write_text(c.clock(t), encoding="utf-8")
                vf += (f",drawtext=fontfile=label.ttf:textfile=t{i}.txt:expansion=none:x=8:y=8:"
                       f"fontsize={max(14, tile_w // 12)}:fontcolor=white:box=1:boxcolor=black@0.65:boxborderw=6")
            c.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i",
                   str(Path(args.input).resolve()), "-frames:v", "1", "-vf", vf, f"f{i:03d}.png"], cwd=work)
        c.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-framerate", "1", "-i", "f%03d.png",
               "-vf", f"tile={cols}x{rows}:padding=6:margin=6:color=white", "-frames:v", "1", "-q:v", "3",
               str(out.resolve())], cwd=work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Contact sheet: {out}  ({len(times)} frames at {', '.join(c.clock(t) for t in times)})")


if __name__ == "__main__":
    main()
