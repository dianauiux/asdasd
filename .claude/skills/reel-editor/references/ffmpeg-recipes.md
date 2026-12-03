# FFmpeg recipes for edit moves the scripts don't cover

Every command here was run and checked frame by frame (FFmpeg 6.1). Paths and times are examples.

## Contents
1. Order of operations
2. Trim · 3. Punch-in zoom · 4. Slow push-in · 5. B-roll cutaway · 6. Speed change and speed ramp
7. Freeze / hold frame · 8. Transitions · 9. Hook title · 10. Logo · 11. Picture-in-picture
12. Tutorial layout (screen + face) · 13. Keyframed pan · 14. Stabilize · 15. LUT and color
16. Progress bar · 17. Joining clips from different cameras · 18. Replace audio · 19. Denoise · 20. Stills

Shared encode settings used below (high quality for intermediates; `export_reel.py` makes the final file):

```bash
ENC="-c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a aac -b:a 320k"
```

## 1. Order of operations

Picture edits first, then captions, then the final export:

1. `cut_silences.py` (jump cuts) or manual trims
2. Picture moves from this file: punch-ins, B-roll, speed, transitions, overlays
3. `captions.py` on the edited timeline (times change when you cut or speed things up)
4. `mix_audio.py` (music, SFX, loudness)
5. `export_reel.py --captions ...` (framing, burn-in, final encode)

Zooms applied after burning captions would zoom the captions too, so keep captions for the end.
Work in 9:16 already (`export_reel.py --fit crop -o vertical.mp4 --no-loudnorm`) when the moves are
designed for the vertical frame, such as punch-ins and B-roll that should fill the screen.

## 2. Trim

```bash
ffmpeg -ss 1.5 -to 6.0 -i in.mp4 $ENC out.mp4          # keep 1.5 s to 6.0 s, frame accurate (re-encodes)
```

## 3. Punch-in zoom (hides jump cuts, emphasizes a word)

A zoomed copy (115%) covers the original only during the listed ranges. `(ih-1920)*0.35` keeps the
zoom centered a little above the middle, where the eyes usually are; use `*0.5` for dead center.

```bash
ffmpeg -i vertical.mp4 -filter_complex "[0:v]split[base][zsrc];[zsrc]scale=iw*1.15:ih*1.15,crop=1080:1920:(iw-1080)/2:(ih-1920)*0.35[zoom];[base][zoom]overlay=0:0:enable='between(t,2.0,3.4)+between(t,7.5,9.0)'[v]" -map "[v]" -map 0:a $ENC punched.mp4
```

Alternate 100% and 115% across consecutive jump cuts; use 120-130% only for a single emphasis word.
On a 1080p source, zooms past about 125% start to look soft.

## 4. Slow push-in (100% to 108% across a shot)

Upscaling first removes the jitter `zoompan` otherwise shows on slow moves. Replace 13.7 with the
clip length in seconds and 30 with its frame rate.

```bash
ffmpeg -i vertical.mp4 -filter_complex "[0:v]scale=2160:3840,zoompan=z='min(1+0.08*on/(30*13.7),1.08)':d=1:x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':s=1080x1920:fps=30[v]" -map "[v]" -map 0:a $ENC pushin.mp4
```

## 5. B-roll cutaway (keep the speaker's audio)

Shows `broll.mp4` from 3.2 s to 5.4 s, filled to 9:16, while the voice continues.

```bash
ffmpeg -i vertical.mp4 -i broll.mp4 -filter_complex "[1:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,setpts=PTS-STARTPTS+3.2/TB[b];[0:v][b]overlay=eof_action=pass:enable='between(t,3.2,5.4)'[v]" -map "[v]" -map 0:a $ENC with_broll.mp4
```

For several cutaways, chain overlays: `[0:v][b1]overlay=...[t1];[t1][b2]overlay=...[v]`.

## 6. Speed change and speed ramp

Whole clip at 1.2x, pitch preserved. Keep talking heads at 1.25x or below; cutting pauses usually
does more for pace than speeding up.

