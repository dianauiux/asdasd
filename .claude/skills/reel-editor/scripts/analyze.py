#!/usr/bin/env python3
"""Measure a reel (or raw clip) and flag what an editor would fix.

Reports format, frame rate, HDR, loudness, when speech starts, dead air, how often
the picture changes, black frames and length, then a ranked list of fixes.

Usage:
  python analyze.py draft.mp4
  python analyze.py draft.mp4 --platform tiktok --json draft.analysis.json
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def frame_timing_vfr(path, seconds: float = 12.0) -> bool:
    """True when frame intervals in the first seconds are irregular (variable frame rate)."""
    proc = c.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-read_intervals", f"%+{seconds}",
                  "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(path)], check=False)
    pts = sorted(float(x) for x in re.findall(r"^(-?[\d.]+)", proc.stdout or "", re.M))
    deltas = [b - a for a, b in zip(pts, pts[1:]) if b > a]
    if len(deltas) < 10:
        return False
    mean = statistics.mean(deltas)
    return mean > 0 and (statistics.pstdev(deltas) / mean) > 0.08


def visual_scan(path, threshold: float):
    """Scene changes and black stretches in one low-res decode pass."""
    chain = (f"fps=10,scale=240:-2,blackdetect=d=0.1:pix_th=0.10,"
             f"select='gt(scene,{threshold})',showinfo")
    proc = c.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-an", "-sn",
                  "-vf", chain, "-f", "null", "-"], check=False)
    err = proc.stderr or ""
    cuts = [float(x) for x in re.findall(r"\[Parsed_showinfo[^\]]*\].*?pts_time:\s*([\d.]+)", err)]
    blacks = [(float(a), float(b)) for a, b in
              re.findall(r"black_start:\s*([\d.]+)\s+black_end:\s*([\d.]+)", err)]
    return sorted(set(round(x, 2) for x in cuts)), blacks


def analyze(path, platform: str, scene_threshold: float) -> dict:
    info = c.media_info(path)
    if not info["has_video"]:
        c.die("no video stream found")
    dur = info["duration"]
    report = {"file": str(path), "info": info, "flags": [], "ok": []}
    flags, ok = report["flags"], report["ok"]

    def flag(priority: int, text: str):
        flags.append({"priority": priority, "text": text})

    # --- Format --------------------------------------------------------------
    w, h = info["width"], info["height"]
    aspect = c.aspect_label(w, h)
    report["aspect"] = aspect
    if not c.is_vertical_916(w, h):
        flag(1, f"Frame is {w}x{h} ({aspect}), not 9:16. Reframe for vertical: crop around the subject, "
                f"blur-fill, or stack two crops (export_reel.py --fit crop|blur|stack).")
    else:
        ok.append(f"Vertical 9:16 ({w}x{h})")
    if min(w, h) < 1080:
        flag(3, f"Resolution {w}x{h} is below 1080p; it will look soft after upscaling. Record at 1080p or 4K.")
    vfr = info.get("vfr_hint") or frame_timing_vfr(path)
    report["vfr"] = vfr
    if vfr:
        flag(4, "Variable frame rate (typical phone footage). Conform to constant frame rate on export "
                "(export_reel.py does this) or editors may drift out of sync.")
    if info["fps"] and info["fps"] < 23.5:
        flag(3, f"Low frame rate ({info['fps']} fps) looks choppy; 24, 25, 30 or 60 fps are standard.")
    if info.get("hdr"):
        flag(2, f"HDR footage ({info['hdr_kind']}). Convert to SDR Rec.709 so it does not look washed out "
                f"or blown out on other phones (export_reel.py does this by default).")
    if info.get("v_bit_rate") and w * h >= 1080 * 1920 * 0.9 and info["v_bit_rate"] < 2_500_000:
        flag(5, f"Low bitrate for 1080p ({info['v_bit_rate'] / 1e6:.1f} Mbps). Fine for simple graphics; for camera "
                f"footage, check for blockiness, and if this is a downloaded or re-recorded copy, export from the "
                f"original files at 10-16 Mbps.")
    limit = c.PLATFORM_MAX_SECONDS.get(platform, 180)
    if dur > limit:
        flag(1, f"Length {dur:.1f}s exceeds the {platform} limit of about {limit}s. Cut it down or split it.")
    elif dur > 90:
        flag(5, f"Length {dur:.0f}s is long for a reel. Keep it only if every section earns its time; "
                f"most tips and stories land in 20-60s.")

    # --- Audio ---------------------------------------------------------------
    speech = None
    if info["has_audio"]:
        loud = c.measure_loudness(path) or {}
        report["loudness"] = {k: loud.get(k) for k in ("input_i", "input_tp", "input_lra")}
        lufs, tp = loud.get("input_i"), loud.get("input_tp")
        if lufs is not None and lufs != float("-inf"):
            if lufs < c.TARGET_LUFS - 2 or lufs > c.TARGET_LUFS + 2:
                flag(2, f"Loudness {lufs:.1f} LUFS (target {c.TARGET_LUFS:.0f}). "
                        f"{'Too quiet: viewers will scroll before turning it up.' if lufs < c.TARGET_LUFS else 'Too loud: the platform will turn it down and it may distort.'} "
                        f"Normalize (export_reel.py does this).")
            else:
                ok.append(f"Loudness {lufs:.1f} LUFS")
            if tp is not None and tp > c.TARGET_TP:
                flag(3, f"True peak {tp:.1f} dBTP is above {c.TARGET_TP:.0f} dBTP; it can clip after platform "
                        f"transcoding. Limit the peaks.")
        noise = c.auto_noise_db(path)
        silences = c.detect_silences(path, noise, 0.5)
        segs = c.speech_segments(silences, dur)
        speech_total = sum(e - s for s, e in segs)
        first_speech = segs[0][0] if segs else None
        last_speech = segs[-1][1] if segs else None
        inner = [(s, e) for s, e in silences if s > (first_speech or 0) + 0.05 and e < (last_speech or dur) - 0.05]
        long_pauses = [(s, e) for s, e in inner if e - s >= 0.7]
        speech = {
            "noise_threshold_db": round(noise, 1),
            "speech_seconds": round(speech_total, 2),
            "first_speech": None if first_speech is None else round(first_speech, 2),
            "last_speech": None if last_speech is None else round(last_speech, 2),
            "pauses_over_0_5s": len(inner),
            "pauses_over_0_7s": len(long_pauses),
            "pause_seconds": round(sum(e - s for s, e in inner), 2),
            "long_pauses": [[round(s, 2), round(e, 2)] for s, e in long_pauses],
        }
        report["speech"] = speech
        if speech_total < 0.5:
            ok.append("No speech detected (music or ambient only)")
        else:
            if first_speech is not None and first_speech > 0.8:
                flag(1, f"Nothing is said until {first_speech:.1f}s. The hook is late; start the video on the first "
                        f"word or the strongest moment (export_reel.py --start {max(0, first_speech - 0.1):.2f}).")
            if speech["pause_seconds"] > 1.0 or long_pauses:
                est = dur - speech["pause_seconds"] - max(0.0, (first_speech or 0) - 0.15) - max(0.0, dur - (last_speech or dur) - 0.3)
                flag(2, f"{len(inner)} pauses over 0.5s ({speech['pause_seconds']:.1f}s of dead air), "
                        f"{len(long_pauses)} of them over 0.7s. Jump-cut them (cut_silences.py); "
                        f"the edit would run about {max(est, 1):.0f}s instead of {dur:.0f}s.")
            else:
                ok.append("Tight delivery (little dead air)")
            if last_speech is not None and dur - last_speech > 1.2:
                flag(3, f"{dur - last_speech:.1f}s of silence after the last word. End on the payoff or loop back "
                        f"to the start (export_reel.py --end {last_speech + 0.3:.2f}).")
    else:
        flag(2, "No audio track. Add voice, music or at least a sound bed; silent reels lose viewers fast.")

    # --- Picture pacing -------------------------------------------------------
    cuts, blacks = visual_scan(path, scene_threshold)
    bounds = [0.0] + [t for t in cuts if 0.2 < t < dur - 0.2] + [dur]
    shots = [b - a for a, b in zip(bounds, bounds[1:]) if b - a > 0.05]
    longest_i = max(range(len(shots)), key=lambda i: shots[i]) if shots else 0
    report["pacing"] = {
        "scene_threshold": scene_threshold,
        "visual_changes": len(bounds) - 2,
        "change_times": [round(t, 2) for t in bounds[1:-1]],
        "avg_shot_seconds": round(sum(shots) / len(shots), 2) if shots else round(dur, 2),
        "longest_shot": [round(bounds[longest_i], 2), round(bounds[longest_i + 1], 2)] if shots else [0, round(dur, 2)],
        "changes_per_10s": round((len(bounds) - 2) / max(dur, 0.1) * 10, 1),
    }
    pacing = report["pacing"]
    longest = pacing["longest_shot"][1] - pacing["longest_shot"][0]
    if longest > 6:
        flag(2, f"The picture barely changes from {c.clock(pacing['longest_shot'][0])} to "
                f"{c.clock(pacing['longest_shot'][1])} ({longest:.0f}s). Add a punch-in, B-roll, text or angle change "
                f"every 2-4s there. (Hard cuts are detected; punch-ins and text pops may be missed.)")
    else:
        ok.append(f"Picture changes about every {pacing['avg_shot_seconds']:.1f}s")
    report["black"] = [[round(a, 2), round(b, 2)] for a, b in blacks]
    for a, b in blacks:
        if a < 0.15:
            flag(1, f"Opens on {b - a:.1f}s of black. The first frame is the thumbnail in the feed; start on a strong image.")
        elif b > dur - 0.15:
            flag(4, f"Ends on {b - a:.1f}s of black. Cut it; end on the payoff or a loop.")
        else:
            flag(3, f"Black frames at {c.clock(a)}-{c.clock(b)} (a flash frame or gap in the edit?).")

    flags.sort(key=lambda f: f["priority"])
    return report


def print_report(r: dict) -> None:
    i = r["info"]
    print(f"REEL ANALYSIS  {Path(r['file']).name}")
    print(f"  Video   {i['width']}x{i['height']} ({r['aspect']}) | {i['fps']} fps{' VFR' if r.get('vfr') else ''} | "
          f"{i.get('vcodec')} {i.get('pix_fmt')} | {'HDR ' + i['hdr_kind'] if i.get('hdr') else 'SDR'} | {i['duration']:.2f}s")
    if i["has_audio"]:
        loud = r.get("loudness", {})
        lufs = loud.get("input_i")
        tp = loud.get("input_tp")
        print(f"  Audio   {i.get('acodec')} {i.get('sample_rate')} Hz {i.get('channels')}ch | "
              f"{lufs if lufs is None else f'{lufs:.1f}'} LUFS | peak {tp if tp is None else f'{tp:.1f}'} dBTP")
    sp = r.get("speech")
    if sp:
        first = sp["first_speech"]
        print(f"  Speech  {sp['speech_seconds']:.1f}s spoken | first word at {first if first is None else f'{first:.2f}s'} | "
              f"{sp['pauses_over_0_5s']} pauses >0.5s ({sp['pause_seconds']:.1f}s) | {sp['pauses_over_0_7s']} >0.7s")
    p = r["pacing"]
    print(f"  Pacing  {p['visual_changes']} visual changes | avg shot {p['avg_shot_seconds']:.1f}s | "
          f"longest {c.clock(p['longest_shot'][0])}-{c.clock(p['longest_shot'][1])}")
    print()
    if r["flags"]:
        print("FIX (most important first)")
        for n, f in enumerate(r["flags"], 1):
            print(f"  {n}. [P{f['priority']}] {f['text']}")
    if r["ok"]:
        print("OK")
        for line in r["ok"]:
            print(f"  - {line}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--platform", default="universal", choices=sorted(c.PLATFORM_MAX_SECONDS))
    ap.add_argument("--scene-threshold", type=float, default=0.2,
                    help="scene-change sensitivity, 0-1 (lower finds subtler cuts; default 0.2)")
    ap.add_argument("--json", help="also write the full report as JSON here")
    args = ap.parse_args()
    c.require_ffmpeg()
    report = analyze(args.input, args.platform, args.scene_threshold)
    print_report(report)
    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2))
        print(f"\nJSON report: {args.json}")


if __name__ == "__main__":
    main()
