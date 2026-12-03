#!/usr/bin/env python3
"""Shared helpers for the reel-editor scripts. Standard library only.

Every script needs ffmpeg and ffprobe on PATH (FFmpeg 5 or newer recommended).
Captions need a build with libass, which the usual Homebrew, apt, winget and
static builds all include. Set REEL_VERBOSE=1 to print every ffmpeg command.
"""
from __future__ import annotations

import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# House defaults. SKILL.md quotes the same numbers; change both together.
# ---------------------------------------------------------------------------
CANVAS_W, CANVAS_H = 1080, 1920          # 9:16 delivery canvas
TARGET_LUFS = -14.0                      # integrated loudness for short-form video
TARGET_TP = -1.0                         # true-peak ceiling in dBTP

# Pixels at 1080x1920 to keep clear of platform UI on organic posts: a
# conservative union of the Instagram, TikTok and YouTube Shorts overlays.
SAFE_ZONE = {"top": 240, "bottom": 480, "left": 64, "right": 140}

# Approximate overlay bands per platform at 1080x1920, for preview overlays.
# They move with app updates and device sizes, so treat them as a guide.
UI_ZONES = {
    "universal": SAFE_ZONE,
    "instagram": {"top": 220, "bottom": 420, "left": 40, "right": 130},
    "tiktok": {"top": 160, "bottom": 470, "left": 40, "right": 140},
    "shorts": {"top": 150, "bottom": 480, "left": 40, "right": 160},
    "meta-ads": {"top": 270, "bottom": 670, "left": 65, "right": 65},
}

# Upload length limits in seconds (checked mid-2026). Platforms change these,
# so scripts only warn when a file is longer.
PLATFORM_MAX_SECONDS = {
    "universal": 180, "instagram": 180, "facebook": 180,
    "tiktok": 600, "shorts": 180, "linkedin": 600,
}

STANDARD_RATES = [23.976, 24.0, 25.0, 29.97, 30.0, 48.0, 50.0, 59.94, 60.0]


# ---------------------------------------------------------------------------
# Process helpers
# ---------------------------------------------------------------------------
def eprint(*args) -> None:
    print(*args, file=sys.stderr)


def die(msg: str, code: int = 1):
    eprint(f"error: {msg}")
    sys.exit(code)


def warn(msg: str) -> None:
    eprint(f"warning: {msg}")


def require_ffmpeg() -> None:
    missing = [t for t in ("ffmpeg", "ffprobe") if shutil.which(t) is None]
    if missing:
        die(
            "FFmpeg is not installed (missing: " + ", ".join(missing) + "). Install it with "
            "`brew install ffmpeg` (macOS), `winget install Gyan.FFmpeg` (Windows) or "
            "`sudo apt install ffmpeg` (Debian/Ubuntu), then run this again."
        )


