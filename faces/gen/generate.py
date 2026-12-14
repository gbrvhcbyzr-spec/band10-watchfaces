#!/usr/bin/env python3
"""Generate all three Band 10 watch faces: PNG assets + manifest.json + layout.json.

Faces:
  aura     - modern, Apple/software-style digital face
  glyph    - Nothing-style dot-matrix face
  meridian - Rolex-inspired gold analogue face, minute track around the screen edge

Run: python3 faces/gen/generate.py   (needs Pillow; DejaVu fonts on the system)
"""
import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FACES = os.path.dirname(HERE)

FONT_CANDIDATES = {
    "sans": ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
    "sans-bold": ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "mono-bold": ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"],
    "serif-bold": ["/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"],
}


def load_font(kind, size):
    for path in FONT_CANDIDATES[kind]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    raise SystemExit(f"No font found for {kind}: {FONT_CANDIDATES[kind]}")


def text_sprite(text, font, color, pad=2):
    probe = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    x0, y0, x1, y1 = probe.textbbox((0, 0), text, font=font)
    img = Image.new("RGBA", (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((pad - x0, pad - y0), text, font=font, fill=color)
    return img


def shrink(img, colors=48):
    """Quantize and save as palette-indexed PNG: smaller on-device and the
    validator counts indexed images at 1 byte/pixel instead of 4."""
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    return img.quantize(colors=colors, method=Image.FASTOCTREE)


def save(img, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def make_digit_set(out_dir, font, color, glyphs="0123456789", minus="\u2212"):
    sprites = {}
    for ch in glyphs + "m":
        sprites[ch] = text_sprite(ch if ch != "m" else minus, font, color, pad=2)
    w = max(im.width for im in sprites.values())
    h = max(im.height for im in sprites.values())
    for ch, spr in sprites.items():
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.paste(spr, ((w - spr.width) // 2, (h - spr.height) // 2), spr)
        name = "minus" if ch == "m" else ch
        save(canvas, os.path.join(out_dir, name + ".png"))
    return w, h


def digits_block(width, count, spacing):
    return count * width + (count - 1) * spacing


def radial_background(width, height, center, radius, inner):
    """Black background with a soft radial glow."""
    bg = Image.new("RGB", (width, height), (0, 0, 0))
    grad = Image.radial_gradient("L")  # 0 at center -> 255 at edge
    glow_mask = Image.eval(grad, lambda v: 255 - v).resize(
        (radius * 2, radius * 2), Image.LANCZOS)
    mask = Image.new("L", (width, height), 0)
    mask.paste(glow_mask, (center[0] - radius, center[1] - radius))
    glow = Image.new("RGB", (width, height), inner)
    bg.paste(glow, (0, 0), mask)
    return bg.convert("RGBA")


# --------------------------------------------------------------------------- #
#  FACE 1 - Aura (modern / Apple-style)                                       #
# --------------------------------------------------------------------------- #
def build_aura():
    out = os.path.join(FACES, "aura", "assets")
    big_color = (245, 245, 247)
    small_color = (232, 232, 237)
    gray = (152, 152, 159)
    icon_gray = (142, 142, 147)

    bw, bh = make_digit_set(os.path.join(out, "digits-big"),
                            load_font("sans-bold", 44), big_color)
    sw, sh = make_digit_set(os.path.join(out, "digits-small"),
                            load_font("sans", 20), small_color)

    # background: near-black with a faint navy glow behind the clock
    bg = radial_background(212, 520, (106, 210), 170, (14, 20, 40))
    save(shrink(bg, 40), os.path.join(out, "bg.png"))

    # colon
    colon = text_sprite(":", load_font("sans-bold", 44), big_color, pad=4)
    save(colon, os.path.join(out, "colon.png"))

    # weekday sprites (uniform size) - source weekday: Sunday = 0
    names = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    wd_font = load_font("sans-bold", 17)
    sprs = [text_sprite(n, wd_font, gray, pad=2) for n in names]
    wmax = max(s.width for s in sprs)
    hmax = max(s.height for s in sprs)
    for n, s in zip(names, sprs):
        canvas = Image.new("RGBA", (wmax, hmax), (0, 0, 0, 0))
        canvas.paste(s, ((wmax - s.width) // 2, (hmax - s.height) // 2), s)
        save(canvas, os.path.join(out, "weekday", n + ".png"))

    # icons
    def icon_canvas():
        return Image.new("RGBA", (22, 22), (0, 0, 0, 0))
    steps_icon = icon_canvas()
    d = ImageDraw.Draw(steps_icon)
    for i, h in enumerate((10, 15, 20)):
        d.rounded_rectangle((i * 8, 22 - h, i * 8 + 5, 21), radius=2, fill=icon_gray)
    save(steps_icon, os.path.join(out, "icon-steps.png"))

    heart = icon_canvas()
    d = ImageDraw.Draw(heart)
    d.ellipse((1, 2, 11, 12), fill=icon_gray)
    d.ellipse((11, 2, 21, 12), fill=icon_gray)
    d.polygon((2, 9, 20, 9, 11, 21), fill=icon_gray)
    save(heart, os.path.join(out, "icon-heart.png"))

    batt = icon_canvas()
    d = ImageDraw.Draw(batt)
    d.rounded_rectangle((0, 5, 19, 17), radius=3, outline=icon_gray, width=2)
    d.rectangle((20, 9, 22, 13), fill=icon_gray)
    d.rounded_rectangle((3, 8, 12, 14), radius=1, fill=icon_gray)
    save(batt, os.path.join(out, "icon-battery.png"))

    percent = text_sprite("%", load_font("sans", 20), small_color, pad=2)
    save(percent, os.path.join(out, "percent.png"))

    # step-goal bar
    fg = Image.new("RGBA", (152, 6), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    for x in range(152):
        t = x / 151
        d.line((x, 0, x, 5), fill=(int(90 + 101 * t), int(200 - 110 * t), int(250 - 8 * t), 255))
    save(fg, os.path.join(out, "progress-fg.png"))
    save(Image.new("RGBA", (152, 6), (58, 58, 62, 255)), os.path.join(out, "progress-bg.png"))

    # ---- layout ----
    sp = 2
    gap = 8
    hours_block = digits_block(bw, 2, sp)
    total = hours_block * 2 + colon.width + gap * 2
    hx = (212 - total) // 2
    time_y = 196
    colon_y = time_y + (bh - colon.height) // 2

    wd_y = 280
    day_block = digits_block(sw, 2, sp)
    row_w = wmax + 8 + day_block
    row_x = (212 - row_w) // 2

    rows = [("steps", 352), ("heart", 392), ("battery", 432)]
    widgets = [
        {"id": "bg", "type": "image", "asset": "assets/bg.png", "x": 0, "y": 0,
         "z": 0, "allowOverlap": True, "label": "Background"},
        {"id": "hours", "type": "number", "source": "hour", "digitSet": "big",
         "digits": 2, "align": "left", "spacing": sp, "leadingZero": True,
         "x": hx, "y": time_y, "z": 2, "label": "Hours"},
        {"id": "colon", "type": "image", "asset": "assets/colon.png",
         "x": hx + hours_block + gap, "y": colon_y, "z": 2, "label": "Colon"},
        {"id": "minutes", "type": "number", "source": "minute", "digitSet": "big",
         "digits": 2, "align": "left", "spacing": sp, "leadingZero": True,
         "x": hx + hours_block + gap + colon.width + gap, "y": time_y, "z": 2,
         "label": "Minutes"},
        {"id": "weekday", "type": "image-list", "source": "weekday",
         "fallback": "floor",
         "items": [{"value": i, "asset": f"assets/weekday/{n}.png"}
                   for i, n in enumerate(names)],
         "x": row_x, "y": wd_y + 1, "z": 3, "label": "Weekday"},
        {"id": "day", "type": "number", "source": "day", "digitSet": "small",
         "digits": 2, "align": "left", "spacing": sp, "leadingZero": True,
         "x": row_x + wmax + 8, "y": wd_y, "z": 3, "label": "Day"},
    ]
    icons = {"steps": "icon-steps.png", "heart": "icon-heart.png",
             "battery": "icon-battery.png"}
    sources = {"steps": ("steps", 5, 352), "heart": ("heartRate", 3, 392),
               "battery": ("battery", 3, 432)}
    for key, (src, ndig, y) in sources.items():
        widgets += [
            {"id": key + "-icon", "type": "image", "asset": "assets/" + icons[key],
             "x": 30, "y": y + (sh - 22) // 2, "z": 4, "label": key + " icon"},
            {"id": key + "-value", "type": "number", "source": src,
             "digitSet": "small", "digits": ndig, "align": "left", "spacing": sp,
             "leadingZero": False, **({"unitAsset": "assets/percent.png"}
                                      if key == "battery" else {}),
             "x": 64, "y": y, "z": 4, "label": key},
        ]
    widgets.append({"id": "step-progress", "type": "progress", "source": "stepProgress",
                    "maximum": 100, "shape": "bar", "width": 152, "height": 6,
                    "thickness": 6, "foreground": "assets/progress-fg.png",
                    "background": "assets/progress-bg.png",
                    "x": 30, "y": 474, "z": 5, "label": "Step goal"})

    aod_widgets = [
        {"id": "aod-hours", "type": "number", "source": "hour", "digitSet": "big",
         "digits": 2, "align": "left", "spacing": sp, "leadingZero": True,
         "opacity": 0.42, "x": hx, "y": time_y, "z": 1, "label": "AOD hours"},
        {"id": "aod-colon", "type": "image", "asset": "assets/colon.png",
         "opacity": 0.42, "x": hx + hours_block + gap, "y": colon_y, "z": 1,
         "label": "AOD colon"},
        {"id": "aod-minutes", "type": "number", "source": "minute",
         "digitSet": "big", "digits": 2, "align": "left", "spacing": sp,
         "leadingZero": True, "opacity": 0.42,
         "x": hx + hours_block + gap + colon.width + gap, "y": time_y, "z": 1,
         "label": "AOD minutes"},
        {"id": "aod-weekday", "type": "image-list", "source": "weekday",
         "fallback": "floor", "opacity": 0.32,
         "items": [{"value": i, "asset": f"assets/weekday/{n}.png"}
                   for i, n in enumerate(names)],
         "x": row_x, "y": wd_y + 1, "z": 2, "label": "AOD weekday"},
        {"id": "aod-day", "type": "number", "source": "day", "digitSet": "small",
         "digits": 2, "align": "left", "spacing": sp, "leadingZero": True,
         "opacity": 0.32, "x": row_x + wmax + 8, "y": wd_y, "z": 2,
         "label": "AOD day"},
        {"id": "aod-battery", "type": "number", "source": "battery",
         "digitSet": "small", "digits": 3, "align": "left", "spacing": sp,
         "leadingZero": False, "unitAsset": "assets/percent.png",
         "opacity": 0.32, "x": 64, "y": 432, "z": 3, "label": "AOD battery"},
    ]

    layout = {
        "formatVersion": 1,
        "canvas": {"width": 212, "height": 520, "clip": "pill"},
        "assets": {"digitSets": {
            "big": {"digits": [f"assets/digits-big/{i}.png" for i in range(10)],
                    "minus": "assets/digits-big/minus.png"},
            "small": {"digits": [f"assets/digits-small/{i}.png" for i in range(10)],
                      "minus": "assets/digits-small/minus.png"},
        }},
        "normal": {"background": "#000000", "widgets": widgets},
        "aod": {"enabled": True, "background": "#000000", "widgets": aod_widgets},
    }
    manifest = {
        "formatVersion": 1, "id": "107230001", "name": "Aura",
        "author": "Band 10 Faces", "version": "1.0.0",
        "description": "Modern soft-glow digital face: large clock, date, steps, heart rate, battery and a step-goal bar.",
        "license": "CC0", "device": "xiaomi-smart-band-10",
        "preview": "generated", "output": "aura",
        "compiler": {"target": "native", "imageCompression": True},
    }
    write_project("aura", manifest, layout)


# --------------------------------------------------------------------------- #
#  FACE 2 - Glyph (Nothing-style)                                             #
# --------------------------------------------------------------------------- #
DOTS_5x7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "E": ["11111", "10000", "11110", "10000", "10000", "10000", "11111"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "F": ["11111", "10000", "11110", "10000", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
}

WHITE = (237, 237, 235)
RED = (229, 68, 59)


def dot_glyph(pattern, pitch, dot_r, color, pad=2):
    dot_d = dot_r * 2
    w = 4 * pitch + dot_d + pad * 2
    h = 6 * pitch + dot_d + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for r, row in enumerate(pattern):
        for c, bit in enumerate(row):
            if bit == "1":
                cx = pad + c * pitch + dot_d // 2
                cy = pad + r * pitch + dot_d // 2
                d.ellipse((cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r), fill=color)
    return img


def build_glyph():
    out = os.path.join(FACES, "glyph", "assets")
    pitch_big, r_big = 6, 3
    pitch_small, r_small = 3, 2

    big_dir = os.path.join(out, "digits-big")
    bw, bh = None, None
    sprites = {ch: dot_glyph(DOTS_5x7[ch], pitch_big, r_big, WHITE) for ch in "0123456789"}
    sprites["m"] = dot_glyph(["00100", "00100", "00100", "00100", "00100", "00100", "00100"],
                             pitch_big, r_big, WHITE)
    bw = max(s.width for s in sprites.values())
    bh = max(s.height for s in sprites.values())
    for ch, s in sprites.items():
        canvas = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
        canvas.paste(s, ((bw - s.width) // 2, (bh - s.height) // 2), s)
        save(canvas, os.path.join(big_dir, ("minus" if ch == "m" else ch) + ".png"))

    small_dir = os.path.join(out, "digits-small")
    sprites = {ch: dot_glyph(DOTS_5x7[ch], pitch_small, r_small, WHITE) for ch in "0123456789"}
    sprites["m"] = dot_glyph(["00100"] * 7, pitch_small, r_small, WHITE)
    sw = max(s.width for s in sprites.values())
    sh = max(s.height for s in sprites.values())
    for ch, s in sprites.items():
        canvas = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        canvas.paste(s, ((sw - s.width) // 2, (sh - s.height) // 2), s)
        save(canvas, os.path.join(small_dir, ("minus" if ch == "m" else ch) + ".png"))

    # colon: two dots
    colon = Image.new("RGBA", (13, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(colon)
    d.ellipse((2, 11, 2 + 2 * r_big, 11 + 2 * r_big), fill=WHITE)
    d.ellipse((2, bh - 11 - 2 * r_big, 2 + 2 * r_big, bh - 11), fill=WHITE)
    save(colon, os.path.join(out, "colon.png"))

    # weekday word sprites
    names = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    sprs = []
    for n in names:
        w = 3 * sw + 2 * 4
        canvas = Image.new("RGBA", (w, sh), (0, 0, 0, 0))
        for i, ch in enumerate(n):
            g = dot_glyph(DOTS_5x7[ch], pitch_small, r_small, WHITE)
            canvas.paste(g, (i * (sw + 4), 0), g)
        sprs.append(canvas)
    for n, s in zip(names, sprs):
        save(s, os.path.join(out, "weekday", n + ".png"))
    wd_w = sprs[0].width

    # red record dot
    dot = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    ImageDraw.Draw(dot).ellipse((1, 1, 12, 12), fill=RED)
    save(dot, os.path.join(out, "red-dot.png"))

    # battery segment bar: 8 dots, 5 fill states
    bar_dir = os.path.join(out, "battery-bar")
    for value, filled in [(0, 0), (20, 2), (50, 4), (80, 6), (100, 8)]:
        bar = Image.new("RGBA", (48, 12), (0, 0, 0, 0))
        d = ImageDraw.Draw(bar)
        for i in range(8):
            x = 2 + i * 6
            color = WHITE if i < filled else (58, 58, 58)
            d.ellipse((x, 2, x + 4, 9), fill=color)
        save(bar, os.path.join(bar_dir, f"{value}.png"))

    # labels
    label_font = load_font("mono-bold", 15)
    save(text_sprite("STEPS", label_font, (185, 185, 185), pad=2),
         os.path.join(out, "label-steps.png"))
    label_batt = text_sprite("BATT", label_font, (185, 185, 185), pad=2)
    save(label_batt, os.path.join(out, "label-batt.png"))

    # background: black + dim glyph dot column on the right edge
    bg = Image.new("RGB", (212, 520), (0, 0, 0))
    d = ImageDraw.Draw(bg)
    for i in range(7):
        cy = 208 + i * 20
        d.ellipse((193, cy - 2, 199, cy + 2), fill=(52, 52, 52))
        d.ellipse((13, cy - 2, 19, cy + 2), fill=(30, 30, 30))
    save(bg.convert("RGBA"), os.path.join(out, "bg.png"))

    # ---- layout ----
    sp = 8
    gap = 8
    hours_block = digits_block(bw, 2, sp)
    total = hours_block * 2 + colon.width + gap * 2
    hx = (212 - total) // 2
    time_y = 168
    colon_y = time_y + (bh - colon.height) // 2

    day_block = digits_block(sw, 2, sp - 4)
    date_w = wd_w + 8 + day_block
    date_x = (212 - date_w) // 2
    date_y = 256

    widgets = [
        {"id": "bg", "type": "image", "asset": "assets/bg.png", "x": 0, "y": 0,
         "z": 0, "allowOverlap": True, "label": "Background"},
        {"id": "red-dot", "type": "image", "asset": "assets/red-dot.png",
         "x": 99, "y": 104, "z": 1, "label": "Red dot"},
        {"id": "hours", "type": "number", "source": "hour", "digitSet": "big",
         "digits": 2, "align": "left", "spacing": sp, "leadingZero": True,
         "x": hx, "y": time_y, "z": 2, "label": "Hours"},
        {"id": "colon", "type": "image", "asset": "assets/colon.png",
         "x": hx + hours_block + gap, "y": colon_y, "z": 2, "label": "Colon"},
        {"id": "minutes", "type": "number", "source": "minute", "digitSet": "big",
         "digits": 2, "align": "left", "spacing": sp, "leadingZero": True,
         "x": hx + hours_block + gap + colon.width + gap, "y": time_y, "z": 2,
         "label": "Minutes"},
        {"id": "weekday", "type": "image-list", "source": "weekday",
         "fallback": "floor",
         "items": [{"value": i, "asset": f"assets/weekday/{n}.png"}
                   for i, n in enumerate(names)],
         "x": date_x, "y": date_y, "z": 3, "label": "Weekday"},
        {"id": "day", "type": "number", "source": "day", "digitSet": "small",
         "digits": 2, "align": "left", "spacing": 4, "leadingZero": True,
         "x": date_x + wd_w + 8, "y": date_y, "z": 3, "label": "Day"},
        {"id": "steps-label", "type": "image", "asset": "assets/label-steps.png",
         "x": 30, "y": 336, "z": 4, "label": "Steps label"},
        {"id": "steps-value", "type": "number", "source": "steps",
         "digitSet": "small", "digits": 5, "align": "left", "spacing": 4,
         "leadingZero": False, "x": 88, "y": 332, "z": 4, "label": "Steps"},
        {"id": "battery-label", "type": "image", "asset": "assets/label-batt.png",
         "x": 30, "y": 382, "z": 4, "label": "Battery label"},
        {"id": "battery-bar", "type": "image-list", "source": "battery",
         "fallback": "floor",
         "items": [{"value": v, "asset": f"assets/battery-bar/{v}.png"}
                   for v in (0, 20, 50, 80, 100)],
         "x": 104, "y": 382, "z": 4, "label": "Battery bar"},
    ]

    aod_widgets = [
        {"id": "aod-hours", "type": "number", "source": "hour", "digitSet": "big",
         "digits": 2, "align": "left", "spacing": sp, "leadingZero": True,
         "opacity": 0.35, "x": hx, "y": time_y, "z": 1, "label": "AOD hours"},
        {"id": "aod-colon", "type": "image", "asset": "assets/colon.png",
         "opacity": 0.35, "x": hx + hours_block + gap, "y": colon_y, "z": 1,
         "label": "AOD colon"},
        {"id": "aod-minutes", "type": "number", "source": "minute",
         "digitSet": "big", "digits": 2, "align": "left", "spacing": sp,
         "leadingZero": True, "opacity": 0.35,
         "x": hx + hours_block + gap + colon.width + gap, "y": time_y, "z": 1,
         "label": "AOD minutes"},
    ]

    layout = {
        "formatVersion": 1,
        "canvas": {"width": 212, "height": 520, "clip": "pill"},
        "assets": {"digitSets": {
            "big": {"digits": [f"assets/digits-big/{i}.png" for i in range(10)],
                    "minus": "assets/digits-big/minus.png"},
            "small": {"digits": [f"assets/digits-small/{i}.png" for i in range(10)],
                      "minus": "assets/digits-small/minus.png"},
        }},
        "normal": {"background": "#000000", "widgets": widgets},
        "aod": {"enabled": True, "background": "#000000", "widgets": aod_widgets},
    }
    manifest = {
        "formatVersion": 1, "id": "107230002", "name": "Glyph",
        "author": "Band 10 Faces", "version": "1.0.0",
        "description": "Nothing-style dot-matrix face: white glyph digits, red accent dot, dot date, steps and a segmented battery bar.",
        "license": "CC0", "device": "xiaomi-smart-band-10",
        "preview": "generated", "output": "glyph",
        "compiler": {"target": "native", "imageCompression": True},
    }
    write_project("glyph", manifest, layout)


# --------------------------------------------------------------------------- #
#  FACE 3 - Meridian (Rolex-inspired analogue)                                #
# --------------------------------------------------------------------------- #
GOLD = (217, 180, 74)
GOLD_HI = (226, 196, 108)
GOLD_DIM = (176, 141, 62)
RED_SEC = (196, 58, 44)
GOLD_AOD = (94, 78, 30)

# Full-sweep frame boxes (screen coords): a rotated hand sweeps a full circle
# around the dial centre, so every frame shares one box that contains the sweep.
HANDS = {
    "hour": {"x": 0, "y": 140, "w": 212, "h": 240},
    "minute": {"x": 0, "y": 70, "w": 212, "h": 380},
    "second": {"x": 0, "y": 65, "w": 212, "h": 390},
}


def gold_background():
    ss = 2
    W, H = 212 * ss, 520 * ss
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = 106 * ss, 260 * ss
    rx, ry = 94 * ss, 238 * ss
    d.ellipse((cx - 92 * ss, cy - 232 * ss, cx + 92 * ss, cy + 232 * ss),
              outline=(56, 45, 18), width=3 * ss)
    for i in range(60):
        # leave a clean gap at the 6 o'clock arc for the date / battery
        if 156 <= i * 6 <= 204:
            continue
        th = math.radians(i * 6)
        s, c = math.sin(th), math.cos(th)
        px, py = cx + rx * s, cy - ry * c
        ux, uy = cx - px, cy - py
        norm = math.hypot(ux, uy)
        ux, uy = ux / norm, uy / norm
        major = i % 5 == 0
        length = (14 if major else 7) * ss
        color = GOLD_HI if major else GOLD_DIM
        width = (3 if major else 2) * ss
        d.line((px, py, px + ux * length, py + uy * length), fill=color, width=width)
    for h in range(12):
        if h == 6:
            continue
        th = math.radians(h * 30)
        s, c = math.sin(th), math.cos(th)
        px, py = cx + rx * s, cy - ry * c
        ux, uy = (cx - px), (cy - py)
        norm = math.hypot(ux, uy)
        ux, uy = ux / norm, uy / norm
        length = 22 * ss
        p1 = (px + ux * 6 * ss, py + uy * 6 * ss)
        p2 = (px + ux * length, py + uy * length)
        if h == 0:
            nx, ny = -uy, ux
            for off in (-5 * ss, 5 * ss):
                d.line((p1[0] + nx * off, p1[1] + ny * off,
                        p2[0] + nx * off, p2[1] + ny * off),
                       fill=GOLD_HI, width=5 * ss)
        else:
            d.line((p1, p2), fill=GOLD_HI, width=5 * ss)
    img = img.resize((212, 520), Image.LANCZOS)
    return shrink(img.convert("RGBA"), 64)


def hand_frame(kind, angle_deg, color, facet=None):
    ss = 3
    W, H = 212 * ss, 520 * ss
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = 106 * ss, 260 * ss
    if kind == "second":
        L, tail, w2 = 195 * ss, 45 * ss, 2 * ss
        d.polygon((cx - w2, cy - L, cx + w2, cy - L, cx + w2 + 1, cy + tail, cx - w2 - 1, cy + tail),
                  fill=color)
        d.ellipse((cx - 6 * ss, cy + 30 * ss, cx + 6 * ss, cy + 42 * ss), fill=color)
    else:
        if kind == "hour":
            L, wb, wt, tail = 118 * ss, 9 * ss, 3 * ss, 16 * ss
        else:
            L, wb, wt, tail = 190 * ss, 7 * ss, 2 * ss, 20 * ss
        pts = [(cx, cy - L), (cx - wt, cy - L * 0.62), (cx - wb, cy + tail),
               (cx + wb, cy + tail), (cx + wt, cy - L * 0.62)]
        d.polygon(pts, fill=color)
        d.polygon([(cx, cy - L), (cx - wt, cy - L * 0.62), (cx - wb, cy + tail),
                   (cx, cy + tail)], fill=facet or color)
    img = img.rotate(-angle_deg, resample=Image.BICUBIC, center=(cx, cy))
    g = HANDS[kind]
    img = img.crop((g["x"] * ss, g["y"] * ss,
                    (g["x"] + g["w"]) * ss, (g["y"] + g["h"]) * ss))
    img = img.resize((g["w"], g["h"]), Image.LANCZOS)
    return shrink(img, 32)


def build_meridian():
    out = os.path.join(FACES, "meridian", "assets")
    save(gold_background(), os.path.join(out, "bg.png"))

    gold_font = load_font("serif-bold", 20)
    sw, sh = make_digit_set(os.path.join(out, "digits-gold"), gold_font, GOLD, minus="-")

    names = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
    wd_font = load_font("serif-bold", 16)
    sprs = [text_sprite(n, wd_font, GOLD, pad=2) for n in names]
    wd_w = max(s.width for s in sprs)
    wd_h = max(s.height for s in sprs)
    for n, s in zip(names, sprs):
        canvas = Image.new("RGBA", (wd_w, wd_h), (0, 0, 0, 0))
        canvas.paste(s, ((wd_w - s.width) // 2, (wd_h - s.height) // 2), s)
        save(canvas, os.path.join(out, "weekday", n + ".png"))

    percent = text_sprite("%", gold_font, GOLD, pad=2)
    save(percent, os.path.join(out, "percent.png"))

    # hands: bright set for the active face, dim set for AOD
    def hand_sets(dirname, gold, gold_dark, red, cap_color):
        directory = os.path.join(out, dirname)
        for m in range(60):
            save(hand_frame("minute", m * 6, gold, gold_dark),
                 os.path.join(directory, "minute", f"{m:02d}.png"))
        for h in range(24):
            save(hand_frame("hour", (h % 12) * 30, gold, gold_dark),
                 os.path.join(directory, "hour", f"{h:02d}.png"))
        if red is not None:
            for s_ in range(60):
                save(hand_frame("second", s_ * 6, red, None),
                     os.path.join(directory, "second", f"{s_:02d}.png"))
        cap = Image.new("RGBA", (22, 22), (0, 0, 0, 0))
        d = ImageDraw.Draw(cap)
        d.ellipse((1, 1, 20, 20), fill=cap_color)
        d.ellipse((8, 8, 13, 13), fill=(26, 22, 12))
        save(cap, os.path.join(directory, "cap.png"))

    hand_sets("hands", GOLD, (120, 94, 34), RED_SEC, GOLD_HI)
    hand_sets("hands-aod", GOLD_AOD, (64, 52, 18), None, (110, 90, 34))

    day_block = digits_block(sw, 2, 2)
    date_w = wd_w + 8 + day_block
    date_x = (212 - date_w) // 2
    date_y = 438

    def hand_widget(wid, src, dirname, subdir, kind, count, z, dim=False):
        g = HANDS[kind]
        items = [{"value": v, "asset": f"assets/{dirname}/{subdir}/{v:02d}.png"}
                 for v in range(count)]
        w = {"id": wid, "type": "image-list", "source": src, "fallback": "floor",
             "items": items, "x": g["x"], "y": g["y"], "z": z, "label": wid}
        if dim:
            w["opacity"] = 0.85
        w["allowOverlap"] = True
        return w

    widgets = [
        {"id": "bg", "type": "image", "asset": "assets/bg.png", "x": 0, "y": 0,
         "z": 0, "allowOverlap": True, "label": "Dial"},
        hand_widget("hour-hand", "hour", "hands", "hour", "hour", 24, 2),
        hand_widget("minute-hand", "minute", "hands", "minute", "minute", 60, 3),
        hand_widget("second-hand", "second", "hands", "second", "second", 60, 4),
        {"id": "cap", "type": "image", "asset": "assets/hands/cap.png",
         "x": 95, "y": 249, "z": 5, "allowOverlap": True, "label": "Cap"},
        {"id": "weekday", "type": "image-list", "source": "weekday",
         "fallback": "floor",
         "items": [{"value": i, "asset": f"assets/weekday/{n}.png"}
                   for i, n in enumerate(names)],
         "x": date_x, "y": date_y, "z": 1, "label": "Weekday"},
        {"id": "day", "type": "number", "source": "day", "digitSet": "gold",
         "digits": 2, "align": "left", "spacing": 2, "leadingZero": True,
         "x": date_x + wd_w + 8, "y": date_y, "z": 1, "label": "Day"},
        {"id": "battery", "type": "number", "source": "battery",
         "digitSet": "gold", "digits": 3, "align": "center", "spacing": 2,
         "leadingZero": False, "unitAsset": "assets/percent.png",
         "x": 106, "y": 474, "z": 1, "label": "Battery"},
    ]

    aod_widgets = [
        hand_widget("aod-hour-hand", "hour", "hands-aod", "hour", "hour", 24, 1, dim=True),
        hand_widget("aod-minute-hand", "minute", "hands-aod", "minute", "minute", 60, 2, dim=True),
        {"id": "aod-cap", "type": "image", "asset": "assets/hands-aod/cap.png",
         "x": 95, "y": 249, "z": 3, "allowOverlap": True, "label": "AOD cap"},
        {"id": "aod-day", "type": "number", "source": "day", "digitSet": "gold",
         "digits": 2, "align": "center", "spacing": 2, "leadingZero": True,
         "opacity": 0.5, "x": 106, "y": 474, "z": 1, "label": "AOD day"},
    ]

    layout = {
        "formatVersion": 1,
        "canvas": {"width": 212, "height": 520, "clip": "pill"},
        "assets": {"digitSets": {
            "gold": {"digits": [f"assets/digits-gold/{i}.png" for i in range(10)],
                     "minus": "assets/digits-gold/minus.png"},
        }},
        "normal": {"background": "#000000", "widgets": widgets},
        "aod": {"enabled": True, "background": "#000000", "widgets": aod_widgets},
    }
    manifest = {
        "formatVersion": 1, "id": "107230003", "name": "Meridian",
        "author": "Band 10 Faces", "version": "1.0.0",
        "description": "Rolex-inspired analogue face: a gold minute track that wraps the whole screen edge, applied hour markers, dauphine hands, red seconds and a date.",
        "license": "CC0", "device": "xiaomi-smart-band-10",
        "preview": "generated", "output": "meridian",
        "compiler": {"target": "native", "imageCompression": True},
    }
    write_project("meridian", manifest, layout)


def write_project(name, manifest, layout):
    base = os.path.join(FACES, name)
    with open(os.path.join(base, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    with open(os.path.join(base, "layout.json"), "w") as f:
        json.dump(layout, f, indent=2)
        f.write("\n")
    print(f"built {name}: {manifest['name']}")


if __name__ == "__main__":
    build_aura()
    build_glyph()
    build_meridian()
    print("done")
