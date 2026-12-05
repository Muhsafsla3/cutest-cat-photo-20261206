#!/usr/bin/env python3
"""Cutest Cat Photo Contest -- "Milo's sunny hello".

Draws a 1024x1024 PNG illustration of a chubby orange tabby kitten
("Milo says hi!") with a hand-written PNG encoder. Python 3.13 stdlib
only, no network, no randomness, no time, no reading files. Deterministic:
the same bytes on every run.

Output: $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).
"""
import binascii
import math
import os
import struct
import zlib

W = 1024
H = 1024

CREAM = (255, 246, 232)
PEACH = (255, 217, 168)
ORANGE = (242, 162, 75)
DARK_ORANGE = (217, 127, 43)
LIGHT_CREAM = (253, 235, 200)
PINK = (247, 168, 184)
RED = (217, 79, 61)
BROWN = (138, 109, 75)
DARK_BROWN = (91, 58, 30)
WHITE = (255, 255, 255)
NOSE_PINK = (242, 125, 141)
HEART = (255, 201, 214)
PAW = (232, 201, 160)

# 5x7 bitmap font: each glyph is 7 rows of 5 characters ('1' = on).
FONT = {
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'i': ("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    'l': ("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    'o': ("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    's': ("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    'a': ("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    'y': ("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    'h': ("10000", "10000", "10110", "11001", "10001", "10001", "10001"),
    '!': ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _idx(x, y):
    return (y * W + x) * 3


def set_px(buf, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = _idx(x, y)
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def fill_span(buf, y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i0 = _idx(x0, y)
    n = x1 - x0 + 1
    buf[i0:i0 + n * 3] = bytes(color) * n


def fill_circle(buf, cx, cy, r, color):
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(r * r - dy * dy))
        fill_span(buf, cy + dy, cx - dx, cx + dx, color)


def fill_ellipse(buf, cx, cy, rx, ry, color):
    for dy in range(-ry, ry + 1):
        t = 1.0 - (dy * dy) / float(ry * ry)
        dx = int(rx * math.sqrt(max(0.0, t)))
        fill_span(buf, cy + dy, cx - dx, cx + dx, color)


def fill_polygon(buf, points, color):
    ys = [p[1] for p in points]
    y0 = max(0, min(ys))
    y1 = min(H - 1, max(ys))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for k in range(n):
            x1, y1p = points[k]
            x2, y2p = points[(k + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / float(y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_span(buf, y, int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), color)


def draw_line(buf, x0, y0, x1, y1, color):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_px(buf, x0, y0, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def draw_thick_line(buf, x0, y0, x1, y1, width, color):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = width // 2
    for s in range(steps + 1):
        t = s / float(steps)
        x = int(round(x0 + (x1 - x0) * t))
        y = int(round(y0 + (y1 - y0) * t))
        fill_circle(buf, x, y, r, color)


def draw_heart(buf, cx, cy, s, color):
    r = s // 2
    fill_circle(buf, cx - r, cy - 2, r, color)
    fill_circle(buf, cx + r, cy - 2, r, color)
    fill_polygon(buf, [(cx - 2 * r, cy + 2), (cx + 2 * r, cy + 2),
                       (cx, cy + 2 * r + 2)], color)


def draw_paw_print(buf, cx, cy, s, color):
    fill_ellipse(buf, cx, cy, s, (s * 3) // 4, color)
    tr = max(2, s // 3)
    fill_circle(buf, cx - s, cy - s, tr, color)
    fill_circle(buf, cx, cy - s - 2, tr, color)
    fill_circle(buf, cx + s, cy - s, tr, color)


def draw_text(buf, text, x, y, scale, color):
    cx = x
    for ch in text:
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '1':
                    for dy in range(scale):
                        for dx in range(scale):
                            set_px(buf, cx + col * scale + dx,
                                   y + row * scale + dy, color)
        cx += 5 * scale + scale


def text_width(text, scale):
    return len(text) * (5 * scale + scale) - scale


def draw_background(buf):
    # Soft peach radial glow centred behind the head (512, 380).
    gx, gy, gr = 512, 380, 340
    for y in range(gy - gr, gy + gr + 1):
        for x in range(gx - gr, gx + gr + 1):
            d = math.sqrt((x - gx) ** 2 + (y - gy) ** 2)
            if d < gr:
                t = d / float(gr)
                r = int(PEACH[0] + (CREAM[0] - PEACH[0]) * t)
                g = int(PEACH[1] + (CREAM[1] - PEACH[1]) * t)
                b = int(PEACH[2] + (CREAM[2] - PEACH[2]) * t)
                set_px(buf, x, y, (r, g, b))
    # Small pale hearts and paw prints near the corners.
    for hx, hy in ((88, 108), (936, 108), (88, 916), (936, 916)):
        draw_heart(buf, hx, hy, 16, HEART)
    for px, py in ((170, 210), (854, 210), (170, 830), (854, 830)):
        draw_paw_print(buf, px, py, 12, PAW)
    return buf


def draw_cat(buf):
    # Curled tail sweeping to the right (drawn before the body).
    tail_pts = [(650, 720), (740, 770), (820, 800), (860, 770), (845, 730)]
    for a, b in zip(tail_pts, tail_pts[1:]):
        draw_thick_line(buf, a[0], a[1], b[0], b[1], 56, ORANGE)
    for (x0, y0, x1, y1) in ((705, 735, 735, 780), (775, 770, 805, 812),
                             (835, 745, 855, 790)):
        draw_thick_line(buf, x0, y0, x1, y1, 12, DARK_ORANGE)
    # Sitting body and lighter belly patch.
    fill_ellipse(buf, 512, 640, 180, 165, ORANGE)
    fill_ellipse(buf, 512, 690, 105, 95, LIGHT_CREAM)
    # Left paw resting on the ground.
    fill_ellipse(buf, 392, 792, 58, 30, ORANGE)
    for bx, by in ((372, 772), (392, 766), (412, 772)):
        fill_circle(buf, bx, by, 8, PINK)
    # Ears (outer triangles first; the head circle overlaps their bases).
    fill_polygon(buf, [(388, 268), (408, 168), (492, 238)], ORANGE)
    fill_polygon(buf, [(636, 268), (616, 168), (532, 238)], ORANGE)
    # Big round head.
    fill_circle(buf, 512, 380, 200, ORANGE)
    # Pink inner ears.
    fill_polygon(buf, [(412, 250), (424, 196), (470, 232)], PINK)
    fill_polygon(buf, [(612, 250), (600, 196), (554, 232)], PINK)
    # Forehead tabby stripes (3 short curved stripes).
    draw_thick_line(buf, 468, 208, 476, 248, 12, DARK_ORANGE)
    draw_thick_line(buf, 512, 192, 512, 236, 12, DARK_ORANGE)
    draw_thick_line(buf, 556, 208, 548, 248, 12, DARK_ORANGE)
    # Cheek stripes.
    draw_thick_line(buf, 330, 430, 360, 445, 10, DARK_ORANGE)
    draw_thick_line(buf, 330, 470, 360, 460, 10, DARK_ORANGE)
    draw_thick_line(buf, 694, 430, 664, 445, 10, DARK_ORANGE)
    draw_thick_line(buf, 694, 470, 664, 460, 10, DARK_ORANGE)
    # Huge round eyes: white, dark brown iris, white sparkle dots.
    for ex in (430, 594):
        fill_circle(buf, ex, 360, 52, WHITE)
        fill_circle(buf, ex, 360, 26, DARK_BROWN)
        fill_circle(buf, ex - 12, 346, 8, WHITE)
        fill_circle(buf, ex + 14, 374, 4, WHITE)
    # Tiny pink triangle nose and smiling mouth.
    fill_polygon(buf, [(496, 436), (528, 436), (512, 458)], NOSE_PINK)
    draw_thick_line(buf, 512, 458, 512, 474, 4, BROWN)
    draw_thick_line(buf, 512, 474, 492, 486, 4, BROWN)
    draw_thick_line(buf, 512, 474, 532, 486, 4, BROWN)
    # Soft blush circles on the cheeks.
    fill_circle(buf, 388, 455, 24, PINK)
    fill_circle(buf, 636, 455, 24, PINK)
    # Three thin whiskers on each side.
    for (x0, y0, x1, y1) in ((340, 420, 238, 398), (338, 448, 232, 448),
                             (340, 476, 238, 498)):
        draw_line(buf, x0, y0, x1, y1, BROWN)
    for (x0, y0, x1, y1) in ((684, 420, 786, 398), (686, 448, 792, 448),
                             (684, 476, 786, 498)):
        draw_line(buf, x0, y0, x1, y1, BROWN)
    # Raised right front paw with three pink toe beans.
    fill_ellipse(buf, 662, 700, 46, 36, ORANGE)
    for bx, by in ((642, 678), (662, 670), (682, 678)):
        fill_circle(buf, bx, by, 9, PINK)
    # Red bow tie at the neck.
    fill_polygon(buf, [(512, 560), (448, 528), (448, 592)], RED)
    fill_polygon(buf, [(512, 560), (576, 528), (576, 592)], RED)
    fill_circle(buf, 512, 560, 17, RED)
    return buf


def draw_caption(buf):
    caption = "Milo says hi!"
    scale = 3
    cw = text_width(caption, scale)
    draw_text(buf, caption, (W - cw) // 2, 950, scale, BROWN)


def render():
    buf = bytearray(bytes(CREAM) * (W * H))
    draw_background(buf)
    draw_cat(buf)
    draw_caption(buf)
    return buf


def _chunk(kind, data):
    crc = binascii.crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)


def write_png(buf):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    row_len = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * row_len:(y + 1) * row_len]
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    data = write_png(render())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)
    print("Wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