def run(cmd, check: bool = True, cwd=None) -> subprocess.CompletedProcess:
    cmd = [str(c) for c in cmd]
    if os.environ.get("REEL_VERBOSE") == "1":
        eprint("$ " + " ".join(shlex.quote(c) for c in cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace", cwd=cwd)
    if check and proc.returncode != 0:
        tail = "\n".join((proc.stderr or "").strip().splitlines()[-25:])
        die(f"{Path(cmd[0]).name} failed (exit {proc.returncode}).\n{tail}")
    return proc


def run_filter_complex(pre_args, graph: str, post_args, cwd=None) -> subprocess.CompletedProcess:
    """Run ffmpeg with a filter graph, moving very long graphs into a file."""
    if len(graph) < 100_000:
        return run(["ffmpeg", *pre_args, "-filter_complex", graph, *post_args], cwd=cwd)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as fh:
        fh.write(graph)
        script = fh.name
    try:
        proc = run(["ffmpeg", *pre_args, "-filter_complex_script", script, *post_args], check=False, cwd=cwd)
        if proc.returncode != 0 and re.search(r"Unrecognized option|Option not found", proc.stderr or ""):
            proc = run(["ffmpeg", *pre_args, "-/filter_complex", script, *post_args], check=False, cwd=cwd)
        if proc.returncode != 0:
            tail = "\n".join((proc.stderr or "").strip().splitlines()[-25:])
            die(f"ffmpeg failed (exit {proc.returncode}).\n{tail}")
        return proc
    finally:
        os.unlink(script)


_FILTERS = None


def has_filter(name: str) -> bool:
    global _FILTERS
    if _FILTERS is None:
        out = run(["ffmpeg", "-hide_banner", "-filters"], check=False).stdout or ""
        names = set()
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 3 and re.fullmatch(r"[TSCA.|]{2,4}", parts[0]):
                names.add(parts[1])
        _FILTERS = names
    return name in _FILTERS


# ---------------------------------------------------------------------------
# Probing
# ---------------------------------------------------------------------------
def parse_rate(value) -> float:
    if not value or value in ("0/0", "N/A"):
        return 0.0
    if "/" in str(value):
        num, den = str(value).split("/", 1)
        return float(num) / float(den) if float(den) else 0.0
    return float(value)


def nearest_standard_rate(fps: float) -> float:
    return min(STANDARD_RATES, key=lambda r: abs(r - fps)) if fps > 0 else 30.0


def rate_arg(fps: float) -> str:
    """ffmpeg-friendly frame rate string (keeps NTSC rates exact)."""
    for ntsc, exact in ((23.976, "24000/1001"), (29.97, "30000/1001"), (59.94, "60000/1001")):
        if abs(fps - ntsc) < 0.01:
            return exact
    return str(int(round(fps))) if abs(fps - round(fps)) < 0.01 else f"{fps:.3f}"


def rate_value(fps: float) -> float:
    return parse_rate(rate_arg(fps))


def _rotation(stream: dict) -> int:
    rot = 0
    tags = stream.get("tags") or {}
    if "rotate" in tags:
        try:
            rot = int(float(tags["rotate"]))
        except ValueError:
            pass
    for side in stream.get("side_data_list") or []:
        if "rotation" in side:
            try:
                rot = int(float(side["rotation"]))
            except (TypeError, ValueError):
                pass
    return rot % 360


def media_info(path) -> dict:
    """Key facts about a media file, with width/height as displayed (rotation applied)."""
    if not Path(path).exists():
        die(f"file not found: {path}")
    proc = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)])
    data = json.loads(proc.stdout or "{}")
    fmt = data.get("format", {})
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"
                  and not (s.get("disposition") or {}).get("attached_pic")), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    info = {
        "path": str(path),
        "duration": float(fmt.get("duration") or 0.0),
        "size_bytes": int(fmt.get("size") or 0),
        "bit_rate": int(fmt.get("bit_rate") or 0),
        "container": fmt.get("format_name"),
        "has_video": video is not None,
        "has_audio": audio is not None,
    }
    if video:
        width, height = int(video.get("width") or 0), int(video.get("height") or 0)
        rotation = _rotation(video)
        if rotation in (90, 270):
            width, height = height, width
        r_rate = parse_rate(video.get("r_frame_rate"))
        avg_rate = parse_rate(video.get("avg_frame_rate"))
        fps = avg_rate or r_rate
        transfer = video.get("color_transfer") or ""
        info.update(
            width=width,
            height=height,
            rotation=rotation,
            fps=round(fps, 3),
            r_frame_rate=video.get("r_frame_rate"),
            avg_frame_rate=video.get("avg_frame_rate"),
            vfr_hint=bool(r_rate and avg_rate and abs(r_rate - avg_rate) / max(r_rate, avg_rate) > 0.01),
            vcodec=video.get("codec_name"),
            vprofile=video.get("profile"),
            pix_fmt=video.get("pix_fmt"),
            color_transfer=transfer,
            color_primaries=video.get("color_primaries") or "",
            color_space=video.get("color_space") or "",
            hdr=transfer in ("smpte2084", "arib-std-b67"),
            hdr_kind={"smpte2084": "HDR10/PQ", "arib-std-b67": "HLG"}.get(transfer),
            v_start=float(video.get("start_time") or 0.0),
            v_bit_rate=int(video.get("bit_rate") or 0),
        )
        if not info["duration"]:
            info["duration"] = float(video.get("duration") or 0.0)
    if audio:
        info.update(
            acodec=audio.get("codec_name"),
            sample_rate=int(audio.get("sample_rate") or 0),
            channels=int(audio.get("channels") or 0),
            a_start=float(audio.get("start_time") or 0.0),
        )
    return info


def aspect_label(width: int, height: int) -> str:
    if not width or not height:
        return "?"
    ratio = width / height
    for label, value in (("9:16", 9 / 16), ("3:4", 3 / 4), ("4:5", 4 / 5), ("1:1", 1.0),
                         ("16:9", 16 / 9), ("4:3", 4 / 3), ("2.39:1", 2.39)):
        if abs(ratio - value) / value < 0.02:
            return label
    return f"{ratio:.3f}:1"


