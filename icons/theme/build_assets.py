""" Generates the bitmap assets used by the modern WeatherFlow PiConsole theme.

This is a development tool only. The generated PNG files are committed to the
repository, so it never needs to run on the Raspberry Pi. Re-run it after
changing any of the colours or dimensions below:

    pip install pillow
    python icons/theme/build_assets.py

Every asset is drawn at SS-times its final size and then downsampled, which
gives clean anti-aliased edges when Kivy rotates or scales the textures.
"""

from PIL import Image, ImageDraw, ImageFilter
import math
import os
import random

OUT = os.path.dirname(os.path.abspath(__file__))
SS  = 4


def hex_rgba(value, alpha=255):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4)) + (alpha,)


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))


def gradient_stops(stops, t):
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return lerp(c0, c1, (t - t0) / (t1 - t0) if t1 > t0 else 0)
    return stops[-1][1]


def finish(img, size, name):
    img = img.resize(size, Image.LANCZOS)
    img.save(os.path.join(OUT, name), optimize=True)
    print('wrote', name, size)


def glow(layer, radius):
    """ Return a blurred copy of layer to use as a soft outer glow """
    return layer.filter(ImageFilter.GaussianBlur(radius))


# ==============================================================================
# Screen background: deep navy vertical gradient with a soft top glow
# ==============================================================================
def background():
    w, h = 800, 480
    img = Image.new('RGB', (w, h))
    px = img.load()
    top, bottom = hex_rgba('#101a2e'), hex_rgba('#05080f')
    glow_col = hex_rgba('#1d3156')
    rnd = random.Random(7)
    for y in range(h):
        base = lerp(top, bottom, (y / (h - 1)) ** 0.9)
        for x in range(w):
            dx, dy = (x - w * 0.5) / (w * 0.75), (y - h * 0.05) / (h * 0.9)
            g = max(0.0, 1 - math.hypot(dx, dy)) ** 2 * 0.55
            c = lerp(base, glow_col, g)
            n = rnd.uniform(-0.8, 0.8)
            px[x, y] = tuple(max(0, min(255, int(v + n))) for v in c[:3])
    img.save(os.path.join(OUT, 'background.png'), optimize=True)
    print('wrote background.png', (w, h))


# ==============================================================================
# Card sheen: very subtle white highlight that fades out down the card
# ==============================================================================
def sheen():
    w, h = 4, 256
    img = Image.new('RGBA', (w, h))
    px = img.load()
    for y in range(h):
        t = y / (h - 1)
        a = int(14 * max(0.0, 1 - t / 0.55) ** 1.6)
        for x in range(w):
            px[x, y] = (255, 255, 255, a)
    img.save(os.path.join(OUT, 'sheen.png'), optimize=True)
    print('wrote sheen.png', (w, h))


# ==============================================================================
# Wind compass dial: ring with 5 degree ticks
# ==============================================================================
def compass_dial():
    size = 512
    S = size * SS
    c = S / 2
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = S * 0.455
    ring_w = S * 0.018
    d.ellipse([c - r - ring_w / 2, c - r - ring_w / 2, c + r + ring_w / 2, c + r + ring_w / 2],
              outline=hex_rgba('#24304a'), width=int(ring_w))
    for deg in range(0, 360, 5):
        a = math.radians(deg)
        if deg % 90 == 0:
            length, width, col = 0.075, 0.012, hex_rgba('#8a97b0')
        elif deg % 45 == 0:
            length, width, col = 0.055, 0.009, hex_rgba('#56637d')
        elif deg % 15 == 0:
            length, width, col = 0.040, 0.007, hex_rgba('#3a4762')
        else:
            length, width, col = 0.026, 0.005, hex_rgba('#2b3650')
        r0 = r - ring_w * 1.4
        r1 = r0 - S * length
        p0 = (c + r0 * math.sin(a), c - r0 * math.cos(a))
        p1 = (c + r1 * math.sin(a), c - r1 * math.cos(a))
        d.line([p0, p1], fill=col, width=int(S * width))
    finish(img, (size, size), 'compass_dial.png')


