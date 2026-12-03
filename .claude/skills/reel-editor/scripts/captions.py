#!/usr/bin/env python3
"""Styled, platform-safe captions (.ass) for vertical video, optionally burned in.

Timing sources (pick one):
  --words FILE    word timestamps: whisper / faster-whisper JSON, transcribe.py output,
                  or a list of {"word","start","end"}  (most accurate)
  --srt FILE      an .srt or .vtt exported from CapCut, Premiere, Resolve, YouTube...
  --script FILE   the plain script (or --text "..."): phrases are aligned to the speech
                  detected in MEDIA. Close, not perfect; spot-check the sync.

Usage:
  python captions.py cut.mp4 --script script.txt --style bold
  python captions.py cut.mp4 --words cut.words.json --style karaoke --emphasize "knees,once a week"
  python captions.py final.mp4 --srt subs.srt --style clean --burn final.captioned.mp4

Styles: bold (1-3 words, caps, active word highlighted), karaoke (word highlight,
sentence case), clean (short phrases, soft shadow), boxed (text on a dark box),
minimal (small lower-third). Positions: lower (default), middle, upper, or --y PIXELS.

Writes <media>.captions.ass (+ --srt-out / --json-out). Layout targets a 1080x1920 canvas;
burn it onto the final vertical video (export_reel.py --captions does this in its encode).
"""
from __future__ import annotations

import argparse
import html
import json
import math
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as c  # noqa: E402

# size: px at 1080 wide | upper: all caps | max_words per chunk | active: highlight the spoken word
STYLES = {
    "bold":    dict(size=88, upper=True, max_words=3, outline=7, shadow=0, active=True, box=False, bold=True),
    "karaoke": dict(size=76, upper=False, max_words=4, outline=6, shadow=0, active=True, box=False, bold=True),
    "clean":   dict(size=64, upper=False, max_words=6, outline=3, shadow=2, active=False, box=False, bold=True),
    "boxed":   dict(size=60, upper=False, max_words=6, outline=14, shadow=0, active=False, box=True, bold=True),
    "minimal": dict(size=50, upper=False, max_words=8, outline=2, shadow=2, active=False, box=False, bold=False),
}
# Sentence and pause marks across scripts (Latin, CJK, Armenian ։ ՝, Arabic ؟ ، ۔, Devanagari ।, Greek ;, Ethiopic ።).
STRONG_END = re.compile(r"[.!?…。！？։؟۔।॥።;]+[\"'”’»)]*$")
WEAK_END = re.compile(r"[,;:—–，、；：،՝፣]+[\"'”’»)]*$")
CJK = re.compile(r"[぀-ヿ㐀-䶿一-鿿가-힯ｦ-ﾟ]")


# ---------------------------------------------------------------------------
# Loading timings
# ---------------------------------------------------------------------------
class Word:
    __slots__ = ("text", "start", "end", "emph")

    def __init__(self, text: str, start: float, end: float):
        self.text, self.start, self.end, self.emph = text, float(start), float(end), False