def is_vertical_916(width: int, height: int, tolerance: float = 0.015) -> bool:
    return bool(width and height) and abs((width / height) - (9 / 16)) / (9 / 16) <= tolerance


# ---------------------------------------------------------------------------
# Audio measurement
# ---------------------------------------------------------------------------
def _parse_loudnorm(stderr: str):
    match = None
    for match in re.finditer(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr or "", re.S):
        pass
    if not match:
        return None
    raw = json.loads(match.group(0))
    out = {}
    for key, value in raw.items():
        try:
            out[key] = float(value)
        except (TypeError, ValueError):
            out[key] = value
    return out


def measure_loudness(path, start=None, duration=None, prefilter: str = ""):
    """EBU R128 stats via loudnorm: input_i (LUFS), input_tp (dBTP), input_lra, ..."""
    cmd = ["ffmpeg", "-hide_banner", "-nostats"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    if duration:
        cmd += ["-t", f"{duration:.3f}"]
    chain = (prefilter + "," if prefilter else "") + \
        f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:print_format=json"
    cmd += ["-i", str(path), "-vn", "-sn", "-dn", "-af", chain, "-f", "null", "-"]
    return _parse_loudnorm(run(cmd, check=False).stderr)


def measure_graph_loudness(pre_args, graph: str, out_label: str):
    """Loudness of the output of a filter graph (graph must end in [out_label])."""
    graph = graph + f";[{out_label}]loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:print_format=json[__meas]"
    proc = run_filter_complex(["-hide_banner", "-nostats", *pre_args], graph, ["-map", "[__meas]", "-f", "null", "-"])
    return _parse_loudnorm(proc.stderr)


def normalize_chain(measured, target_i: float = TARGET_LUFS, target_tp: float = TARGET_TP) -> str:
    """Static gain to the target loudness plus a peak limiter: predictable, no pumping."""
    if not measured or not math.isfinite(measured.get("input_i", float("-inf"))):
        return ""
    gain = target_i - measured["input_i"]
    gain = max(-30.0, min(30.0, gain))
    ceiling = 10 ** ((target_tp - 0.5) / 20)   # half a dB of margin for inter-sample peaks
    return f"volume={gain:.2f}dB,alimiter=limit={ceiling:.4f}:attack=3:release=60:level=0"


def detect_silences(path, noise_db: float, min_dur: float, prefilter: str = ""):
    """List of (start, end) silences, in seconds on the file's timeline."""
    chain = (prefilter + "," if prefilter else "") + f"silencedetect=noise={noise_db:.1f}dB:d={min_dur:.3f}"
    proc = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-sn", "-dn",
                "-af", chain, "-f", "null", "-"], check=False)
    starts = [max(0.0, float(x)) for x in re.findall(r"silence_start: (-?[\d.]+)", proc.stderr or "")]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", proc.stderr or "")]
    duration = media_info(path)["duration"]
    if len(ends) < len(starts):
        ends.append(duration)
    return [(s, e) for s, e in zip(starts, ends) if e > s]


def auto_noise_db(path) -> float:
    """Silence threshold relative to the speech level, so quiet and loud takes both work."""
    stats = measure_loudness(path)
    level = stats.get("input_i") if stats else None
    if level is None or not math.isfinite(level):
        return -40.0
    return max(-60.0, min(-26.0, level - 20.0))


def speech_segments(silences, duration: float, start: float = 0.0):
    segments, cursor = [], start
    for s, e in sorted(silences):
        if s > cursor:
            segments.append((cursor, s))
        cursor = max(cursor, e)
    if duration > cursor:
        segments.append((cursor, duration))
    return [(s, e) for s, e in segments if e - s > 0.01]


# ---------------------------------------------------------------------------
# Video helpers
# ---------------------------------------------------------------------------
def to_sdr_filter(info: dict) -> str:
    """HDR (HLG/PQ) to SDR Rec.709 tone mapping, or '' when not needed or not possible."""
    if not info.get("hdr"):
        return ""
    if not (has_filter("zscale") and has_filter("tonemap")):
        warn("source is HDR but this FFmpeg lacks zscale/tonemap; colors may look washed out. "
             "Install an FFmpeg build with libzimg, or export SDR from the camera/editor.")
        return ""
    tin = info["color_transfer"]
    return (f"zscale=tin={tin}:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=100,format=gbrpf32le,"
            "zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")


def x264_args(crf: int = 18, preset: str = "medium", fps: float = 30.0, width: int = CANVAS_W,
              height: int = CANVAS_H):
    big = width * height > 2_500_000
    gop = max(1, int(round(fps * 2)))
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            "-maxrate", "45M" if big else "16M", "-bufsize", "90M" if big else "32M",
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", str(gop),
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


