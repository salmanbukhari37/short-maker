"""Thumbnail in the channel style: a graded frame from the clip, a two-line
title (white + yellow), an optional comic 'burst' sticker and the brand name."""
import io
import math

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from . import captions
from .util import die, run, tool

THUMB_KEYS = {"clip", "t", "title", "zoom", "focus", "sticker", "title_y", "brand", "flip", "theme"}


def grab_frame(clip, t):
    info = clip["info"]
    t = max(0.0, min(float(t), info["duration"] - 0.05))
    vf = "scale=2160:-2:flags=lanczos" if info["width"] > 2160 else "null"
    raw = run([tool("ffmpeg"), "-hide_banner", "-nostdin", "-v", "error", "-ss", f"{t:.3f}", "-i", clip["path"],
               "-frames:v", "1", "-vf", vf, "-f", "image2pipe", "-c:v", "png", "-"], binary=True)
    return Image.open(io.BytesIO(raw)).convert("RGB")


def crop_to(im, W, H, zoom, focus, cx=0.5):
    """Cover-crop to W:H, then zoom towards focus (fractions of the frame)."""
    ar = W / H
    w, h = im.size
    if w / h > ar:
        nw = round(h * ar)
        x = round((w - nw) * cx)
        im = im.crop((x, 0, x + nw, h))
    else:
        nh = round(w / ar)
        y = (h - nh) // 2
        im = im.crop((0, y, w, y + nh))
    w, h = im.size
    zoom = max(1.0, float(zoom))
    cw, chh = w / zoom, h / zoom
    x = min(max(focus[0] * w - cw / 2, 0), w - cw)
    y = min(max(focus[1] * h - chh / 2, 0), h - chh)
    return im.crop((round(x), round(y), round(x + cw), round(y + chh))).resize((W, H), Image.LANCZOS)


def grade(im, g):
    im = ImageEnhance.Contrast(im).enhance(g["contrast"])
    im = ImageEnhance.Color(im).enhance(g["saturation"])
    im = ImageEnhance.Brightness(im).enhance(g["brightness"])
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
    W, H = im.size
    a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    shade = 1.0 - g["vignette"] * np.clip(r - 0.35, 0, 1) ** 1.6 * 2.2
    top = 1.0 - g["top_shade"] * np.clip(1 - yy / (H * 0.36), 0, 1) ** 1.3
    a *= np.clip(shade * top, 0.15, 1.0)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def outlined_text(layer, xy, text, fnt, fill, stroke_w, anchor="mt", shadow=True):
    w, h = layer.size
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((xy[0] + fnt.size * 0.04, xy[1] + fnt.size * 0.07), text, font=fnt,
                                fill=(0, 0, 0, 200), anchor=anchor, stroke_width=stroke_w, stroke_fill=(0, 0, 0, 200))
        layer.alpha_composite(sh.filter(ImageFilter.GaussianBlur(fnt.size * 0.05)))
    ImageDraw.Draw(layer).text(xy, text, font=fnt, fill=tuple(fill) + (255,), anchor=anchor,
                               stroke_width=stroke_w, stroke_fill=(0, 0, 0, 255))


