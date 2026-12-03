#!/usr/bin/env python3
"""Jump-cut a talking clip: remove pauses (and, with word timestamps, filler words).

Cuts land on frame boundaries and every join gets a tiny audio fade, so the result
stays in sync and has no clicks.

Usage:
  python cut_silences.py raw.mp4                    # natural pace  -> raw.cut.mp4
  python cut_silences.py raw.mp4 --pace tight       # punchy, high-energy pacing
  python cut_silences.py raw.mp4 --dry-run          # only list what would be cut
  python cut_silences.py raw.mp4 --words raw.words.json --remove-fillers
        # also cuts um/uh/... and writes raw.cut.words.json on the new timeline

Writes <out>.mp4 and <out>.cuts.json (kept source ranges + stats).
Pace presets (min pause removed / padding kept around speech):
  tight 0.30s / 0.06s   natural 0.45s / 0.10s   loose 0.70s / 0.18s
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402

PACES = {"tight": (0.30, 0.06), "natural": (0.45, 0.10), "loose": (0.70, 0.18)}
DEFAULT_FILLERS = "um,umm,uh,uhh,uhm,erm,er,ah,ahh,eh,hmm,hm,mm,mhm"


def load_words(path):
    """Accept [{word,start,end}], {"words": [...]}, or whisper-style {"segments": [{"words": [...]}]}."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "segments" in data and not data.get("words"):
        items = [w for seg in data["segments"] for w in seg.get("words", [])]
    elif isinstance(data, dict):
        items = data.get("words", [])
    else:
        items = data
    words = []
    for w in items:
        text = str(w.get("word", w.get("text", ""))).strip()
        if text and w.get("start") is not None and w.get("end") is not None:
            words.append({**w, "word": text, "start": float(w["start"]), "end": float(w["end"])})
    return words


def norm(token: str) -> str:
    return re.sub(r"[^\w]", "", token.lower())


