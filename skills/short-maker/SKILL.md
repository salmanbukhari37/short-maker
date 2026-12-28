---
name: short-maker
description: Edit a finished vertical Short (YouTube Shorts, Reels, TikTok) and its thumbnail from a folder holding a video clip and voice lines, using the shortmaker command. Use when the user wants to make or edit a Short, add voice lines, captions, slow motion or sound effects to a clip, or make a thumbnail for it.
license: MIT
compatibility: Needs Python 3.10+, ffmpeg, and the shortmaker command. Works on local files.
---

# Short Maker

The `shortmaker` command does all the editing. Your job is to look at the clip, write a small `short.json`, and run the
commands. Do not write your own ffmpeg or Python code for a Short.

## Setup

Run `shortmaker doctor`. If the command is missing, tell the user it needs installing and, once they agree, run
`pip install git+https://github.com/salmanbukhari37/short-maker`. If ffmpeg is missing, point them to the README.

## Workflow

The user's folder holds the clip, with voice files beside it or in `audio/`.

1. `shortmaker scan "<folder>"` lists clips and numbered voice lines, drafts `short.json`, and builds `_sm/sheet_a.jpg`
   (one frame every 0.5 s). Look at the sheet to learn what happens when. For an exact moment:
   `shortmaker frames "<folder>" a 12.5 14`, then look at `_sm/frames.jpg`.
2. Edit `short.json`. Read `references/short-json.md` for the format.
3. `shortmaker preview "<folder>"`. Fix every `ERROR` and `WARNING`; each says what to change. Look at `_sm/preview.jpg` and
   check that captions do not cover faces or the action, and that the right person is on screen for each line.
4. `shortmaker render "<folder>"`, with `--res 4k` or `8k` if the user wants it. Look at `_sm/final.jpg`.
5. `shortmaker thumb "<folder>"`, then look at the thumbnail once.
6. Tell the user the names of the finished files. Offer `shortmaker clean "<folder>"` to free disk space.

If a command prints `STATUS: PARTIAL`, run the same command again until it says `DONE`. If your shell stops commands after a
time limit, set `SM_BUDGET` to a little under that many seconds so the program pauses in time.

## What makes a good Short

- Open with a hook in the first two seconds.
- Keep captions to 2 to 5 words each, written as spoken, with an emoji only on punchlines.
- Give the big moment slow motion, one sound effect, a flash and a short shake.
- End on the punchline, with a `hold` of about 0.5 s so it can be read.
- Aim for 12 to 25 seconds. Cut dead time instead of speeding it up.
- Only use voices, footage and music the user has the right to use.
