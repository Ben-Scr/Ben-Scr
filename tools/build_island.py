"""Generates the island of the day as animated pixel-art SVG.

Everything is derived from the date, so any day can be rebuilt at any time.

    python tools/build_island.py                 today (UTC): assets/island.svg + README
    python tools/build_island.py --date 2027-03-01
    python tools/build_island.py --sheet 24 out.png   contact sheet (needs Pillow)
"""
import argparse
import datetime as dt
import math
import os
import random

W, SCENE_H, H = 224, 110, 126
SEA = 78
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FONT = {
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011",
    "D": "110101101101110", "E": "111100110100111", "F": "111100110100100",
    "G": "011100101101011", "H": "101101111101101", "I": "111010010010111",
    "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
    "M": "101111111101101", "N": "110101101101101", "O": "010101101101010",
    "P": "110101110100100", "Q": "010101101111011", "R": "110101110101101",
    "S": "011100010001110", "T": "111010010010010", "U": "101101101101111",
    "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
    "Y": "101101010010010", "Z": "111001010100111",
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111",
    "3": "111001111001111", "4": "101101111001001", "5": "111100111001111",
    "6": "111100111101111", "7": "111001001001001", "8": "111101111101111",
    "9": "111101111001111", "-": "000000111000000", ".": "000000000000010",
    "#": "101111101111101", " ": "000000000000000",
}

SKIES = {
    "day": ["#3f8fd9", "#57a5e6", "#74bbef", "#9bd0f5", "#c6e6fb"],
    "dawn": ["#2a2f6b", "#5a3f8a", "#b0528f", "#f0816e", "#ffc27a"],
    "dusk": ["#1b1b4b", "#44296e", "#8a3470", "#d9533f", "#f59a4a"],
    "night": ["#070b1e", "#0b1026", "#101a3a", "#162550", "#1d3266"],
}
TINTS = {"day": (1, 1, 1), "dawn": (1, .88, .9), "dusk": (.95, .74, .72), "night": (.42, .5, .78)}

BIOMES = {
    "meadow": dict(label="MEADOW ISLE", surf="#4fae5a", hi="#7fd07a", lo="#3a8a48", soil="#7a5234",
                   rock="#7d8499", peaks=(1, 2), ph=(8, 20), trees=("oak",), density=.5),
    "pine": dict(label="PINE ISLE", surf="#2f7d4f", hi="#4fa068", lo="#22603b", soil="#5f4630",
                 rock="#737a90", peaks=(2, 3), ph=(18, 36), trees=("pine",), density=.75),
    "snow": dict(label="FROZEN ISLE", surf="#e8f0fb", hi="#ffffff", lo="#b9c8e3", soil="#8a93ad",
                 rock="#6d7590", peaks=(2, 3), ph=(18, 38), trees=("snowpine",), density=.45),
    "desert": dict(label="DUNE ISLE", surf="#e2c27a", hi="#f3dd9d", lo="#c7a25c", soil="#c08a52",
                   rock="#a8703f", peaks=(1, 3), ph=(6, 16), trees=("cactus", "palm"), density=.25),
    "tropical": dict(label="PALM CAY", surf="#3fbf6a", hi="#7fe08f", lo="#2e9a52", soil="#8a6238",
                     rock="#8a8fa0", peaks=(1, 2), ph=(6, 18), trees=("palm", "palm", "oak"), density=.55),
    "volcanic": dict(label="VOLCANO", surf="#4a4450", hi="#655d6e", lo="#35303a", soil="#3a3340",
                     rock="#2e2a36", peaks=(1, 1), ph=(34, 44), trees=("dead",), density=.25),
    "autumn": dict(label="AUTUMN ISLE", surf="#a3a648", hi="#c9c865", lo="#7f8236", soil="#7a5234",
                   rock="#7d8499", peaks=(1, 3), ph=(10, 24), trees=("maple",), density=.6),
}
SEASON_WEIGHTS = {
    "winter": dict(snow=4, pine=3, meadow=1, desert=1, tropical=1, volcanic=1.5),
    "spring": dict(meadow=4, pine=2, tropical=2, desert=1, volcanic=1, snow=.5),
    "summer": dict(tropical=4, desert=3, meadow=3, pine=1, volcanic=1),
    "autumn": dict(autumn=5, pine=2, meadow=1, volcanic=1, desert=1, tropical=1, snow=1),
}
NAME_A = ["Kar", "Vel", "Tor", "Brim", "Eld", "Mor", "Sel", "Fen", "Ash", "Dun", "Hal", "Isk", "Nor",
          "Orm", "Quel", "Ryn", "Syl", "Thal", "Ul", "Wyr", "Zan", "Cal", "Dre", "Gal", "Bex", "Jor"]
NAME_B = ["", "", "a", "e", "i", "o", "u", "ar", "en", "or", "il"]
NAME_C = ["holm", "mere", "wick", "ness", "garde", "fell", "haven", "ey", "oth", "ara", "skerry",
          "reach", "tide", "cay", "mar", "stad", "vik"]

