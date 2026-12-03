# Visuals, framing and color

## Contents
- Framing for 9:16
- Reframing horizontal footage
- Color: correct, then grade
- HDR footage from phones
- Screen recordings
- Graphics and overlays
- Transitions
- Stabilization, sharpness, noise
- Visual mistakes that cost views

## Framing for 9:16

- **Eyes on the upper-third line**, about 640 px from the top of 1920, centered or slightly left
  (the right edge holds the like/comment buttons).
- **Headroom:** small. Cropping the top of the head slightly is better than empty space above it.
- **Shot sizes:** medium close-up (chest up) for talking heads; close-ups for emphasis and reactions;
  wides only to establish a place, briefly.
- **Gestures and props** must stay inside the frame and the safe zone; vertical frames are narrow.
- **Fill the frame.** Black bars and tiny centered horizontal video look unedited.
- **Two people:** stack them (top/bottom), alternate between single crops, or shoot vertically closer together.

## Reframing horizontal footage

| Method | When | `export_reel.py` |
|---|---|---|
| Crop around the subject | One person or object, fairly static | `--fit crop --focus-x 0.45` (look at a contact sheet to set it) |
| Keyframed pan / auto-reframe | Subject moves across the frame | Recipe 13 in ffmpeg-recipes.md, or an editor's auto-reframe |
| Stack two crops | Podcasts and interviews, two people side by side | `--fit stack --stack-x 0.27,0.73` |
| Screen + face stack | Tutorials | Recipe 12 |
| Blur-fill | Wide content that can't be cropped (landscapes, a whole slide) | `--fit blur` |
| Letterbox | Almost never for reels | `--fit pad` |

A 1920x1080 source cropped to 9:16 gives only 608x1080 of real pixels, upscaled 1.78x, so it will
look softer. Shoot vertical, or shoot 4K horizontal if you plan to crop.

## Color: correct, then grade

1. **Correct** each clip: white balance (neutral whites and true skin), exposure (faces bright but not
   clipped), contrast. Match clips from different cameras or times of day to each other.
2. **Grade** the whole piece with one look, applied lightly (LUTs at 30-60% strength; recipe 15).
3. **Skin tones** are the reference: oversaturated or green/magenta skin is the most visible color error.
4. Keep consistency within a reel more than any particular style; a mismatched clip looks like a mistake.

## HDR footage from phones

Recent iPhones and many Android phones record HDR (HLG or Dolby Vision) by default. Mixed with SDR
clips, or viewed on a non-HDR screen, it can look washed out, overly bright or shifted in color, and
platform handling varies. Unless you are deliberately delivering HDR, convert to SDR Rec.709:
`export_reel.py` does it automatically (`analyze.py` flags HDR sources). In-camera, the fix is to turn
off HDR video recording for social work.

## Screen recordings

- Record at the highest resolution; hide notifications, bookmarks, personal data and other tabs.
- Zoom in on the active area so interface text is at least about 28 px tall on the 1080-wide output
  (crop 150-250% around the cursor or the panel in use).
- Cut all waiting: loading, rendering, long typing (speed it up instead), cursor wandering.
- Make the cursor easy to follow (larger cursor, click highlights) and move it deliberately.
- Blur or crop out emails, API keys, client names and anything private before export.
- Captions go where they don't cover the UI being demonstrated (often `--position upper` or a box).

## Graphics and overlays

- One template: font family, accent color(s), corner radius, animation style. Reuse it every time;
  consistency reads as professional and as a recognizable brand.
- Arrows, circles and highlight boxes point at what matters for 1-2 s, then disappear.
- Numbers and short labels beat sentences on screen.
- Logos: small, inside the safe zone, or not at all (native-feeling content performs better).
- Progress bars and step counters help on longer tutorials and lists.

## Transitions

Default to hard cuts. Add a transition only when it means something:
- Whip pan or whoosh: moving between places or ideas with energy (motion-matched).
- Match cut: before/after, same pose in a different place, object to object.
- Mask or object wipe: a person or object passing the lens reveals the next shot.
- Zoom transition: diving into a detail.
- Dissolve: time passing, dreamy montage.

Overused or decorative transitions (spins, 3D cubes, glitch on every cut) date an edit immediately.

## Stabilization, sharpness, noise

- Stabilize handheld walk-and-talk lightly (recipe 14 or the editor's stabilizer); heavy
  stabilization warps faces. A locked-off phone on a tripod needs none.
- Light sharpening after heavy scaling helps; oversharpening adds halos.
- Low-light grain: gentle denoise (recipe 19) before grading; better light next time.

## Visual mistakes that cost views

- Another platform's watermark (for example a downloaded TikTok re-posted to Reels): platforms
  deprioritize visibly recycled content. Export the clean original.
- Low resolution or a re-compressed screen capture of a video.
- Text or faces under the platform UI.
- Black bars, tiny centered horizontal video.
- A dark or murky first frame.
- Unmatched color between clips, and HDR clips that look washed out.