def burst(text, style, W, scale=1.0):
    """Comic 'explosion' sticker with red text. -> RGBA image"""
    fs = round(0.062 * W * scale)
    fnt = captions.font(style["fonts"]["sticker"], fs)
    tw = fnt.getlength(text)
    rx, ry = tw / 2 + fs * 1.5, fs * 1.75
    S = 3                                               # supersample for smooth edges
    cw, chh = int((rx * 2 + fs) * S), int((ry * 2 + fs) * S)
    im = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = cw / 2, chh / 2
    spikes = 16
    pts = []
    for i in range(spikes * 2):
        ang = math.pi * i / spikes
        k = 1.0 if i % 2 == 0 else 0.74
        k *= 1.0 + 0.10 * math.sin(i * 2.3)
        pts.append((cx + math.cos(ang) * rx * k * S, cy + math.sin(ang) * ry * k * S))
    d.polygon(pts, fill=(255, 255, 255, 255))
    d.line(pts + [pts[0]], fill=(0, 0, 0, 255), width=max(2, round(fs * 0.10 * S)), joint="curve")
    im = im.resize((cw // S, chh // S), Image.LANCZOS)
    ImageDraw.Draw(im).text((im.width / 2, im.height / 2), text, font=fnt, fill=(222, 24, 32, 255),
                            anchor="mm", stroke_width=max(1, round(fs * 0.045)), stroke_fill=(0, 0, 0, 255))
    return im


# ---------------------------------------------------------------- "vice" theme (GTA 6 / Vice City look)
VICE = {
    "shadow": (0.30, 0.06, 0.55),      # purple shadows
    "high": (1.00, 0.58, 0.42),        # warm sunset highlights
    "sky": (255, 50, 150),             # magenta haze at the top
    "floor": (0.10, 0.01, 0.20),       # deep purple at the bottom / edges
    "glow": (255, 40, 160),
    "outline": (28, 4, 52),
    "line_grads": [[(255, 255, 255), (255, 214, 236)],          # line 1: white -> blush
                   [(255, 196, 64), (255, 92, 120), (236, 40, 190)]],  # line 2: sunset orange -> pink
    "badge": [(255, 150, 50), (255, 50, 140), (170, 50, 255)],
}


def _lerp_stops(stops, t):
    t = np.clip(t, 0, 1)[..., None]
    n = len(stops) - 1
    out = np.zeros(t.shape[:-1] + (3,), np.float32)
    for i in range(n):
        a, b = np.array(stops[i], np.float32), np.array(stops[i + 1], np.float32)
        lo, hi = i / n, (i + 1) / n
        k = np.clip((t - lo) / (hi - lo), 0, 1)
        m = ((t >= lo) & ((t <= hi) if i == n - 1 else (t < hi))).astype(np.float32)
        out += m * (a + (b - a) * k)
    return out


def vice_grade(im):
    """Split-tone purple shadows / sunset highlights, magenta sky haze, purple vignette."""
    a = np.asarray(im).astype(np.float32) / 255
    H, W = a.shape[:2]
    lum = (a @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    tint = np.array(VICE["shadow"]) * (1 - lum) + np.array(VICE["high"]) * lum
    soft = (1 - 2 * tint) * a * a + 2 * tint * a
    a = a * 0.5 + soft * 0.5
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sky = 0.30 * np.clip(1 - yy / (H * 0.5), 0, 1) ** 1.4
    c = np.array(VICE["sky"], np.float32) / 255
    a = 1 - (1 - a) * (1 - c * sky[..., None])                      # screen
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.55) / (H / 2)) ** 2) / math.sqrt(2)
    edge = np.clip((r - 0.45) * 1.9, 0, 1) ** 1.5 * 0.75
    floor = np.clip((yy / H - 0.78) / 0.22, 0, 1) * 0.45
    k = np.clip(edge + floor, 0, 0.85)[..., None]
    a = a * (1 - k) + np.array(VICE["floor"], np.float32) * k
    return Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))


def vice_text(layer, xy, text, fnt, stops, stroke_w, glow=VICE["glow"]):
    """Gradient-filled title line with a dark-purple outline and a neon glow."""
    w, h = layer.size
    fill_m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(fill_m).text(xy, text, font=fnt, fill=255, anchor="mt")
    stroke_m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(stroke_m).text(xy, text, font=fnt, fill=255, anchor="mt", stroke_width=stroke_w, stroke_fill=255)
    for rad, alpha in ((fnt.size * 0.30, 0.7), (fnt.size * 0.09, 0.85)):
        g = stroke_m.filter(ImageFilter.GaussianBlur(rad)).point(lambda v, a=alpha: int(v * a))
        layer.alpha_composite(Image.merge("RGBA", [Image.new("L", (w, h), c) for c in glow] + [g]))
    layer.alpha_composite(Image.merge("RGBA", [Image.new("L", (w, h), c) for c in VICE["outline"]] + [stroke_m]))
    x0, y0, x1, y1 = ImageDraw.Draw(layer).textbbox(xy, text, font=fnt, anchor="mt")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = ((xx - x0) / max(1, x1 - x0)) * 0.55 + ((yy - y0) / max(1, y1 - y0)) * 0.45   # diagonal sweep
    grad = Image.fromarray(np.clip(_lerp_stops(stops, t), 0, 255).astype(np.uint8)).convert("RGBA")
    grad.putalpha(fill_m)
    layer.alpha_composite(grad)