# ==============================================================================
# Wind compass pointer: glowing marker on the ring (rotated by Kivy)
# ==============================================================================
def compass_pointer():
    size = 512
    S = size * SS
    c = S / 2
    r = S * 0.455
    accent = hex_rgba('#4cc9f0')

    # Active arc segment fading away from the pointer
    arc = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    da = ImageDraw.Draw(arc)
    ring_w = S * 0.018
    for step in range(-40, 41):
        t = abs(step) / 40
        alpha = int(235 * (1 - t) ** 1.8)
        a0, a1 = step - 0.6 - 90, step + 0.6 - 90
        da.arc([c - r - ring_w / 2, c - r - ring_w / 2, c + r + ring_w / 2, c + r + ring_w / 2],
               a0, a1, fill=accent[:3] + (alpha,), width=int(ring_w))

    # Triangular marker pointing in towards the dial centre
    tri = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dt = ImageDraw.Draw(tri)
    tip_y = c - r + S * 0.085
    base_y = c - r - S * 0.030
    half = S * 0.052
    dt.polygon([(c, tip_y), (c - half, base_y), (c + half, base_y)], fill=accent)

    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    halo = glow(tri, S * 0.018)
    img.alpha_composite(halo)
    img.alpha_composite(arc)
    img.alpha_composite(tri)
    finish(img, (size, size), 'compass_pointer.png')


# ==============================================================================
# Small direction pointer (average wind direction badge)
# ==============================================================================
def mini_pointer():
    size = 128
    S = size * SS
    c = S / 2
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.polygon([(c, S * 0.10), (c - S * 0.20, S * 0.62), (c, S * 0.50), (c + S * 0.20, S * 0.62)],
              fill=hex_rgba('#7bd88f'))
    finish(img, (size, size), 'mini_pointer.png')


# ==============================================================================
# Barometer gauge arc (upper half of the dial) and rotating knob
# ==============================================================================
GAUGE_R = 0.455


