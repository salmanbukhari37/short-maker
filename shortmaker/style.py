"""The look of a Short. Layers, weakest first: DEFAULTS, a named preset, the user's
style.json (whole channel), the "style" block in short.json (one Short only)."""
import os
from pathlib import Path

from .util import PKG, ROOT, deep_merge, die, load_json

DEFAULTS = {
    "brand": "",                # channel name printed on the thumbnail ("" = none)
    "fonts": {
        "caption": "fonts/Montserrat-Bold.ttf",
        "title": "fonts/Montserrat-ExtraBoldItalic.ttf",
        "sticker": "fonts/Montserrat-BlackItalic.ttf",
        "emoji": "fonts/NotoColorEmoji.ttf",
    },
    # All caption sizes are fractions: of frame WIDTH for size/max_w, of frame HEIGHT for y,
    # of the font size for pad/radius/stroke.
    "caption": {
        "size": 0.055, "y": 0.195, "max_w": 0.76,
        "pad_x": 0.55, "pad_y": 0.32, "radius": 0.36, "line_height": 1.16,
        "stroke": 0.045, "shadow": 0.5,
        "pop": True,            # small slide-in when a caption appears
        "lead": 0.04,           # show caption this many seconds before its words
        "hold": 0.35,           # keep last caption of a line this long after the voice ends
        "max_words": 6,         # auto-split longer lines into chunks
        "positions": {"top": 0.195, "mid": 0.50, "low": 0.70},
    },
    # Caption pill colour per speaker [r, g, b, alpha 0-255].
    "speakers": {
        "hook":     {"pill": [233, 190, 22, 205]},
        "default":  {"pill": [58, 58, 58, 170]},
    },
    # Speakers not listed above take these colours in order of appearance ([] = use "default").
    "palette": [[37, 99, 176, 205], [214, 96, 24, 205], [34, 139, 84, 205],
                [147, 51, 180, 205], [200, 40, 70, 205], [14, 130, 140, 205]],
    "text_color": [255, 255, 255],
    "stroke_color": [28, 28, 28],
    # voice file name prefix (lowercase) -> speaker key
    "aliases": {},
    "name_ignore": "",          # regex removed from voice file names before the speaker is read
    "audio": {
        "voice_db": -19.0,      # RMS level every voice line is normalised to
        "bed_db": 0.0,          # gain on the clip's own (game) audio
        "duck_db": -10.0,       # how far game audio/music drops under a voice
        "line_gap": 0.30,       # default pause between consecutive lines without "at"
        "music_db": -20.0,
        "sfx_db": -6.0,
        "master_lufs": -14.0,
    },
    "video": {
        "res": "1080",           # 1080 | 1440 | 4k | 8k
        "fps": "source",        # "source" (max 60) or a number
        "codec": "auto",        # auto = NVIDIA GPU (hevc_nvenc) when present, else x264
        "crf": {"1080": 16, "1440": 16, "4k": 15, "8k": 19},   # x264 quality (lower = bigger/better)
        "x264_preset": "veryfast", "nvenc_cq": 18,
        "grade": None,          # optional whole-video look: punch | warm | None
        "chunk_s": {"1080": 20, "1440": 10, "4k": 5, "8k": 2},
    },
    "cta": {                    # animated like+subscribe overlay (your own transparent .mov)
        "file": "",
        "audio_db": -10.0,
    },
    "thumbnail": {
        "size": [1080, 1920],
        "title_colors": [[255, 255, 255], [255, 208, 0]],
        "title_y": 0.085, "title_max_w": 0.92, "title_size": 0.125,
        "grade": {"contrast": 1.12, "saturation": 1.22, "brightness": 1.0, "vignette": 0.42, "top_shade": 0.40},
        "brand_y": 0.955,
    },
}

RES = {"1080": (1080, 1920), "1440": (1440, 2560), "4k": (2160, 3840), "8k": (4320, 7680),
       "preview": (540, 960)}


def presets():
    return sorted(p.stem for p in (PKG / "presets").glob("*.json"))


def find_style_file(folder=None):
    """The user's style.json: $SM_STYLE, else the nearest one in the Short's folder or
    up to three folders above it, else the one next to a source checkout."""
    env = os.environ.get("SM_STYLE")
    if env:
        p = Path(env).expanduser()
        if not p.is_file():
            die(f"SM_STYLE points to a missing file: {p}")
        return p
    if folder:
        f = Path(folder).resolve()
        for d in [f, *f.parents][:4]:
            if (d / "style.json").is_file():
                return d / "style.json"
    p = ROOT / "style.json"
    return p if p.is_file() and (ROOT / "sm.py").is_file() else None


def _localise(st, base):
    """Make font/overlay paths that exist next to the user's style.json absolute."""
    st = dict(st)
    for block in ("fonts", "cta"):
        if isinstance(st.get(block), dict):
            st[block] = {k: str((base / v).resolve()) if isinstance(v, str) and v and (base / v).is_file() else v
                         for k, v in st[block].items()}
    return st


def load_style(extra=None, folder=None):
    user, extra = {}, dict(extra or {})
    p = find_style_file(folder)
    if p:
        user = load_json(p)
        if not isinstance(user, dict):
            die(f"{p} must be a JSON object")
        user = _localise(user, p.parent)
    if folder:
        extra = _localise(extra, Path(folder))
    st = DEFAULTS
    name = extra.pop("preset", None) or user.pop("preset", None)
    user.pop("preset", None)
    if name and name != "default":
        if name not in presets():
            die(f"unknown preset '{name}'. Available: default, {', '.join(presets())}")
        st = deep_merge(st, load_json(PKG / "presets" / f"{name}.json"))
    return deep_merge(deep_merge(st, user), extra)


def assign_colours(style, whos):
    """Give every speaker without a colour of its own the next palette colour."""
    speakers = dict(style["speakers"])
    palette = style.get("palette") or []
    new = [w for w in dict.fromkeys(whos) if w not in speakers]
    if palette:
        for i, w in enumerate(new):
            speakers[w] = {"pill": palette[i % len(palette)]}
    return dict(style, speakers=speakers)


def asset(rel):
    """Resolve a style path: absolute, inside the package, or relative to a checkout."""
    p = Path(rel)
    if p.is_absolute():
        return p
    return PKG / p if (PKG / p).exists() else (ROOT / p).resolve()
