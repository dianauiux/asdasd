# Format playbooks

Edit recipes by reel format. Each lists length, structure, pace, captions, sound, visuals, the
ending, typical mistakes and, where it helps, the render-mode commands.

## Contents
1. Talking head (tips, opinion, education)
2. Tutorial / screen recording
3. Faceless: voiceover + B-roll
4. Montage / aesthetic / beat-synced
5. Product demo / UGC ad
6. Before and after / transformation
7. Story, day-in-the-life, vlog
8. Podcast or interview clip
9. Trend, meme, skit
10. Photo slideshow / carousel-to-reel
11. Behind the scenes / process

## 1. Talking head

- **Length:** 15-45 s; up to 60-90 s if the value holds.
- **Structure:** hook line, one line of context (or none), 2-5 points, payoff, CTA or loop.
- **Pace:** remove all pauses (`--pace tight` or `natural`); a visual change every 2-4 s through
  punch-ins, B-roll and text pops.
- **Captions:** `bold` or `karaoke` for energy, `clean` for calm expertise. One emphasized word per sentence.
- **Sound:** voice first (`--clean`), light music bed at -14 dB under the voice, ducked; a hit on the
  hook and a few pops on list items.
- **Visuals:** eyes on the upper third; alternate 100%/115% framing across jump cuts; B-roll on nouns.
- **Mistakes:** greeting or self-introduction first; one static shot for 20 s; reading-from-a-screen eyes.
- **Render:**
  `cut_silences.py raw.mp4 --pace tight -o edit/cut.mp4` → `captions.py edit/cut.mp4 --script script.txt --style bold --emphasize "..." -o edit/cut.ass`
  → `mix_audio.py edit/cut.mp4 --clean --music bed.mp3 -o edit/mix.mp4` → `export_reel.py edit/mix.mp4 --captions edit/cut.ass --fit crop --focus-x 0.5 --cover-at 0.8 --cover-title "..."`

## 2. Tutorial / screen recording

- **Length:** 30-90 s. Split longer tutorials into a series.
- **Structure:** show the result (1-2 s), the steps (one per 3-8 s, numbered), the result again, "save this".
- **Pace:** cut all waiting, speed up repetitive actions 2-4x, zoom to where the action is.
- **Captions:** `clean` or `boxed`, positioned away from the UI being shown (often `--position upper`).
  Step labels ("1/4 Auto layout") in a consistent spot.
- **Sound:** voiceover or face cam audio leveled; subtle click/typing sounds; quiet music.
- **Visuals:** screen on top + face below (recipe 12), or full-screen zoomed screen with a round
  face cam (recipe 11); UI text at least ~28 px tall on the output; cursor highlights; blur private info.
- **Mistakes:** full desktop shown tiny; dead time while something loads; steps not labeled; no final result.

## 3. Faceless: voiceover + B-roll

- **Length:** 20-60 s.
- **Structure:** a striking first image plus the hook line; each sentence gets its own shot; payoff image.
- **Pace:** a new shot every 1.5-3 s, cut on the words; music-driven rhythm.
- **Captions:** essential (there is no face to read). `bold` or `clean`, centered (`--position middle`)
  if nothing important sits there.
- **Sound:** clean, close voiceover; music more present than in talking heads (`--music-level -10`,
  `--duck medium`); ambience in the B-roll where it adds texture.
- **Visuals:** literal B-roll; consistent color across stock and phone clips; avoid generic stock clichés.
- **Mistakes:** B-roll unrelated to the words; robotic TTS voice with no pacing; one clip held too long.

## 4. Montage / aesthetic / beat-synced

- **Length:** 7-20 s (loops well), up to 30 s for travel stories.
- **Structure:** strongest shot first, build, the best moment on the drop, end on a loopable shot.
- **Pace:** cut on beats (60/BPM seconds per beat), every 2-4 beats, faster near the drop; speed ramps;
  match cuts on movement.
- **Captions:** none or `minimal`; one title or a short line of context.
- **Sound:** the music is the structure. Pick the track first, find the drop, edit around it. For
  trending audio, add it in-app (licensing and discoverability).
- **Visuals:** a consistent grade (LUT at partial strength), movement in every shot, varied shot
  sizes, and transitions that follow motion.
- **Mistakes:** cuts that ignore the beat; shots without motion; a grade that changes clip to clip.

