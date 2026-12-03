# Platform specs (checked mid-2026)

Limits and features change often. When a decision depends on an exact current number (maximum
length, a monetization rule), say it was last checked mid-2026 and suggest verifying in the app.

## Contents
- Universal export spec
- Platform table
- Safe zones
- Covers and thumbnails
- Upload practices
- Platform notes that affect the edit

## Universal export spec (works everywhere)

| Setting | Value |
|---|---|
| Frame | 1080x1920, 9:16 (2160x3840 if you shot 4K and want maximum sharpness) |
| Frame rate | Keep the source rate (24, 25, 30 or 60), constant. Don't mix 25 and 30 fps clips without conforming |
| Video codec | H.264 High profile, yuv420p, MP4 container with faststart (HEVC is accepted by most apps, H.264 is the safest) |
| Bitrate | CRF 17-20, or 10-16 Mbps at 1080p; 35-45 Mbps at 4K. Platforms re-encode, so feed them quality |
| Color | SDR, Rec.709, tagged. Convert phone HDR to SDR unless you deliberately deliver HDR |
| Audio | AAC-LC, 48 kHz, stereo, 256-320 kbps |
| Loudness | -14 LUFS integrated, true peak at or below -1 dBTP |

`export_reel.py` produces exactly this and prints a QC line.

## Platform table

| | Instagram Reels | TikTok | YouTube Shorts | Facebook Reels | LinkedIn video |
|---|---|---|---|---|---|
| Aspect | 9:16 | 9:16 | 9:16 (1:1 allowed) | 9:16 | 9:16, 4:5, 1:1, 16:9 |
| Max length | ~3 min | ~10 min in-app; longer via upload for many accounts | ~3 min | Cross-posted reels follow Instagram; Facebook itself treats most video as reels | ~10 min (up to 15 on desktop) |
| Sweet spot | 15-60 s | 15-60 s (longer for monetized storytelling) | 20-60 s | 15-60 s | 30-90 s |
| Grid / cover crop | 3:4 profile grid | about 3:4 profile grid | frame picked in app | follows Instagram cross-post | feed preview; keep key content in the center 4:5 |
| Notes | Trial Reels test with non-followers first; Edits app exports without watermark | Business accounts: Commercial Music Library only; on-screen text and speech help search | Shorts over 1 min with a Content ID music claim can be blocked worldwide | Cross-post from Instagram | Most watch muted at work: captions are mandatory; professional tone |

## Safe zones (1080x1920)

Approximate areas covered by platform UI on organic posts:

| Platform | Top | Bottom | Right | Left |
|---|---|---|---|---|
| Universal (use this when cross-posting) | 240 px | 480 px | 140 px | 64 px |
| Instagram Reels | ~220 | ~420 | ~130 | ~40 |
| TikTok | ~160 | ~470 | ~140 | ~40 |
| YouTube Shorts | ~150 | ~480 | ~160 | ~40 |
| Meta paid ads (Reels placements) | 14% (~270) | 35% (~670) | 6% (~65) | 6% (~65) |

The universal box leaves a clear area of about 876x1200 px (x 64-940, y 240-1440). Faces, captions,
titles, products and CTAs belong inside it. Overlays move with app versions and screen shapes, so
preview in the app's draft screen before posting. `contact_sheet.py --safe-zones <platform>` shades these areas.

## Covers and thumbnails

- Pick a frame with a clear face or the result, plus a 3-6 word title, large (100+ px) and high contrast.
- Instagram shows covers cropped to 3:4 (1080x1440 from the center) on the profile grid; some
  surfaces crop to 1:1. Keeping the title and face within the center square (y 420-1500) is safe for both.
- Use one cover template (font, color, position) across posts for a coherent grid.
- The first frame matters even with a custom cover: in the feed, autoplay starts on frame 1.
- `export_reel.py --cover-at 1.2 --cover-title "..."` writes the cover plus a 3:4 preview crop.

## Upload practices

- Upload the original export through the official app or website. Messaging apps (WhatsApp,
  Telegram as media, some cloud previews) recompress video; send as a file or use AirDrop or a cloud
  drive's original download.
- Turn on the app's high-quality upload option where there is one (Instagram: Settings → Data usage
  and media quality → Upload at highest quality).
- Don't re-post files downloaded from another platform; the watermark and recompression both hurt.
- Don't add in-app auto captions on top of burned-in captions (double text). Pick one.
- Put searchable keywords in the post caption and in on-screen text; platforms read both.
- After posting, check the cover, the first frame and caption placement in the real feed.

## Platform notes that affect the edit

- **Instagram:** reels are ranked partly on watch time, rewatches, shares and saves; loops and tight
  edits help. Trial Reels (professional accounts) let you test two edits of the same idea on
  non-followers. Original content is favored over reposts.
- **TikTok:** fast-moving culture; sounds and trends matter. Use the in-app sound for trend formats.
  Longer videos can be worth it for creators in monetization programs that require a minimum length
  (rules change; check the current program terms).
- **YouTube Shorts:** a Short can link to a related long video; use it to send viewers deeper.
  Music claims matter more here for Shorts over a minute.
- **LinkedIn:** captions are essential; a calmer, clean style fits better; 4:5 crops show more
  of the frame in the desktop feed.
- **Cross-posting the same file:** use the universal safe zone, no platform-specific stickers or
  watermarks, and music licensed everywhere you post (or add sound per platform in-app).
