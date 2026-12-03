#!/usr/bin/env python3
"""Finish a reel in one encode: 9:16 framing, captions burned in, loudness, platform-ready file.

Usage:
  python export_reel.py mixed.mp4                                    # -> mixed.reel.mp4
  python export_reel.py talk_16x9.mp4 --fit crop --focus-x 0.42      # crop around a speaker left of center
  python export_reel.py podcast.mp4 --fit stack --stack-x 0.27,0.73  # two speakers, one above the other
  python export_reel.py cut.mp4 --captions cut.captions.ass --start 0.4 --end 31.2
  python export_reel.py final.mp4 --cover-at 1.2 --cover-title "3 squat mistakes"

--fit: auto (scale if already 9:16, otherwise blur-fill), crop, blur, pad, stack, none.
Output: 1080x1920 H.264 High yuv420p, constant frame rate, SDR Rec.709, AAC 48 kHz 320k,
-14 LUFS / -1 dBTP, faststart. Prints a QC summary; --cover-at also writes a cover JPG and
a 3:4 preview of how the cover crops on the profile grid.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def even(x: float) -> int:
    return max(2, int(round(x / 2)) * 2)


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def framing(info, args, tw: int, th: int):
    """Filter chain from [0:v] to [framed], plus human notes."""
    w, h = info["width"], info["height"]
    notes = []
    pre = c.to_sdr_filter(info) if args.sdr == "auto" else ""
    if pre:
        notes.append(f"HDR {info['hdr_kind']} converted to SDR")
    pre = (pre + "," if pre else "") + "setsar=1"
    fit = args.fit
    if fit == "auto":
        fit = "crop" if c.is_vertical_916(w, h, 0.03) else "blur"
        if fit == "blur":
            notes.append("auto framing: blur-fill (pass --fit crop --focus-x N to fill the frame with the subject)")
    target_ar, src_ar = tw / th, w / h
    zoom = max(1.0, args.zoom)
    if fit in ("crop", "none"):
        if fit == "none":
            return f"[0:v]{pre},scale={tw}:{th}:flags=lanczos[framed]", notes, fit
        if src_ar > target_ar:
            ch = h / zoom
            cw = ch * target_ar
        else:
            cw = w / zoom
            ch = cw / target_ar
        cw, ch = min(even(cw), w - w % 2), min(even(ch), h - h % 2)
        x = clamp(args.focus_x * w - cw / 2, 0, w - cw)
        y = clamp(args.focus_y * h - ch / 2, 0, h - ch)
        up = tw / cw
        if up > 1.15:
            notes.append(f"crop is upscaled {up:.2f}x and will look softer (film vertical or in 4K to avoid this)")
        return f"[0:v]{pre},crop={cw}:{ch}:{int(x)}:{int(y)},scale={tw}:{th}:flags=lanczos[framed]", notes, fit
    if src_ar > target_ar:
        fw, fh = tw, even(tw / src_ar)
    else:
        fw, fh = even(th * src_ar), th
    if fit == "pad":
        return (f"[0:v]{pre},scale={fw}:{fh}:flags=lanczos,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color={args.pad_color}"
                f"[framed]"), notes, fit
    if fit == "blur":
        sw, sh = even(tw / 4), even(th / 4)
        return (f"[0:v]{pre},split=2[bgsrc][fgsrc];"
                f"[bgsrc]scale={sw}:{sh}:force_original_aspect_ratio=increase,crop={sw}:{sh},gblur=sigma=10,"
                f"scale={tw}:{th},eq=brightness=-0.06:saturation=1.1[bg];"
                f"[fgsrc]scale={fw}:{fh}:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)*{args.fg_y:.3f}[framed]"), notes, fit
    if fit == "stack":
        xs = [float(v) for v in args.stack_x.split(",")]
        if len(xs) != 2:
            c.die("--stack-x needs two values, e.g. 0.27,0.73")
        half_ar = tw / (th / 2)
        ch = h / zoom
        cw = ch * half_ar
        if cw > w:
            cw, ch = w, w / half_ar
        cw, ch = even(min(cw, w)), even(min(ch, h))
        y = clamp(args.focus_y * h - ch / 2, 0, h - ch)
        crops = [int(clamp(sx * w - cw / 2, 0, w - cw)) for sx in xs]
        return (f"[0:v]{pre},split=2[top_src][bot_src];"
                f"[top_src]crop={cw}:{ch}:{crops[0]}:{int(y)},scale={tw}:{th // 2}:flags=lanczos[top];"
                f"[bot_src]crop={cw}:{ch}:{crops[1]}:{int(y)},scale={tw}:{th // 2}:flags=lanczos[bot];"
                f"[top][bot]vstack[framed]"), notes, fit
    c.die(f"unknown --fit {fit}")


def shift_ass(text: str, offset: float) -> str:
    """Move every caption event by -offset seconds (used when --start trims the head)."""
    def to_s(t):
        h, m, s = t.split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)

    out = []
    for line in text.splitlines():
        m = re.match(r"^(Dialogue:\s*[^,]*,)([^,]+),([^,]+),(.*)$", line)
        if m:
            start, end = to_s(m.group(2)) - offset, to_s(m.group(3)) - offset
            if end <= 0:
                continue
            line = f"{m.group(1)}{c.ass_time(max(0.0, start))},{c.ass_time(end)},{m.group(4)}"
        out.append(line)
    return "\n".join(out) + "\n"


def wrap_title(text: str, max_chars: int = 15, max_lines: int = 3):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        if cur and len(cur) + 1 + len(wd) > max_chars:
            lines.append(cur)
            cur = wd
        else:
            cur = f"{cur} {wd}".strip()
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        c.warn("cover title is long; keep it to 3-6 words so it reads in the grid")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    ap.add_argument("--platform", default="universal", choices=sorted(c.PLATFORM_MAX_SECONDS))
    ap.add_argument("--size", default=f"{c.CANVAS_W}x{c.CANVAS_H}", help="output WxH (e.g. 2160x3840 for 4K)")
    ap.add_argument("--fit", default="auto", choices=["auto", "crop", "blur", "pad", "stack", "none"])
    ap.add_argument("--focus-x", type=float, default=0.5, help="horizontal center of the crop, 0-1")
    ap.add_argument("--focus-y", type=float, default=0.5, help="vertical center of the crop, 0-1")
    ap.add_argument("--zoom", type=float, default=1.0, help="extra crop zoom (1.1 = 10%% tighter)")
    ap.add_argument("--stack-x", default="0.25,0.75", help="--fit stack: centers of the top and bottom crops")
    ap.add_argument("--fg-y", type=float, default=0.5, help="--fit blur: vertical position of the picture, 0-1")
    ap.add_argument("--pad-color", default="black")
    ap.add_argument("--captions", help=".ass file from captions.py to burn in")
    ap.add_argument("--fonts-dir", help="folder with brand fonts for the captions")
    ap.add_argument("--start", type=float, default=0.0, help="cut everything before this time (s)")
    ap.add_argument("--end", type=float, help="cut everything after this time (s)")
    ap.add_argument("--fps", type=float, help="output frame rate (default: source rate, max 60)")
    ap.add_argument("--loudness", type=float, default=c.TARGET_LUFS)
    ap.add_argument("--tp", type=float, default=c.TARGET_TP)
    ap.add_argument("--no-loudnorm", action="store_true")
    ap.add_argument("--sdr", choices=["auto", "off"], default="auto", help="HDR to SDR conversion (default auto)")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--cover-at", type=float, help="also write a cover JPG from this time (s, on the output timeline)")
    ap.add_argument("--cover-title", help="title text drawn on the cover")
    ap.add_argument("--cover-font", help="font family for the cover title")
    args = ap.parse_args()

    c.require_ffmpeg()
    src = Path(args.input).resolve()
    info = c.media_info(src)
    if not info["has_video"]:
        c.die("no video stream found")
    tw, th = (int(v) for v in args.size.lower().split("x"))
    start = max(0.0, args.start)
    end = min(args.end, info["duration"]) if args.end else info["duration"]
    if end <= start:
        c.die("--end must be after --start")
    dur = end - start
    src_fps = info["fps"] or 30.0
    fps = args.fps or (c.nearest_standard_rate(src_fps) if src_fps <= 61 else 60.0)
    out = c.guard_output(src, args.output or c.default_output(src, "reel", ".mp4")).resolve()

    chain, notes, fit = framing(info, args, tw, th)
    work = Path(tempfile.mkdtemp(prefix="reel_export_"))
    try:
        vtail = f"[framed]fps={c.rate_arg(fps)}"
        if args.captions:
            ass = Path(args.captions).read_text(encoding="utf-8")
            if start > 0:
                ass = shift_ass(ass, start)
            (work / "subs.ass").write_text(ass, encoding="utf-8")
            vtail += ",subtitles=subs.ass"
            if args.fonts_dir:
                shutil.copytree(args.fonts_dir, work / "fonts")
                vtail += ":fontsdir=fonts"
            m = re.search(r"PlayResX:\s*(\d+)\s*\nPlayResY:\s*(\d+)", ass)
            if m and (int(m.group(1)) * th != int(m.group(2)) * tw):
                c.warn(f"captions were laid out for {m.group(1)}x{m.group(2)}, not {tw}x{th}; rebuild them with --canvas {tw}x{th}")
        graph = chain + ";" + vtail + ",format=yuv420p[vout]"

        trim_in = (["-ss", f"{start:.3f}"] if start > 0 else []) + ["-t", f"{dur:.3f}"]
        inputs = [*trim_in, "-i", str(src)]
        if info["has_audio"]:
            achain = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
            if not args.no_loudnorm:
                m = c.measure_loudness(src, start=start or None, duration=dur)
                if m and (abs(m["input_i"] - args.loudness) > 0.5 or m["input_tp"] > args.tp + 0.2):
                    achain += "," + c.normalize_chain(m, args.loudness, args.tp)
                    notes.append(f"loudness {m['input_i']:.1f} -> {args.loudness:.0f} LUFS")
            graph += f";[0:a]{achain},aresample=48000[aout]"
        else:
            inputs += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
            graph += ";[1:a]anull[aout]"
            notes.append("no audio in source: added a silent track (add music in-app or with mix_audio.py)")

        c.run_filter_complex(["-y", "-hide_banner", "-loglevel", "error", *inputs], graph,
                             ["-map", "[vout]", "-map", "[aout]", *c.x264_args(args.crf, args.preset, fps, tw, th),
                              *c.AAC_ARGS, "-movflags", "+faststart", str(out)], cwd=work)

        if args.cover_at is not None:
            cover = out.with_name(out.stem + ".cover.jpg")
            cchain, _, _ = framing(info, args, tw, th)
            vf = cchain + ";[framed]format=yuvj420p"
            if args.cover_title:
                fam = args.cover_font or c.pick_font(None, args.cover_title)
                ffile = c.font_file(fam)
                if ffile:
                    shutil.copy(ffile, work / "cover.ttf")
                    size = int(round(112 * tw / c.CANVAS_W))
                    lines = wrap_title(args.cover_title.upper() if len(args.cover_title) < 40 else args.cover_title)
                    line_h = int(size * 1.15)
                    y0 = int(th * 0.42 - line_h * len(lines) / 2)
                    for i, ln in enumerate(lines):
                        (work / f"title{i}.txt").write_text(ln, encoding="utf-8")
                        vf += (f",drawtext=fontfile=cover.ttf:textfile=title{i}.txt:expansion=none:fontsize={size}:"
                               f"fontcolor=white:borderw={max(4, size // 14)}:bordercolor=black@0.9:"
                               f"x=(w-text_w)/2:y={y0 + i * line_h}")
                else:
                    c.warn("no font file found for the cover title; cover written without it")
            vf += "[cv]"
            at = start + clamp(args.cover_at, 0, max(0.0, dur - 0.05))
            c.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{at:.3f}", "-i", str(src),
                   "-filter_complex", vf, "-map", "[cv]", "-frames:v", "1", "-q:v", "2", str(cover)], cwd=work)
            grid = out.with_name(out.stem + ".cover-grid.jpg")
            gh = even(tw * 4 / 3)
            c.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(cover), "-vf",
                   f"crop={tw}:{gh}:0:(ih-{gh})/2", "-q:v", "3", str(grid)])
            notes.append(f"cover {cover.name} + grid preview {grid.name}")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    q = c.media_info(out)
    loud = c.measure_loudness(out) or {}
    print(f"Exported {out.name}")
    print(f"  {q['width']}x{q['height']} | {q['fps']} fps | {q['duration']:.2f}s | {q['vcodec']} {q['pix_fmt']} | "
          f"{q['size_bytes'] / 1e6:.1f} MB | {loud.get('input_i', float('nan')):.1f} LUFS, "
          f"peak {loud.get('input_tp', float('nan')):.1f} dBTP | framing: {fit}")
    for n in notes:
        print(f"  - {n}")
    limit = c.PLATFORM_MAX_SECONDS.get(args.platform, 180)
    if q["duration"] > limit:
        c.warn(f"{q['duration']:.0f}s is over the ~{limit}s {args.platform} limit")


if __name__ == "__main__":
    main()
