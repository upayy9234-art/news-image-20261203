"""The World Today: one front page summing up Thursday 3 December 2026.

Pure standard library. Draws a 1024x1024 broadsheet front page with a
hand-written 5x7 bitmap font and simple vector shapes, renders it at
twice the size and averages it down for clean edges, then writes a
deterministic PNG to the output directory.
"""

import binascii
import math
import os
import struct
import zlib

W = 1024
H = 1024
SS = 2  # supersampling factor

PAPER = (247, 243, 233)
CARD = (255, 253, 247)
INK = (22, 26, 40)
NAVY = (18, 38, 84)
RED = (192, 39, 45)
GOLD = (201, 145, 47)
SKY = (170, 201, 226)
SKY_DARK = (96, 140, 188)
TEAL = (16, 122, 122)
SAND = (233, 221, 192)
GREY = (96, 102, 116)
WHITE = (255, 255, 255)
GREEN = (46, 125, 72)
ORANGE = (224, 122, 26)
SMOKE = (120, 124, 134)

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."),
    "X": ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": ("..#..", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", "..#.."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "%": ("##..#", "##.#.", "....#", "...#.", "..#..", ".#.##", "#..##"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "&": (".#...", "#.#..", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "*": (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
}


class Canvas:
    """An RGB canvas rendered at SS times the final size.

    All drawing methods take final-image coordinates; the supersampled
    buffer is averaged down at the end so edges stay clean.
    """

    def __init__(self, width, height, background):
        self.w = width * SS
        self.h = height * SS
        self.buf = bytearray(bytes(background) * (self.w * self.h))

    def _set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        x0 = int(round(x * SS))
        y0 = int(round(y * SS))
        x1 = int(round((x + w) * SS))
        y1 = int(round((y + h) * SS))
        row = bytes(color) * max(0, x1 - x0)
        for yy in range(max(0, y0), min(self.h, y1)):
            i = (yy * self.w + max(0, x0)) * 3
            self.buf[i:i + len(row)] = row

    def frame(self, x, y, w, h, color, thick=2):
        self.rect(x, y, w, thick, color)
        self.rect(x, y + h - thick, w, thick, color)
        self.rect(x, y, thick, h, color)
        self.rect(x + w - thick, y, thick, h, color)

    def circle(self, cx, cy, r, color):
        cx *= SS
        cy *= SS
        r *= SS
        r2 = r * r
        for yy in range(int(cy - r), int(cy + r) + 1):
            dy = yy - cy
            span = math.sqrt(max(0.0, r2 - dy * dy))
            for xx in range(int(cx - span), int(cx + span) + 1):
                self._set(xx, yy, color)

    def ring(self, cx, cy, r, color, thick=3):
        steps = max(24, int(r * 6))
        for i in range(steps + 1):
            a = 2.0 * math.pi * i / steps
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        thick / 2.0, color)

    def line(self, x0, y0, x1, y1, color, thick=2):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(1, int(dist * SS))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        thick / 2.0, color)

    def polyline(self, points, color, thick=2):
        for i in range(len(points) - 1):
            self.line(points[i][0], points[i][1],
                      points[i + 1][0], points[i + 1][1], color, thick)

    def polygon(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        y_lo = max(0, int(min(ys)))
        y_hi = min(self.h - 1, int(max(ys)))
        n = len(pts)
        for yy in range(y_lo, y_hi + 1):
            yc = yy + 0.5
            nodes = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    nodes.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for xx in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    self._set(xx, yy, color)

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, x, y, s, scale, color, bold=False, align="left"):
        w = self.text_width(s, scale)
        if align == "center":
            x = x - w / 2.0
        elif align == "right":
            x = x - w
        extra = scale // 2 if bold else 0
        for ci, ch in enumerate(s.upper()):
            glyph = FONT.get(ch, FONT[" "])
            gx = x + ci * 6 * scale
            for row in range(7):
                line = glyph[row]
                for col in range(5):
                    if line[col] == "#":
                        self.rect(gx + col * scale, y + row * scale,
                                  scale + extra, scale, color)

    def downscale(self):
        out = bytearray(W * H * 3)
        block = SS * SS
        for y in range(H):
            for x in range(W):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * self.w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.buf[i]
                        g += self.buf[i + 1]
                        b += self.buf[i + 2]
                o = (y * W + x) * 3
                out[o] = r // block
                out[o + 1] = g // block
                out[o + 2] = b // block
        return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", binascii.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def draw_gate(c):
    """A Beijing gate with flags under a winter sun, lead-story art."""
    c.rect(56, 442, 572, 92, SKY)
    c.circle(566, 468, 17, GOLD)
    c.rect(56, 520, 572, 14, SAND)
    # flag poles and flags
    c.line(150, 534, 150, 456, INK, 3)
    c.polygon([(150, 456), (192, 464), (150, 474)], RED)
    c.line(534, 534, 534, 456, INK, 3)
    c.polygon([(534, 456), (492, 464), (534, 474)], RED)
    # gate: red walls, two dark roofs, pale arch
    c.rect(222, 498, 240, 36, RED)
    c.rect(252, 478, 180, 22, RED)
    c.polygon([(222, 478), (462, 478), (444, 462), (240, 462)], INK)
    c.polygon([(268, 462), (416, 462), (402, 448), (282, 448)], INK)
    c.rect(282, 445, 120, 4, GOLD)
    c.circle(342, 534, 15, CARD)
    c.rect(327, 516, 30, 18, CARD)
    c.rect(252, 488, 10, 10, GOLD)
    c.rect(422, 488, 10, 10, GOLD)