def subtract(ranges, cuts):
    """Remove each (s, e) in cuts from the list of (s, e) ranges."""
    out = []
    for rs, re_ in ranges:
        pieces = [(rs, re_)]
        for cs, ce in cuts:
            nxt = []
            for ps, pe in pieces:
                if ce <= ps or cs >= pe:
                    nxt.append((ps, pe))
                    continue
                if cs > ps:
                    nxt.append((ps, cs))
                if ce < pe:
                    nxt.append((ce, pe))
            pieces = nxt
        out.extend(pieces)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    ap.add_argument("--pace", choices=sorted(PACES), default="natural")
    ap.add_argument("--min-silence", type=float, help="shortest pause to remove, seconds (overrides --pace)")
    ap.add_argument("--pad", type=float, help="audio kept before/after each phrase, seconds (overrides --pace)")
    ap.add_argument("--noise", default="auto", help="silence threshold in dB, or 'auto' (speech level - 20 dB)")
    ap.add_argument("--min-keep", type=float, default=0.12,
                    help="drop kept bits shorter than this (breaths, clicks); default 0.12s")
    ap.add_argument("--keep-ends", action="store_true", help="do not trim silence at the very start/end")
    ap.add_argument("--words", help="word timestamps JSON (whisper/faster-whisper or [{word,start,end}])")
    ap.add_argument("--remove-fillers", action="store_true", help="with --words: cut filler words too")
    ap.add_argument("--fillers", default=DEFAULT_FILLERS, help="comma-separated filler words")
    ap.add_argument("--crf", type=int, default=16, help="x264 quality for this intermediate (lower = better)")
    ap.add_argument("--preset", default="fast")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    c.require_ffmpeg()
    src = Path(args.input)
    info = c.media_info(src)
    if not info["has_audio"]:
        c.die("no audio track: silence detection needs the voice track")
    if not info["has_video"]:
        c.die("no video stream found")
    min_sil, pad = PACES[args.pace]
    min_sil = args.min_silence if args.min_silence is not None else min_sil
    pad = args.pad if args.pad is not None else pad
    noise = c.auto_noise_db(src) if args.noise == "auto" else float(args.noise)
    duration = info["duration"]
    fps = c.nearest_standard_rate(info["fps"]) if info["fps"] else 30.0
    fps_exact = c.rate_value(fps)
    frame = 1.0 / fps_exact

    silences = c.detect_silences(src, noise, min_sil)
    speech = c.speech_segments(silences, duration)
    if not speech:
        c.die(f"no speech found above {noise:.0f} dB; try --noise with a lower value (e.g. -50)")
    keep = [(max(0.0, s - pad), min(duration, e + pad)) for s, e in speech]
    if args.keep_ends:
        keep[0] = (0.0, keep[0][1])
        keep[-1] = (keep[-1][0], duration)

    words = load_words(args.words) if args.words else []
    fillers = {norm(f) for f in args.fillers.split(",") if f.strip()}
    removed_fillers = []
    if words and args.remove_fillers:
        spans = []
        for i, w in enumerate(words):
            if norm(w["word"]) in fillers:
                nxt = words[i + 1]["start"] if i + 1 < len(words) else w["end"] + 0.1
                spans.append((w["start"] - 0.02, min(w["end"] + 0.05, nxt)))
                removed_fillers.append(w["word"])
        keep = subtract(keep, spans)

    # Snap to the frame grid so audio and video lengths match exactly at every join.
    t0 = info.get("v_start", 0.0)
    snapped = []
    for s, e in sorted(keep):
        a = round((s - t0) * fps_exact)
        b = round((e - t0) * fps_exact)
        if b <= a:
            continue
        if snapped and a <= snapped[-1][1] + 1:      # touching or one frame apart: merge
            snapped[-1][1] = max(snapped[-1][1], b)
        else:
            snapped.append([max(0, a), b])
    content_words = [w for w in words if norm(w["word"]) not in fillers]

    def has_word(a, b):
        s, e = t0 + a / fps_exact, t0 + b / fps_exact
        return any(w["start"] < e and w["end"] > s for w in content_words)

    min_frames = max(1, round(args.min_keep * fps_exact))
    segs = [(a, b) for a, b in snapped if (b - a) >= min_frames or has_word(a, b)]
    if not segs:
        c.die("nothing left after cutting; loosen --min-silence or --noise")
    ranges = [(t0 + a / fps_exact, t0 + b / fps_exact) for a, b in segs]
    kept = sum(e - s for s, e in ranges)

    print(f"Pace {args.pace}: removing pauses >= {min_sil:.2f}s, keeping {pad:.2f}s around speech, "
          f"threshold {noise:.1f} dB, grid {fps:g} fps")
    print(f"{len(ranges)} pieces kept, {len(ranges) - 1} cuts | {duration:.2f}s -> {kept:.2f}s "
          f"(-{duration - kept:.2f}s, {100 * (duration - kept) / max(duration, 0.01):.0f}%)")
    if removed_fillers:
        print(f"Filler words cut: {len(removed_fillers)} ({', '.join(removed_fillers[:12])}{'...' if len(removed_fillers) > 12 else ''})")

    out = c.guard_output(src, args.output or c.default_output(src, "cut", ".mp4"))
    report = {
        "source": str(src), "output": str(out), "fps": fps, "noise_db": round(noise, 1),
        "min_silence": min_sil, "pad": pad, "original_seconds": round(duration, 3),
        "new_seconds": round(kept, 3), "removed_seconds": round(duration - kept, 3),
        "kept_ranges": [[round(s, 3), round(e, 3)] for s, e in ranges],
        "fillers_removed": removed_fillers,
    }
    if args.dry_run:
        for i, (s, e) in enumerate(ranges):
            print(f"  keep {i + 1:3d}: {c.clock(s)} - {c.clock(e)}  ({e - s:.2f}s)")
        return
    if len(ranges) == 1 and ranges[0][0] <= t0 + frame and ranges[0][1] >= duration - frame:
        print("Nothing worth cutting; no file written.")
        return

    n = len(ranges)
    fade = 0.008
    parts = [f"[0:v]fps={c.rate_arg(fps)},setsar=1,split={n}" + "".join(f"[vs{i}]" for i in range(n)),
             "[0:a]aresample=48000,asplit=" + str(n) + "".join(f"[as{i}]" for i in range(n))]
    for i, ((s, e), (a, b)) in enumerate(zip(ranges, segs)):
        # Frame indices (not seconds) so each piece holds exactly b-a frames: time-based
        # trims round through microseconds and can grab a neighbouring frame.
        length = e - s
        parts.append(f"[vs{i}]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS[v{i}]")
        parts.append(f"[as{i}]atrim=start={s:.6f}:end={e:.6f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:st=0:d={fade},afade=t=out:st={max(0.0, length - fade):.6f}:d={fade}[a{i}]")
    parts.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vout][aout]")
    graph = ";".join(parts)
    c.run_filter_complex(["-y", "-hide_banner", "-loglevel", "error", "-i", str(src)], graph,
                         ["-map", "[vout]", "-map", "[aout]",
                          *c.x264_args(args.crf, args.preset, fps, info["width"], info["height"]),
                          *c.AAC_ARGS, "-movflags", "+faststart", str(out)])

    report_path = out.with_suffix(".cuts.json")
    if words:
        remapped = []
        for w in content_words if args.remove_fillers else words:
            mid = (w["start"] + w["end"]) / 2
            new_mid = c.remap_time(mid, ranges)
            if new_mid is None:
                continue
            seg = next((s, e) for s, e in ranges if s <= mid <= e)
            start = c.remap_time(max(w["start"], seg[0]), ranges)
            end = c.remap_time(min(w["end"], seg[1]), ranges)
            remapped.append({"word": w["word"], "start": round(start, 3), "end": round(end, 3)})
        words_out = out.with_suffix(".words.json")
        words_out.write_text(json.dumps(remapped, ensure_ascii=False, indent=1), encoding="utf-8")
        report["words_file"] = str(words_out)
        print(f"Word timings on the new timeline: {words_out}")
    report_path.write_text(json.dumps(report, indent=1), encoding="utf-8")
    new_info = c.media_info(out)
    print(f"Wrote {out} ({new_info['duration']:.2f}s) and {report_path.name}")


if __name__ == "__main__":
    main()
