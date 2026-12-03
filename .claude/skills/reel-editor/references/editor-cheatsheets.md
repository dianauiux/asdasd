# Doing the moves in common editors

Feature names and menus move between versions, so name the technique first and the feature second.
If the person's version differs, describe what to look for ("the transcript panel", "the keyframe
diamond") rather than insisting on a menu path. Paid-only features are marked.

## Contents
- CapCut (desktop and mobile)
- Edits (Instagram's editor)
- Premiere Pro
- DaVinci Resolve
- Final Cut Pro
- Connected editors (AI automation)
- Universal export settings to type in

## CapCut

| Move | How |
|---|---|
| Vertical project | Ratio 9:16 |
| Cut pauses and filler words | Transcript / text-based editing: delete words, remove pauses and fillers (desktop; availability varies by region and version) |
| Auto captions | Text → Auto captions; pick a caption template; use keyword highlight if offered; proofread every line |
| Punch-in | Keyframe the clip's Scale (100% → 115%) at a cut, or split the clip and scale the second half |
| B-roll | Overlay (mobile) or a clip on the track above (desktop); keep the main audio |
| Beat sync | Select the music → Beats (auto markers), then snap cuts to markers |
| Speed ramp | Speed → Curve |
| Voice | Enhance voice, Reduce noise; Normalize loudness (desktop) |
| Music under voice | Lower the music volume, or keyframe its volume down under speech (ducking options vary by version) |
| Auto reframe | Auto reframe (follows the subject when converting 16:9 to 9:16) |
| Color | Adjust (basic, HSL, curves); filters at low intensity |
| Export | 1080p, 30 fps (or source), bitrate Higher/Recommended, H.264, MP4 |

Watch-outs: remove the CapCut end clip if added; templates, effects and music from CapCut's library
may not be cleared for commercial or business use; check before brand work.

## Edits (Instagram's editor app)

Mobile app from Meta built for Reels; exports without a watermark and posts straight to Instagram and
Facebook.

| Move | How |
|---|---|
| Cuts and trims | Timeline split/trim; record or import multiple takes |
| Captions | Auto captions with styles; proofread |
| Punch-in / motion | Keyframes on scale and position |
| Cutout, green screen | Cutout to isolate a person or object; green screen backgrounds |
| Voice | Voice enhancement / noise reduction |
| Sound effects and music | Built-in library; Instagram's licensed audio |
| Insights | Post-performance data inside the app, useful for comparing edit styles |

Good fit when the person edits on a phone and posts to Instagram anyway.

## Premiere Pro

| Move | How |
|---|---|
| Vertical project | Sequence 1080x1920, or Auto Reframe Sequence from a 16:9 sequence |
| Cut pauses and fillers | Text-Based Editing: transcribe, then delete pauses and filler words from the transcript |
| Captions | Transcribe → Create captions; style the caption track (font, size, background, position) |
| Punch-in | Effect Controls → Scale keyframes, or an adjustment layer scaled to 115% over the cut |
| B-roll | V2 track above the speaker; J/L cuts with the linked audio |
| Voice | Essential Sound → Dialogue → Enhance Speech (use partial strength), Loudness Auto-Match |
| Music under voice | Essential Sound → Music → Ducking (generates keyframes); Remix tool to fit length to the edit |
| Color | Lumetri: Auto, Color Match, Creative looks at reduced intensity |
| Loudness at export | Export → Effects → Loudness Normalization, ITU BS.1770, target -14 LUFS, true peak -1 |
| Export | H.264, 1080x1920, match frame rate, VBR 12-16 Mbps, AAC 320 kbps 48 kHz |

## DaVinci Resolve

| Move | How |
|---|---|
| Vertical project | Timeline settings: 1080x1920 (vertical resolution) |
| Reframe 16:9 | Smart Reframe (Studio), or manual Transform keyframes |
| Cut pauses | Transcribe audio and edit by text, using silence detection where available (recent versions, some features Studio) |
| Captions | Create Subtitles from Audio (Studio); style the subtitle track |
| Punch-in | Inspector → Zoom keyframes, or Dynamic Zoom |
| Voice | Fairlight: Voice Isolation (Studio), Dialogue Leveler, EQ, compressor |
| Music under voice | Compressor with sidechain from the dialogue track, or volume keyframes |
| Color | Color page: match clips, LUTs at partial key output, Magic Mask (Studio) |
| Loudness | Deliver → Normalize Audio to -14 LUFS (or check with the Fairlight loudness meter) |
| Export | Deliver: H.264, 1080x1920, restrict bitrate to ~16,000 kb/s, AAC 320 kbps |

## Final Cut Pro

| Move | How |
|---|---|
| Vertical project | Custom 1080x1920 project; Smart Conform reframes 16:9 clips automatically |
| Captions | Transcribe to Captions (recent versions, on-device); style captions in the inspector |
| Punch-in | Video Animation → Transform Scale keyframes |
| Masking | Magnetic Mask (recent versions) for isolating a person |
| Voice | Voice Isolation, Loudness, EQ in the audio inspector |
| Music under voice | Volume keyframes, or range-select under dialogue and lower |
| Export | Share → Master File or a custom H.264 preset at 1080x1920 |

## Connected editors (AI automation)

Some editors can be driven by an AI agent through an automation server or MCP connection; for
example, the Edits app on Apple-silicon Macs offers one for Claude Code. When such tools are
available in the session, apply the blueprint through them (cuts, captions, pause removal),
announce each change, and confirm before anything destructive. Never ask the person to share secret
keys in chat; setup steps belong in their terminal.

## Universal export settings to type in

Resolution 1080x1920 · frame rate = source (constant) · H.264 High · 10-16 Mbps (or the "high"
quality preset) · AAC 48 kHz 320 kbps stereo · -14 LUFS, -1 dBTP · MP4.