CSS = {
    "tw1": "animation:blink 3.2s steps(1) infinite",
    "tw2": "animation:blink 3.2s steps(1) -1.6s infinite",
    "wave1": "animation:blink 2.4s steps(1) infinite",
    "wave2": "animation:blink 2.4s steps(1) -1.2s infinite",
    "fire1": "animation:blink .7s steps(1) infinite",
    "fire2": "animation:blink .7s steps(1) -.35s infinite",
    "puff1": "animation:blink 2s steps(1) infinite",
    "puff2": "animation:blink 2s steps(1) -1s infinite",
    "lamp": "animation:blink 3s steps(1) infinite",
    "aur1": "animation:blink 4s steps(1) infinite",
    "aur2": "animation:blink 4s steps(1) -2s infinite",
    "bolt": "opacity:0;animation:strike 6s steps(1) infinite",
    "shoot": "opacity:0;animation:shoot 11s steps(1) infinite",
    "cloud": f"animation:drift 150s steps({W}) infinite",
    "rain": "animation:fall .5s steps(8) infinite",
    "snow1": "animation:snow 5s steps(32) infinite",
    "snow2": "animation:snow 8s steps(32) infinite",
    "boat": "animation:bob 2.4s steps(1) infinite",
}
KEYFRAMES = (
    "@keyframes blink{0%{opacity:1}50%{opacity:0}}"
    "@keyframes strike{0%{opacity:0}80%{opacity:1}82%{opacity:0}84%{opacity:1}89%{opacity:0}}"
    "@keyframes shoot{0%{opacity:0}90%{opacity:1;transform:translate(0,0)}"
    "92%{transform:translate(-6px,3px)}94%{transform:translate(-12px,6px)}"
    "96%{transform:translate(-18px,9px)}98%{opacity:0}}"
    f"@keyframes drift{{to{{transform:translate({W}px,0)}}}}"
    "@keyframes fall{to{transform:translate(0,24px)}}"
    "@keyframes snow{to{transform:translate(0,32px)}}"
    "@keyframes bob{0%{transform:translate(0,0)}50%{transform:translate(0,1px)}}"
)


