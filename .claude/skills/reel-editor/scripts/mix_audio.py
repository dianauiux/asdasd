#!/usr/bin/env python3
"""Mix voice, music and sound effects, then land the mix at -14 LUFS. Picture is copied as is.

Voice is leveled first, so music ducking behaves the same on quiet and loud takes.

Usage:
  python mix_audio.py cut.mp4 --clean                          # voice cleanup + loudness only
  python mix_audio.py cut.mp4 --music bed.mp3                  # music 14 dB under the voice, ducked ~8 dB more
  python mix_audio.py cut.mp4 --music bed.mp3 --music-start 31.5 --music-level -18 --duck strong
  python mix_audio.py cut.mp4 --sfx whoosh.wav@0 --sfx pop.wav@3.2@-6   # FILE@SECONDS[@GAIN_DB]
  python mix_audio.py montage.mp4 --music track.mp3 --no-voice  # music only (replace camera audio)

Writes <video>.mix.mp4 (or -o).
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402

VOICE_REF = -16.0                     # voice is leveled here before mixing
# (threshold, ratio) calibrated on a voice leveled to -16 LUFS: about 4 / 8 / 14 dB of ducking.
DUCK = {"light": (0.1, 3), "medium": (0.06, 5), "strong": (0.03, 8)}
CLEAN = ("highpass=f=80,afftdn=nr=10:nf=-45:tn=1,"
         "acompressor=threshold=-20dB:ratio=3:attack=8:release=150:makeup=2")
STEREO = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"


def peak_db(path) -> float:
    proc = c.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "volumedetect",
                  "-f", "null", "-"], check=False)
    m = re.search(r"max_volume:\s*(-?[\d.]+) dB", proc.stderr or "")
    return float(m.group(1)) if m else -6.0


def amix_supports_normalize() -> bool:
    out = c.run(["ffmpeg", "-hide_banner", "-h", "filter=amix"], check=False).stdout or ""
    return "normalize" in out


def parse_sfx(spec: str):
    parts = spec.split("@")
    if len(parts) < 2:
        c.die(f"--sfx needs FILE@SECONDS[@GAIN_DB], got '{spec}'")
    path, at = parts[0], float(parts[1])
    gain = float(parts[2]) if len(parts) > 2 else 0.0
    if not Path(path).exists():
        c.die(f"sound effect not found: {path}")
    return path, at, gain


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    ap.add_argument("--music")
    ap.add_argument("--music-start", type=float, default=0.0, help="start this many seconds into the track")
    ap.add_argument("--music-level", type=float, default=-14.0,
                    help="music loudness vs the voice in pauses, dB (ducking takes it ~8 dB lower under speech)")
    ap.add_argument("--music-fade-in", type=float, default=0.3)
    ap.add_argument("--music-fade-out", type=float, default=1.5)
    ap.add_argument("--duck", choices=["none", "light", "medium", "strong"], default="medium")
    ap.add_argument("--no-voice", action="store_true", help="drop the clip's own audio")
    ap.add_argument("--clean", action="store_true", help="voice cleanup: rumble cut, denoise, gentle compression")
    ap.add_argument("--voice-gain", type=float, default=0.0, help="extra voice gain in dB, before the mix")
    ap.add_argument("--sfx", action="append", default=[], help="FILE@SECONDS[@GAIN_DB]; repeatable")
    ap.add_argument("--loudness", type=float, default=c.TARGET_LUFS)
    ap.add_argument("--tp", type=float, default=c.TARGET_TP)
    args = ap.parse_args()

    c.require_ffmpeg()
    src = Path(args.input)
    info = c.media_info(src)
    dur = info["duration"]
    use_voice = info["has_audio"] and not args.no_voice
    if not use_voice and not args.music:
        c.die("nothing to mix: the clip has no audio (or --no-voice) and no --music was given")
    out = c.guard_output(src, args.output or c.default_output(src, "mix", ".mp4"))

    inputs = ["-i", str(src)]
    parts, labels, notes = [], [], []
    n_in = 1
    duck_key = None
    if use_voice:
        chain = STEREO + ("," + CLEAN if args.clean else "")
        vm = c.measure_loudness(src, prefilter=chain)
        if not vm or not math.isfinite(vm.get("input_i", float("-inf"))):
            c.die("the voice track is silent")
        vgain = VOICE_REF - vm["input_i"] + args.voice_gain
        notes.append(f"voice {vm['input_i']:.1f} LUFS{' (cleaned)' if args.clean else ''}")
        if args.music and args.duck != "none":
            parts.append(f"[0:a]{chain},volume={vgain:.2f}dB,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f},asplit=2[voice][vkey]")
            duck_key = "vkey"
        else:
            parts.append(f"[0:a]{chain},volume={vgain:.2f}dB,apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[voice]")
        labels.append("voice")

    if args.music:
        if not Path(args.music).exists():
            c.die(f"music not found: {args.music}")
        minfo = c.media_info(args.music)
        avail = max(0.1, minfo["duration"] - args.music_start)
        mm = c.measure_loudness(args.music, start=args.music_start or None, duration=min(dur, avail))
        m_lufs = mm["input_i"] if mm and math.isfinite(mm.get("input_i", float("-inf"))) else -20.0
        target = VOICE_REF + args.music_level if use_voice else VOICE_REF
        mgain = target - m_lufs
        inputs += ["-stream_loop", "-1", "-ss", f"{args.music_start:.3f}", "-i", str(args.music)]
        fo = min(args.music_fade_out, dur / 3)
        # Reset timestamps before trimming (seeking into MP3/AAC rarely lands on 0), then pad so
        # every branch is exactly the clip length and amix never stops early.
        chain = (f"[{n_in}:a]{STEREO},asetpts=PTS-STARTPTS,atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,"
                 f"apad=whole_dur={dur:.3f},volume={mgain:.2f}dB,"
                 f"afade=t=in:st=0:d={args.music_fade_in:.2f},afade=t=out:st={max(0.0, dur - fo):.3f}:d={fo:.2f}")
        n_in += 1
        if duck_key:
            th, ratio = DUCK[args.duck]
            parts.append(chain + "[mus]")
            parts.append(f"[mus][{duck_key}]sidechaincompress=threshold={th}:ratio={ratio}:attack=15:release=350:makeup=1[music]")
        else:
            parts.append(chain + "[music]")
        labels.append("music")
        loop_note = " (looped)" if avail < dur else ""
        notes.append(f"music {m_lufs:.1f} LUFS -> " + (f"{args.music_level:+.0f} dB vs voice, duck {args.duck}" if use_voice else "music only") + loop_note)

    for k, spec in enumerate(args.sfx):
        path, at, gain = parse_sfx(spec)
        sgain = (-12.0 + gain) - peak_db(path)      # SFX peaks around -12 dBFS before the final level
        ms = int(round(max(0.0, at) * 1000))
        inputs += ["-i", path]
        parts.append(f"[{n_in}:a]{STEREO},volume={sgain:.2f}dB,adelay={ms}|{ms},apad=whole_dur={dur:.3f},"
                     f"atrim=0:{dur:.3f}[sfx{k}]")
        labels.append(f"sfx{k}")
        n_in += 1
    if args.sfx:
        notes.append(f"{len(args.sfx)} sound effect(s)")

    # Every branch is padded/trimmed to exactly the clip length, so "longest" ends on time.
    # ("first" can drop the voice tail when another input lags behind in the scheduler.)
    if len(labels) == 1:
        parts.append(f"[{labels[0]}]anull[mix]")
    elif amix_supports_normalize():
        parts.append("".join(f"[{l}]" for l in labels) +
                     f"amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0[mix]")
    else:
        parts.append("".join(f"[{l}]" for l in labels) +
                     f"amix=inputs={len(labels)}:duration=longest:dropout_transition=0,volume={len(labels)}[mix]")
    graph = ";".join(parts)

    measured = c.measure_graph_loudness(inputs, graph, "mix")
    norm = c.normalize_chain(measured, args.loudness, args.tp)
    final = graph + f";[mix]{norm + ',' if norm else ''}aresample=48000[aout]"
    c.run_filter_complex(["-y", "-hide_banner", "-loglevel", "error", *inputs], final,
                         ["-map", "0:v?", "-c:v", "copy", "-map", "[aout]", *c.AAC_ARGS,
                          "-t", f"{dur:.3f}", "-movflags", "+faststart", str(out)])
    result = c.measure_loudness(out) or {}
    print("Mix: " + "; ".join(notes))
    print(f"Wrote {out}: {result.get('input_i', float('nan')):.1f} LUFS, true peak {result.get('input_tp', float('nan')):.1f} dBTP")


if __name__ == "__main__":
    main()