AAC_ARGS = ["-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2"]


# ---------------------------------------------------------------------------
# Fonts (best effort: needs fontconfig's fc-list / fc-match on PATH)
# ---------------------------------------------------------------------------
PREFERRED_FONTS = [
    "Montserrat ExtraBold", "Montserrat Black", "Montserrat", "Inter Display", "Inter",
    "Poppins", "Arial Black", "Helvetica Neue", "Arial", "Roboto", "Noto Sans",
    "DejaVu Sans", "Liberation Sans", "FreeSans",
]


def installed_font_families():
    if not shutil.which("fc-list"):
        return None
    out = run(["fc-list", ":", "family"], check=False).stdout or ""
    families = set()
    for line in out.splitlines():
        for fam in line.split(","):
            fam = fam.strip().replace("\\-", "-")
            if fam:
                families.add(fam)
    return families


def families_covering(char: str):
    if not shutil.which("fc-list"):
        return None
    out = run(["fc-list", f":charset={ord(char):x}", "family"], check=False).stdout or ""
    fams = set()
    for line in out.splitlines():
        for fam in line.split(","):
            fam = fam.strip().replace("\\-", "-")
            if fam:
                fams.add(fam)
    return fams


def is_emoji(char: str) -> bool:
    cp = ord(char)
    return (0x1F000 <= cp <= 0x1FAFF) or (0x2600 <= cp <= 0x27BF) or cp in (0xFE0F, 0x200D)


def font_coverage(font: str, text: str):
    """(missing_chars, suggested_families, emoji_found). Empty lists mean fine or unknown."""
    letters = sorted({c for c in text if ord(c) > 0x7F and not c.isspace()
                      and unicodedata.category(c)[0] in "LN"})
    emoji = any(is_emoji(c) for c in text)
    if not letters or not shutil.which("fc-list"):
        return [], [], emoji
    step = max(1, len(letters) // 12)
    sample = letters[::step][:12]
    missing, common = [], None
    for ch in sample:
        fams = families_covering(ch) or set()
        common = fams if common is None else (common & fams)
        if not any(f.lower().startswith(font.lower()) for f in fams):
            missing.append(ch)
    suggestions = sorted(common or [])[:8] if missing else []
    return missing, suggestions, emoji


def pick_font(requested=None, text: str = "") -> str:
    """The requested family if usable, else the first preferred family that is installed
    and covers the text's script."""
    families = installed_font_families()
    if requested:
        if families is not None and not any(f.lower() == requested.lower() for f in families):
            warn(f"font '{requested}' is not installed; libass will substitute another font. "
                 "Install it or pass --fonts-dir with the .ttf/.otf files.")
        return requested
    if families is None:
        return "Arial"
    for fam in PREFERRED_FONTS:
        if fam in families:
            missing, _, _ = font_coverage(fam, text) if text else ([], [], False)
            if not missing:
                return fam
    return "DejaVu Sans" if "DejaVu Sans" in families else sorted(families)[0]


def font_file(family: str, bold: bool = True):
    """Path to a font file for drawtext (needs fc-match), else a few common locations."""
    if shutil.which("fc-match"):
        style = ":bold" if bold else ""
        out = run(["fc-match", "-f", "%{file}", f"{family}{style}"], check=False).stdout.strip()
        if out and Path(out).exists():
            return out
    for cand in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
                 "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if Path(cand).exists():
            return cand
    return None


# ---------------------------------------------------------------------------
# Time and path formatting
# ---------------------------------------------------------------------------
def clock(t: float) -> str:
    """0:07.25 style, for humans."""
    t = max(0.0, t)
    minutes, seconds = divmod(t, 60)
    return f"{int(minutes)}:{seconds:05.2f}"


def ass_time(t: float) -> str:
    cs = int(round(max(0.0, t) * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def srt_time(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def default_output(src, tag: str, ext=None) -> Path:
    src = Path(src)
    return src.with_name(f"{src.stem}.{tag}{ext or src.suffix}")


def guard_output(src, out) -> Path:
    out = Path(out)
    if out.resolve() == Path(src).resolve():
        die("output would overwrite the input; choose another name with -o")
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def remap_time(t: float, segments) -> float | None:
    """Map a source timestamp onto a timeline made of the kept (start, end) segments."""
    offset = 0.0
    for s, e in segments:
        if s <= t <= e:
            return offset + (t - s)
        offset += e - s
    return None