```bash
ffmpeg -i in.mp4 -filter_complex "[0:v]setpts=PTS/1.2[v];[0:a]atempo=1.2[a]" -map "[v]" -map "[a]" $ENC faster.mp4
```

Ramp: normal until 4 s, 2x from 4-6 s, then normal. Good for skipping a walk or a loading screen.

```bash
ffmpeg -i in.mp4 -filter_complex "[0:v]split=3[v1][v2][v3];[0:a]asplit=3[a1][a2][a3];[v1]trim=0:4,setpts=PTS-STARTPTS[va];[a1]atrim=0:4,asetpts=PTS-STARTPTS[aa];[v2]trim=4:6,setpts=(PTS-STARTPTS)/2[vb];[a2]atrim=4:6,asetpts=PTS-STARTPTS,atempo=2[ab];[v3]trim=6,setpts=PTS-STARTPTS[vc];[a3]atrim=6,asetpts=PTS-STARTPTS[ac];[va][aa][vb][ab][vc][ac]concat=n=3:v=1:a=1[v][a]" -map "[v]" -map "[a]" $ENC ramped.mp4
```

`atempo` accepts 0.5-2.0 per instance; chain two for 4x (`atempo=2,atempo=2`), or mute the sped-up
section and let music carry it.

## 7. Hold the last frame (end card, loop point, CTA)

```bash
ffmpeg -i in.mp4 -filter_complex "[0:v]tpad=stop_mode=clone:stop_duration=1.5[v];[0:a]apad=pad_dur=1.5[a]" -map "[v]" -map "[a]" $ENC held.mp4
```

## 8. Transitions between two clips

Normalize both clips first (same size, fps, pixel format) or `xfade` fails. `offset` = length of
clip A minus the transition length. Transitions: `fade`, `smoothleft`, `slideup`, `wipeleft`,
`circleopen`, `hblur`, `zoomin` (FFmpeg 5+). Use them rarely and with motivation; a hard cut is the default.

```bash
ffmpeg -i a.mp4 -i b.mp4 -filter_complex "[0:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[a];[1:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[b];[a][b]xfade=transition=smoothleft:duration=0.3:offset=13.4[v];[0:a][1:a]acrossfade=d=0.3[aud]" -map "[v]" -map "[aud]" $ENC joined.mp4
```

## 9. Hook title for the first 2.5 seconds

Text goes in a file (`textfile` + `expansion=none` avoids escaping problems with quotes, colons and %).
Copy the font next to the command, or give its full path. `y=380` sits just under the top UI band.

```bash
printf 'Stop doing this' > hook.txt
ffmpeg -i in.mp4 -vf "drawtext=fontfile=Font.ttf:textfile=hook.txt:expansion=none:fontsize=96:fontcolor=white:borderw=8:bordercolor=black:x=(w-text_w)/2:y=380:enable='between(t,0,2.5)':alpha='min(t/0.15,1)'" -c:a copy -c:v libx264 -crf 18 -pix_fmt yuv420p titled.mp4
```

For styled or multi-line titles, an ASS file (as `captions.py` writes) gives better typography.

## 10. Your own logo, top right inside the safe zone

```bash
ffmpeg -i in.mp4 -i logo.png -filter_complex "[1:v]scale=220:-1,format=rgba,colorchannelmixer=aa=0.8[lg];[0:v][lg]overlay=W-w-150:250[v]" -map "[v]" -map 0:a $ENC logo.mp4
```

Keep logos small or skip them: a corner bug lowers the native feel and competes with the hook.

## 11. Picture-in-picture (round face cam over a screen recording)

```bash
ffmpeg -i screen.mp4 -i face.mp4 -filter_complex "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2[bg];[1:v]crop=900:900:90:300,scale=360:360,format=yuva420p,geq=lum='p(X,Y)':cb='p(X,Y)':cr='p(X,Y)':a='if(lte(hypot(X-W/2,Y-H/2),W/2),255,0)'[pip];[bg][pip]overlay=W-w-150:H-h-520:shortest=1[v]" -map "[v]" -map 0:a $ENC pip.mp4
```

Adjust `crop=` to frame the face. The circle mask (`geq`) is slow; drop that part for a square cam.

