"""A sample project made entirely by the program: an abstract clip and two robot
"voices" (plain tones), so there is something to render without any downloads."""
import numpy as np

from .util import SR, SMError, ffmpeg, save_json, write_wav

SPEC = {
    "name": "Demo",
    "clips": {"a": "clip.mp4"},
    "timeline": [
        ["a", 0, 4],
        ["a", 4, 5, {"speed": 0.5, "look": "drama"}],
        ["a", 5, 7, {"zoom": [1.0, 1.15], "hold": 0.5}],
    ],
    "hook": "Wait for it… 👀",
    "lines": [
        {"who": "robot", "audio": "robot", "at": 2.6, "text": "One JSON file / in…"},
        {"who": "human", "audio": "human", "at": 6.2, "text": "One finished | Short out! 🎉"},
    ],
    "sfx": [{"at": 4.0, "name": "boom"}],
    "fx": [{"at": 4.0, "type": "flash"}, {"at": 4.0, "type": "shake", "dur": 0.6}],
    "thumbnail": {"clip": "a", "t": 5, "title": ["ONE FILE", "ONE SHORT?!"], "sticker": "DEMO"},
}


def _voice(notes):
    """Syllable-like tones with short gaps, standing in for speech."""
    out = []
    for hz in notes:
        t = np.arange(int(0.16 * SR)) / SR
        env = np.minimum(1, t * 80) * np.minimum(1, (0.16 - t) * 80)
        out += [np.tanh(2 * np.sin(2 * np.pi * hz * t)) * env * 0.4, np.zeros(int(0.09 * SR))]
    x = np.concatenate(out)
    return np.stack([x, x], axis=1)


def make_demo(folder):
    if folder.exists() and any(folder.iterdir()):
        raise SMError(f"{folder} is not empty - give a new folder name")
    (folder / "audio").mkdir(parents=True)
    ffmpeg("-f", "lavfi", "-i", "mandelbrot=size=540x960:rate=30:end_scale=0.05:end_pts=240", "-t", "7",
           "-vf", "hue=h=200+8*t:s=0.55", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
           folder / "clip.mp4")
    write_wav(folder / "audio" / "robot.wav", _voice([150, 170, 150, 190]))
    write_wav(folder / "audio" / "human.wav", _voice([260, 300, 280, 340, 390]))
    save_json(folder / "short.json", SPEC)
    return folder