def load_words_json(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and data.get("segments") and not data.get("words"):
        items = [w for seg in data["segments"] for w in seg.get("words", [])]
    elif isinstance(data, dict):
        items = data.get("words", [])
    else:
        items = data
    words = []
    for w in items:
        text = str(w.get("word", w.get("text", ""))).strip()
        if text and w.get("start") is not None and w.get("end") is not None:
            words.append(Word(text, w["start"], w["end"]))
    return words


def parse_cue_time(value: str) -> float:
    value = value.strip().replace(",", ".")
    parts = value.split(":")
    secs = float(parts[-1])
    if len(parts) >= 2:
        secs += int(parts[-2]) * 60
    if len(parts) >= 3:
        secs += int(parts[-3]) * 3600
    return secs


def tokenize(text: str):
    if CJK.search(text):
        return re.findall(r"[぀-ヿ㐀-䶿一-鿿가-힯ｦ-ﾟ][^\s぀-ヿ㐀-䶿一-鿿가-힯ｦ-ﾟ]*|[^\s぀-ヿ㐀-䶿一-鿿가-힯ｦ-ﾟ]+", text)
    return text.split()


def weight(token: str) -> float:
    letters = len(re.sub(r"[\W_]", "", token))
    return (1.0 if CJK.search(token) else max(1.0, letters)) + 0.8


def spread(tokens, start: float, end: float):
    """Distribute tokens over [start, end] in proportion to their length."""
    total = sum(weight(t) for t in tokens) or 1.0
    out, cursor = [], start
    for tok in tokens:
        span = (end - start) * weight(tok) / total
        out.append(Word(tok, cursor, cursor + span))
        cursor += span
    return out


def load_srt(path):
    raw = Path(path).read_text(encoding="utf-8-sig")
    words = []
    for block in re.split(r"\n\s*\n", raw.replace("\r", "")):
        m = re.search(r"([\d:.,]+)\s*-->\s*([\d:.,]+)", block)
        if not m:
            continue
        start, end = parse_cue_time(m.group(1)), parse_cue_time(m.group(2))
        text = block[m.end():].strip()
        text = re.sub(r"<[^>]+>", "", html.unescape(text))   # strip vtt/srt tags
        text = re.sub(r"\{[^}]*\}", "", text)
        tokens = tokenize(" ".join(text.split()))
        if tokens and end > start:
            words.extend(spread(tokens, start, end))
    return words


def clean_script(text: str) -> str:
    text = re.sub(r"\[[^\]]*\]", " ", text)           # [B-roll notes], [pause]
    text = "\n".join(line for line in text.splitlines() if not line.strip().startswith("#"))
    return " ".join(text.split())


def align_script(text: str, segments):
    """Align script phrases to detected speech segments (dynamic programming)."""
    tokens = tokenize(clean_script(text))
    if not tokens:
        c.die("the script is empty")
    if not segments:
        c.die("no speech detected in the media; cannot time the script")
    n, m = len(tokens), len(segments)
    w = [weight(t) for t in tokens]
    prefix = [0.0]
    for x in w:
        prefix.append(prefix[-1] + x)
    durs = [e - s for s, e in segments]
    rate = sum(durs) / prefix[-1]                      # seconds per weight unit
    avg_w = prefix[-1] / n
    bonus = [0.0] * (n + 1)
    for i, tok in enumerate(tokens, 1):
        bonus[i] = 2.0 if STRONG_END.search(tok) else (1.0 if WEAK_END.search(tok) else 0.0)
    INF = float("inf")
    dp = [[INF] * (n + 1) for _ in range(m + 1)]
    back = [[0] * (n + 1) for _ in range(m + 1)]
    dp[0][0] = 0.0
    for j in range(1, m + 1):
        d = durs[j - 1]
        span_max = min(n, int(4 * d / (rate * avg_w)) + 12)
        tol = 0.25 + 0.2 * d
        empty_cost = 1.0 + (d / 0.35) ** 2
        for i in range(n + 1):
            best, arg = dp[j - 1][i] + empty_cost, i       # segment with no words (noise, laugh)
            for k in range(max(0, i - span_max), i):
                prev = dp[j - 1][k]
                if prev == INF:
                    continue
                err = (d - rate * (prefix[i] - prefix[k])) / tol
                cost = prev + err * err - (bonus[i] if i < n else 0.0)
                if cost < best:
                    best, arg = cost, k
            dp[j][i], back[j][i] = best, arg
    if dp[m][n] == INF:
        return spread(tokens, segments[0][0], segments[-1][1])
    bounds, i = [], n
    for j in range(m, 0, -1):
        k = back[j][i]
        bounds.append((k, i))
        i = k
    bounds.reverse()
    words = []
    for (k, i), (s, e) in zip(bounds, segments):
        if i > k:
            words.extend(spread(tokens[k:i], s, e))
    letters = sum(len(re.sub(r"[\W_]", "", t)) for t in tokens)
    cps = letters / max(sum(durs), 0.01)
    if not CJK.search(text) and (cps < 6 or cps > 25):
        c.warn(f"the script works out to {cps:.0f} letters per second of speech (normal is about 10-20). "
               "The script may not match the recording; check the sync or use word timestamps.")
    return words


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
def norm(token: str) -> str:
    return re.sub(r"[\W_]", "", token.lower())


def mark_emphasis(words, phrases):
    targets = [[norm(t) for t in tokenize(p)] for p in phrases if p.strip()]
    keys = [norm(w.text) for w in words]
    for target in targets:
        target = [t for t in target if t]
        if not target:
            continue
        for i in range(len(words) - len(target) + 1):
            if keys[i:i + len(target)] == target:
                for k in range(i, i + len(target)):
                    words[k].emph = True


def display_text(text: str, style: dict, keep_punct: bool) -> str:
    if style["upper"]:
        text = text.upper()
    if not keep_punct:
        text = re.sub(r"(?<=\w)[.,;:։՝،]+(?=[\"'”’»)]*$)", "", text)
    return text


def separators(tokens):
    """Space between tokens, except between two CJK characters."""
    return ["" if (CJK.search(a[-1:]) and CJK.search(b[:1])) else " " for a, b in zip(tokens, tokens[1:])]


def join_tokens(tokens, shown=None) -> str:
    """Join raw tokens (or their styled versions in `shown`) with the right separators."""
    shown = shown if shown is not None else tokens
    if not shown:
        return ""
    out = shown[0]
    for sep, tok in zip(separators(tokens), shown[1:]):
        out += sep + tok
    return out


# Words a caption chunk or line should not end on ("...mistake with" / "your squats").
DANGLING = set("""a an the and or but nor so yet of to in on at by for with from into onto over under about
as than then that this these those your my our his her their its is are was were be been am i you we they
he she it if when while because like just very really not no""".split())


def est_width(text: str, size: float, upper: bool, font: str = "") -> float:
    """Rough rendered width in px for a bold sans; good enough to choose line breaks."""
    if upper:
        text = text.upper()
    width = 0.0
    for ch in text:
        if ch == " ":
            width += 0.28
        elif ch in "iIl1.,:;!'|":
            width += 0.32
        elif ch in "MWmw@%":
            width += 0.9
        elif CJK.search(ch):
            width += 1.0
        elif ch.isupper():
            width += 0.70
        elif ch.isdigit():
            width += 0.62
        else:
            width += 0.57
    f = font.lower()
    factor = 1.1 if any(k in f for k in ("montserrat", "poppins", "arial black", "archivo black")) else \
        0.72 if any(k in f for k in ("bebas", "anton", "oswald", "league gothic", "impact", "condensed")) else 1.0
    return width * size * factor


def make_chunks(words, max_words: int, fits):
    """Split at punctuation and pauses into phrases, then cut each phrase into chunks with a
    small exact search: balanced lengths, no stranded single words, no chunk ending on
    'the/with/your...', every chunk at most max_words and fitting in two lines (fits())."""
    phrases, cur = [], []
    for w in words:
        if cur and (w.start - cur[-1].end) > 0.45:
            phrases.append(cur)
            cur = []
        cur.append(w)
        if STRONG_END.search(w.text) or WEAK_END.search(w.text):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    chunks = []
    for ph in phrases:
        n = len(ph)
        texts = [w.text for w in ph]
        total = len(join_tokens(texts))
        k_min = max(1, math.ceil(n / max_words))
        best = None
        for k in (k_min, k_min + 1, k_min + 2):
            if k > n:
                break
            target = total / k
            INF = float("inf")
            dp = [[INF] * (n + 1) for _ in range(k + 1)]
            arg = [[0] * (n + 1) for _ in range(k + 1)]
            dp[0][0] = 0.0
            for g in range(1, k + 1):
                for i in range(1, n + 1):
                    for j in range(max(0, i - max_words), i):
                        if dp[g - 1][j] == INF:
                            continue
                        group = texts[j:i]
                        if not fits(group):
                            continue
                        size = len(join_tokens(group))
                        cost = (size - target) ** 2
                        if len(group) == 1 and n > 1:
                            cost += 40
                        if i < n and norm(group[-1]) in DANGLING:
                            cost += 45
                        if dp[g - 1][j] + cost < dp[g][i]:
                            dp[g][i], arg[g][i] = dp[g - 1][j] + cost, j
            score = dp[k][n] + 25 * (k - k_min)
            if score < INF and (best is None or score < best[0]):
                cuts, i = [], n
                for g in range(k, 0, -1):
                    cuts.append((arg[g][i], i))
                    i = arg[g][i]
                best = (score, list(reversed(cuts)))
        if best is None:                                   # nothing fits: fall back to fixed groups
            chunks.extend(ph[i:i + max_words] for i in range(0, n, max_words))
        else:
            chunks.extend(ph[j:i] for j, i in best[1])
    return chunks


def split_lines(tokens, line_fits):
    """One line if it fits, else the most balanced two-line break that avoids a dangling word."""
    if line_fits(tokens) or len(tokens) < 2:
        return [list(range(len(tokens)))]
    best, best_i = None, 1
    for i in range(1, len(tokens)):
        a, b = len(join_tokens(tokens[:i])), len(join_tokens(tokens[i:]))
        score = max(a, b) * 2 + abs(a - b) + (6 if norm(tokens[i - 1]) in DANGLING else 0)
        if best is None or score < best:
            best, best_i = score, i
    return [list(range(best_i)), list(range(best_i, len(tokens)))]


def ass_color(hex_color: str, alpha: int = 0) -> str:
    hex_color = hex_color.lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", hex_color):
        c.die(f"colors must look like #FFD400 (got {hex_color})")
    r, g, b = hex_color[0:2], hex_color[2:4], hex_color[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def esc(text: str) -> str:
    return text.replace("\\", "⧵").replace("{", "(").replace("}", ")")


def build_ass(words, args, style, canvas):
    cw, ch = canvas
    scale = cw / c.CANVAS_W
    size = int(round((args.size or style["size"]) * scale))
    outline = style["outline"] if args.outline is None else args.outline
    primary = ass_color(args.color)
    hi = ass_color(args.highlight)
    emph = ass_color(args.emphasis_color or args.highlight)
    if style["box"]:
        border_style, outline_col, back_col = 3, ass_color(args.box_color, 0x40), ass_color(args.box_color, 0x40)
    else:
        soft = 0x60 if args.style in ("clean", "minimal") else 0x00
        border_style, outline_col, back_col = 1, ass_color(args.outline_color, soft), ass_color("#000000", 0x80)
    margin_lr = int(round(140 * scale))
    if args.y is not None:
        align, margin_v = 2, int(round(ch - args.y * (ch / c.CANVAS_H)))
    else:
        align, margin_v = {"lower": (2, 600), "middle": (5, 0), "upper": (8, 300)}[args.position]
        margin_v = int(round(margin_v * ch / c.CANVAS_H))
    header = [
        "[Script Info]", "; made by reel-editor/captions.py", "ScriptType: v4.00+",
        f"PlayResX: {cw}", f"PlayResY: {ch}", "WrapStyle: 0", "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
        "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Reel,{args.font},{size},{primary},{hi},{outline_col},{back_col},{-1 if style['bold'] else 0},0,0,0,"
        f"100,100,{1 if style['upper'] else 0},0,{border_style},{outline * scale:.1f},{style['shadow'] * scale:.1f},"
        f"{align},{margin_lr},{margin_lr},{margin_v},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    max_words = args.max_words or style["max_words"]
    avail = cw - 2 * margin_lr

    def shown(raw):
        return [display_text(t, style, args.keep_punctuation) for t in raw]

    def line_fits(tokens):                       # tokens already in display form
        text = join_tokens(tokens)
        if args.max_chars:
            return len(text) <= args.max_chars
        return est_width(text, size, False, args.font) <= avail

    def fits(raw):                               # fits on at most two lines
        toks = shown(raw)
        return line_fits(toks) or any(line_fits(toks[:i]) and line_fits(toks[i:]) for i in range(1, len(toks)))

    chunks = make_chunks(words, max_words, fits)
    events, cues = [], []
    pop = args.style == "bold" and not args.no_pop
    for n, chunk in enumerate(chunks):
        start = chunk[0].start + args.offset
        end = chunk[-1].end + args.offset
        nxt = chunks[n + 1][0].start + args.offset if n + 1 < len(chunks) else None
        hold = 0.3 if nxt is None else min(0.3, max(0.0, nxt - end - 0.02))
        end += hold
        if nxt is not None and nxt - end < 0.25:
            end = nxt                                   # no flicker between chunks
        if end - start < 0.4:
            end = start + 0.4 if nxt is None else min(start + 0.4, max(nxt, end))
        tokens = shown([w.text for w in chunk])
        lines = split_lines(tokens, line_fits)
        cues.append((start, end, "\n".join(join_tokens([tokens[i] for i in ln]) for ln in lines)))

        def render(active):
            rendered = []
            for ln in lines:
                shown = []
                for i in ln:
                    t = esc(tokens[i])
                    if active is not None and i == active:
                        t = f"{{\\c{hi}}}{t}{{\\c{primary}}}"
                    elif chunk[i].emph:
                        t = f"{{\\c{emph}}}{t}{{\\c{primary}}}"
                    shown.append(t)
                rendered.append(join_tokens([tokens[i] for i in ln], shown))
            return "\\N".join(rendered)

        lead = "{\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}" if pop else "{\\fad(70,0)}" if args.style != "boxed" else ""
        if style["active"] and not args.no_highlight:
            for i in range(len(chunk)):
                s = start if i == 0 else chunk[i].start + args.offset
                e = end if i == len(chunk) - 1 else chunk[i + 1].start + args.offset
                if e - s <= 0.005:
                    continue
                events.append((s, e, (lead if i == 0 else "") + render(i)))
        else:
            events.append((start, end, lead + render(None)))
    body = [f"Dialogue: 0,{c.ass_time(s)},{c.ass_time(e)},Reel,,0,0,0,,{t}" for s, e, t in events]
    return "\n".join(header + body) + "\n", cues


# ---------------------------------------------------------------------------
def burn(media, ass_text: str, out: Path, fonts_dir=None, crf: int = 18):
    info = c.media_info(media)
    work = Path(tempfile.mkdtemp(prefix="reel_caps_"))
    try:
        (work / "subs.ass").write_text(ass_text, encoding="utf-8")
        vf = "subtitles=subs.ass"
        if fonts_dir:
            shutil.copytree(fonts_dir, work / "fonts")
            vf += ":fontsdir=fonts"
        c.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(Path(media).resolve()),
               "-vf", vf + ",format=yuv420p", *c.x264_args(crf, "medium", info.get("fps") or 30,
                                                            info["width"], info["height"]),
               "-c:a", "copy", "-movflags", "+faststart", str(out.resolve())], cwd=work)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", help="the video (or audio) the captions are for")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--words")
    src.add_argument("--srt")
    src.add_argument("--script")
    src.add_argument("--text")
    ap.add_argument("-o", "--output", help="output .ass path")
    ap.add_argument("--style", choices=sorted(STYLES), default="bold")
    ap.add_argument("--font", help="font family (default: best installed bold sans that covers the text)")
    ap.add_argument("--fonts-dir", help="folder with brand .ttf/.otf files (used when burning)")
    ap.add_argument("--size", type=int, help="font size in px at 1080 wide")
    ap.add_argument("--color", default="#FFFFFF")
    ap.add_argument("--highlight", default="#FFD400", help="active-word color")
    ap.add_argument("--emphasis-color", help="color for --emphasize words (default: highlight)")
    ap.add_argument("--outline-color", default="#000000")
    ap.add_argument("--box-color", default="#000000")
    ap.add_argument("--outline", type=float, help="outline width in px (style default)")
    ap.add_argument("--position", choices=["lower", "middle", "upper"], default="lower")
    ap.add_argument("--y", type=float, help="bottom edge of the caption block, px on a 1920-high canvas")
    ap.add_argument("--max-words", type=int)
    ap.add_argument("--max-chars", type=int, help="characters per line")
    ap.add_argument("--emphasize", default="", help="comma-separated words/phrases to color everywhere")
    ap.add_argument("--keep-punctuation", action="store_true", help="keep . , ; : at word ends")
    ap.add_argument("--no-highlight", action="store_true", help="no active-word color")
    ap.add_argument("--no-pop", action="store_true", help="no pop-in on new chunks (bold style)")
    ap.add_argument("--offset", type=float, default=0.0, help="shift all captions by N seconds")
    ap.add_argument("--canvas", help="WxH layout size (default 1080x1920, or the media size with --burn)")
    ap.add_argument("--noise", default="auto", help="speech detection threshold for --script (dB or auto)")
    ap.add_argument("--srt-out", nargs="?", const=True, help="also write an .srt (for platform CC upload)")
    ap.add_argument("--json-out", nargs="?", const=True, help="also write the word timings used")
    ap.add_argument("--burn", help="burn into MEDIA and write this video")
    args = ap.parse_args()
    if args.style in ("clean", "boxed", "minimal") and not args.keep_punctuation:
        args.keep_punctuation = True

    c.require_ffmpeg()
    media = Path(args.media)
    info = c.media_info(media)
    if args.words:
        words = load_words_json(args.words)
    elif args.srt:
        words = load_srt(args.srt)
    else:
        text = Path(args.script).read_text(encoding="utf-8") if args.script else args.text
        if not info["has_audio"]:
            c.die("--script needs the media's audio to find when each phrase is spoken")
        noise = c.auto_noise_db(media) if args.noise == "auto" else float(args.noise)
        segments = c.speech_segments(c.detect_silences(media, noise, 0.25), info["duration"])
        words = align_script(text, segments)
    if not words:
        c.die("no words with timings found")
    words.sort(key=lambda w: w.start)
    mark_emphasis(words, args.emphasize.split(","))

    style = STYLES[args.style]
    all_text = " ".join(w.text for w in words)
    args.font = c.pick_font(args.font, all_text)
    missing, suggestions, emoji = c.font_coverage(args.font, all_text)
    if missing and not args.fonts_dir:
        c.warn(f"font '{args.font}' lacks some characters ({''.join(missing[:8])}); libass will fall back to another "
               f"font for them. Fonts that cover this text: {', '.join(suggestions) or 'none found; install a Noto Sans font for this script'}.")
    if emoji:
        c.warn("emoji are not rendered in burned-in captions (libass has no color emoji); add them as stickers in your editor.")

    if args.canvas:
        cw, ch = (int(x) for x in args.canvas.lower().split("x"))
    elif args.burn and info["has_video"]:
        cw, ch = info["width"], info["height"]
    else:
        cw, ch = c.CANVAS_W, c.CANVAS_H
    ass_text, cues = build_ass(words, args, style, (cw, ch))
    out = Path(args.output) if args.output else c.default_output(media, "captions", ".ass")
    out = c.guard_output(media, out)
    out.write_text(ass_text, encoding="utf-8")
    print(f"Captions: {out}  ({len(cues)} chunks, style {args.style}, font '{args.font}', canvas {cw}x{ch})")
    if args.srt_out:
        srt = Path(args.srt_out) if isinstance(args.srt_out, str) else out.with_suffix(".srt")
        srt.write_text("".join(f"{i}\n{c.srt_time(s)} --> {c.srt_time(e)}\n{t}\n\n"
                               for i, (s, e, t) in enumerate(cues, 1)), encoding="utf-8")
        print(f"SRT: {srt}")
    if args.json_out:
        jp = Path(args.json_out) if isinstance(args.json_out, str) else out.with_suffix(".words.json")
        jp.write_text(json.dumps([{"word": w.text, "start": round(w.start, 3), "end": round(w.end, 3)} for w in words],
                                 ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Word timings: {jp}")
    if args.burn:
        if not info["has_video"]:
            c.die("--burn needs a video")
        if not c.is_vertical_916(info["width"], info["height"]) and not args.canvas:
            c.warn("burning onto a non-9:16 video; usually you burn on the final vertical export instead")
        dest = c.guard_output(media, args.burn)
        burn(media, ass_text, dest, args.fonts_dir)
        print(f"Burned: {dest}")


if __name__ == "__main__":
    main()
