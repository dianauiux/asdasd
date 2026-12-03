# Reel Editor: a Claude skill for professional reel edits

Turns Claude into a short-form video editor for Instagram Reels, TikTok and YouTube Shorts.

- **Plan:** give it your script or idea and get a timecoded edit plan: hook, cuts, B-roll, captions, music, sound effects, cover and export settings, plus steps for your editor (CapCut, Edits, Premiere Pro, DaVinci Resolve, Final Cut Pro).
- **Review:** give it a draft and get a scorecard with the fixes ranked by how much they will help retention, with timestamps.
- **Edit:** give it the footage and it does the edit: removes pauses and filler words, reframes horizontal video to 9:16, burns in styled captions in any language, mixes music under the voice, sets loudness to -14 LUFS, and exports a platform-ready file and a cover.

## Install

**Claude app or claude.ai:** open Settings, find the Skills section (under Capabilities), choose to upload a skill, and select `reel-editor.skill`. Menu names can vary a little between app versions.

**Claude Code:** unzip the file into your skills folder, so you end up with `~/.claude/skills/reel-editor/SKILL.md`:

```bash
unzip reel-editor.skill -d ~/.claude/skills/
```

Then just ask, for example:

- "Plan the edit for this reel script. I edit in CapCut and want saves."
- "Here's my draft reel. Why is it stuck at 300 views and what should I fix first?"
- "Edit raw.mp4 into a vertical reel with bold captions from script.txt and a cover titled '3 squat mistakes'."

## Requirements

- **Plan** mode works anywhere, with nothing to install.
- **Review** and **Edit** modes run the bundled scripts, so they need Python 3.8 or newer and FFmpeg:
  - macOS: `brew install ffmpeg`
  - Windows: `winget install Gyan.FFmpeg`
  - Linux: `sudo apt install ffmpeg`
- Optional, for word-exact caption timing: `pip install faster-whisper` (it runs locally; the first run downloads a speech model). Without it, captions are timed from your script text or from an .srt file you export from your editor.

## What's inside

- `SKILL.md`: the editing playbook Claude follows (modes, principles, templates, checklist).
- `references/`: hooks and structure, pacing, captions, audio, visuals, format playbooks, platform specs, editor cheat sheets, tested FFmpeg recipes.
- `scripts/`: `analyze.py`, `contact_sheet.py`, `cut_silences.py`, `captions.py`, `mix_audio.py`, `export_reel.py`, `transcribe.py`. Each one explains itself with `--help`.

Your files stay on your machine: nothing in the scripts uploads anything.