def draw_chart(c):
    """A rising market chart for the Buffett panel."""
    c.line(696, 534, 956, 534, INK, 3)
    c.line(696, 534, 696, 470, INK, 3)
    bars = [(712, 18), (752, 28), (792, 24), (832, 40), (872, 52), (912, 66)]
    for i, (bx, bh) in enumerate(bars):
        c.rect(bx, 534 - bh, 26, bh, GOLD if i % 2 else NAVY)
    c.polyline([(706, 522), (782, 508), (846, 496), (946, 472)], RED, 4)
    c.polygon([(946, 472), (928, 470), (938, 486)], RED)


def draw_dome(c, cx):
    """A parliament dome for the India panel."""
    c.circle(cx, 772, 26, GOLD)
    c.rect(cx - 30, 772, 60, 30, CARD)
    c.line(cx, 750, cx, 744, INK, 3)
    c.circle(cx, 742, 4, RED)
    for i in range(5):
        c.rect(cx - 52 + i * 24, 772, 9, 20, NAVY)
    c.rect(cx - 62, 792, 124, 8, NAVY)
    c.rect(cx - 72, 800, 144, 4, INK)


def draw_skyline(c, x0):
    """A city skyline under missile arcs for the Kyiv panel."""
    c.rect(x0, 742, 268, 61, (52, 58, 84))
    c.circle(x0 + 224, 758, 10, (220, 224, 235))
    heights = [34, 48, 28, 54, 40, 30, 46]
    bx = x0 + 12
    for bh in heights:
        c.rect(bx, 803 - bh, 26, bh, INK)
        bx += 36
    c.polyline([(x0 + 18, 748), (x0 + 90, 762), (x0 + 150, 784)], RED, 3)
    c.polyline([(x0 + 60, 746), (x0 + 150, 758), (x0 + 205, 780)], ORANGE, 3)
    c.polygon([(x0 + 150, 772), (x0 + 158, 784), (x0 + 170, 782),
               (x0 + 160, 790), (x0 + 162, 800), (x0 + 150, 792),
               (x0 + 138, 800), (x0 + 140, 790), (x0 + 130, 782),
               (x0 + 142, 784)], ORANGE)
    c.circle(x0 + 150, 788, 6, GOLD)


def draw_flood(c, x0):
    """Rain over rising water for the Los Angeles panel."""
    c.rect(x0, 742, 268, 61, SKY)
    for i in range(7):
        rx = x0 + 18 + i * 38
        c.line(rx, 748, rx - 8, 766, SKY_DARK, 3)
    c.rect(x0 + 96, 772, 54, 30, CARD)
    c.polygon([(x0 + 90, 772), (x0 + 123, 754), (x0 + 156, 772)], INK)
    for row, base in ((0, 788), (1, 798)):
        pts = []
        for i in range(25):
            px = x0 + 6 + i * 11
            py = base + 4.0 * math.sin(i * 0.9 + row * 1.7)
            pts.append((px, py))
        c.polyline(pts, TEAL, 4)
    c.polygon([(x0 + 224, 748), (x0 + 244, 780), (x0 + 204, 780)], GOLD)
    c.text(x0 + 224, 760, "!", 3, INK, align="center")