def vice_badge(text, style, W, scale=1.0):
    """Neon pill badge (sunset gradient, white rim, pink glow). -> RGBA image"""
    fs = round(0.05 * W * scale)
    fnt = captions.font(style["fonts"]["sticker"], fs)
    tw = fnt.getlength(text)
    bw, bh, g = int(tw + fs * 1.3), int(fs * 1.65), int(fs * 0.7)
    cw, chh = bw + 2 * g, bh + 2 * g
    im = Image.new("RGBA", (cw, chh), (0, 0, 0, 0))
    S = 3
    m = Image.new("L", (cw * S, chh * S), 0)
    ImageDraw.Draw(m).rounded_rectangle((g * S, g * S, (g + bw) * S, (g + bh) * S), radius=bh * S // 2, fill=255)
    m = m.resize((cw, chh), Image.LANCZOS)
    glow = m.filter(ImageFilter.GaussianBlur(fs * 0.35))
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", (cw, chh), c) for c in VICE["glow"]] + [glow]))
    rim = m.filter(ImageFilter.MaxFilter(2 * max(1, round(fs * 0.06)) + 1))
    im.alpha_composite(Image.merge("RGBA", [Image.new("L", (cw, chh), 255)] * 3 + [rim]))
    xx = np.tile(np.linspace(0, 1, cw, dtype=np.float32), (chh, 1))
    grad = Image.fromarray(_lerp_stops(VICE["badge"], xx).astype(np.uint8)).convert("RGBA")
    grad.putalpha(m)
    im.alpha_composite(grad)
    d = ImageDraw.Draw(im)
    d.text((cw / 2, chh / 2), text, font=fnt, fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=max(2, round(fs * 0.07)), stroke_fill=VICE["outline"] + (255,))
    return im


def make_thumbnail(plan, out):
    spec = plan["spec"].get("thumbnail")
    if not spec:
        die("short.json has no \"thumbnail\" block, e.g. "
            "{\"clip\": \"a\", \"t\": 12.5, \"title\": [\"MARRY MY\", \"DAUGHTER?\"]}")
    bad = [k for k in spec if k not in THUMB_KEYS]
    if bad:
        die(f"thumbnail: unknown key(s) {bad}. Allowed: {sorted(THUMB_KEYS)}")
    style = plan["style"]
    T = style["thumbnail"]
    W, H = T["size"]
    key = spec.get("clip") or next(iter(plan["clips"]))
    if key not in plan["clips"]:
        die(f"thumbnail.clip '{key}' unknown")
    clip = plan["clips"][key]
    im = grab_frame(clip, spec.get("t", clip["info"]["duration"] / 2))
    if clip.get("box"):                                 # same black-bar removal as the video
        k = im.width / clip["info"]["width"]
        bw, bh, bx, by = clip["box"]
        im = im.crop((round(bx * k), round(by * k), round((bx + bw) * k), round((by + bh) * k)))
    im = crop_to(im, W, H, spec.get("zoom", 1.0), spec.get("focus", [0.5, 0.5]), clip["cx"])
    if spec.get("flip"):
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    theme = spec.get("theme", T.get("theme"))
    if theme not in (None, "classic", "vice"):
        die(f"thumbnail.theme '{theme}' unknown. Use \"classic\" or \"vice\" (GTA 6 neon look)")
    vice = theme == "vice"
    g = dict(T["grade"], **({"top_shade": 0.12, "vignette": 0.15, "saturation": 1.3} if vice else {}))
    im = grade(im, g)
    if vice:
        im = vice_grade(im)
    im = im.convert("RGBA")

    title = spec.get("title") or []
    if isinstance(title, str):
        title = [title]
    if title:
        fs = round(T["title_size"] * W)
        while fs > 30:
            fnt = captions.font(style["fonts"]["title"], fs)
            if max(fnt.getlength(t) for t in title) + fs * 0.2 <= T["title_max_w"] * W:
                break
            fs -= 3
        y = spec.get("title_y", T["title_y"]) * H
        for i, line in enumerate(title):
            col = T["title_colors"][min(i, len(T["title_colors"]) - 1)]
            if vice:
                stops = VICE["line_grads"][min(i, len(VICE["line_grads"]) - 1)]
                vice_text(im, (W / 2, y), line, fnt, stops, max(3, round(fs * 0.085)))
            else:
                outlined_text(im, (W / 2, y), line, fnt, col, max(2, round(fs * 0.075)))
            y += fs * 1.16

    st = spec.get("sticker")
    if st:
        st = {"text": st} if isinstance(st, str) else st
        b = (vice_badge if vice else burst)(st["text"], style, W, st.get("size", 1.0))
        b = b.rotate(st.get("rot", -5), expand=True, resample=Image.BICUBIC)
        px, py = st.get("at", [0.70, 0.55])
        x = min(max(round(px * W - b.width / 2), 0), W - b.width)
        yy = min(max(round(py * H - b.height / 2), 0), H - b.height)
        im.alpha_composite(b, (x, yy))

    if spec.get("brand", True) and style.get("brand"):
        fnt = captions.font(style["fonts"]["caption"], round(0.026 * W))
        text = "  ".join(style["brand"].upper()) if False else "  ".join(style["brand"].upper())
        outlined_text(im, (W / 2, T["brand_y"] * H), text, fnt, (255, 255, 255), 0, anchor="mm")
    im.convert("RGB").save(out, quality=93)
    return out
