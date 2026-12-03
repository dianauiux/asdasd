# Captions and on-screen text

## Contents
- Why captions matter
- Caption styles (and the captions.py presets)
- Typography: fonts, sizes, color, outline
- Placement and the safe zone
- Chunking and timing
- Accuracy and proofreading
- Titles, labels and other on-screen text
- Multilingual captions (non-Latin scripts, RTL, CJK)
- Accessibility

## Why captions matter

Many feed views start muted, so captions carry the hook, the story and the payoff for those viewers.
They also keep sound-on viewers locked in (reading plus listening holds attention), make content
accessible to deaf and hard-of-hearing people, and give platforms readable text about the topic.
Treat captions as a designed layer of the video, not a utility.

## Caption styles

| Style | Look | Best for | captions.py |
|---|---|---|---|
| Word-highlight, bold | 1-3 words, caps, the spoken word in an accent color, pop-in | Tips, motivation, high energy | `--style bold` |
| Karaoke | 2-4 words, sentence case, spoken word colored | Talking heads that want energy without shouting | `--style karaoke` |
| Clean phrases | 3-6 words, sentence case, soft shadow | Education, personal brand, B2B | `--style clean` |
| Boxed | Text on a semi-opaque box | Busy or bright backgrounds, tutorials | `--style boxed` |
| Minimal lower-third | Small, subtle, bottom-center inside the safe zone | Cinematic, aesthetic, documentary | `--style minimal` |

Pick one style per reel and keep it consistent. Brand colors replace the defaults with `--color`,
`--highlight` and `--box-color`.

## Typography

- **Fonts:** heavy, wide-aperture sans-serifs read best on phones: Montserrat (Bold/ExtraBold),
  Inter (Bold/ExtraBold), Poppins, Roboto, Arial Black, Helvetica Neue Bold; condensed display faces
  (Bebas Neue, Anton) for titles. Avoid thin weights, scripts and decorative fonts for captions.
- **Size** at 1080 px wide: captions 64-90 px (`bold` default 88, `clean` 64), titles 90-130 px.
  If you can't read it with the phone at arm's length, it's too small.
- **Line length:** one line where possible, two at most. The usable width inside the side margins
  is about 800 px; `captions.py` breaks lines by estimated width.
- **Color:** white text with a black outline (5-8 px) is readable on anything. One accent color for
  emphasis (yellow #FFD400 is the classic; a brand color works if it contrasts with the footage).
  Never rely on color alone to carry meaning.
- **Busy backgrounds:** switch to a box (`boxed`) or add shadow rather than thickening the outline
  until letters fill in.
- **Case:** caps read as louder and suit 1-3 word chunks; sentence case reads faster for longer chunks.
- **Emojis:** optional in bold styles, at most one per chunk, never in clean or corporate looks.
  Burned-in captions made with libass can't render color emoji; add emoji as stickers in an editor.

## Placement and the safe zone

On a 1080x1920 frame, platform UI covers roughly: top 240 px (status, tabs, search), bottom 480 px
(username, caption, audio, sometimes a CTA button) and right 140 px (like, comment, share, profile).
Paid placements cover more (Meta recommends keeping about 14% top, 35% bottom and 6% sides clear for ads).

- **Default caption position:** lower-middle, with the bottom of the text block about 600 px above
  the bottom edge (`--position lower`). That clears the UI and usually sits below a talking head's chin.
- **Move it** when it covers the subject's mouth, a product, or on-screen UI in a tutorial: `--position
  upper` (top of the text at about 300 px), `middle`, or an exact `--y`.
- Keep the same position all the way through, except for deliberate one-off moments.
- Titles and labels go in the upper part of the safe area (about 300-600 px from the top).
- Check with `contact_sheet.py --safe-zones` and look at the frames.

## Chunking and timing

- Break at phrase boundaries: punctuation, natural pauses, and before function words. Avoid ending a
  chunk or line on "the / a / with / your / and" (`captions.py` penalizes that).
- Words per chunk: 1-3 bold, 2-4 karaoke, 3-6 clean. Avoid a lone word stranded at the end of a sentence.
- A chunk appears with its first word (or 1-2 frames before) and stays until the next chunk, unless
  there is a pause of more than about 0.3 s, then it clears.
- Minimum time on screen about 0.4 s; maximum reading speed about 3-4 words per second (15-20
  characters per second). Faster speech needs smaller chunks, not tinier text.
- Emphasize one keyword per sentence: the number, the promise, the twist (`--emphasize`).
- Keep captions in sync after every timeline change: re-run captions after cuts or speed changes
  (`cut_silences.py --words` writes remapped word timings for this).

## Accuracy

- Proofread names, brands, jargon, numbers and slang. ASR mishears exactly these, and one wrong
  word looks careless. `transcribe.py --prompt "Names, Jargon"` helps; it also lists low-confidence words.
- Keep the speaker's language and wording; don't translate or paraphrase unless asked.
- Captions should match the audio. Light cleanup (dropping "um", fixing a stumble) is fine;
  rewriting what was said is not.
- Bilingual reels: primary language large, the second smaller underneath, or separate exports per language.

## Titles, labels and other text

- **Hook title:** 0-3 s, 7 words or fewer, upper safe area, large. It should add to the spoken hook, not repeat it.
- **Reading-time rule:** words / 3 + 0.5 s, minimum 1.5 s, for anything the viewer must read.
- **Labels and counters:** "Step 2/4", "Mistake #1", tool names, prices. Same position each time.
- **Animation:** pop/scale-in over 4-6 frames or a 3-5 frame fade. Pick one entrance and reuse it.
  Avoid spinning, bouncing and typewriter effects except where they mean something (typewriter for code).
- **CTA text:** the last 1.5-3 s, short ("Save this for later", "Comment GUIDE"), inside the safe zone.

## Multilingual captions

- **Font coverage:** the font must contain the script's glyphs, or captions show boxes or switch to
  a fallback font mid-word. Families with wide coverage: Noto Sans (Noto Sans Armenian, Arabic,
  Devanagari, Hebrew, Thai, JP/KR/SC...), Montserrat (Latin, Cyrillic; Montserrat Armenian is a
  separate family), Inter and Roboto (Latin, Greek, Cyrillic), DejaVu Sans (broad fallback).
  `captions.py` checks coverage, warns, and picks a covering font automatically when `--font` isn't given.
  Pass brand font files with `--fonts-dir`.
- **Case:** caps only make sense for scripts with case (Latin, Cyrillic, Greek, Armenian); other
  scripts are unaffected by `--style bold` uppercasing.
- **Punctuation:** sentence ends differ (Armenian ։, Arabic ؟, Devanagari ।, CJK 。). `captions.py`
  recognizes these when splitting phrases.
- **Right-to-left** (Arabic, Hebrew, Persian, Urdu): libass shapes and orders RTL text correctly;
  proofread line breaks with a native reader.
- **CJK:** no spaces between words; chunks are split by character. Use about 8-12 characters per line.
- **Longer words** (German, Finnish, Armenian, Russian) need smaller sizes or fewer words per chunk.
- **Reading speed** varies by language; when in doubt, use shorter chunks.

## Accessibility

- Contrast of at least 4.5:1 between text and what's behind it (outline, shadow or box guarantees it).
- No flashing text or strobing faster than 3 flashes per second.
- Captions for every spoken word that matters, including the CTA.
- Where a platform supports uploaded captions (YouTube SRT, auto-captions elsewhere), add them in
  addition to burned-in text: they help search and screen readers (`captions.py --srt-out`).