## 12. Tutorial layout: horizontal screen on top, face below

608 px (16:9 screen at full width) plus 1312 px of face cam fills 1920.

```bash
ffmpeg -i screen.mp4 -i face_vertical.mp4 -filter_complex "[0:v]scale=1080:608,setsar=1[s];[1:v]crop=1080:1312:0:304,setsar=1[c];[s][c]vstack=shortest=1[v]" -map "[v]" -map 1:a -shortest $ENC tutorial.mp4
```

When the UI text is too small at 608 px tall, crop the screen to the active area first
(`crop=1280:720:X:Y` before the scale), or zoom in fully as in recipe 13.

## 13. Keyframed pan across a horizontal shot

A 9:16 window that holds at x=300, slides to x=1000 between 3 s and 4 s, then holds. Useful for
following a subject or moving across a UI in a screen recording.

```bash
ffmpeg -i wide.mp4 -vf "crop=608:1080:x='if(lt(t,3),300,if(lt(t,4),300+(t-3)*700,1000))':y=0,scale=1080:1920:flags=lanczos,setsar=1" -c:a copy -c:v libx264 -crf 18 -pix_fmt yuv420p panned.mp4
```

For a subject that moves constantly, an editor's auto-reframe (Premiere Auto Reframe, CapCut
Auto reframe, Resolve Smart Reframe) tracks better than hand-made keyframes.

## 14. Stabilize shaky handheld footage (needs FFmpeg built with libvidstab)

```bash
ffmpeg -i shaky.mp4 -vf vidstabdetect=shakiness=5:result=transforms.trf -f null -
ffmpeg -i shaky.mp4 -vf "vidstabtransform=input=transforms.trf:smoothing=20:zoom=2,unsharp=5:5:0.6" -c:a copy -c:v libx264 -crf 18 -pix_fmt yuv420p steady.mp4
```

## 15. LUT at partial strength, and quick color fixes

```bash
# LUT at 60% (full-strength LUTs usually look overdone on phone footage)
ffmpeg -i in.mp4 -filter_complex "[0:v]format=gbrp,split[o][l];[l]lut3d=file=look.cube[g];[o][g]blend=all_mode=normal:all_opacity=0.6,format=yuv420p[v]" -map "[v]" -map 0:a $ENC graded.mp4

# gentle contrast/saturation lift with a touch of warmth
ffmpeg -i in.mp4 -vf "eq=contrast=1.05:saturation=1.08:gamma=0.98,colorbalance=rs=0.03:bs=-0.03" -c:a copy -c:v libx264 -crf 18 -pix_fmt yuv420p fixed.mp4
```

## 16. Progress bar (long tutorials and lists)

Replace 13.77 with the video length. `y=240` puts it just below the top UI band; `y=0` hides under it on some apps.

```bash
ffmpeg -i in.mp4 -f lavfi -i "color=c=white:s=1080x8:r=30" -filter_complex "[0:v][1:v]overlay=x='-W+W*t/13.77':y=240:shortest=1[v]" -map "[v]" -map 0:a $ENC progress.mp4
```

## 17. Joining clips from different cameras or apps

Normalize frame rate, size, aspect and audio format first, then concatenate.

```bash
ffmpeg -i a.mp4 -i b.mov -filter_complex "[0:v]fps=30,scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1[v0];[1:v]fps=30,scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1[v1];[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" $ENC joined.mp4
```

## 18. Replace the audio, keep the picture untouched

```bash
ffmpeg -i video.mp4 -i new_audio.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k -shortest replaced.mp4
```

## 19. Clean up grainy low-light video

```bash
ffmpeg -i in.mp4 -vf "hqdn3d=1.5:1.5:6:6" -c:a copy -c:v libx264 -crf 18 -pix_fmt yuv420p clean.mp4
```

## 20. Still frame (thumbnail, cover base, review)

```bash
ffmpeg -ss 1.2 -i in.mp4 -frames:v 1 -q:v 2 still.jpg
```

`export_reel.py --cover-at` makes a framed cover with a title plus a 3:4 grid preview, and
`contact_sheet.py` makes review grids.
