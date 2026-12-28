# Short Maker

Turn a clip and some voice lines into a finished vertical Short and thumbnail, from one small JSON file.

Captions in each speaker's colour, colour emoji, slow motion, zooms, sound effects, automatic volume balancing and renders up
to 8K. Everything runs on your own computer, with no account and no upload. You can drive it by hand or let an AI agent such
as Claude Code do it.

## Install

You need Python 3.10 or newer, and ffmpeg:

| System | ffmpeg |
| --- | --- |
| Windows | `winget install Gyan.FFmpeg` |
| macOS | `brew install ffmpeg` |
| Linux | `sudo apt install ffmpeg` |

```
pip install git+https://github.com/salmanbukhari37/short-maker
shortmaker doctor
```

## Try it

This makes a sample project and renders it, with no footage needed:

```
shortmaker demo my-demo
shortmaker render my-demo
shortmaker thumb my-demo
```

## Make your own

Put your clip in a folder, and your voice lines beside it or in `audio/`. Naming them `speaker__what-they-say.mp3` lets the
program draft the captions for you.

| Step | Command | Result |
| --- | --- | --- |
| 1 | `shortmaker scan <folder>` | Lists clips and voice lines, drafts `short.json` |
| 2 | Edit `short.json` | [Format reference](skills/short-maker/references/short-json.md) |
| 3 | `shortmaker preview <folder>` | Fast 540p preview and a sheet with one frame per caption |
| 4 | `shortmaker render <folder>` | Final video and `.srt` captions |
| 5 | `shortmaker thumb <folder>` | Thumbnail |

Use `--res 1080`, `1440`, `4k` or `8k`. An NVIDIA GPU is used when there is one, otherwise the CPU. If a render stops, run the
same command again and it carries on. After a small edit, only the parts that changed are rendered again.

Working files go in `_sm` inside the folder. `shortmaker clean <folder>` frees most of that space.

## Your channel's look

```
shortmaker init <folder> --brand "My Channel"
```

This writes a `style.json` with your brand, colours and quality, used by every Short in that folder and below.

## Use it with an AI agent

`skills/short-maker` is a standard agent skill. For Claude Code, copy that folder to `~/.claude/skills/short-maker`, then ask:

> Make a Short from the parking folder. Sam finds a spot, but it's a fire hydrant.

## Windows shortcuts

From a downloaded copy of this repository, `SETUP_CHECK.bat` checks your PC and `RENDER_8K_GPU.bat` renders a Short in 8K when
you drag its folder onto it. `python sm.py` works in place of `shortmaker`.

## Development

```
pip install -e ".[dev]"
pytest
```

## Licence

The code is under the [MIT licence](LICENSE). The bundled Montserrat and Noto Color Emoji fonts are under the SIL Open Font
Licence; see `shortmaker/fonts`. You are responsible for the rights to the footage, voices and music you use.
