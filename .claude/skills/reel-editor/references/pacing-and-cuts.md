# Pacing and cuts

## Contents
- Cut types and when to use them
- Removing dead air
- Jump cuts and punch-ins
- Rhythm targets by style
- Cutting to music (beat math)
- B-roll rules
- Speed changes
- Pattern interrupts
- Common pacing mistakes

## Cut types

| Cut | What | Use it for |
|---|---|---|
| Hard cut | Straight cut | The default. Most reel cuts should be invisible hard cuts |
| Jump cut | Same framing, time removed | Tightening a talking head; hide or embrace it (see below) |
| Punch-in | Same shot, scaled 110-130% | Hiding jump cuts, emphasizing a word, adding energy |
| J-cut | Next shot's audio starts before its picture | Smooth scene changes; pulls the viewer forward |
| L-cut | Current audio continues over the next picture | Showing B-roll while the speaker finishes a thought |
| Cutaway / B-roll | Different picture over continuing audio | Illustrating words, covering edits, adding information |
| Match cut | Shape, motion or framing matches across the cut | Transformations, transitions with style, "same pose, new place" |
| Smash cut | Abrupt jump to a contrasting moment, often louder | Comedy, reveals, result-first hooks |
| Speed ramp | Speed changes within a shot | Movement transitions, skipping boring parts with style |
| Dissolve | Cross-fade | Rare: passage of time or dreamy montage. Not between sentences |

## Removing dead air

Professional talking-head edits keep almost no silence.

- Remove pauses longer than about 0.3 s (tight), 0.45 s (natural) or 0.7 s (loose, emotional).
- Keep 0.06-0.18 s of audio around each phrase so consonants aren't clipped. Gaps left between
  phrases end up around 0.1-0.35 s.
- Cut filler words (um, uh, like, you know, so, basically) when they sit at a phrase boundary; leave
  them when cutting would break a word or the rhythm.
- False starts and retakes: keep the last complete take of a line; it is usually the best one.
- Breaths: reduce (cut most, keep one before an important line), so it doesn't sound robotic.
- Leave space on purpose: 0.3-0.5 s after a punchline, a surprising number or an emotional beat.

`cut_silences.py` does this with `--pace tight|natural|loose`, plus filler words when given word
timestamps (`--words ... --remove-fillers`).

## Jump cuts and punch-ins

Jump cuts are accepted in reels, but small position shifts across a cut read as a glitch. Either:

- **Hide** them by alternating framing: 100%, then 115%, then 100%... (recipe in ffmpeg-recipes.md §3).
  Keep the eyes on the same horizontal line across scales.
- **Embrace** them: bold style, fast cadence, the cut itself becomes the rhythm.

Punch-in values: 105-110% subtle, 115% standard, 120-130% emphasis (one word or reaction). A 4K
source can punch in to 200% at 1080p output cleanly; a 1080p source starts softening past ~125%.
Ease slow push-ins (100% to 108% over a few seconds) for emotional or serious moments.

## Rhythm targets by style

"A visual change" means any of: cut, punch-in, B-roll, graphic, text pop, angle change.

| Style | Visual change every | Notes |
|---|---|---|
| Bold / high energy | 1.5-3 s | Vary between 1 and 4 s; a perfectly regular beat feels mechanical |
| Clean / educational | 3-4 s | Let diagrams and screens breathe long enough to read |
| Cinematic | on the beat, 2-4 beats | Shots end on motion; holds on the most beautiful frames |
| Story / emotional | 3-6 s | Hold on faces during the key line; speed up the backstory |
| Tutorial | as the action requires | Cut all waiting (loading, typing long strings, cursor wandering) |

Change pace within a reel: fast through setup and lists, slower on the key line, fast again into
the payoff. The contrast is what makes the slow moment land.

## Cutting to music

- Seconds per beat = 60 / BPM. Frames per beat at 30 fps = 1800 / BPM.
  - 100 BPM = 0.6 s = 18 frames · 120 BPM = 0.5 s = 15 frames · 128 BPM = 0.469 s ≈ 14 frames
- Cut on downbeats (beat 1 of a bar) for big changes and every 2 or 4 beats for steady montage.
  Save cuts on every beat for peaks.
- Cut 1-2 frames before the beat for the picture to feel exactly on it (the eye registers a cut
  slightly late).
- Align the music drop or chorus with the reveal or payoff. Find the drop first, then build the
  edit backwards from it.
- Trim music on bar lines (4 beats) so loops and endings sound natural; end on a musical button or
  ending rather than a fade if you can.
- Most editors can mark beats automatically (CapCut "Beats", Premiere "Remix", Resolve markers).

## B-roll rules

- Literal beats clever: show the noun or verb being said, at the moment it is said.
- Cut in on the word, hold 1-3 s, cut out before the speaker's next key line (faces build trust;
  don't hide them during the most important sentences).
- Keep the A-roll audio running under B-roll (L-cut); duck it only if the B-roll has its own sound
  worth hearing.
- Close-ups and details (hands, screens, products, textures) cut together better than wide shots.
- Screen recordings count as B-roll; zoom into the relevant area so the text is legible on a phone.
- Stock footage is the last resort; generic stock reads as filler. Your own phone B-roll beats it.
- Match motion direction across cuts (subject moving left to right keeps moving left to right).

## Speed changes

- Whole talking-head clips: at most 1.1-1.25x with pitch preserved; above that, voices sound
  unnatural. Removing pauses is the better first move.
- Process footage (cooking, building, design work): 2-8x with music, or a timelapse; mute or duck
  the sped-up audio.
- Speed ramps: ramp up into a movement and back down into the landing for energetic transitions.
- Slow motion needs footage shot at 60 fps or more; slowing 30 fps footage stutters.

## Pattern interrupts

Zoom or punch-in · cut to B-roll · on-screen graphic, emoji or sticker · text pop-up of a key word ·
sound effect · camera angle change · location change · freeze frame with a callout · split screen ·
quick reaction shot · color flash or brief black-and-white for a "flashback".

Use them to reset attention at the moments viewers tend to leave (after the hook, between list items,
before the payoff), and vary them. The same interrupt on a fixed timer becomes background noise.

## Common pacing mistakes

- Equal-length shots for the whole reel (monotone rhythm).
- Cutting mid-word or clipping the first consonant (keep 0.06 s or more of padding).
- Clicks at cuts: add 5-10 ms audio fades at each edit (`cut_silences.py` does).
- Flash frames: one or two stray frames left between cuts. Scrub every cut, or run `analyze.py`
  (black flashes) and a contact sheet.
- Transitions on every cut. They slow the edit down and look dated; motivate each one.
- A slow last 10%: the edit is tight until the CTA, then it relaxes. Keep the ending as tight as the start.
- Cutting the breathing room after the key line, so nothing lands.