def card(c, x, y, w, h):
    c.rect(x, y, w, h, CARD)
    c.frame(x, y, w, h, INK, 2)


def build():
    c = Canvas(W, H, PAPER)

    # Masthead and date band
    c.text(512, 30, "THE WORLD TODAY", 10, INK, bold=True, align="center")
    c.rect(36, 108, 952, 4, RED)
    c.rect(36, 120, 952, 60, NAVY)
    c.circle(60, 150, 7, GOLD)
    c.circle(964, 150, 7, GOLD)
    c.text(512, 129, "THURSDAY 3 DECEMBER 2026", 6, WHITE,
           bold=True, align="center")

    # Lead story: Kim in Beijing
    card(c, 36, 196, 612, 404)
    c.text(56, 210, "DIPLOMACY - BEIJING", 3, RED, bold=True)
    c.text(56, 238, "KIM IN", 12, INK, bold=True)
    c.text(56, 346, "BEIJING", 12, INK, bold=True)
    draw_gate(c)
    c.text(56, 546, "XI GIVES KIM A 21-GUN SALUTE:", 3, INK)
    c.text(56, 572, "FIRST STATE VISIT IN 44 YEARS", 3, INK)

    # Buffett panel
    card(c, 664, 196, 324, 404)
    c.text(684, 210, "FINANCE - OMAHA", 3, RED, bold=True)
    c.text(684, 238, "BUFFETT", 7, INK, bold=True)
    c.text(684, 292, "DIES AT", 7, INK, bold=True)
    c.text(826, 352, "96", 15, RED, bold=True, align="center")
    draw_chart(c)
    c.text(684, 546, "THE ORACLE OF", 3, INK)
    c.text(684, 572, "OMAHA, 1930-2026", 3, INK)

    # Second row: India, Kyiv, Los Angeles
    card(c, 36, 616, 306, 256)
    c.text(56, 630, "POLITICS - DELHI", 3, RED, bold=True)
    c.text(56, 656, "INDIA:", 5, INK, bold=True)
    c.text(56, 701, "850 SEATS", 5, INK, bold=True)
    draw_dome(c, 189)
    c.text(56, 804, "BILL PASSES", 3, INK)
    c.text(56, 827, "363 TO 166;", 3, INK)
    c.text(56, 850, "33% FOR WOMEN", 3, INK)

    card(c, 358, 616, 306, 256)
    c.text(378, 630, "WAR - UKRAINE", 3, RED, bold=True)
    c.text(378, 656, "KYIV HIT", 5, INK, bold=True)
    c.text(378, 701, "24 KILLED", 5, INK, bold=True)
    draw_skyline(c, 378)
    c.text(378, 804, "RUSSIAN STRIKES", 3, INK)
    c.text(378, 827, "DAMAGE GERMAN", 3, INK)
    c.text(378, 850, "EMBASSY", 3, INK)

    card(c, 680, 616, 308, 256)
    c.text(700, 630, "WEATHER - USA", 3, RED, bold=True)
    c.text(700, 656, "LA FLOOD", 5, INK, bold=True)
    c.text(700, 701, "EMERGENCY", 5, INK, bold=True)
    draw_flood(c, 700)
    c.text(700, 804, "WINTER STORM", 3, INK)
    c.text(700, 827, "BRINGS FLASH", 3, INK)
    c.text(700, 850, "FLOODS", 3, INK)

    # Ticker band and footer
    c.rect(36, 888, 952, 64, NAVY)
    c.text(512, 898, "BRENT OIL ABOVE $96 - SENSEX FALLS 852", 3, WHITE,
           align="center")
    c.text(512, 924, "GUKESH DRAWS GAME 7 - OXFORD WORD: SLOPAGANDA", 3,
           WHITE, align="center")
    c.rect(36, 964, 952, 2, INK)
    c.text(36, 974, "3 DECEMBER 2026", 2, GREY)
    c.text(512, 974, "THE WORLD IN ONE PAGE", 2, GREY, align="center")
    c.text(988, 974, "ONE DAY - ONE PAGE", 2, GREY, align="right")

    return png_bytes(c.downscale())


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(build())


if __name__ == "__main__":
    main()