def mix(a, b, t):
    pa, pb = (int(a[i:i + 2], 16) for i in (1, 3, 5)), (int(b[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def moon_phase(date):
    days = (dt.datetime(date.year, date.month, date.day, 12) - dt.datetime(2000, 1, 6, 18, 14)).total_seconds() / 86400
    return (days % 29.530588853) / 29.530588853


def phase_name(p):
    names = ["new moon", "waxing crescent", "first quarter", "waxing gibbous",
             "full moon", "waning gibbous", "last quarter", "waning crescent"]
    return names[int((p * 8 + .5) % 8)]


class Island:
    def __init__(self, date):
        self.date = date
        self.rng = random.Random(date.toordinal() * 7919 + 13)
        self.number = (date - dt.date(2026, 1, 1)).days + 1
        self.layers = {}
        self.extras = []
        self.rare = []
        self.tint = (1, 1, 1)
        self._tint_cache = {}
        self.build()

    # ------------------------------------------------------------ drawing
    def t(self, c):
        if c not in self._tint_cache:
            v = [int(c[i:i + 2], 16) * f for i, f in zip((1, 3, 5), self.tint)]
            self._tint_cache[c] = "#" + "".join(f"{min(255, round(x)):02x}" for x in v)
        return self._tint_cache[c]

    def px(self, x, y, c, layer="base", glow=False):
        if -W <= x < 2 * W and -64 <= y < H:
            self.layers.setdefault(layer, {})[(x, y)] = c if glow else self.t(c)

    def rect(self, x, y, w, h, c, layer="base", glow=False):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, c, layer, glow)

    def disc(self, cx, cy, r, c, layer="base", glow=False):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + r * .6:
                    self.px(cx + dx, cy + dy, c, layer, glow)

    def text(self, x, y, s, c, scale=1, layer="top"):
        for i, ch in enumerate(s):
            g = FONT.get(ch, FONT[" "])
            for k in range(15):
                if g[k] == "1":
                    self.rect(x + (i * 4 + k % 3) * scale, y + (k // 3) * scale, scale, scale, c, layer, True)

    @staticmethod
    def text_width(s, scale=1):
        return len(s) * 4 * scale - scale

    def pick(self, weights):
        keys = sorted(weights)
        return self.rng.choices(keys, [weights[k] for k in keys])[0]

    # ------------------------------------------------------------ scene
    def build(self):
        rng, month = self.rng, self.date.month
        self.season = ("winter", "spring", "summer", "autumn")[(month % 12) // 3]
        self.biome_key = self.pick(SEASON_WEIGHTS[self.season])
        self.biome = BIOMES[self.biome_key]
        self.time = self.pick(dict(day=40, dusk=20, dawn=15, night=25))
        if self.biome_key == "snow":
            weather = dict(clear=3, cloudy=2, snow=4)
        elif self.biome_key == "desert":
            weather = dict(clear=8, cloudy=1)
        elif self.biome_key == "tropical":
            weather = dict(clear=5, cloudy=2, rain=2, storm=1.5)
        else:
            weather = dict(clear=4, cloudy=3, rain=2, storm=1)
            if self.season == "winter" and self.biome_key == "pine":
                weather["snow"] = 3
        self.weather = self.pick(weather)
        self.overcast = self.weather in ("rain", "storm", "snow")
        self.name = rng.choice(NAME_A) + rng.choice(NAME_B) + rng.choice(NAME_C)
        self.phase = moon_phase(self.date)
        self.tint = TINTS[self.time]
        if self.overcast:
            self.tint = tuple(f * g for f, g in zip(self.tint, (.8, .83, .88)))

        self.sky()
        self.terrain_shape()
        self.sea()
        self.terrain_draw()
        self.flora()
        self.structure()
        self.boat()
        self.clouds()
        self.precipitation()
        self.label()

    def sky(self):
        rng = self.rng
        bands = SKIES[self.time]
        if self.overcast:
            grey = "#59627a" if self.time != "night" else "#1a1f33"
            bands = [mix(c, grey, .65) for c in bands]
        self.bands = bands
        edges = [16, 32, 47, 62, SEA]
        sky_pixels = set()
        for y in range(SEA):
            band = next(i for i, e in enumerate(edges) if y < e)
            for x in range(W):
                c = bands[band]
                if band < 4 and edges[band] - y <= 2 and (x + y) % 2 == 0:
                    c = bands[band + 1]
                self.px(x, y, c, glow=True)
                sky_pixels.add((x, y))

        clear = not self.overcast
        if clear and self.time in ("night", "dusk", "dawn"):
            count = 80 if self.time == "night" else 18
            for _ in range(count):
                x, y = rng.randrange(W), rng.randrange(2, 44 if self.time != "night" else 66)
                self.px(x, y, "#9fb2e6" if self.time == "night" else "#e8d8f0", glow=True)
                lay = rng.choice(["tw1", "tw2", None])
                if lay:
                    self.px(x, y, "#ffffff", lay, True)

        if clear and self.time == "night" and self.biome_key in ("snow", "pine") and rng.random() < .4:
            self.rare.append("aurora")
            for band_i, (col, lay) in enumerate((("#3fe0a0", "aur1"), ("#4fb8ff", "aur2"))):
                phase, amp = rng.uniform(0, 6), rng.uniform(4, 8)
                for x in range(W):
                    top = 10 + band_i * 5 + round(amp * math.sin(x / 19 + phase) + 3 * math.sin(x / 7 + phase))
                    length = 9 + round(5 * math.sin(x / 11 + phase * 2))
                    for k in range(length):
                        if (x + k) % 2 == 0 and (k < length - 3 or x % 4 == 0):
                            self.px(x, top + k, mix(col, self.bands[1], k / (length + 2)), "base", True)
                            if k < 4:
                                self.px(x, top + k, mix(col, "#ffffff", .45), lay, True)

        if clear and self.time == "day" and rng.random() < .1:
            self.rare.append("rainbow")
            cx, cy = rng.randrange(60, W - 60), SEA + 14
            for i, col in enumerate(["#ff5a5a", "#ffa040", "#ffe45c", "#5fd06a", "#4fa8ff", "#9a6ae0"]):
                r = 74 - i * 2
                for a in range(0, 1800):
                    ang = math.pi * a / 1800
                    x, y = round(cx + r * math.cos(ang)), round(cy - r * math.sin(ang))
                    for yy in (y, y + 1):
                        if (x + yy) % 2 == 0 and yy < SEA:
                            self.px(x, yy, mix(col, self.bands[2], .25), glow=True)

        self.light_x = None
        if clear or self.weather == "cloudy":
            x = rng.randrange(24, W - 24)
            self.light_x = x
            if self.time == "night":
                y, r = rng.randrange(12, 30), 6
                p, c = self.phase, math.cos(2 * math.pi * self.phase)
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if dx * dx + dy * dy > r * r + r * .6:
                            continue
                        s = math.sqrt(max(0, r * r - dy * dy))
                        lit = dx >= c * s if p < .5 else dx <= -c * s
                        col = "#f4f1d0" if lit else mix(self.bands[1], "#f4f1d0", .12)
                        if lit and (dx, dy) in ((-2, -2), (1, 2), (2, -1), (-1, 3)):
                            col = "#d3cfa6"
                        self.px(x + dx, y + dy, col, glow=True)
                self.light_color = "#f4f1d0" if .12 < p < .88 else None
            else:
                y = rng.randrange(10, 30) if self.time == "day" else SEA - rng.randrange(0, 6)
                col = "#fff3b0" if self.time == "day" else "#fff6d8"
                halo = self.bands[3 if self.time == "day" else 4]
                self.disc(x, y, 11, mix(col, halo, .8), glow=True)
                self.disc(x, y, 9, mix(col, halo, .55), glow=True)
                self.disc(x, y, 7, col, glow=True)
                self.disc(x - 1, y - 1, 4, "#ffffff", glow=True)
                self.light_color = col

        if clear and self.time == "night" and rng.random() < .25:
            self.rare.append("shooting star")
            x, y = rng.randrange(60, W - 20), rng.randrange(6, 24)
            for k, col in enumerate(["#ffffff", "#ffffff", "#cfe0ff", "#8fa8e0", "#5f78b8"]):
                self.px(x + 2 * k, y - k, col, "shoot", True)
                self.px(x + 2 * k + 1, y - k, col, "shoot", True)

        if clear and self.time in ("day", "dawn") and rng.random() < .6:
            for _ in range(rng.randrange(2, 5)):
                x, y = rng.randrange(20, W - 20), rng.randrange(18, 50)
                for dx, dy in ((-2, -1), (-1, 0), (0, 0), (1, 0), (2, -1)):
                    self.px(x + dx, y + dy, "#2a2f45", "wave1" if dy else "base")
                for dx in (-2, 2):
                    self.px(x + dx, y + 1, "#2a2f45", "wave2")

    def terrain_shape(self):
        rng, b = self.rng, self.biome
        width = rng.randint(100, 164)
        cx = W // 2 + rng.randint(-16, 16)
        x0 = cx - width // 2
        n = rng.randint(*b["peaks"])
        peaks = [(x0 + width * rng.uniform(.28, .72), rng.uniform(*b["ph"]), rng.uniform(11, 22)) for _ in range(n)]
        ctrl = [rng.random() for _ in range(W // 6 + 3)]
        fine = [rng.random() for _ in range(W + 1)]
        base = rng.uniform(4, 7)
        h = [0] * W
        for x in range(W):
            t = (x - x0) / width
            if 0 < t < 1:
                env = math.sin(math.pi * t) ** .6
                v = base + 4 * (ctrl[x // 6] * (1 - x % 6 / 6) + ctrl[x // 6 + 1] * (x % 6 / 6)) + fine[x] * .9
                v += sum(ph * math.exp(-((x - px) / pw) ** 2) for px, ph, pw in peaks)
                h[x] = max(0, env * v)
        squash = min(1, 44 / max(h))
        h = [round(v * squash) for v in h]
        self.crater = None
        if self.biome_key == "volcanic":
            px = round(peaks[0][0])
            for dx in range(-4, 5):
                h[px + dx] -= max(0, 5 - abs(dx)) + (1 if abs(dx) < 3 else 0)
            self.crater = px
        self.h, self.x0, self.x1 = h, x0, x0 + width

        # level a building site
        self.site = None
        kind = self.pick(dict(lighthouse=3, hut=3, windmill=2, camp=2, ruin=2, none=2))
        if self.biome_key == "volcanic" and kind in ("windmill", "hut"):
            kind = "ruin"
        if self.biome_key == "desert" and kind == "windmill":
            kind = "camp"
        sw = dict(lighthouse=8, hut=13, windmill=10, camp=14, ruin=14, none=0)[kind]
        if sw:
            best = None
            for x in range(x0 + 8, x0 + width - 8 - sw):
                span = h[x:x + sw]
                if min(span) < 3 or (self.crater and abs(x + sw / 2 - self.crater) < 16):
                    continue
                score = max(span) - min(span) + rng.random() + min(span) * .3
                if best is None or score < best[0]:
                    best = (score, x)
            if best:
                x = best[1]
                level = sorted(h[x:x + sw])[sw // 2]
                for i in range(x, x + sw):
                    h[i] = level
                self.site = (kind, x, sw, level)

    def sea(self):
        rng = self.rng
        cols = ["#2f74c8", "#2565b5", "#1b4f9c"]
        horizon = mix(self.bands[4], cols[0], .5)
        for y in range(SEA, SCENE_H):
            d = y - SEA
            for x in range(W):
                c = cols[0] if d < 6 else cols[1] if d < 16 else cols[2]
                if d in (5, 15) and (x + y) % 2 == 0:
                    c = cols[1] if d == 5 else cols[2]
                self.px(x, y, c)
            if d == 0:
                self.rect(0, y, W, 1, horizon, glow=True)
        for _ in range(70):
            x, y = rng.randrange(W - 4), rng.randrange(SEA + 2, SCENE_H - 1)
            self.rect(x, y, rng.choice((2, 3, 4)), 1, "#5a9be0", rng.choice(["wave1", "wave2", "base"]))
        if self.light_x is not None and self.light_color:
            for y in range(SEA + 1, SCENE_H - 2):
                w = rng.choice((1, 2, 3, 4)) + (y - SEA) // 8
                if rng.random() < .75:
                    self.rect(self.light_x - w, y, 2 * w, 1, mix(self.light_color, "#2f74c8", .35),
                              rng.choice(["wave1", "wave2", "base"]), True)

    def terrain_draw(self):
        rng, b, h = self.rng, self.biome, self.h
        key = self.biome_key
        snowline = {"pine": 26, "meadow": 99, "autumn": 99, "tropical": 99, "desert": 99, "volcanic": 99}.get(key, 0)
        rockline = {"pine": 18, "meadow": 15, "autumn": 16, "tropical": 14, "desert": 99, "volcanic": 0}.get(key, 99)
        sandy = key in ("meadow", "tropical", "autumn", "pine")
        for x in range(W):
            if h[x] <= 0:
                continue
            top = SEA - h[x]
            left = h[x - 1] if x else 0
            right = h[x + 1] if x < W - 1 else 0
            if key != "snow" and h[x] >= snowline:
                surf, hi, lo, cover = "#e8f0fb", "#ffffff", "#b9c8e3", 2 + (h[x] - snowline) // 4
            elif h[x] >= rockline and key != "snow":
                surf, hi, lo, cover = mix(b["rock"], "#ffffff", .12), mix(b["rock"], "#ffffff", .3), b["rock"], 1
            elif sandy and h[x] <= 2:
                surf, hi, lo, cover = "#e2c27a", "#f3dd9d", "#c7a25c", 2
            else:
                surf, hi, lo, cover = b["surf"], b["hi"], b["lo"], 2 + (x * 7 % 3 == 0)
                if key == "snow":
                    cover = 3 + h[x] // 5 + (x * 7 % 3 == 0)
            soil_depth = cover + 3 + (x * 5 % 4)
            for y in range(top, SEA):
                d = y - top
                if d == 0:
                    c = hi if h[x] > left else lo if h[x] > right else surf
                elif d < cover:
                    c = surf if h[x] >= left else lo
                elif d < soil_depth and h[x] < rockline:
                    c = b["soil"]
                else:
                    c = b["rock"]
                slope = h[min(W - 1, x + 3)] - h[max(0, x - 3)]
                if d > 0 and slope >= 2:
                    c = mix(c, "#ffffff", .1 if d < cover else .14)
                elif d > 0 and slope <= -2:
                    c = mix(c, "#000000", .12 if d < cover else .2)
                if d >= cover and (y + x // 9) % 7 == 0:
                    c = mix(c, "#000000", .1)
                if d >= cover:
                    r = rng.random()
                    if r < .1:
                        c = mix(c, "#000000", .2)
                    elif r < .16:
                        c = mix(c, "#ffffff", .12)
                    if h[x] < right - 1 or (left - h[x] > 2 and d < 4):
                        c = mix(c, "#000000", .15)
                self.px(x, y, c)
            for d in range(min(6, 1 + h[x] // 3)):
                if (x + d) % 2 == 0:
                    self.px(x, SEA + 1 + d, "#163f80")
            if (left <= 0 or right <= 0) and h[x] > 0:
                self.px(x - (1 if left <= 0 else -1), SEA, "#cfe6ff", "wave1")
                self.px(x - (2 if left <= 0 else -2), SEA + 1, "#cfe6ff", "wave2")
        if self.crater:
            cx = self.crater
            floor = SEA - h[cx]
            self.rect(cx - 2, floor - 1, 5, 2, "#ff7a1a", glow=True)
            self.rect(cx - 1, floor - 1, 3, 1, "#ffc83d", glow=True)
            self.rect(cx - 2, floor - 1, 5, 1, "#fff3b0", "fire1", True)
            for k in range(3):                                 # lava streak down one flank
                side = rng.choice((-1, 1))
                x = cx + side * (4 + k)
                for i in range(rng.randrange(4, 12)):
                    xx = x + side * (i * 2 // 3)
                    if 0 <= xx < W and h[xx] > 2:
                        self.px(xx, SEA - h[xx], "#ff7a1a", glow=True)
                        if i % 3 == 0:
                            self.px(xx, SEA - h[xx], "#ffc83d", "fire2", True)
            for i in range(10):                                # smoke plume
                yy = floor - 4 - i * 3
                xx = cx + round(2 * math.sin(i * .9)) + i // 2
                r = 2 + i // 3
                self.disc(xx, yy, r, mix("#6b6878", self.bands[1], i / 14), "puff1" if i % 2 else "puff2")
                self.disc(xx, yy + 1, max(1, r - 1), mix("#57546a", self.bands[1], i / 14))
            if rng.random() < .35:
                self.rare.append("eruption")
                for i in range(14):
                    xx, yy = cx + rng.randrange(-9, 10), floor - rng.randrange(3, 22)
                    self.px(xx, yy, rng.choice(["#ffc83d", "#ff7a1a", "#fff3b0"]), "fire1" if i % 2 else "fire2", True)

    # ------------------------------------------------------------ plants
    def tree(self, kind, x, y):
        rng = self.rng
        if kind in ("oak", "maple"):
            if kind == "oak":
                leaf, hi, lo = "#2f9e4f", "#5fc874", "#1f7438"
            else:
                leaf, hi, lo = rng.choice([("#e0762a", "#f5a24a", "#a84f1c"), ("#c9402e", "#e8684a", "#8f2a22"),
                                           ("#e0b02a", "#f5d25a", "#a87f1c")])
            th, r = rng.randrange(3, 6), rng.randrange(3, 6)
            self.rect(x, y - th, 2, th, "#6b4426")
            self.px(x + 1, y - 1, "#4d2f18")
            cy = y - th - r + 1
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 2):
                    if (dx - .5) ** 2 + dy * dy * 1.25 <= r * r + .8:
                        s = dx + dy * 1.4
                        self.px(x + dx, cy + dy, hi if s < -r * .7 else lo if s > r * .75 else leaf)
        elif kind in ("pine", "snowpine"):
            hgt = rng.randrange(8, 15)
            self.rect(x, y - 2, 1, 2, "#4d2f18")
            for i in range(hgt):
                half = i % 3 + i // 3
                yy = y - 2 - hgt + i
                for dx in range(-half, half + 1):
                    c = "#1f6b45" if dx > 0 else "#2f8a58"
                    if dx == -half and half:
                        c = "#4fae74"
                    if kind == "snowpine" and (i % 3 == 0 or (dx <= 0 and i % 3 == 1 and dx == -half)):
                        c = "#f4f8ff"
                    self.px(x + dx, yy, c)
        elif kind == "palm":
            th, lean = rng.randrange(7, 12), rng.choice((-1, 1))
            tx = x
            for i in range(th):
                tx = x + lean * (i * i // (th * 2))
                self.px(tx, y - 1 - i, "#8a6238" if i % 2 else "#6b4a28")
            ty = y - th
            for sx in (-1, 1):
                for dx, dy in ((1, 0), (2, 0), (3, 1), (4, 2), (5, 4), (1, -1), (2, -2), (3, -2), (4, -1), (5, 0)):
                    self.px(tx + sx * dx, ty + dy, "#2e9a52" if dy > 0 or sx > 0 else "#4fc06c")
            self.px(tx, ty - 1, "#4fc06c")
            self.px(tx, ty, "#2e9a52")
            self.px(tx + lean, ty + 1, "#5c3a20")
        elif kind == "cactus":
            hgt = rng.randrange(5, 9)
            self.rect(x, y - hgt, 2, hgt, "#3f9a52")
            self.rect(x, y - hgt, 1, hgt, "#5fc06e")
            for dx, dy in ((-2, -3), (-2, -4), (-1, -3)):
                self.px(x + dx, y + dy, "#3f9a52")
            if hgt > 5:
                for dx, dy in ((3, -4), (3, -5), (3, -6), (2, -4)):
                    self.px(x + dx, y + dy, "#2f7d42")
        elif kind == "dead":
            hgt = rng.randrange(4, 8)
            self.rect(x, y - hgt, 1, hgt, "#1f1b24")
            for dx, dy in ((-1, -hgt + 1), (-2, -hgt), (1, -hgt + 2), (2, -hgt + 1), (2, -hgt)):
                self.px(x + dx, y + dy, "#1f1b24")

    def flora(self):
        rng, h = self.rng, self.h
        site = self.site
        spots, last = [], -99
        for x in range(self.x0 + 4, self.x1 - 4):
            if h[x] < 3 or x - last < 4:
                continue
            if site and site[1] - 3 <= x <= site[1] + site[2] + 2:
                continue
            if self.crater and abs(x - self.crater) < 9:
                continue
            steep = abs(h[x] - h[x + 1]) > 2
            if not steep and rng.random() < self.biome["density"] * .45:
                spots.append(x)
                last = x + rng.randrange(0, 4)
        rng.shuffle(spots)
        for x in spots:
            self.tree(rng.choice(self.biome["trees"]), x, SEA - h[x])
        for _ in range(rng.randrange(2, 6)):                    # boulders
            x = rng.randrange(self.x0 + 3, self.x1 - 5)
            if h[x] >= 2 and not (site and site[1] - 2 <= x <= site[1] + site[2]):
                y = SEA - h[x]
                self.rect(x, y - 1, 3, 1, "#8d94a8")
                self.px(x + 1, y - 2, "#aab1c4")
                self.px(x + 2, y - 1, "#5f667c")

    # ------------------------------------------------------------ buildings
    def structure(self):
        if not self.site:
            self.building = None
            return
        rng = self.rng
        kind, x, sw, level = self.site
        y = SEA - level                     # ground row; things stand on y-1
        self.building = kind
        dark = self.time in ("night", "dusk") or self.overcast
        window = "#ffd27a" if dark else "#5a6a8a"
        if kind == "lighthouse":
            self.rect(x, y - 2, 8, 2, "#6d7590")
            for i in range(16):
                inset = 1 if i < 9 else 2
                c = "#d9534f" if (i // 4) % 2 else "#eef2fb"
                self.rect(x + inset, y - 3 - i, 8 - 2 * inset, 1, c)
                self.px(x + 7 - inset, y - 3 - i, mix(c, "#000000", .25))
            self.rect(x + 1, y - 20, 6, 1, "#3a4163")
            self.rect(x + 2, y - 23, 4, 3, "#2a2f45")
            self.rect(x + 3, y - 22, 2, 2, "#ffe45c", glow=True)
            self.rect(x + 1, y - 24, 6, 1, "#3a4163")
            self.rect(x + 3, y - 26, 2, 2, "#d9534f")
            self.rect(x + 3, y - 6, 2, 4, "#5a3a22")
            self.px(x + 3, y - 11, window, glow=dark)
            if dark:
                for i in range(1, 14):
                    for dy in range(-(i // 4), i // 4 + 1):
                        if (i + dy) % 2 == 0:
                            self.px(x + 5 + i, y - 21 + dy, "#fff3b0", "lamp", True)
                            self.px(x + 2 - i, y - 21 + dy, "#fff3b0", "lamp", True)
                self.rect(x + 2, y - 23, 4, 3, "#ffffff", "lamp", True)
        elif kind == "hut":
            wall = "#a8744a" if self.biome_key != "snow" else "#8a5a3a"
            self.rect(x + 2, y - 7, 10, 7, wall)
            self.rect(x + 11, y - 7, 1, 7, mix(wall, "#000000", .25))
            roof = "#eef2fb" if self.biome_key == "snow" or self.weather == "snow" else "#8f3a34"
            for i in range(5):
                self.rect(x + 1 + i, y - 8 - i, 12 - 2 * i, 1, roof if i % 2 == 0 else mix(roof, "#000000", .18))
            self.rect(x + 4, y - 5, 2, 5, "#5a3a22")
            self.rect(x + 8, y - 5, 2, 2, window, glow=dark)
            self.rect(x + 9, y - 13, 2, 4, "#6d7590")
            for i, lay in enumerate(("puff1", "puff2", "puff1", "puff2")):
                self.rect(x + 9 + i + (i % 2), y - 15 - i * 3, 2 + i // 2, 2, "#c9cedd", lay)
        elif kind == "windmill":
            for i in range(11):
                inset = 2 if i > 5 else 1
                self.rect(x + 1 + inset, y - 1 - i, 8 - 2 * inset, 1, "#d8cdb4")
                self.px(x + 8 - inset, y - 1 - i, "#a89a7c")
            for i in range(3):
                self.rect(x + 3 + i, y - 12 - i, 4 - 2 * i if i < 2 else 0, 1, "#8f3a34")
            self.rect(x + 4, y - 4, 2, 4, "#5a3a22")
            self.px(x + 5, y - 7, window, glow=dark)
            hx, hy = x + 5, y - 11
            for k in range(1, 8):
                for dx, dy in ((k, 0), (-k, 0), (0, k), (0, -k)):
                    self.px(hx + dx, hy + dy, "#f4ecd8", "fire1")
                for dx, dy in ((k * 3 // 4, k * 3 // 4), (-(k * 3 // 4), k * 3 // 4),
                               (k * 3 // 4, -(k * 3 // 4)), (-(k * 3 // 4), -(k * 3 // 4))):
                    self.px(hx + dx, hy + dy, "#f4ecd8", "fire2")
            self.px(hx, hy, "#5a3a22", "top2")
        elif kind == "camp":
            cloth = rng.choice(["#d9534f", "#e0b02a", "#4f8fd9", "#eef2fb"])
            for i in range(6):
                self.rect(x + 1 + i, y - 1 - i, 11 - 2 * i, 1, cloth if i % 2 == 0 else mix(cloth, "#000000", .15))
            self.rect(x + 5, y - 4, 2, 4, "#2a2f45")
            fx = x + 12
            self.rect(fx - 1, y - 1, 4, 1, "#5a3a22")
            self.rect(fx, y - 3, 2, 2, "#ff7a1a", glow=True)
            self.px(fx, y - 4, "#ffc83d", "fire1", True)
            self.px(fx + 1, y - 4, "#ffc83d", "fire2", True)
            self.px(fx + 1, y - 5, "#ff7a1a", "fire1", True)
            self.rect(fx, y - 2, 2, 1, "#ffc83d", glow=True)
        elif kind == "ruin":
            stone, shade = "#b9c0d2", "#7f879e"
            self.rect(x, y - 1, 14, 1, shade)
            for cx, hgt in ((1, rng.randrange(6, 11)), (5, rng.randrange(3, 7)), (9, rng.randrange(7, 12)),
                            (12, rng.randrange(2, 5))):
                self.rect(x + cx, y - 1 - hgt, 2, hgt, stone)
                self.rect(x + cx + 1, y - 1 - hgt, 1, hgt, shade)
                if hgt > 6:
                    self.rect(x + cx - 1, y - 2 - hgt, 4, 1, stone)
            self.px(x + 7, y - 2, "#3a8a48")
            self.px(x + 3, y - 2, "#3a8a48")

    def boat(self):
        rng = self.rng
        self.has_boat = False
        if self.weather == "storm" or rng.random() < .35:
            return
        sides = []
        if self.x0 > 34:
            sides.append((10, self.x0 - 18))
        if W - self.x1 > 34:
            sides.append((self.x1 + 10, W - 18))
        if not sides:
            return
        lo, hi = rng.choice(sides)
        x, y = rng.randrange(lo, hi), SEA + rng.randrange(4, 12)
        self.has_boat = True
        sail = rng.choice(["#f4f8ff", "#f4ecd8", "#e86a5a"])
        self.rect(x, y, 9, 1, "#8a5a34", "boat")
        self.rect(x + 1, y + 1, 7, 1, "#5c3a20", "boat")
        self.rect(x + 4, y - 8, 1, 8, "#4d2f18", "boat")
        for i in range(6):
            self.rect(x + 5, y - 7 + i, 1 + i * 2 // 3, 1, sail, "boat")
        for i in range(4):
            self.rect(x + 3 - i // 2, y - 5 + i, 1 + i // 2, 1, mix(sail, "#000000", .15), "boat")
        self.rect(x + 1, y + 2, 7, 1, "#5a9be0", "wave1")

    # ------------------------------------------------------------ weather
    def clouds(self):
        rng = self.rng
        count = {"clear": rng.randrange(0, 4), "cloudy": rng.randrange(5, 8)}.get(self.weather, 9)
        if self.overcast:
            body, top, under = "#5d6680", "#7a84a0", "#474e66"
        elif self.time == "night":
            body, top, under = "#3a4468", "#4d5880", "#2a3252"
        elif self.time == "day":
            body, top, under = "#f4f8ff", "#ffffff", "#c9d8ee"
        else:
            body, top, under = "#f0b8b0", "#ffd9c0", "#b8809a"
        if self.overcast and self.time == "night":
            body, top, under = "#2a3048", "#3a4160", "#1c2136"
        for _ in range(count):
            w = rng.randrange(14, 34)
            x, y = rng.randrange(W), rng.randrange(4, 20 if not self.overcast else 14)
            for ox in (0, -W):
                self.rect(x + ox, y + 2, w, 3, body, "cloud", True)
                self.rect(x + ox + 3, y, w - 8, 2, body, "cloud", True)
                self.rect(x + ox + w // 3, y - 2, w // 3, 2, body, "cloud", True)
                self.rect(x + ox + w // 3, y - 2, w // 3, 1, top, "cloud", True)
                self.rect(x + ox + 3, y, w // 3 - 3, 1, top, "cloud", True)
                self.rect(x + ox + 1, y + 5, w - 2, 1, under, "cloud", True)

    def precipitation(self):
        rng = self.rng
        if self.weather in ("rain", "storm"):
            for _ in range(34 if self.weather == "rain" else 56):
                x, y = rng.randrange(W), rng.randrange(24)
                for k in range(-2, SCENE_H // 24 + 1):
                    self.rect(x, y + k * 24, 1, 3, mix("#a8c8f0", self.bands[2], .45), "rain", True)
        if self.weather == "snow":
            for lay, n in (("snow1", 26), ("snow2", 20)):
                for _ in range(n):
                    x, y = rng.randrange(W), rng.randrange(32)
                    for k in range(-2, SCENE_H // 32 + 1):
                        self.px(x, y + k * 32, "#ffffff", lay, True)
        if self.weather == "storm":
            x, y = rng.randrange(30, W - 30), 16
            while y < SEA + 2:
                step = rng.choice((-2, -1, 1, 2, 2))
                seg = rng.randrange(3, 7)
                for i in range(seg):
                    self.rect(x, y + i, 2, 1, "#ffe45c", "bolt", True)
                    self.px(x, y + i, "#ffffff", "bolt", True)
                y += seg
                self.rect(min(x, x + step), y - 1, abs(step) + 2, 1, "#ffe45c", "bolt", True)
                x += step
            self.extras.append(f'<path class="bolt" fill="#fff" fill-opacity=".22" d="M0 0h{W}v{SCENE_H}h-{W}z"/>')

    def label(self):
        self.rect(0, SCENE_H, W, H - SCENE_H, "#0d1020", "top", True)
        self.rect(0, SCENE_H, W, 1, "#2b3157", "top", True)
        self.text(6, SCENE_H + 3, self.name.upper(), "#f0f6fc", 2)
        accent = {"day": "#7fc4ff", "dawn": "#ffb37a", "dusk": "#ff8a6a", "night": "#9fb2e6"}[self.time]
        line1 = f"ISLAND {self.number}  {self.date.isoformat()}"
        line2 = f"{self.biome['label']} - {self.time.upper()} - {self.weather.upper()}"
        self.text(W - 6 - self.text_width(line1), SCENE_H + 3, line1, "#8b949e")
        self.text(W - 6 - self.text_width(line2), SCENE_H + 10, line2, accent)

    # ------------------------------------------------------------ output
    ORDER = ["base", "tw1", "tw2", "aur1", "aur2", "shoot", "wave1", "wave2", "fire1", "fire2", "puff1",
             "puff2", "lamp", "top2", "boat", "cloud", "rain", "snow1", "snow2", "bolt", "top"]

    def describe(self):
        weather = {"clear": "clear skies", "cloudy": "drifting clouds", "rain": "rain",
                   "storm": "a thunderstorm", "snow": "snowfall"}[self.weather]
        bits = [f"{self.biome['label'].lower()} at {self.time}", weather]
        if self.time == "night" and not self.overcast:
            bits.append(phase_name(self.phase))
        if self.building:
            bits.append({"lighthouse": "a lighthouse", "hut": "a hut", "windmill": "a windmill",
                         "camp": "a camp", "ruin": "old ruins"}[self.building])
        bits += self.rare
        return ", ".join(bits)

    @staticmethod
    def paths(pixels):
        rows = {}
        for (x, y), c in pixels.items():
            rows.setdefault(y, []).append((x, c))
        by_color, open_runs, prev_y = {}, {}, None

        def flush(runs, y_end):
            for (sx, w, c), y_start in runs.items():
                by_color.setdefault(c, []).append(f"M{sx} {y_start}h{w}v{y_end - y_start}h-{w}z")

        for y in sorted(rows):
            if prev_y is not None and y != prev_y + 1:
                flush(open_runs, prev_y + 1)
                open_runs = {}
            cells = sorted(rows[y])
            runs, i = {}, 0
            while i < len(cells):
                j = i
                while j + 1 < len(cells) and cells[j + 1][0] == cells[j][0] + 1 and cells[j + 1][1] == cells[i][1]:
                    j += 1
                key = (cells[i][0], j - i + 1, cells[i][1])
                runs[key] = open_runs.pop(key, y)
                i = j + 1
            flush(open_runs, y)
            open_runs, prev_y = runs, y
        if prev_y is not None:
            flush(open_runs, prev_y + 1)
        return "".join(f'<path fill="{c}" d="{"".join(d)}"/>' for c, d in sorted(by_color.items()))

    def svg(self, label=True):
        height = H if label else SCENE_H
        used = [n for n in self.ORDER if n in self.layers and (label or n != "top")]
        css = "".join(f".{n}{{{CSS[n]}}}" for n in used if n in CSS)
        if self.extras and "bolt" not in used:
            css += f".bolt{{{CSS['bolt']}}}"
        css += KEYFRAMES + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W * 4}" '
               f'height="{height * 4}" shape-rendering="crispEdges"><style>{css}</style>']
        for n in used:
            body = self.paths(self.layers[n])
            if n == "bolt":
                body += "".join(self.extras)
            out.append(body if n == "base" else f'<g class="{n}">{body}</g>')
        out.append("</svg>")
        return "".join(out)

    def image(self, scale=1):
        from PIL import Image
        img = Image.new("RGB", (W, H))
        for n in self.ORDER:
            for (x, y), c in self.layers.get(n, {}).items():
                if 0 <= x < W and 0 <= y < H:
                    img.putpixel((x, y), tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)))
        return img.resize((W * scale, H * scale), Image.NEAREST)


def write_outputs(today):
    assets = os.path.join(ROOT, "assets")
    os.makedirs(assets, exist_ok=True)
    island = Island(today)
    with open(os.path.join(assets, "island.svg"), "w", newline="\n") as f:
        f.write(island.svg(label=False))
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write('<img src="assets/island.svg" width="100%" alt="Pixel-art island of the day" />\n')
    print(f"Island #{island.number} {island.name}: {island.describe()}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--sheet", nargs=2, metavar=("COUNT", "PNG"))
    args = ap.parse_args()
    today = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(dt.timezone.utc).date()
    if args.sheet:
        from PIL import Image
        n, cols = int(args.sheet[0]), 3
        sheet = Image.new("RGB", (cols * W * 2, -(-n // cols) * H * 2))
        for i in range(n):
            isl = Island(today + dt.timedelta(days=i * 13))
            sheet.paste(isl.image(2), ((i % cols) * W * 2, (i // cols) * H * 2))
            print(isl.date, isl.name, "-", isl.describe())
        sheet.save(args.sheet[1])
    else:
        write_outputs(today)


if __name__ == "__main__":
    main()