def gauge_arc():
    size = 512
    S = size * SS
    c = S / 2
    r = S * GAUGE_R
    w = S * 0.040
    stops = [(0.00, hex_rgba('#8b7cf6')), (0.35, hex_rgba('#4cc9f0')),
             (0.65, hex_rgba('#7bd88f')), (1.00, hex_rgba('#ffb547'))]
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Coloured track drawn as many short segments to get an angular gradient
    steps = 360
    for i in range(steps):
        t = i / (steps - 1)
        ang = 180 + 180 * t
        col = gradient_stops(stops, t)
        d.arc([c - r, c - r, c + r, c + r], ang - 0.4, ang + 0.6, fill=col, width=int(w))

    # Rounded caps
    for t, ang in ((0.0, 180), (1.0, 360)):
        col = gradient_stops(stops, t)
        x = c + (r - w / 2) * math.cos(math.radians(ang))
        y = c + (r - w / 2) * math.sin(math.radians(ang))
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)

    # Inner scale ticks every 10 % of the range
    for i in range(11):
        ang = math.radians(180 + 18 * i)
        major = i % 5 == 0
        r0 = r - w - S * 0.022
        r1 = r0 - S * (0.045 if major else 0.026)
        col = hex_rgba('#6b7893') if major else hex_rgba('#36435e')
        d.line([(c + r0 * math.cos(ang), c + r0 * math.sin(ang)),
                (c + r1 * math.cos(ang), c + r1 * math.sin(ang))],
               fill=col, width=int(S * (0.010 if major else 0.007)))

    img = img.crop((0, 0, S, S // 2))
    finish(img, (size, size // 2), 'gauge_arc.png')


def gauge_knob():
    size = 512
    S = size * SS
    c = S / 2
    r = S * GAUGE_R - S * 0.020
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    knob = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(knob)
    outer = S * 0.040
    inner = S * 0.024
    cy = c - r
    d.ellipse([c - outer, cy - outer, c + outer, cy + outer], fill=hex_rgba('#0b1120'))
    d.ellipse([c - inner, cy - inner, c + inner, cy + inner], fill=hex_rgba('#ffffff'))
    halo = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([c - outer * 1.2, cy - outer * 1.2, c + outer * 1.2, cy + outer * 1.2],
                                 fill=(255, 255, 255, 70))
    img.alpha_composite(glow(halo, S * 0.02))
    img.alpha_composite(knob)
    finish(img, (size, size), 'gauge_knob.png')


# ==============================================================================
# Lightning bolt badges (idle and strike)
# ==============================================================================
BOLT = [(0.58, 0.08), (0.27, 0.55), (0.47, 0.55), (0.40, 0.92), (0.74, 0.42), (0.53, 0.42), (0.64, 0.08)]


def bolt(name, fill_top, fill_bottom, ring, glow_col):
    size = 256
    S = size * SS
    c = S / 2
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))

    # Ring
    ring_img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    rw = S * 0.035
    r = S * 0.44
    ImageDraw.Draw(ring_img).ellipse([c - r, c - r, c + r, c + r], outline=ring, width=int(rw))

    # Bolt filled with a vertical gradient
    pts = [(c + (x - 0.5) * S * 0.78, c + (y - 0.5) * S * 0.78) for x, y in BOLT]
    mask = Image.new('L', (S, S), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    grad = Image.new('RGBA', (S, S))
    gp = ImageDraw.Draw(grad)
    for y in range(S):
        gp.line([(0, y), (S, y)], fill=lerp(fill_top, fill_bottom, y / (S - 1)))
    bolt_img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    bolt_img.paste(grad, (0, 0), mask)

    if glow_col:
        halo = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        halo.paste(Image.new('RGBA', (S, S), glow_col), (0, 0), mask)
        img.alpha_composite(glow(halo, S * 0.05))
        img.alpha_composite(glow(halo, S * 0.02))
    img.alpha_composite(ring_img)
    img.alpha_composite(bolt_img)
    finish(img, (size, size), name)


# ==============================================================================
# Rain gauge water texture. The texture is eight gauge-widths wide and Kivy
# scrolls it by seven gauge-widths before looping, so the wave count must be a
# multiple of eight for the loop to be seamless.
# ==============================================================================
def water():
    w, h = 2048, 768
    waves = 16
    amp = 16
    crest = 26
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = img.load()
    top, bottom = hex_rgba('#62d6f7', 235), hex_rgba('#2f6fe0', 235)
    for x in range(w):
        surface = crest + amp * math.sin(2 * math.pi * waves * x / w)
        for y in range(h):
            if y < surface - 1:
                continue
            t = (y - crest) / (h - crest)
            col = lerp(top, bottom, max(0.0, min(1.0, t)))
            if y < surface:
                col = col[:3] + (int(col[3] * (y - surface + 1)),)
            elif y < surface + 5:
                k = 1 - (y - surface) / 5
                col = lerp(col, (200, 245, 255, 245), 0.55 * k)
            px[x, y] = col
    img.save(os.path.join(OUT, 'water.png'), optimize=True)
    print('wrote water.png', (w, h))


if __name__ == '__main__':
    background()
    sheen()
    compass_dial()
    compass_pointer()
    mini_pointer()
    gauge_arc()
    gauge_knob()
    bolt('lightningBolt.png',
         hex_rgba('#5b6782'), hex_rgba('#3a4660'), hex_rgba('#24304a'), None)
    bolt('lightningBoltStrike.png',
         hex_rgba('#fff1a8'), hex_rgba('#ffb547'), hex_rgba('#ffb547', 150), hex_rgba('#ffb547', 170))
    water()
