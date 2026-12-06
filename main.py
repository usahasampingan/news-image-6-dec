#!/usr/bin/env python3
"""Sum up 6 December 2026's world news in one image.

Pure Python 3 standard library only (no PIL, no network). Draws a
newspaper front page -- masthead with the date, five story panels with
a drawn pictogram, a short headline and a two-line summary each -- and
writes it as a deterministic PNG to /output/entry.png (or
$MAKEFUN_OUTPUT_DIR/entry.png).

Gate: PNG, at most 1 MiB and 1024x1024 px, byte-identical across runs.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font
# 5x7 bitmap font: each glyph is 7 rows of 5 cells, '#' = ink.
FONT = {
    'A': (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    'B': ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
    'C': (" ####", "#    ", "#    ", "#    ", "#    ", "#    ", " ####"),
    'D': ("#### ", "#   #", "#   #", "#   #", "#   #", "#   #", "#### "),
    'E': ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#####"),
    'F': ("#####", "#    ", "#    ", "#### ", "#    ", "#    ", "#    "),
    'G': (" ####", "#    ", "#    ", "# ###", "#   #", "#   #", " ### "),
    'H': ("#   #", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    'I': ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "#####"),
    'J': ("  ###", "   # ", "   # ", "   # ", "   # ", "#  # ", " ##  "),
    'K': ("#   #", "#  # ", "# #  ", "##   ", "# #  ", "#  # ", "#   #"),
    'L': ("#    ", "#    ", "#    ", "#    ", "#    ", "#    ", "#####"),
    'M': ("#   #", "## ##", "# # #", "# # #", "#   #", "#   #", "#   #"),
    'N': ("#   #", "##  #", "##  #", "# # #", "#  ##", "#  ##", "#   #"),
    'O': (" ### ", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    'P': ("#### ", "#   #", "#   #", "#### ", "#    ", "#    ", "#    "),
    'Q': (" ### ", "#   #", "#   #", "#   #", "# # #", "#  # ", " ## #"),
    'R': ("#### ", "#   #", "#   #", "#### ", "# #  ", "#  # ", "#   #"),
    'S': (" ####", "#    ", "#    ", " ### ", "    #", "    #", "#### "),
    'T': ("#####", "  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "  #  "),
    'U': ("#   #", "#   #", "#   #", "#   #", "#   #", "#   #", " ### "),
    'V': ("#   #", "#   #", "#   #", "#   #", "#   #", " # # ", "  #  "),
    'W': ("#   #", "#   #", "#   #", "# # #", "# # #", "## ##", "#   #"),
    'X': ("#   #", "#   #", " # # ", "  #  ", " # # ", "#   #", "#   #"),
    'Y': ("#   #", "#   #", " # # ", "  #  ", "  #  ", "  #  ", "  #  "),
    'Z': ("#####", "    #", "   # ", "  #  ", " #   ", "#    ", "#####"),
    '0': (" ### ", "#  ##", "# # #", "##  #", "#   #", "#   #", " ### "),
    '1': ("  #  ", " ##  ", "  #  ", "  #  ", "  #  ", "  #  ", " ### "),
    '2': (" ### ", "#   #", "    #", "   # ", "  #  ", " #   ", "#####"),
    '3': ("#### ", "    #", "    #", " ### ", "    #", "    #", "#### "),
    '4': ("   # ", "  ## ", " # # ", "#  # ", "#####", "   # ", "   # "),
    '5': ("#####", "#    ", "#### ", "    #", "    #", "#   #", " ### "),
    '6': (" ### ", "#    ", "#    ", "#### ", "#   #", "#   #", " ### "),
    '7': ("#####", "    #", "   # ", "  #  ", "  #  ", "  #  ", "  #  "),
    '8': (" ### ", "#   #", "#   #", " ### ", "#   #", "#   #", " ### "),
    '9': (" ### ", "#   #", "#   #", " ####", "    #", "    #", " ### "),
    ' ': ("     ", "     ", "     ", "     ", "     ", "     ", "     "),
    ',': ("     ", "     ", "     ", "     ", " ##  ", " ##  ", "#    "),
    '.': ("     ", "     ", "     ", "     ", "     ", " ##  ", "     "),
    ':': ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", "     "),
    ';': ("     ", " ##  ", " ##  ", "     ", " ##  ", " ##  ", " #   "),
    "'": ("  #  ", "  #  ", "  #  ", "     ", "     ", "     ", "     "),
    '-': ("     ", "     ", "     ", " ### ", "     ", "     ", "     "),
    '/': ("    #", "    #", "   # ", "  #  ", " #   ", "#    ", "#    "),
    '(': ("   ##", "  #  ", " #   ", " #   ", " #   ", "  #  ", "   ##"),
    ')': ("##   ", "  #  ", "   # ", "   # ", "   # ", "  #  ", "##   "),
    '!': ("  #  ", "  #  ", "  #  ", "  #  ", "  #  ", "     ", "  #  "),
    '?': (" ### ", "#   #", "    #", "   # ", "  #  ", "     ", "  #  "),
    '%': ("##  #", "## # ", "   # ", "  #  ", " #   ", "# ## ", "#  ##"),
    '+': ("     ", "  #  ", "  #  ", "#####", "  #  ", "  #  ", "     "),
    '=': ("     ", "     ", "#####", "     ", "#####", "     ", "     "),
}

# ---------------------------------------------------------------- canvas
PAPER = (247, 243, 234)
INK = (20, 20, 20)
NAVY = (20, 33, 61)
GOLD = (201, 162, 39)
GREY = (90, 90, 90)
WHITE = (255, 255, 255)


class Canvas:
    """A plain RGB pixel buffer with tiny drawing primitives."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg) * (w * h)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, thick, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if (r - thick) ** 2 <= d2 <= r * r:
                    self.set(xx, yy, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        while True:
            self.set(x, y, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def thick_line(self, x0, y0, x1, y1, t, c):
        for ox in range(-(t // 2), t // 2 + 1):
            for oy in range(-(t // 2), t // 2 + 1):
                self.line(x0 + ox, y0 + oy, x1 + ox, y1 + oy, c)

    def text(self, x, y, s, scale, c):
        """Draw uppercase ASCII text; returns width in px."""
        cx = x
        for ch in s.upper():
            glyph = FONT.get(ch, FONT[' '])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == '#':
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx - x - scale  # width without trailing space

    def text_w(self, s, scale):
        return len(s) * 6 * scale - scale

    def text_center(self, y, s, scale, c):
        w = self.text_w(s, scale)
        self.text((self.w - w) // 2, y, s, scale, c)


# ---------------------------------------------------------------- icons
def icon_gambia(cv, x, y, s):
    # Marble ballot: a steel drum, three marbles dropping in, and the
    # Gambian flag (red, blue, green) as a band along the bottom.
    cv.rect(x, y, s, s, (214, 232, 242))
    # Drum body.
    cv.rect(x + 42, y + 42, 66, 78, (140, 150, 160))
    cv.rect(x + 42, y + 42, 66, 10, (90, 100, 110))
    cv.rect(x + 42, y + 76, 66, 6, (90, 100, 110))
    cv.rect(x + 42, y + 108, 66, 6, (90, 100, 110))
    cv.rect(x + 38, y + 36, 74, 8, (110, 120, 130))
    # Marbles dropping into the drum.
    cv.disc(x + 58, y + 22, 9, (206, 17, 38))
    cv.disc(x + 80, y + 14, 9, (0, 122, 61))
    cv.disc(x + 102, y + 22, 9, (12, 33, 139))
    cv.disc(x + 58, y + 20, 3, (255, 150, 150))
    cv.disc(x + 80, y + 12, 3, (150, 255, 190))
    cv.disc(x + 102, y + 20, 3, (150, 180, 255))
    # Gambian flag band.
    cv.rect(x, y + s - 30, s, 9, (206, 17, 38))
    cv.rect(x, y + s - 21, s, 3, WHITE)
    cv.rect(x, y + s - 18, s, 9, (12, 33, 139))
    cv.rect(x, y + s - 9, s, 3, WHITE)
    cv.rect(x, y + s - 6, s, 6, (0, 122, 61))


def icon_gaza(cv, x, y, s):
    # A tent in the rain, water rising around it.
    cv.rect(x, y, s, s * 62 // 100, (168, 203, 230))
    cv.rect(x, y + s * 62 // 100, s, s - s * 62 // 100, (206, 186, 148))
    # Rain: short diagonal streaks.
    for rx, ry in ((14, 8), (44, 20), (74, 6), (104, 18), (128, 8),
                   (28, 40), (60, 48), (96, 40), (122, 48)):
        cv.line(x + rx, y + ry, x + rx - 6, y + ry + 12, (90, 130, 190))
    # Tent: filled triangle with a dark door.
    apex_x, apex_y = x + s // 2, y + 46
    base_y = y + 118
    for dy in range(0, base_y - apex_y + 1):
        half = int(dy * 52 / (base_y - apex_y))
        cv.rect(apex_x - half, apex_y + dy, half * 2 + 1, 1, (238, 232, 214))
    cv.rect(apex_x - 12, base_y - 26, 24, 26, (60, 55, 48))
    # Flood water: two wavy lines across the ground.
    for wx in range(x + 4, x + s - 4, 24):
        cv.line(wx, y + 130, wx + 12, y + 124, (0, 90, 160))
        cv.line(wx, y + 142, wx + 12, y + 136, (0, 90, 160))


def icon_lebanon(cv, x, y, s):
    # A road barricade at dusk, a burning tyre, smoke above.
    cv.rect(x, y, s, s, (64, 64, 78))
    cv.rect(x, y + 96, s, s - 96, (38, 38, 44))
    # Smoke puffs.
    cv.disc(x + 104, y + 22, 12, (120, 120, 130))
    cv.disc(x + 118, y + 12, 9, (140, 140, 150))
    cv.disc(x + 88, y + 12, 8, (120, 120, 130))
    # Striped barrier board.
    for i in range(6):
        col = (200, 30, 30) if i % 2 == 0 else WHITE
        cv.rect(x + 12 + i * 21, y + 58, 21, 16, col)
    cv.rect(x + 20, y + 74, 8, 24, (90, 90, 96))
    cv.rect(x + 122, y + 74, 8, 24, (90, 90, 96))
    # Burning tyre on the road.
    cv.ring(x + 106, y + 122, 18, 7, (10, 10, 12))
    cv.disc(x + 106, y + 100, 10, (255, 120, 0))
    cv.disc(x + 106, y + 104, 5, (255, 220, 60))
    cv.disc(x + 92, y + 106, 6, (255, 140, 20))


def icon_wallstreet(cv, x, y, s):
    # Candlestick chart climbing, a gold arrow, a small clock at 9.
    cv.rect(x, y, s, s, (16, 36, 60))
    # Candles: (x offset, top, height, colour).
    for cx, top, hgt, col in ((18, 96, 34, (0, 180, 90)),
                              (48, 78, 30, (200, 60, 60)),
                              (78, 62, 26, (0, 180, 90)),
                              (108, 44, 30, (0, 180, 90))):
        cv.line(x + cx + 9, y + top - 10, x + cx + 9, y + top + hgt + 10,
                (180, 180, 180))
        cv.rect(x + cx, y + top, 18, hgt, col)
    # Rising arrow across the chart.
    cv.thick_line(x + 12, y + 108, x + s - 14, y + 26, 5, (255, 210, 60))
    cv.thick_line(x + s - 14, y + 26, x + s - 34, y + 28, 5, (255, 210, 60))
    cv.thick_line(x + s - 14, y + 26, x + s - 16, y + 46, 5, (255, 210, 60))
    # Clock face showing nine o'clock, bottom right (kept clear of
    # the arrow, which ends at the top right).
    cv.disc(x + s - 26, y + s - 24, 15, WHITE)
    cv.ring(x + s - 26, y + s - 24, 15, 2, (20, 20, 20))
    cv.line(x + s - 26, y + s - 24, x + s - 26, y + s - 35, (20, 20, 20))
    cv.line(x + s - 26, y + s - 24, x + s - 36, y + s - 24, (20, 20, 20))


def icon_riyadh(cv, x, y, s):
    # A blue shield with a white check, a small drone above it and a
    # gold interceptor trail rising from the city below.
    cv.rect(x, y, s, s * 58 // 100, (135, 206, 235))
    cv.rect(x, y + s * 58 // 100, s, s - s * 58 // 100, (214, 196, 160))
    # City skyline along the bottom.
    for bx, bw, bh in ((8, 26, 34), (40, 20, 48), (66, 30, 30),
                       (102, 22, 42), (128, 16, 26)):
        cv.rect(x + bx, y + s - bh, bw, bh, (120, 110, 95))
    # Drone silhouette, top left.
    cv.rect(x + 18, y + 18, 26, 8, (40, 40, 46))
    cv.rect(x + 10, y + 14, 14, 3, (40, 40, 46))
    cv.rect(x + 38, y + 14, 14, 3, (40, 40, 46))
    cv.rect(x + 28, y + 26, 6, 8, (40, 40, 46))
    # Interceptor trail: dashed gold line up to the shield.
    for i in range(0, 5):
        yy = y + s - 22 - i * 14
        cv.disc(x + s - 30 - i * 3, yy, 3, (255, 180, 40))
    # Shield.
    cx, cy = x + s // 2 + 12, y + 66
    cv.rect(cx - 26, cy - 26, 52, 44, (20, 60, 140))
    cv.disc(cx, cy + 18, 26, (20, 60, 140))
    cv.ring(cx, cy, 30, 3, WHITE)
    # White check inside the shield.
    cv.thick_line(cx - 14, cy + 2, cx - 4, cy + 12, 5, WHITE)
    cv.thick_line(cx - 4, cy + 12, cx + 16, cy - 12, 5, WHITE)


# ---------------------------------------------------------------- stories
# (headline, summary line 1, summary line 2, icon fn, accent colour)
STORIES = [
    ("BARROW LEADS GAMBIA COUNT",
     "President Barrow ahead with 49% as",
     "marble votes are counted in Gambia.",
     icon_gambia, (0, 122, 61)),
    ("GAZA TENT CAMPS FLOODED",
     "Storms flood 103,630 tents; over",
     "220,000 displaced hit, more rain due.",
     icon_gaza, (0, 90, 160)),
    ("LEBANON CLASHES: 100 HURT",
     "Injured security toll rises to 100",
     "as Hezbollah protests enter day six.",
     icon_lebanon, (179, 25, 66)),
    ("WALL STREET GOES 23/5",
     "US stocks trade 23 hours a day as",
     "Nasdaq opens a new overnight session.",
     icon_wallstreet, (34, 139, 34)),
    ("SAUDI DOWNS HOUTHI DRONES",
     "Two drones aimed at Riyadh shot",
     "down; coalition hits launchers.",
     icon_riyadh, (255, 140, 30)),
]


def draw():
    cv = Canvas(W, H, PAPER)

    # Masthead.
    cv.rect(0, 0, W, 118, NAVY)
    cv.text_center(16, "THE WORLD IN ONE PAGE", 5, WHITE)
    cv.text_center(66, "SUNDAY, 6 DECEMBER 2026", 3, GOLD)
    cv.rect(0, 118, W, 4, GOLD)

    # Story rows.
    y = 130
    row_h, gap = 164, 8
    for headline, l1, l2, icon, accent in STORIES:
        cv.rect(0, y, 8, row_h, accent)
        cv.rect(20, y + 7, 150, 150, WHITE)
        icon(cv, 20, y + 7, 150)
        cv.text(190, y + 16, headline, 5, INK)
        cv.text(190, y + 66, l1, 3, (40, 40, 40))
        cv.text(190, y + 94, l2, 3, (40, 40, 40))
        cv.rect(190, y + 132, 810, 3, (210, 205, 190))
        y += row_h + gap

    # Footer.
    cv.text_center(982, "SOURCES: REUTERS - AP - AFP - BLOOMBERG - MENAFN", 2, GREY)
    return cv


# ---------------------------------------------------------------- png
def chunk(typ, data):
    body = struct.pack(">I", len(data)) + typ + data
    return body + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)


def encode_png(cv):
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)  # filter: none
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    png = encode_png(draw())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png)


if __name__ == "__main__":
    main()
