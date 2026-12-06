#!/usr/bin/env python3
"""Variant B - news-image-20261206: magazine-cover front page.

Sums up the world news of Sunday 6 December 2026 as one magazine-cover
front page: a big hero world map with a drawn globe and three marked
flashpoints (Fort Hood TX, Fuding China, Reko Diq Pakistan), three lead
stories with summaries, a day-in-numbers strip, 32 story blocks across
8 regions (headline + one-line summary each), and a day-unfolds strip.

Pure Python 3.13 standard library. Own minimal PNG encoder
(zlib + struct), own 5x7 bitmap font, own scanline polygon fill.
Fully deterministic: no timestamps, no randomness, no network,
no dict-order dependence.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024
PAPER = (253, 251, 243)
INK = (22, 22, 22)
RED = (172, 32, 32)
NAVY = (23, 47, 96)
GREY = (96, 92, 84)
RULE = (158, 152, 138)
LIGHT_RULE = (205, 200, 186)
GOLD = (212, 160, 28)
GOLD_DARK = (176, 128, 16)
WHITE = (255, 255, 255)
OCEAN = (206, 224, 232)
LAND = (126, 168, 150)
LAND_DARK = (90, 130, 112)
GRAT = (186, 203, 211)

# ---------------------------------------------------------------- font
# 5x7 bitmap font, one row per string, "#" = ink. Uppercase only;
# all drawn text is uppercased first (newspaper caps style).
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
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    ".": (".....", ".....", ".....", ".....", ".....", ".....", "..#.."),
    ",": (".....", ".....", ".....", ".....", ".....", "..#..", ".#..."),
    ":": (".....", "..#..", ".....", ".....", "..#..", ".....", "....."),
    ";": (".....", "..#..", ".....", ".....", "..#..", "..#..", ".#..."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "(": ("...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"),
    ")": ("##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "&": (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    ">": ("#....", ".#...", "..#..", "...#.", "..#..", ".#...", "#...."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def wrap(s, scale, max_w):
    """Greedy word wrap of uppercased text; returns list of lines."""
    max_chars = max(1, max_w // (6 * scale))
    lines, cur = [], ""
    for word in s.upper().split():
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(c) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def hline(self, x0, x1, y, c, t=1):
        self.rect(x0, y, x1 - x0, t, c)

    def vline(self, x, y0, y1, c, t=1):
        self.rect(x, y0, t, y1 - y0, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            for ox in range(t):
                for oy in range(t):
                    self.set(x0 + ox, y0 + oy, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for dy in range(-r, r + 1):
            dx = int((r * r - dy * dy) ** 0.5)
            self.rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)

    def circle(self, cx, cy, r, c, t=2):
        for deg in range(720):
            a = deg * math.pi / 360.0
            for ox in range(t):
                for oy in range(t):
                    self.set(int(cx + r * math.cos(a)) + ox,
                             int(cy + r * math.sin(a)) + oy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for deg in range(720):
            a = deg * math.pi / 360.0
            self.set(int(cx + rx * math.cos(a)), int(cy + ry * math.sin(a)), c)

    def tri(self, p1, p2, p3, c):
        xs = (p1[0], p2[0], p3[0])
        ys = (p1[1], p2[1], p3[1])
        x0, x1 = min(xs), max(xs)
        y0, y1 = min(ys), max(ys)
        d = ((p2[1] - p3[1]) * (p1[0] - p3[0])
             + (p3[0] - p2[0]) * (p1[1] - p3[1]))
        if d == 0:
            return
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                a = ((p2[1] - p3[1]) * (x - p3[0])
                     + (p3[0] - p2[0]) * (y - p3[1])) / d
                b = ((p3[1] - p1[1]) * (x - p3[0])
                     + (p1[0] - p3[0]) * (y - p3[1])) / d
                cc = 1 - a - b
                if a >= 0 and b >= 0 and cc >= 0:
                    self.set(x, y, c)

    def poly(self, pts, c):
        """Scanline polygon fill (handles concave outlines)."""
        ys = [p[1] for p in pts]
        y0, y1 = min(ys), max(ys)
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x1, ya = pts[i]
                x2, yb = pts[(i + 1) % n]
                if (ya <= y < yb) or (yb <= y < ya):
                    t = (y - ya) / (yb - ya)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.hline(int(xs[i]), int(xs[i + 1]) + 1, y, c)

    def star(self, cx, cy, r, c):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((int(cx + rr * math.cos(a)),
                        int(cy + rr * math.sin(a))))
        for i in range(10):
            self.tri((cx, cy), pts[i], pts[(i + 1) % 10], c)

    def text(self, x, y, s, scale, color, bold=False):
        s = s.upper()
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[" "])
            for r, row in enumerate(g):
                for cc, bit in enumerate(row):
                    if bit == "#":
                        self.rect(cx + cc * scale, y + r * scale,
                                  scale, scale, color)
                        if bold:
                            self.rect(cx + cc * scale + 1, y + r * scale,
                                      scale, scale, color)
            cx += 6 * scale
        return cx

    def text_centred(self, cx, y, s, scale, color, bold=False):
        w = text_width(s.upper(), scale)
        return self.text(cx - w // 2, y, s, scale, color, bold)


# ---------------------------------------------------------------- stories
# (region tag, headline, one-line summary). All first reported 6 Dec 2026.
LEADS = [
    ("UNITED STATES - TEXAS",
     "FORT HOOD EXECUTION",
     "Former Maj. Nidal Hasan executed by firing squad at Fort Hood, "
     "Texas, where he shot 13 people in 2009. The Supreme Court denied "
     "a final halt."),
    ("CHINA - FUJIAN",
     "CHINA TUNNEL FIRE KILLS 26",
     "A lorry caught fire in a highway tunnel in Fuding, Fujian; 26 "
     "people killed as thick smoke filled the tunnel."),
    ("PAKISTAN - REKO DIQ",
     "MINE ATTACK KILLS 8 HOSTAGES",
     "Eight hostages, among them Australian and South African nationals, "
     "killed in a militant attack on the Reko Diq mine. Pakistan says all "
     "gunmen killed."),
]

# Interleaved so each grid column mixes regions.
STORIES = [
    ("N. AMERICA", "WALTZ NAMED PRESS SECRETARY",
     "Trump names UN envoy Mike Waltz as press secretary, effective 1 January."),
    ("MIDDLE EAST", "SAUDI-LED RESPONSE TO HOUTHIS",
     "Coalition launches response as Houthis threaten Riyadh and Jeddah port."),
    ("EUROPE", "MI6: 600,000 RUSSIANS KILLED",
     "UK spy chief says over 600,000 Russian troops killed in the Ukraine war."),
    ("EAST ASIA", "CHINA TESTS MISSILE INTERCEPT",
     "Reuters reports China tested satellite-based missile interception."),
    ("N. AMERICA", "F-16 DOWN OVER HORMUZ",
     "US jet goes down over the Strait of Hormuz; pilot rescued off Oman."),
    ("MIDDLE EAST", "IRAN WAR LEVERAGE SOUGHT",
     "Democrats seek leverage over the Iran war in shutdown talks."),
    ("EUROPE", "STRIKES KILL 25 IN UKRAINE",
     "Russian strikes kill 25 across Ukraine and damage the German embassy in Kyiv."),
    ("EAST ASIA", "ABBY CHOI MURDER VERDICTS",
     "Hong Kong court convicts the ex-husband and in-laws of influencer Abby Choi."),
    ("N. AMERICA", "BOLTON JAILED SIX MONTHS",
     "Ex-Trump adviser sentenced for mishandling classified material."),
    ("MIDDLE EAST", "POPE CONDEMNS CHURCH ATTACKS",
     "Pope condemns 'racist' attacks on Palestinian churches in the West Bank."),
    ("EUROPE", "FIVE KILLED AT SAROV CENTRE",
     "Five killed in an incident at a secretive Russian nuclear centre."),
    ("EAST ASIA", "NVIDIA DELAYS 10-Q FILING",
     "Nvidia delays its quarterly filing and discloses material control weaknesses."),
    ("N. AMERICA", "US LOSES 6,000 JOBS",
     "Economy unexpectedly sheds 6,000 jobs in November."),
    ("MIDDLE EAST", "US DESTROYS IRAN SEA DRONE",
     "US destroys an Iranian mine-laying sea drone in the Strait of Hormuz."),
    ("EUROPE", "GREECE TAX SITE HIT BY CYBER-ATTACK",
     "Greece's tax site temporarily taken offline over a cyber-attack."),
    ("EAST ASIA", "HUANG: 'I DO NOT RECALL'",
     "Nvidia chief said 'I do not recall' over 250 times in House testimony."),
    ("N. AMERICA", "DEMOCRATS WIN 258 SEATS",
     "House Democrats take their largest majority since 1992."),
    ("SOUTH ASIA", "NEPAL: 3,915 FLOOD DEAD",
     "Nepal declares 3,915 people missing since August floods dead."),
    ("AFRICA", "BOAT CAPSIZES OFF MAURITANIA",
     "Migrant boat capsizes off the Mauritania coast."),
    ("WORLD", "CUBA CONDEMNS LEAFLET PLANE",
     "Cuba condemns a plane dropping leaflets over Havana as airspace violation."),
    ("N. AMERICA", "SCHUMER RE-ELECTED LEADER",
     "Senate Democrats re-elect Chuck Schumer as majority leader, 38-12."),
    ("WORLD", "HEZBOLLAH LAUNCHES MOVEMENT",
     "Hezbollah launches a political movement to defend its existence."),
    ("SPORT", "MAN UTD 3-1 COVENTRY",
     "United win at Old Trafford; protests delay kick-off by 95 minutes."),
    ("N. AMERICA", "MANGIONE SEEKS 25-YEAR CAP",
     "Luigi Mangione's lawyers ask for a 25-year maximum sentence."),
    ("SPORT", "CHELSEA THRASH LIVERPOOL 3-0",
     "Chelsea win 3-0 at Stamford Bridge."),
    ("WORLD", "LAGARDE TO LEAD WEF",
     "Christine Lagarde elected chair of the World Economic Forum."),
    ("SPORT", "CITY HELD 1-1 BY BRENTFORD",
     "Haaland penalty, then Thiago's 88th-minute equaliser for Brentford."),
    ("N. AMERICA", "TRUMP RENAMES FOREST",
     "Trump renames a California forest after film star John Wayne."),
    ("SPORT", "VILLA FIGHT BACK TO DRAW 3-3",
     "Aston Villa come back from 3-0 down to draw with Crystal Palace."),
    ("N. AMERICA", "TRUMP SEEKS $1.5TN DEFENCE BUDGET",
     "Trump pushes approval of a $1.5 trillion defence budget."),
    ("SPORT", "LEEDS 2-1 IPSWICH",
     "Dominic Calvert-Lewin scores a 91st-minute winner."),
    ("SPORT", "FOREST 0-0 BRIGHTON",
     "Nottingham Forest and Brighton share a goalless draw."),
]

NUMBERS = ("DAY IN NUMBERS: 26 KILLED IN CHINA TUNNEL FIRE | 13 SHOT AT "
           "FORT HOOD IN 2009 | 600,000+ RUSSIAN TROOPS KILLED | 6,000 US "
           "JOBS LOST | 258 HOUSE SEATS | 8 HOSTAGES KILLED | $1.5TN "
           "DEFENCE BUDGET | 95-MIN KICK-OFF DELAY")

DAY_UNFOLDS = ("THE DAY UNFOLDS > FORT HOOD EXECUTION > FUDING TUNNEL FIRE > "
               "REKO DIQ ATTACK > AND 29 MORE STORIES INSIDE")


# ---------------------------------------------------------------- world map
# Equirectangular projection over the hero panel.
MAP_X0, MAP_X1 = 48, 976
MAP_Y0, MAP_Y1 = 142, 392


def proj(lon, lat):
    x = MAP_X0 + int((lon + 180) / 360.0 * (MAP_X1 - MAP_X0))
    y = MAP_Y0 + int((78 - lat) / 136.0 * (MAP_Y1 - MAP_Y0))
    return (x, y)


NORTH_AMERICA = [(-168, 66), (-150, 70), (-135, 70), (-125, 71), (-115, 68),
                 (-100, 68), (-95, 69), (-90, 73), (-85, 70), (-80, 73),
                 (-75, 72), (-70, 62), (-65, 60), (-60, 55), (-55, 47),
                 (-60, 45), (-65, 44), (-70, 42), (-75, 38), (-76, 35),
                 (-80, 32), (-81, 26), (-84, 24), (-87, 21), (-90, 21),
                 (-91, 19), (-95, 19), (-97, 16), (-100, 18), (-105, 20),
                 (-110, 23), (-114, 28), (-118, 33), (-122, 37), (-124, 42),
                 (-125, 48), (-130, 55), (-135, 58), (-145, 60), (-155, 58),
                 (-160, 55), (-165, 60), (-168, 66)]
GREENLAND = [(-58, 64), (-52, 60), (-43, 60), (-40, 64), (-32, 68),
             (-25, 70), (-20, 76), (-30, 80), (-45, 81), (-58, 76),
             (-60, 70), (-58, 64)]
SOUTH_AMERICA = [(-79, 9), (-77, 7), (-72, 11), (-68, 11), (-62, 9),
                 (-60, 5), (-55, 5), (-52, 4), (-50, 0), (-45, -2),
                 (-40, -5), (-35, -8), (-35, -12), (-38, -18), (-40, -22),
                 (-45, -24), (-48, -28), (-52, -32), (-57, -35), (-62, -38),
                 (-65, -42), (-67, -46), (-68, -50), (-70, -53), (-73, -50),
                 (-73, -44), (-72, -37), (-71, -30), (-70, -22), (-75, -15),
                 (-78, -10), (-80, -5), (-80, 0), (-79, 9)]
EUROPE = [(-9, 37), (-9, 43), (-2, 44), (-1, 46), (0, 48), (2, 51),
          (5, 53), (8, 55), (10, 57), (12, 55), (15, 56), (18, 56),
          (21, 55), (23, 58), (24, 60), (25, 62), (28, 65), (30, 68),
          (32, 70), (35, 68), (40, 68), (42, 66), (40, 62), (38, 58),
          (35, 55), (32, 52), (30, 48), (28, 45), (27, 42), (25, 40),
          (23, 38), (20, 38), (16, 38), (12, 38), (8, 38), (3, 37),
          (0, 36), (-5, 36), (-9, 37)]
AFRICA = [(-17, 15), (-16, 20), (-15, 25), (-10, 30), (-5, 35), (0, 36),
          (5, 37), (10, 37), (15, 32), (20, 32), (25, 32), (30, 31),
          (32, 31), (34, 28), (35, 24), (37, 20), (39, 15), (40, 12),
          (43, 11), (46, 11), (50, 10), (51, 5), (50, 0), (48, -5),
          (45, -10), (40, -15), (38, -20), (35, -25), (32, -28), (28, -32),
          (24, -34), (19, -35), (15, -30), (12, -25), (12, -18), (12, -12),
          (10, -5), (8, 0), (5, 4), (0, 5), (-5, 5), (-10, 6), (-13, 8),
          (-17, 12), (-17, 15)]
ASIA = [(40, 68), (45, 68), (50, 69), (55, 69), (60, 69), (65, 70),
        (70, 72), (75, 73), (80, 73), (85, 75), (90, 75), (95, 76),
        (100, 77), (105, 77), (110, 76), (115, 73), (120, 73), (125, 71),
        (130, 71), (135, 70), (140, 72), (145, 72), (150, 70), (155, 68),
        (160, 68), (162, 65), (160, 60), (158, 55), (155, 52), (150, 50),
        (145, 45), (142, 42), (140, 38), (138, 35), (135, 33), (132, 32),
        (130, 30), (128, 28), (122, 25), (120, 22), (115, 20), (110, 15),
        (108, 10), (105, 8), (103, 8), (101, 8), (100, 10), (98, 12),
        (97, 15), (95, 16), (93, 18), (91, 22), (89, 22), (87, 21),
        (85, 19), (83, 17), (80, 14), (78, 10), (76, 8), (74, 12),
        (72, 18), (70, 20), (68, 22), (66, 25), (64, 25), (62, 25),
        (60, 25), (58, 26), (56, 28), (54, 28), (52, 29), (50, 30),
        (48, 30), (46, 30), (44, 31), (42, 32), (40, 35), (38, 38),
        (36, 36), (35, 40), (38, 45), (40, 50), (40, 55), (40, 60),
        (40, 68)]
AUSTRALIA = [(113, -22), (113, -26), (114, -30), (115, -33), (118, -35),
             (122, -34), (126, -32), (129, -32), (132, -32), (135, -35),
             (138, -35), (140, -38), (142, -38), (145, -38), (147, -39),
             (150, -37), (152, -35), (153, -32), (153, -28), (152, -25),
             (150, -22), (148, -20), (146, -19), (143, -15), (142, -11),
             (141, -13), (139, -15), (137, -12), (135, -12), (132, -11),
             (130, -13), (128, -14), (126, -14), (124, -15), (122, -17),
             (120, -19), (117, -20), (114, -21), (113, -22)]
NEW_ZEALAND = [(167, -45), (170, -42), (173, -40), (175, -38), (177, -38),
               (175, -40), (172, -43), (168, -46), (167, -45)]

CONTINENTS = [NORTH_AMERICA, GREENLAND, SOUTH_AMERICA, EUROPE, AFRICA,
              ASIA, AUSTRALIA, NEW_ZEALAND]

# (lon, lat, label, label anchor x, label anchor y)
FLASHPOINTS = [
    (-97.8, 31.1, "FORT HOOD, TEXAS", 148, 196),
    (62.2, 28.9, "REKO DIQ, PAKISTAN", 613, 198),
    (120.2, 27.3, "FUDING, CHINA", 760, 200),
]


def draw_hero(cv):
    x0, y0, x1, y1 = 18, 132, 1006, 396
    cv.rect(x0, y0, x1 - x0, y1 - y0, OCEAN)
    # graticule
    for lon in range(-150, 181, 30):
        x = proj(lon, 78)[0]
        cv.vline(x, y0 + 4, y1 - 4, GRAT)
    for lat in (60, 30, 0, -30):
        y = proj(0, lat)[1]
        cv.hline(x0 + 4, x1 - 4, y, GRAT)
    # continents
    for cont in CONTINENTS:
        cv.poly([proj(lon, lat) for lon, lat in cont], LAND)
    # globe overlay: circle + meridians over the map
    cv.circle(512, 267, 118, NAVY, 2)
    cv.ellipse(512, 267, 56, 118, NAVY)
    cv.ellipse(512, 267, 118, 56, NAVY)
    cv.hline(512 - 118, 512 + 118, 267, NAVY)
    cv.text(48, 146, "THE WORLD - THREE FLASHPOINTS IN RED", 1, NAVY, bold=True)
    # flashpoint stars + labels
    for lon, lat, label, lx, ly in FLASHPOINTS:
        mx, my = proj(lon, lat)
        cv.disc(mx, my, 14, WHITE)
        cv.star(mx, my, 12, RED)
        cv.disc(mx, my, 3, WHITE)
        w = text_width(label, 1) + 12
        cv.rect(lx, ly, w, 13, NAVY)
        cv.text(lx + 6, ly + 3, label, 1, WHITE, bold=True)
        cv.line(mx, my - 12, lx + w // 2, ly + 13, NAVY, 1)
    # frame
    cv.rect(x0, y0, x1 - x0, 2, NAVY)
    cv.rect(x0, y1 - 2, x1 - x0, 2, NAVY)
    cv.rect(x0, y0, 2, y1 - y0, NAVY)
    cv.rect(x1 - 2, y0, 2, y1 - y0, NAVY)


# ---------------------------------------------------------------- drawing
def draw_masthead(cv):
    cv.text_centred(512, 6, "ONE DAY'S NEWS, DRAWN ON ONE PAGE", 1, GREY)
    cv.text_centred(512, 20, "THE WORLD TODAY", 6, INK, bold=True)
    cv.hline(18, 1006, 70, INK, 2)
    cv.rect(18, 76, 988, 34, NAVY)
    cv.text(30, 88, "WORLD NEWS", 1, WHITE, bold=True)
    cv.text_centred(512, 84, "SUNDAY 6 DECEMBER 2026", 3, WHITE, bold=True)
    cv.text(1006 - text_width("ONE DAY - ONE PAGE", 1) - 12, 88,
            "ONE DAY - ONE PAGE", 1, WHITE, bold=True)
    cv.text_centred(512, 118,
                    "32 STORIES - 8 REGIONS - THREE FLASHPOINTS", 1, INK)


def draw_leads(cv):
    colx = (18, 352, 686)
    for i, (tag, headline, summary) in enumerate(LEADS):
        x = colx[i]
        cv.text(x, 406, tag, 1, RED, bold=True)
        ly = 418
        for ln in wrap(headline, 2, 320):
            cv.text(x, ly, ln, 2, INK, bold=True)
            ly += 17
        sy = 458
        for ln in wrap(summary, 1, 320):
            cv.text(x, sy, ln, 1, INK)
            sy += 9
        if i < 2:
            cv.vline(colx[i] + 332, 406, 486, LIGHT_RULE)
    cv.hline(18, 1006, 492, INK, 2)


def draw_numbers(cv):
    cv.rect(18, 498, 988, 42, NAVY)
    lines = wrap(NUMBERS, 1, 960)
    ly = 506
    for ln in lines:
        cv.text_centred(512, ly, ln, 1, WHITE, bold=True)
        ly += 10


def draw_grid(cv):
    cols = (18, 268, 518, 768)
    colw = 238
    y0 = 548
    row_h = 49
    for idx, (tag, headline, summary) in enumerate(STORIES):
        col = idx % 4
        row = idx // 4
        x = cols[col]
        y = y0 + row * row_h
        cv.text(x, y, tag, 1, RED, bold=True)
        hlines = wrap(headline, 1, colw)[:2]
        hy = y + 11
        for ln in hlines:
            cv.text(x, hy, ln, 1, INK, bold=True)
            hy += 9
        slines = wrap(summary, 1, colw)[:2]
        sy = hy + 2
        for ln in slines:
            cv.text(x, sy, ln, 1, GREY)
            sy += 9
        if row < 7:
            cv.hline(x, x + colw, y + row_h - 4, LIGHT_RULE)
    for vx in (256, 506, 756):
        cv.vline(vx, y0, y0 + 8 * row_h - 6, LIGHT_RULE)


def draw_timeline(cv):
    cv.rect(18, 944, 988, 28, GOLD)
    cv.text_centred(512, 953, DAY_UNFOLDS, 1, INK, bold=True)


def draw_footer(cv):
    cv.hline(18, 1006, 980, INK, 2)
    cv.text_centred(512, 988,
                    "EVERY STORY ABOVE WAS FIRST REPORTED ON SUNDAY 6 DECEMBER 2026.",
                    1, INK, bold=True)
    cv.text_centred(512, 1004, "THE WORLD TODAY - SUNDAY 6 DECEMBER 2026",
                    1, GREY)


def build():
    cv = Canvas(W, H, PAPER)
    draw_masthead(cv)
    draw_hero(cv)
    draw_leads(cv)
    draw_numbers(cv)
    draw_grid(cv)
    draw_timeline(cv)
    draw_footer(cv)
    return cv


# ---------------------------------------------------------------- png
def write_png(path, w, h, rgb):
    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3]
                   for y in range(h))
    comp = zlib.compress(raw, 9)

    def chunk(typ, data):
        out = struct.pack(">I", len(data)) + typ + data
        return out + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    cv = build()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    write_png(path, W, H, bytes(cv.px))
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        with open(path, "rb") as f:
            data = f.read()
        with open(os.path.join(here, "entry.png"), "wb") as f:
            f.write(data)
    except Exception:
        pass


if __name__ == "__main__":
    main()
