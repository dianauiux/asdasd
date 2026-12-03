# Audio: voice, music, sound effects, loudness

## Contents
- Priorities
- Loudness targets
- Voice treatment
- Music: choosing, licensing, editing, levels
- Ducking
- Sound effects
- Silence and room tone
- Fixing common problems
- Final listening check

## Priorities

1. Every word intelligible on a phone speaker.
2. Consistent level from the first second to the last (no jumps between clips).
3. Music that sets the mood without competing with the voice.
4. Sound effects that add energy at chosen moments, never on every cut.

Viewers forgive average video far more than bad audio. Fix audio before color.

## Loudness targets

- **Integrated loudness:** -14 LUFS for the finished reel (accept -15 to -13). Quieter reels sound
  weak next to others in the feed; much louder ones get turned down by the platform and may distort.
- **True peak:** at or below -1 dBTP, so platform transcoding doesn't clip.
- **Voice vs music:** music about 14 dB under the voice in pauses, about 20-25 dB under during speech
  (ducked).
- **Measure, don't guess:** `analyze.py` reports LUFS and true peak; `mix_audio.py` and
  `export_reel.py` land the mix on target with a static gain plus a peak limiter (no pumping).

## Voice treatment

Apply gently and in this order; each step solves one problem:

| Step | Purpose | Typical setting | FFmpeg |
|---|---|---|---|
| High-pass | Remove rumble, handling noise, AC hum lows | 70-100 Hz | `highpass=f=80` |
| Noise reduction | Lower steady background noise | Gentle, 6-12 dB | `afftdn=nr=10:nf=-45:tn=1` |
| De-ess | Tame harsh S sounds | Only if needed | `deesser` |
| EQ | Clarity: cut mud, add presence | -2 dB at 250-400 Hz, +2 dB at 3-5 kHz | `equalizer=f=300:t=q:w=1:g=-2` |
| Compression | Even out loud and soft words | 3:1, 3-6 dB of reduction | `acompressor=threshold=-20dB:ratio=3:attack=8:release=150:makeup=2` |
| Level + limit | Hit loudness, stop peaks | -14 LUFS, -1 dBTP | `mix_audio.py` / `export_reel.py` |

`mix_audio.py --clean` applies the high-pass, noise reduction and compression steps. Over-processing
(metallic, underwater, or pumping sound) is worse than a little noise; if noise reduction makes the
voice sound processed, back it off.

Editors have one-button versions: CapCut "Enhance voice" / "Reduce noise", Premiere "Enhance Speech",
Resolve "Voice Isolation" (Studio), Final Cut "Voice Isolation", Edits voice enhancement. Use them at
partial strength (50-80%) for a natural sound.

## Music

**Choosing**
- Match the energy of the edit: tempo around the pace you want (90-110 BPM calm, 115-130 energetic).
- Instrumental under speech; vocals in the music fight the voice for attention.
- One track per reel. Find the section (drop, chorus, clean bar) that fits, rather than starting at 0:00.

**Licensing**
- Personal/creator accounts: music added inside the app (Instagram, TikTok, YouTube) is licensed
  for use there, and trending audio can help discovery.
- Business accounts and brands: only commercially cleared libraries (Meta Sound Collection, TikTok
  Commercial Music Library, YouTube Audio Library, or a paid royalty-free license that covers social).
- Popular songs baked into an exported file can get muted, blocked, demonetized, or (on YouTube
  Shorts over one minute) blocked globally when a Content ID claim hits.
- Practical pattern: export with your licensed bed (or no music), and add trending audio in-app at a
  low level if you want it.

**Editing music**
- Cut on bar lines (every 4 beats) and crossfade 20-50 ms at the joins.
- Land the drop or a musical accent on the reveal or payoff.
- End on a natural musical ending or button; if you must fade, fade over 1-2 s on the last bar.
- Extend or shorten tracks with an editor's remix tool (Premiere "Remix") or by looping whole bars.

## Ducking

Ducking automatically lowers the music while someone speaks.

`mix_audio.py` levels the voice first, then uses a sidechain compressor:

| `--duck` | Music under speech | Use |
|---|---|---|
| light | about 4 dB lower | music-forward edits, short voice lines |
| medium (default) | about 8 dB lower | most talking-head reels |
| strong | about 14 dB lower | dense information, fast talkers, busy music |

Raise the music between sentences and in the intro/outro, which the ducker does on its own
(release about 350 ms, so it doesn't pump between words). If the music still distracts, lower
`--music-level` (for example -18) rather than ducking harder.

## Sound effects

| Moment | Sound | Level |
|---|---|---|
| Hook / first frame | Impact, hit, record scratch, riser ending on frame 1 | Noticeable but under the voice |
| Text pop / emoji / sticker | Pop, click, soft blip | Subtle |
| Transition, whip, fast zoom | Whoosh, swish | Short, timed to the motion |
| Reveal / result | Riser into a hit, shimmer | Build under the line before it |
| UI / tutorial actions | Mouse click, keyboard, UI tap | Quiet, realistic |
| Mistake / wrong way | Buzzer, error tone | Short; don't overdo comedy sounds |
| List items | Same subtle tick for each item | Consistent sound = consistent structure |

Rules: sync to the exact frame of the visual event; vary the sounds; keep them 10-20 dB under the
voice; skip them on most cuts. `mix_audio.py --sfx file@seconds[@gainDB]` places them with
peak-normalized levels.

## Silence and room tone

- Deliberate silence (0.3-1 s) before a key line or reveal is powerful.
- Unintended digital silence (a dropout between clips) sounds broken. Fill gaps with room tone,
  ambience or the music bed.
- Removing every breath can sound robotic; keep a few before important lines.

## Fixing common problems

| Problem | Fix |
|---|---|
| Echoey room | Noise/reverb reduction (editor "voice isolation"), then re-record closer to the mic or with soft furnishings next time |
| Constant hiss or fan | `afftdn` (gentle) or an editor's noise reduction |
| Mains hum (50/60 Hz) | Notch filters: `bandreject=f=50:width_type=h:w=4` (or 60), plus harmonics if needed |
| Wind | High-pass at 100-150 Hz; cover the mic next time |
| Clipping (distorted peaks) | Can't be fully undone; reduce level, soften with a de-clipper, re-record if bad |
| Level jumps between clips | Level each clip to the same loudness before mixing, then normalize the whole |
| Mouth clicks | De-click in an editor, or cut them in silence |
| Voice too quiet against music | Lower the music (`--music-level`), duck stronger, or EQ a dip in the music at 2-4 kHz |

## Final listening check

Listen once on phone speakers and once on earbuds: every word clear, no sudden jumps, music never
louder than the voice, no clicks at cuts, the ending not cut off mid-sound.
