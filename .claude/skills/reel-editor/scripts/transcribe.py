#!/usr/bin/env python3
"""Word-level transcript (for exact caption sync and filler-word cuts) with a local Whisper model.

Needs one of:   pip install faster-whisper   (recommended, fast on CPU)
           or   pip install openai-whisper
The first run downloads the model (small is about 0.5 GB). Audio never leaves the machine.

Usage:
  python transcribe.py raw.mp4                         # -> raw.words.json + raw.srt
  python transcribe.py raw.mp4 --model medium --language hy
  python transcribe.py raw.mp4 --prompt "Figma, Pixel Academy, UX/UI"   # spell names right

Model guide: small for clear English; medium or large-v3 for other languages, accents or noise.
Low-confidence words are listed at the end so you can proofread them before burning captions.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402


def run_faster_whisper(wav, model, language, prompt):
    from faster_whisper import WhisperModel
    engine = WhisperModel(model, device="auto", compute_type="auto")
    segments, info = engine.transcribe(str(wav), language=language, word_timestamps=True,
                                       vad_filter=True, initial_prompt=prompt)
    words, segs = [], []
    for seg in segments:
        segs.append({"start": round(seg.start, 3), "end": round(seg.end, 3), "text": seg.text.strip()})
        for w in seg.words or []:
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3),
                          "probability": round(float(w.probability), 3)})
    return info.language, words, segs


def run_openai_whisper(wav, model, language, prompt):
    import whisper
    engine = whisper.load_model(model)
    result = engine.transcribe(str(wav), language=language, word_timestamps=True, initial_prompt=prompt)
    words, segs = [], []
    for seg in result.get("segments", []):
        segs.append({"start": round(seg["start"], 3), "end": round(seg["end"], 3), "text": seg["text"].strip()})
        for w in seg.get("words", []):
            words.append({"word": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3),
                          "probability": round(float(w.get("probability", 1.0)), 3)})
    return result.get("language"), words, segs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output", help="words JSON path (default <input>.words.json)")
    ap.add_argument("--model", default="small", help="tiny, base, small, medium, large-v3 ...")
    ap.add_argument("--language", help="ISO code such as en, es, hy, ar; default: auto-detect")
    ap.add_argument("--prompt", help="names and jargon spelled the way you want them")
    args = ap.parse_args()

    c.require_ffmpeg()
    engines = []
    try:
        import faster_whisper  # noqa: F401
        engines.append(("faster-whisper", run_faster_whisper))
    except ImportError:
        pass
    try:
        import whisper  # noqa: F401
        engines.append(("openai-whisper", run_openai_whisper))
    except ImportError:
        pass
    if not engines:
        c.die("no local Whisper found. Install one:  pip install faster-whisper   (or: pip install openai-whisper)\n"
              "No Whisper? Export an .srt from CapCut, Premiere, Resolve or YouTube and use captions.py --srt, "
              "or time the script with captions.py --script.", code=2)

    src = Path(args.input)
    if not c.media_info(src)["has_audio"]:
        c.die("no audio track to transcribe")
    out = c.guard_output(src, args.output or c.default_output(src, "words", ".json"))
    work = Path(tempfile.mkdtemp(prefix="reel_asr_"))
    try:
        wav = work / "audio.wav"
        c.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-vn", "-ac", "1",
               "-ar", "16000", "-c:a", "pcm_s16le", str(wav)])
        name, fn = engines[0]
        print(f"Transcribing with {name} ({args.model})...")
        language, words, segs = fn(wav, args.model, args.language, args.prompt)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if not words:
        c.die("the model returned no words (is there speech?)")
    out.write_text(json.dumps({"language": language, "engine": name, "model": args.model,
                               "words": words, "segments": segs}, ensure_ascii=False, indent=1), encoding="utf-8")
    if out.name.endswith(".words.json"):
        srt = out.with_name(out.name[: -len(".words.json")] + ".srt")
    else:
        srt = out.with_suffix(".srt")
    srt.write_text("".join(f"{i}\n{c.srt_time(s['start'])} --> {c.srt_time(s['end'])}\n{s['text']}\n\n"
                           for i, s in enumerate(segs, 1)), encoding="utf-8")
    shaky = [w for w in words if w["probability"] < 0.5]
    print(f"Wrote {out} ({len(words)} words, language {language}) and {srt.name}")
    if shaky:
        listed = ", ".join(f"'{w['word']}' @{c.clock(w['start'])}" for w in shaky[:15])
        print(f"Proofread these low-confidence words: {listed}{' ...' if len(shaky) > 15 else ''}")


if __name__ == "__main__":
    main()