## 5. Product demo / UGC ad

- **Length:** 15-30 s (ads), up to 45 s (organic demos).
- **Structure:** problem or result hook (product visible within 2 s), product in use, benefit
  proof (before/after, reaction, numbers), social proof, CTA.
- **Pace:** fast; a new angle every 1-2 s during the demo; slow down for the money shot.
- **Captions:** `bold` or `boxed`; benefits not features; the price/offer as a label.
- **Sound:** authentic voice (UGC feels like a friend, not an announcer); punchy SFX on reveals;
  commercial-cleared music only for brand accounts.
- **Visuals:** close-ups of the product in hands; real environments; clean, natural color. For
  paid placements, use the bigger ads safe zone (`contact_sheet.py --safe-zones meta-ads`).
- **Mistakes:** brand logo intro; feature lists; product appears late; overproduced look in a UGC slot.

## 6. Before and after / transformation

- **Length:** 8-30 s.
- **Structure:** flash of the after (or the strongest moment), the before, the process (sped up),
  the reveal timed to a music hit, an optional quick split-screen comparison.
- **Pace:** process at 4-16x or as quick cuts; hold the reveal 1.5-3 s.
- **Visuals:** identical framing and light for before and after (tripod), so only the change moves.
  A match cut or swipe on the reveal. For design work, the same screen size and zoom both times.
- **Mistakes:** different angles or lighting between before and after; a reveal too short to see.

## 7. Story, day-in-the-life, vlog

- **Length:** 30-90 s.
- **Structure:** start in the most tense or interesting moment, quick backstory, the turn, the
  resolution, the lesson or feeling.
- **Pace:** slower than tips; hold on faces during key lines; speed through travel and routine.
- **Captions:** `clean` or `boxed`; text-on-screen narration works for silent clips.
- **Sound:** natural sound (ambience, real moments) plus music that follows the emotion; music swells on the turn.
- **Visuals:** varied shots (wide, medium, detail); time-of-day continuity; consistent grade.
- **Mistakes:** chronological "and then..." from the morning alarm; no clear point; ending that just stops.

## 8. Podcast or interview clip

- **Length:** 20-60 s from one strong moment.
- **Structure:** start on the most quotable or provocative line (pull it forward if needed),
  necessary context only, the full answer, a beat after the punchline.
- **Pace:** remove pauses and crosstalk; cut to the listener's reaction for emphasis.
- **Captions:** essential; `karaoke` or `bold`. Name labels for speakers on first appearance.
- **Sound:** match the levels of both speakers (`--clean`), no music or very low music.
- **Visuals:** `--fit stack` for two speakers (one above the other), or alternate single crops on
  whoever talks. Keep crops tight enough that faces fill the frame.
- **Mistakes:** starting with the question instead of the answer; a static wide two-shot; no captions.

## 9. Trend, meme, skit

- **Length:** 6-20 s.
- **Structure:** follow the trend's format precisely, with your twist in the payoff.
- **Pace:** to the audio's timing; cuts exactly on the audio's beats or words (lip-sync).
- **Captions:** POV/text-led formats; text on screen as the setup.
- **Sound:** use the original sound in-app (that's how trends are found and credited), not baked in.
- **Mistakes:** jumping on a trend that's already stale; off-timing by a few frames (it shows).

## 10. Photo slideshow / carousel-to-reel

- **Length:** 7-20 s.
- **Structure:** the best image first; 0.5-1.5 s per image on the beat; the key message image held longer.
- **Pace:** beat-synced; slow push-ins (recipe 4) or pans keep stills alive.
- **Captions:** one line per image, or a single title; for text-heavy slides, keep each long enough
  to read (words / 3 + 0.5 s).
- **Sound:** music-led; a soft whoosh or click between slides at most.
- **Mistakes:** slides that flash by faster than they can be read; letterboxed square images
  (fill the 9:16 frame with a blur-fill or a designed background).

## 11. Behind the scenes / process

- **Length:** 10-45 s.
- **Structure:** final result tease, process highlights (fast), the satisfying final moment.
- **Pace:** timelapse and speed ramps; hold on the most satisfying actions.
- **Captions:** short labels of the steps or tools; optional.
- **Sound:** ASMR-style real sounds of the process work well, or music with natural sound mixed in.
- **Mistakes:** too long at normal speed; no payoff shot.
