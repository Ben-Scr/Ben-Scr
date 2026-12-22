"""Generates the island of the day as animated pixel-art SVG.

Everything is derived from the date, so any day can be rebuilt at any time.

    python tools/build_island.py                 today (UTC): assets/island.svg + README
    python tools/build_island.py --date 2027-03-01
    python tools/build_island.py --sheet 24 out.png   contact sheet, 13 days apart
    python tools/build_island.py --frames out.png     the animation frames of one day
    python tools/build_island.py --events 2027 out.png   every special day of a year
"""
import argparse
import datetime as dt
import math
import os
import random
import struct
import zlib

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
    "night": ["#070a20", "#0d1433", "#17234d", "#263a6c", "#40588c"],
}
TINTS = {"day": (1, 1, 1), "dawn": (1, .88, .9), "dusk": (.95, .74, .72), "night": (.5, .59, .77)}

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
                     rock="#4a4352", peaks=(1, 1), ph=(34, 44), trees=("dead",), density=.25),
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

LEAVES = {
    "oak": ("#2f9e4f", "#62cc74", "#1f7438", "#155a2e"),
    "cherry": ("#f0a6c8", "#ffd3e6", "#cf7aa6", "#9a4f78"),
    "maple": [("#e0762a", "#f5a24a", "#a84f1c", "#7a3814"), ("#c9402e", "#e8684a", "#8f2a22", "#661c1a"),
              ("#e0b02a", "#f5d25a", "#a87f1c", "#7a5c14")],
}

# Special days. Keys override what the dice would have picked; "stage" is the width of the levelled spot for props.
EVENTS = {
    "eve": dict(title="Christmas Eve with Santa's sleigh", biome="snow", time="night", site="hut", stage=24, phase=.5),
    "christmas": dict(title="Christmas Day in light snowfall", biome="snow", time="dusk", site="hut", stage=34),
    "silvester": dict(title="New Year's Eve fireworks", biome="pine", time="night", site="hut"),
    "newyear": dict(title="New Year fireworks", biome="snow", time="night", site="lighthouse"),
    "valentine": dict(title="Valentine's Day with a heart balloon", biome="meadow", time="dawn", site="hut",
                      trees=("cherry",)),
    "fools": dict(title="April Fools' Day with a giant rubber duck", biome="tropical", time="day", site="lighthouse"),
    "easter": dict(title="Easter with painted eggs and a bunny", biome="meadow", time="day", site="windmill", stage=36,
                   trees=("oak", "cherry")),
    "pirate": dict(title="Pirate Day with a treasure chest", biome="tropical", time="day", site="camp", stage=14,
                   trees=("palm",)),
    "halloween": dict(title="Halloween with pumpkins, bats and a ghost", biome="autumn", time="night", site="ruin",
                      stage=30, trees=("dead", "maple"), phase=.5),
}
FIXED_DAYS = {(12, 24): "eve", (12, 25): "christmas", (12, 31): "silvester", (1, 1): "newyear", (2, 14): "valentine",
              (4, 1): "fools", (9, 19): "pirate", (10, 31): "halloween"}

INK = {"r": "#d9434a", "R": "#a82a38", "w": "#ffffff", "W": "#c9d6ec", "k": "#1c1a26", "f": "#f2b48c", "g": "#4fae5a",
       "G": "#2c7a40", "y": "#ffd24a", "Y": "#c98a2a", "b": "#8a5a36", "B": "#5c3a22", "o": "#f58a24", "O": "#b8541a",
       "p": "#ff9ac0", "P": "#d8608f", "u": "#5aa8f0", "s": "#7a869e"}
SPRITES = {
    "santa": ["....w.........", "....rrr.......", ".bb.wfff......", "bbbbwwwf......", "bbbrrwwr.....r", "rrrrrrrrr...rr",
              "RrrrrrrrrrrrR.", ".RRRRRRRRRRR..", "..y...y...y..y", "yyyyyyyyyyyyy."],
    "deer0": ["....Y.Y..", "....YYY..", ".....bbb.", ".....bbk.", "wbbbbbb..", ".bbbbbb..", ".b.B.b.B.", "b.B...b.B"],
    "deer1": ["....Y.Y..", "....YYY..", ".....bbb.", ".....bbk.", "wbbbbbb..", ".bbbbbb..", "..bB.bB..", "..bB.bB.."],
    "snowman": ["..kkk..", "..kkk..", ".kkkkk.", "..www..", ".wkwkw.", ".wwoow.", ".rrrrr.", ".wwwrW.", "wwkwwrW", "wwwwwWW",
                "wwkwwWW", ".wwwWW."],
    "pumpkin": ["....G....", "...GG....", ".oooOooo.", "oooOooOoO", "ooyoOoyoO", "oyyoOoyyO", "oooOooOoO", "oyoyoyoyO", ".oyyyyyO.", "..oOoOo.."],
    "gourd": ["..G..", ".ooo.", "oyoyO", "ooooO", ".yyy."],
    "ghost": ["..www..", ".wwwww.", "wwkwkww", "wwkwkww", "wwwwwwW", "wwwkwwW", "wwwwwwW", "wwwwwWW", "w.ww.WW", "..w..W."],
    "bunny0": ["..w.w...", "..wpwp..", "..wwww..", "..wwkw..", "..wwwwp.", ".wwwww..", "wwwwwww.", "Wwwwwww.", ".WW.WW.."],
    "bunny1": ["..w.w...", "..wpwp..", "..wwww..", "..wwkw..", ".wwwwwp.", "wwwwwww.", "Wwwwww..", ".W...WW.", "........"],
    "chest": [".bbbbbbb.", "bBbbbbbBb", "YYYYYYYYY", "kykyyykyk", "yyyyyyyyy", "YYYYkYYYY", "bbbYYYbbb", "bBbbbbbBb", "BBBBBBBBB"],
    "gift": ["y.y", "ryr", "yyy", "ryR", "ryR"],
    "present": [".y.y.", "uuyuu", "yyyyy", "uuyuu", "uuyuu"],
    "ship": ["........k...........", "........krr..........", "....k...kkkkk........", "....k..kkkkkkk.......",
             "..kkkk.kkwwwkkk......", ".kkkkkkkkwkwkkkk.....", ".kkkkkkkkwwwkkkk.....", ".kkkkkkkkkwkkkkk...B.",
             "..kkkk.kkkkkkkk..BB..", "....B...B......BB....", "bb..B...B....BB....", "bbb.B...B..bbbb....",
             "bybbbbbbbbbbbbb.....", "BbbybbybbybbbB......", ".BBbbbbbbbbbB.......", "..BBBBBBBBBB........"],
}

# Frame sets: N layers "<name>0".."<name>N-1" shown one after another, seconds per cycle.
FRAMES = {
    "star": (3, 3.3), "aur": (4, 6), "sun": (2, 3), "refl": (2, 2.4), "glint": (4, 3.2),
    "foam": (4, 2.8), "fire": (3, .45), "lava": (3, 1.8), "smoke": (4, 2.4), "lamp": (6, 4.8),
    "mill": (4, 1.6), "leaf": (4, 3.6), "ffly": (4, 3.2), "bird": (2, .6), "wake": (2, 1.2),
    "fw": (16, 5.6), "xmas": (3, 2.4), "gait": (2, .5), "hop": (2, 1.2),
}
# Back to front. A tuple is a wrapper group, so a moving thing can also animate inside itself.
ORDER = ["base", "aur", "star", "shoot", "sun", "fw", "cloudfar", "refl", "glint", "foam", "land", "lava", "fire",
         "smoke", "lamp", "mill", "leaf", "sway1", "sway2", "sway3", "xmas", "hop", "ffly", ("flock", ["bird"]),
         ("sleigh", ["santa", "gait"]), ("balloon", ["heart"]), ("hover", ["ghost"]),
         ("sail", [("bob", ["boat"]), "wake"]), "cloud", "rain1", "rain2",
         ("flutter", ["snow1", "snow2"]), "bolt", "top"]

KEYFRAMES = {
    "strike": "0%{opacity:0}80%{opacity:1}82%{opacity:0}84%{opacity:1}89%{opacity:0}",
    "shoot": "0%{opacity:0}90%{opacity:1;transform:translate(0,0)}92%{transform:translate(-6px,3px)}"
             "94%{transform:translate(-12px,6px)}96%{transform:translate(-18px,9px)}98%{opacity:0}",
    "drift": f"to{{transform:translate({W}px,0)}}",
    "rain": "to{transform:translate(6px,24px)}",
    "snow": "to{transform:translate(0,32px)}",
    "flutter": "0%{transform:translate(0,0)}25%,75%{transform:translate(1px,0)}50%{transform:translate(2px,0)}",
    "bob": "0%{transform:translate(0,0)}50%{transform:translate(0,1px)}",
    "hover": "0%{transform:translate(0,0)}25%{transform:translate(1px,-1px)}50%{transform:translate(1px,-2px)}"
             "75%{transform:translate(0,-1px)}",
    "sway": "0%{transform:translate(0,0)}60%{transform:translate(1px,0)}",
}
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def mix(a, b, t):
    pa, pb = (int(a[i:i + 2], 16) for i in (1, 3, 5)), (int(b[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


def dith(x, y, t):
    """Ordered dither: True for a share t of the pixels."""
    return t * 16 > BAYER[y & 3][x & 3] + .5


def noise(x, y, s=0):
    n = (x * 374761393 + y * 668265263 + s * 1442695041) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65536


def vnoise(x, s=0):
    """Smooth 1D noise between 0 and 1."""
    i = math.floor(x)
    t = x - i
    t = t * t * (3 - 2 * t)
    return noise(i, 0, s) * (1 - t) + noise(i + 1, 0, s) * t


def num(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s.replace("0.", ".", 1) if s.startswith(("0.", "-0.")) else s


def short(c):
    return "#" + c[1] + c[3] + c[5] if c[1] == c[2] and c[3] == c[4] and c[5] == c[6] else c


def moon_phase(date):
    days = (dt.datetime(date.year, date.month, date.day, 12) - dt.datetime(2000, 1, 6, 18, 14)).total_seconds() / 86400
    return (days % 29.530588853) / 29.530588853


def easter(year):
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    return dt.date(year, (h + k - 7 * m + 114) // 31, (h + k - 7 * m + 114) % 31 + 1)


def event_of(date):
    return "easter" if date == easter(date.year) else FIXED_DAYS.get((date.month, date.day))


def phase_name(p):
    names = ["new moon", "waxing crescent", "first quarter", "waxing gibbous",
             "full moon", "waning gibbous", "last quarter", "waning crescent"]
    return names[int((p * 8 + .5) % 8)]


class Island:
    def __init__(self, date):
        self.date = date
        self.seed = date.toordinal() * 7919 + 13
        self.rng = random.Random(self.seed)
        self.number = (date - dt.date(2026, 1, 1)).days + 1
        self.layers = {}
        self.extras = []
        self.rare = []
        self.css = {}
        self.keyframes = dict(KEYFRAMES)
        self.tint = (1, 1, 1)
        self._tint_cache = {}
        self.default = "base"
        self.build()

    def sub(self, name):
        """Own random stream per stage, so changing one stage leaves the others alone."""
        return random.Random(f"{self.seed}:{name}")

    # ------------------------------------------------------------ drawing
    def t(self, c):
        if c not in self._tint_cache:
            v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
            gain = .7 + .55 * sum(v) / 765 if self.time == "night" else 1      # moonlight keeps its contrast
            v = [a * f * gain for a, f in zip(v, self.tint)]
            self._tint_cache[c] = "#" + "".join(f"{min(255, round(x)):02x}" for x in v)
        return self._tint_cache[c]

    def px(self, x, y, c, layer=None, glow=False):
        if -W <= x < 2 * W and -64 <= y < H:
            self.layers.setdefault(layer or self.default, {})[(x, y)] = c if glow else self.t(c)

    def rect(self, x, y, w, h, c, layer=None, glow=False):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px(xx, yy, c, layer, glow)

    def disc(self, cx, cy, r, c, layer=None, glow=False):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + r * .6:
                    self.px(cx + dx, cy + dy, c, layer, glow)

    def blob(self, cx, cy, r, c, shade, layer, density=1.0):
        """Soft puff: shaded away from the light and thinned out by dithering."""
        n = int(r + 1)
        for dy in range(-n, n + 1):
            for dx in range(-n, n + 1):
                if dx * dx + dy * dy <= r * r + r * .6 and (density >= 1 or dith(cx + dx, cy + dy, density)):
                    dark = dy - dx * self.ldir * .5 > r * .35
                    self.px(cx + dx, cy + dy, shade if dark else c, layer, True)

    def sprite(self, x, y, name, layer=None, glow=False, /, **swap):
        """Draws a text-grid sprite standing on row y - 1."""
        rows = SPRITES[name]
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != ".":
                    self.px(x + i, y - len(rows) + j, INK[swap.get(ch, ch)], layer, glow)

    def text(self, x, y, s, c, scale=1, layer="top"):
        for i, ch in enumerate(s):
            g = FONT.get(ch, FONT[" "])
            for k in range(15):
                if g[k] == "1":
                    self.rect(x + (i * 4 + k % 3) * scale, y + (k // 3) * scale, scale, scale, c, layer, True)

    @staticmethod
    def text_width(s, scale=1):
        return len(s) * 4 * scale - scale

    def pick(self, weights, rng=None):
        keys = sorted(weights)
        return (rng or self.rng).choices(keys, [weights[k] for k in keys])[0]

    def sky_at(self, y):
        return self.ramp[max(0, min(8, int(y * 9 / SEA)))]

    def travel(self, name, x, direction, seconds, margin):
        """Moves a wrapper group across the whole scene, passing its drawn spot at load time."""
        before, after = x + margin, W - x + margin
        start, end = (-before, after) if direction > 0 else (after, -before)
        total = before + after
        done = (before if direction > 0 else after) / total
        self.css[name] = f"animation:{name} {seconds}s steps({total}) {num(-seconds * done)}s infinite"
        self.keyframes[name] = (f"from{{transform:translate({start}px,0)}}"
                                f"to{{transform:translate({end}px,0)}}")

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
        self.event = event_of(self.date)
        plan = EVENTS.get(self.event, {})
        if plan:
            self.biome_key, self.time, self.weather = plan["biome"], plan["time"], "clear"
            self.biome = dict(BIOMES[self.biome_key], trees=plan.get("trees", BIOMES[self.biome_key]["trees"]))
            if self.event in ("eve", "christmas", "newyear", "silvester"):
                self.biome.update(ph=(10, 22), peaks=(1, 2))    # lower hills leave room for the sky show
        self.plan = plan
        self.overcast = self.weather in ("rain", "storm", "snow")
        self.name = rng.choice(NAME_A) + rng.choice(NAME_B) + rng.choice(NAME_C)
        self.phase = moon_phase(self.date)
        self.phase = plan.get("phase", self.phase)
        self.tint = TINTS[self.time]
        if self.overcast:
            self.tint = tuple(f * g for f, g in zip(self.tint, (.8, .83, .88)))
        self.gust = {"storm": .35, "rain": .65, "snow": .8}.get(self.weather, 1)   # < 1 = windier
        self.dark = self.time in ("night", "dusk") or self.overcast

        self.sky()
        self.far_islands()
        self.terrain_shape()
        self.sea()
        self.default = "land"
        self.terrain_draw()
        self.flora()
        self.structure()
        self.celebrate()
        self.reflection()
        self.birds()
        self.fireflies()
        self.boat()
        self.clouds()
        self.precipitation()
        self.label()

    def sky(self):
        rng = self.sub("sky")
        keys = SKIES[self.time]
        if self.overcast:
            grey = "#59627a" if self.time != "night" else "#1a1f33"
            keys = [mix(c, grey, .65) for c in keys]
        self.bands = keys
        ramp = []
        for i in range(4):
            ramp += [keys[i], mix(keys[i], keys[i + 1], .5)]
        self.ramp = ramp + [keys[4]]
        step = SEA / 9
        for y in range(SEA):
            k = min(8, int(y / step))
            t = max(0, 1 - ((k + 1) * step - y) / 4) * .85 if k < 8 else 0
            for x in range(W):
                self.px(x, y, self.ramp[k + 1] if t and dith(x, y, t) else self.ramp[k], glow=True)

        clear = not self.overcast
        if clear and self.time != "day":
            night = self.time == "night"
            for _ in range(95 if night else 20):
                x, y = rng.randrange(W), rng.randrange(1, 68 if night else 40)
                roll = rng.random()
                col = rng.choice(["#9fb2e6", "#c8d4f5", "#e8d8c0"]) if night else "#e8d8f0"
                self.px(x, y, mix(col, self.sky_at(y), .15 + .5 * y / 68), glow=True)
                lay = f"star{rng.randrange(3)}"
                if roll < .6:
                    self.px(x, y, "#ffffff", lay, True)
                if night and roll < .08:
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        self.px(x + dx, y + dy, "#c8d4f5", lay, True)

        self.aurora = clear and self.time == "night" and self.biome_key in ("snow", "pine") \
            and rng.random() < .4 and not self.event
        if self.aurora:
            self.rare.append("aurora")
            for _ in range(4):                                  # keeps the moon and meteor of past islands in place
                rng.random()
        elif clear and self.time == "night":
            self.milky_way()

        if clear and self.time == "day" and (rng.random() < .1 or self.event == "easter"):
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

        self.light_x, self.light_color = None, None
        if clear or self.weather == "cloudy":
            x = rng.randrange(24, W - 24)
            x = {"newyear": W - 26, "eve": 62, "halloween": 60}.get(self.event, x)
            self.light_x = x
            if self.time == "night":
                y, r = rng.randrange(12, 30), 6
                if self.event in ("eve", "halloween"):          # a huge moon to fly past
                    y, r = 26, 11
                p, c = self.phase, math.cos(2 * math.pi * self.phase)
                moon = "#ffb14d" if self.event == "halloween" else "#f4f1d0"
                if .12 < p < .88:
                    self.light_color = moon
                    for dy in range(-r - 4, r + 5):
                        for dx in range(-r - 4, r + 5):
                            d = math.hypot(dx, dy)
                            if d <= r + 4 and dith(x + dx, y + dy, .45 * (1 - (d - r) / 4)):
                                self.px(x + dx, y + dy, mix(self.sky_at(y + dy), moon, .22), glow=True)
                for dy in range(-r, r + 1):
                    for dx in range(-r, r + 1):
                        if dx * dx + dy * dy > r * r + r * .6:
                            continue
                        s = math.sqrt(max(0, r * r - dy * dy))
                        lit = .03 < p < .97 and (dx >= c * s - .6 if p < .5 else dx <= .6 - c * s)
                        col = moon if lit else mix(self.bands[1], moon, .12)
                        if lit and (dx, dy) in ((-2, -2), (1, 2), (2, -1), (-1, 3), (3, 1), (-3, 1)):
                            col = mix(moon, "#6b5f50", .22)
                        if lit and r > 6 and any((dx - a) ** 2 + (dy - b) ** 2 <= q for a, b, q in
                                                 ((-4, -4, 5), (4, 1, 8), (-3, 5, 3), (3, -7, 2), (-7, 1, 2))):
                            col = mix(moon, "#6b5f50", .16)
                        self.px(x + dx, y + dy, col, glow=True)
            else:
                day = self.time == "day"
                y = rng.randrange(10, 30) if day else SEA - rng.randrange(0, 6)
                col = "#fff3b0" if day else "#fff6d8"
                self.light_color = col
                if not day:                                     # the horizon glows around a low sun
                    warm = mix(col, self.bands[4], .55)
                    for gy in range(SEA - 16, SEA):
                        for gx in range(W):
                            t = (1 - abs(gx - x) / 80) * (gy - SEA + 16) / 16
                            if t > 0 and dith(gx, gy, t * .9):
                                self.px(gx, gy, warm, glow=True)
                for dy in range(-15, 16):
                    for dx in range(-15, 16):
                        d = math.hypot(dx, dy)
                        halo = self.sky_at(y + dy)
                        if d <= 4.3:
                            self.px(x + dx, y + dy, "#ffffff", glow=True)
                        elif d <= 7.4:
                            self.px(x + dx, y + dy, col, glow=True)
                        elif d <= 9.4:
                            self.px(x + dx, y + dy, mix(col, halo, .5), glow=True)
                        elif d <= 11.4:
                            self.px(x + dx, y + dy, mix(col, halo, .76), glow=True)
                        elif y + dy >= SEA:
                            continue
                        elif d <= 13.4 and dith(x + dx, y + dy, .5):
                            self.px(x + dx, y + dy, mix(col, halo, .76), "sun0", True)
                        elif 12.4 < d <= 15 and dith(x + dx + 1, y + dy, .3):
                            self.px(x + dx, y + dy, mix(col, halo, .8), "sun1", True)
                        if 11.4 < d <= 12.4 and dith(x + dx, y + dy, .5):
                            self.px(x + dx, y + dy, mix(col, halo, .76), "sun1", True)
        self.light_y = y if self.light_x is not None else None
        self.ldir = 1 if (self.light_x or 0) > W / 2 else -1     # side the light comes from
        if self.aurora:
            self.curtains(x, y)

        if clear and self.time == "night" and rng.random() < .25 and not self.event:
            self.rare.append("shooting star")
            x, y = rng.randrange(60, W - 20), rng.randrange(6, 24)
            for k, col in enumerate(["#ffffff", "#ffffff", "#cfe0ff", "#8fa8e0", "#5f78b8"]):
                self.px(x + 2 * k, y - k, col, "shoot", True)
                self.px(x + 2 * k + 1, y - k, col, "shoot", True)

    def milky_way(self):
        """Faint diagonal band of star dust."""
        rng = self.sub("milky")
        cx, lean = rng.randrange(50, W - 50), rng.choice((-1, 1)) * rng.uniform(.9, 1.5)
        seed = rng.randrange(1000)
        for y in range(SEA - 14):
            mid = cx + lean * (y - 30)
            for x in range(W):
                off = (x - mid) / 21
                if abs(off) >= 1:
                    continue
                cloud = vnoise(x / 9 + y / 13, seed) * .6 + vnoise(y / 6 - x / 17, seed + 1) * .6
                t = (1 - off * off) * cloud * (1 - y / SEA)
                if abs(off + .12) < .16 and vnoise(y / 5, seed + 2) > .4:
                    t *= .3                                     # dust lane
                for edge, tone in ((.18, .09), (.36, .17), (.56, .26)):         # solid steps, dithered only at the seams
                    if dith(x, y, (t - edge) * 9 + .5):
                        self.px(x, y, mix(self.sky_at(y), "#9a90d8", tone), glow=True)
                if noise(x, y, seed) < t * .03:
                    self.px(x, y, "#c8d4f5", glow=True)

    def curtains(self, moon_x, moon_y):
        """Aurora: folded curtains with a bright lower hem and rays fading upwards, kept off the moon."""
        rng = self.sub("aurora")
        n = FRAMES["aur"][0]
        for band, (low, high, foot) in enumerate((("#3f8fd0", "#7a5fd0", 27), ("#4fe8a8", "#4a78d8", 38))):
            phase, amp, seed = rng.uniform(0, 6), rng.uniform(4, 7), rng.randrange(1000)
            for f in range(n):
                swing = math.sin(2 * math.pi * f / n)
                for x in range(W):
                    fold = x / 30 + phase + .22 * swing
                    hem = round(foot + amp * math.sin(fold) + 2.5 * math.sin(x / 12 + phase * 2 - .4 * swing))
                    reach = min(1, max(0, vnoise(x / 34 + .1 * swing, seed) * 2.6 - .55))
                    ray = vnoise(x // 2 / 1.7 + .5 * swing, seed + 1)
                    glow = reach * (.4 + .6 * ray) * (.8 + .2 * math.cos(fold))
                    length = round((9 + 17 * vnoise(x // 2 / 3 + .3 * swing, seed + 2)) * (.5 + .5 * reach))
                    for k in range(length):
                        y, up = hem - k, k / length
                        a = int(glow * (1 - up) ** 1.2 * (.6 if k == 0 else 1) * 7 + .5) / 7
                        if a > 0 and y >= 0 and math.hypot(x - moon_x, y - moon_y) > 8:
                            self.px(x, y, mix(self.sky_at(y), mix(low, high, int(up * 4) / 4), a * .95), f"aur{f}", True)

    def far_islands(self):
        """Pale silhouettes on the horizon, for depth."""
        rng = self.sub("far")
        for i in range(rng.randrange(1, 4)):
            cx, width, hgt = rng.randrange(10, W - 10), rng.randrange(30, 78), rng.uniform(5, 13)
            col = mix(self.ramp[8], self.t("#35507f"), .28 + .12 * i)
            phase = rng.uniform(0, 6)
            seed = rng.randrange(1000)

            def height(x):
                t = (x - cx + width / 2) / width
                if not 0 < t < 1:
                    return 0
                return round(math.sin(math.pi * t) ** .8 * hgt * (.45 + .75 * vnoise(t * width / 9 + phase, seed)))

            for x in range(cx - width // 2, cx + width // 2):
                e = height(x)
                lit = height(x + 2 * self.ldir) < e             # slope facing the light
                for y in range(SEA - e, SEA):
                    haze = .55 if SEA - y <= 1 else .3 if SEA - y <= 3 else 0
                    c = mix(col, self.ramp[8], .3) if lit and y < SEA - e + 1 + e // 3 else col
                    self.px(x, y, mix(c, self.ramp[8], haze), glow=True)

    def terrain_shape(self):
        rng, b = self.sub("shape"), self.biome
        width = rng.randint(100, 164)
        cx = W // 2 + rng.randint(-16, 16)
        x0 = cx - width // 2
        n = rng.randint(*b["peaks"])
        peaks = [(x0 + width * rng.uniform(.28, .72), rng.uniform(*b["ph"]), rng.uniform(11, 22)) for _ in range(n)]
        if self.plan.get("stage"):                              # the hill moves aside for the props
            width = max(width, 146)
            x0 = W // 2 - width // 2
            side = .25 if peaks[0][0] < cx else .75
            peaks = [(x0 + width * side, min(peaks[0][1], 20), min(peaks[0][2], 13))]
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
        for x in range(1, W - 1):                               # no one-pixel spikes or pits
            if h[x - 1] == h[x + 1] and abs(h[x] - h[x - 1]) == 1:
                h[x] = h[x - 1]
        land = [x for x in range(W) if h[x] > 0]
        x0, x1 = land[0], land[-1] + 1
        for i in range(8):                                      # shallow beaches at both ends
            cap = 1 + i * 2 // 3
            h[x0 + i], h[x1 - 1 - i] = min(h[x0 + i], cap), min(h[x1 - 1 - i], cap)
        self.crater = None
        if self.biome_key == "volcanic":
            px = round(peaks[0][0])
            for dx in range(-4, 5):
                h[px + dx] -= max(0, 5 - abs(dx)) + (1 if abs(dx) < 3 else 0)
            self.crater = px
        self.h, self.x0, self.x1 = h, x0, x1

        # level a building site
        self.site = None
        kind = self.pick(dict(lighthouse=3, hut=3, windmill=2, camp=2, ruin=2, none=2), rng)
        if self.biome_key == "volcanic" and kind in ("windmill", "hut"):
            kind = "ruin"
        if self.biome_key == "desert" and kind == "windmill":
            kind = "camp"
        kind = self.plan.get("site", kind)
        sw = dict(lighthouse=8, hut=13, windmill=10, camp=14, ruin=14, none=0)[kind]
        if sw:
            best = None
            for x in range(x0 + 10, x1 - 10 - sw):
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

        self.stage = None                                       # level ground for the props of a special day
        width = self.plan.get("stage", 0)
        spots = []
        for x in range(x0 + 7, x1 - 7 - width) if width else ():
            span = h[x:x + width]
            if self.site and self.site[1] - width - 2 < x < self.site[1] + self.site[2] + 2:
                continue
            spots.append((max(span) - min(span) + min(span) * .8 + (20 if min(span) < 3 else 0), x))
        if spots:
            x = min(spots)[1]
            level = max(3, sorted(h[x:x + width])[width // 2])
            h[x:x + width] = [level] * width
            for side, i in ((-1, x - 1), (1, x + width)):       # soften the cut into the slope
                step = 1
                while 0 < i < W - 1 and h[i] and abs(h[i] - level) > step * 2:
                    h[i] = level + step * 2 * (1 if h[i] > level else -1)
                    i, step = i + side, step + 1
            self.stage = (x, width, level)

        # summits the rock shading hangs its ridges on
        if self.crater:
            c = self.crater
            self.peaks = [max(range(c - 7, c - 2), key=lambda i: h[i]), max(range(c + 3, c + 8), key=lambda i: h[i])]
        else:
            self.peaks = []
            for px, _, _ in peaks:
                p = max(range(max(0, round(px) - 6), min(W, round(px) + 7)), key=lambda i: h[i])
                if h[p] >= 8 and all(abs(p - q) > 8 for q in self.peaks):
                    self.peaks.append(p)
            if not self.peaks:
                self.peaks = [max(range(W), key=lambda i: h[i])]

    def sea(self):
        rng, h = self.sub("sea"), self.h
        cols = ["#3a82d4", "#2f74c8", "#2565b5", "#1b4f9c", "#17438a"]
        if self.time == "night":
            cols = ["#2c4c86", "#203f78", "#183265", "#112552", "#0c1b40"]
            if self.overcast:
                cols = [mix(c, "#1a2030", .4) for c in cols]
        else:
            cols = [self.t(c) for c in cols]
        edges = [0, 1, 3, 6, 10, 15, 21, 27, 99]
        water = []
        for k in range(8):                                      # the sky mirrors strongest near the horizon
            p = k * 4 / 7
            deep = mix(cols[int(p)], cols[min(4, int(p) + 1)], p % 1)
            water.append(mix(deep, self.sky_at(SEA - 1 - edges[k] * 2.4), .62 * math.exp(-edges[k] / 11) + .06))
        self.water = []
        low_sun = self.light_color if self.time in ("dawn", "dusk") else None
        for y in range(SEA, SCENE_H):
            d = y - SEA
            k = sum(d >= e for e in edges) - 1
            t = max(0, 1 - (edges[k + 1] - d) / 3) * .8 if k < 7 else 0
            self.water.append(water[k])
            for x in range(W):
                c = water[k + 1] if t and dith(x, y, t) else water[k]
                if low_sun:
                    warm = max(0, 1 - abs(x - self.light_x) / (46 + d)) * max(0, 1 - d / 20)
                    if warm > 0 and dith(x, y, warm):
                        c = mix(water[k], self.bands[4], .4)
                self.px(x, y, c, glow=True)
        self.rect(0, SEA, W, 1, mix(self.bands[4], cols[0], .4), glow=True)

        for _ in range(85):                                     # wave glints rolling with the wind
            y = rng.randrange(SEA + 2, SCENE_H - 1)
            d = y - SEA
            length = 2 + d // 9 + rng.randrange(2)
            x, k = rng.randrange(-2, W), rng.randrange(4)
            tone = mix(self.sky_at(SEA - 1 - d), "#cfe4ff", .35)
            if self.aurora and rng.random() < .4:
                tone = "#4fd8a8"
            c = mix(self.water[d], tone, rng.choice((.22, .36, .5)))
            self.rect(x + length // 3, y, max(1, length // 2), 1, c, f"glint{k}", True)
            self.rect(x, y, length, 1, c, f"glint{(k + 1) % 4}", True)
            self.rect(x + 1, y, length, 1, c, f"glint{(k + 2) % 4}", True)

        if self.light_x is not None and self.light_color:       # glitter path below sun or moon
            for y in range(SEA + 1, SCENE_H - 1):
                d = y - SEA
                spread = 1.6 + d * .22
                for f in range(4):
                    for _ in range(2 + d // 7):
                        off = rng.gauss(0, spread * .6)
                        if rng.random() < .28 + d / 90:
                            continue
                        w = 1 + rng.randrange(1 + min(5, 1 + d // 5))
                        dim = min(.8, .08 + abs(off) / spread * .4 + d / 80)
                        c = mix(self.light_color, self.water[d], round(dim * 5) / 5)
                        self.rect(round(self.light_x + off - w / 2), y, w, 1, c, f"glint{f}", True)

        foam = "#dff0ff"
        for side, edge in ((-1, self.x0), (1, self.x1 - 1)):    # surf running up both beaches
            for f, cells in enumerate((((1, 0),), ((1, 0), (2, 0), (3, 1)),
                                       ((1, 0), (2, 1), (3, 1), (4, 1)), ((4, 2), (5, 2)))):
                for dx, dy in cells:
                    self.px(edge + side * dx, SEA + dy, foam, f"foam{f}")
        for x in range(self.x0 + 3, self.x1 - 6):               # ripples leaving the shore
            if rng.random() < .11:
                length, k = rng.randrange(2, 5), rng.randrange(4)
                self.rect(x, SEA + 1, length, 1, foam, f"foam{k}")
                self.rect(x + 1, SEA + 2, max(1, length - 1), 1, mix(foam, "#2f74c8", .35), f"foam{(k + 1) % 4}")
                self.rect(x + 1, SEA + 3, max(1, length - 2), 1, mix(foam, "#2f74c8", .6), f"foam{(k + 2) % 4}")

    def reflection(self):
        """The finished island mirrored in the water: squashed, rippled and dissolving with depth."""
        seen = {}
        for name in ("land", "mill0", "sway1", "sway2", "sway3"):
            seen.update(self.layers.get(name, {}))
        memo = {}
        for d in range(1, SCENE_H - SEA):
            fade = .4 + .5 * d / 30
            for f in range(FRAMES["refl"][0]):
                shift = round(math.sin(d * 1.7 + f * math.pi) * (.6 + d / 16))
                for x in range(W):
                    c = seen.get((x + shift, SEA - 1 - int(d * 1.6)))
                    if not c or noise((x + 3 * f) // 5, d, 41) < d / 34:        # wave crests break it up
                        continue
                    key = c, d
                    if key not in memo:                         # few tones: calmer, and a smaller file
                        flat = "#" + "".join(f"{min(255, (int(c[i:i + 2], 16) + 24) // 48 * 48):02x}" for i in (1, 3, 5))
                        memo[key] = mix(mix(flat, "#0a1a3a", .22), self.water[d], round(fade * 8) / 8)
                    self.px(x, SEA + d, memo[key], f"refl{f}", True)
        for x in range(W):
            if self.h[x] > 0:
                self.px(x, SEA, mix(self.water[0], "#081430", .6), "base", True)

    def terrain_draw(self):
        rng, b, h, key, light = self.sub("land"), self.biome, self.h, self.biome_key, self.ldir
        snowline = {"pine": 25, "snow": 9}.get(key, 99)
        rockline = {"pine": 18, "meadow": 15, "autumn": 16, "tropical": 14, "snow": 13, "volcanic": 0}.get(key, 99)
        sandy = key in ("meadow", "tropical", "autumn", "pine")
        mossy = key in ("meadow", "tropical", "autumn", "pine")
        rock, soil = b["rock"], b["soil"]
        rocks = [mix(rock, "#0c0c24", .5), mix(rock, "#0c0c24", .25), rock,
                 mix(rock, "#ffffff", .2), mix(rock, "#ffffff", .42)]
        soils = [mix(soil, "#000000", .32), mix(soil, "#000000", .15), soil, mix(soil, "#ffffff", .12)]
        snows = ["#8fa3cc", "#b9c8e3", "#e8f0fb", "#ffffff"]
        bloom = {"meadow": .09, "tropical": .07, "pine": .02}.get(key, 0) * (1.6 if self.season == "spring" else 1)

        ridges = {}
        for p in self.peaks:                                    # ridge wandering down from each summit
            line, rx = {}, p
            for e in range(h[p], -1, -1):
                line[e] = rx
                roll = rng.random()
                rx += -light if roll < .36 else light if roll < .46 else 0
            ridges[p] = line

        self.rocky = set()
        for x in range(W):
            if h[x] <= 0:
                continue
            top = SEA - h[x]
            toward = h[x + light] if 0 <= x + light < W else 0  # neighbour on the lit side
            away = h[x - light] if 0 <= x - light < W else 0
            rocky = h[x] >= rockline + round(noise(x // 3, 0, 7) * 2 - 1)
            sand = sandy and h[x] <= 2 and not rocky
            cover = 2 + int(noise(x // 2, 1, 3) * 2.4) + (2 if key == "snow" else 0)
            soil_depth = cover + 3 + int(noise(x // 3, 2, 4) * 4)
            peak = min(self.peaks, key=lambda p: abs(x - p))
            if rocky:
                self.rocky.add(x)
            for y in range(top, SEA):
                d, e = y - top, SEA - y
                blk = noise((x + (y // 2 % 2) * 2) // 4, y // 2, 11)       # staggered 4x2 stone blocks
                ridge = ridges[peak].get(e, peak)
                lit = (x - ridge) * light > 0
                fan = vnoise((x - ridge) / (max(0, h[peak] - e) + 7) * 10 + .5 * noise(y // 2, peak, 15), peak)
                if rocky:
                    if e >= snowline + int(noise(x // 2, 3, 5) * 3) + (0 if lit else 2):
                        lvl = (3 if d == 0 or fan < .55 else 2) if lit else (2 if d == 0 or fan > .72 else 1 if fan > .3 else 0)
                        c = snows[lvl]
                    elif mossy and d < 2 and e < rockline + 3 and noise(x // 2, 0, 9) < .55:
                        c = b["hi"] if d == 0 else b["surf"]
                    else:
                        lvl = 3 if lit else 1
                        lvl += -1 if fan > .6 else 1 if fan < .22 else 0        # spurs fanning out below the summit
                        lvl += -1 if blk < .1 else 0
                        if d == 0:
                            lvl = 4 if lit else 2
                        elif (x * light + 2 * y) % 11 == 0 and noise(x // 6, y // 6, 13) < .6:
                            lvl -= 1                                        # cracks running with the slope
                        if e <= 2:
                            lvl -= 1
                        c = rocks[max(0, min(4, lvl))]
                elif sand:
                    c = "#f3dd9d" if d == 0 else "#e2c27a" if blk > .25 else "#c7a25c"
                elif d == 0:
                    c = b["hi"] if h[x] >= toward else b["surf"]
                elif d < cover:
                    c = b["lo"] if h[x] < toward - 1 or (d == cover - 1 and noise(x, y, 2) < .5) else b["surf"]
                    if key == "desert" and (x + y * 3) % 9 < 2:
                        c = b["lo"]                                         # wind ripples in the dunes
                elif d == cover:
                    c = soils[0]
                elif d < soil_depth:
                    c = soils[1 if blk < .25 else 3 if blk > .88 else 2]
                    if noise(x, y, 5) < .03:
                        c = rocks[3]
                else:
                    c = rocks[3 if noise(x, y, 6) < .05 else 2 if blk > .3 else 1]
                if d > 0 and not rocky:
                    if e > toward:
                        c = mix(c, "#ffffff", .14)
                    elif e > away:
                        c = mix(c, "#000000", .2)
                if e == 1:
                    c = mix(c, "#0b2a5a", .35)                              # wet at the waterline
                self.px(x, y, c)

            if rocky or sand or key in ("snow", "volcanic") or x in (self.x0, self.x1 - 1):
                continue
            roll = noise(x, 0, 21)                              # what grows on the turf
            if key == "desert":
                if roll < .05:
                    self.px(x, top, "#a8703f")
            elif roll < .26:
                self.px(x, top - 1, b["hi"] if roll < .13 else b["surf"])
            elif roll < .26 + bloom:
                self.px(x, top - 1, ["#ffffff", "#ffe45c", "#ff8fb0", "#f05a5a"][int(noise(x, 1, 22) * 4)])
            elif key == "autumn" and roll > .88:
                self.px(x, top, ["#e0762a", "#c9402e", "#e0b02a"][int(noise(x, 1, 22) * 3)])

        if self.crater:
            self.volcano(rng, rocks)

    def volcano(self, rng, rocks):
        h, cx = self.h, self.crater
        floor = SEA - h[cx]
        self.rect(cx - 2, floor - 1, 5, 2, "#ff7a1a", glow=True)
        self.rect(cx - 1, floor - 1, 3, 1, "#ffc83d", glow=True)
        for f in range(3):
            self.px(cx - 2 + (f * 2) % 5, floor - 1, "#fff3b0", f"lava{f}", True)
            self.px(cx - 1 + (f * 2 + 1) % 4, floor, "#ffc83d", f"lava{f}", True)
        for dx in (-4, -3, 3, 4):                               # rim lit from below
            self.px(cx + dx, SEA - h[cx + dx], mix(rocks[2], "#ff7a1a", .45), glow=True)
        for k in range(3):                                      # lava running down the flanks
            side = rng.choice((-1, 1))
            x = cx + side * (4 + k)
            for i in range(rng.randrange(5, 14)):
                xx = x + side * (i * 2 // 3)
                if 0 <= xx < W and h[xx] > 2:
                    self.px(xx, SEA - h[xx], "#ff7a1a", glow=True)
                    self.px(xx, SEA - h[xx] + 1, "#c9401a", glow=True)
                    self.px(xx, SEA - h[xx], "#ffc83d", f"lava{i % 3}", True)
        self.smoke(cx, floor - 3, puffs=5, r0=1.6, grow=.24, rise=2.1, drift=.55, col="#6b6878")
        if rng.random() < .35:
            self.rare.append("eruption")
            for i in range(18):
                xx, yy = cx + rng.randrange(-9, 10), floor - rng.randrange(3, 22)
                self.px(xx, yy, rng.choice(["#ffc83d", "#ff7a1a", "#fff3b0"]), f"fire{i % 3}", True)

    def smoke(self, x, y, puffs, r0, grow, rise, drift, col):
        """Puffs climbing one step per frame; the last frame of a puff is the first of the next."""
        n = FRAMES["smoke"][0]
        for j in range(puffs):
            for f in range(n):
                s = j * n + f
                fade = s / (puffs * n)
                cx = x + round(drift * s + 1.2 * math.sin(s * .9))
                cy = y - round(rise * s)
                c = mix(self.t(col), self.sky_at(cy), fade * .7)
                self.blob(cx, cy, r0 + grow * s, c, mix(c, "#000000", .16), f"smoke{f}", 1 - fade * .85)

    # ------------------------------------------------------------ plants
    def leafy(self, kind, x, y, rng, sway):
        light = self.ldir
        pal = LEAVES[kind]
        leaf, hi, lo, dk = rng.choice(pal) if isinstance(pal, list) else pal
        r, th = rng.randrange(4, 7), rng.randrange(3, 6)
        dark_col = x + (1 if light < 0 else 0)
        self.rect(x, y - th - 1, 2, th + 1, "#6b4426")
        self.rect(dark_col, y - th - 1, 1, th + 1, "#4d2f18")
        self.px(x - 1, y - 1, "#6b4426" if light < 0 else "#4d2f18")
        self.px(x + 2, y - 1, "#4d2f18" if light < 0 else "#6b4426")
        cy = y - th - r + 1
        lobes = [(0, 0, r), (-r * .55, r * .3, r * .62), (r * .55, r * .3, r * .62), (light * r * .3, -r * .45, r * .6)]
        cells = set()
        for ox, oy, rr in lobes:
            for dy in range(-r - 2, r + 3):
                for dx in range(-r - 4, r + 6):
                    if (dx - .5 - ox) ** 2 + ((dy - oy) * 1.2) ** 2 <= rr * rr + .5:
                        cells.add((dx, dy))
        for dx, dy in cells:
            xx, yy = x + dx, cy + dy
            lum = ((dx - .5) * light - dy * 1.3) / r
            if (dx, dy + 1) not in cells and lum < .2:
                c = dk
            elif lum > 1:
                c = hi
            elif lum > .45:
                c = hi if dith(xx, yy, .5) else leaf
            elif lum > -.55:
                c = lo if noise(xx // 2, yy // 2, 31) < .16 else leaf
            elif lum > -1:
                c = lo if dith(xx, yy, .5) else leaf
            else:
                c = lo
            self.px(xx, yy, c, sway if dy <= 0 else "land")
        if kind != "oak" and rng.random() < .65:                # a leaf or petal coming down
            k, lx, bottom = rng.randrange(4), x + rng.randrange(-r, r + 1), cy + r - 1
            for f in range(4):
                self.px(lx + (0, 1, 1, 2)[f], round(bottom + (y - 1 - bottom) * f / 3), hi, f"leaf{(f + k) % 4}")

    def conifer(self, x, y, rng, snowy, sway):
        light = self.ldir
        hgt = rng.randrange(9, 16)
        self.rect(x, y - 2, 1, 2, "#4d2f18")
        for i in range(hgt):
            half = i % 3 + i // 3
            yy = y - 2 - hgt + i
            for dx in range(-half, half + 1):
                lit, edge = dx * light > 0, abs(dx) == half and half > 0
                c = "#2f8a58" if lit else "#277a4e" if dx == 0 else "#1f6b45"
                if i % 3 == 0 and i and not edge:
                    c = "#185638"                               # shade under the tier above
                if lit and edge:
                    c = "#4fae74"
                if snowy:                                       # snow lies on the boughs facing the light
                    side = dx * light
                    if i < 2 or (side >= half - 1 - i % 3 // 2 and side > 0) or (i % 3 == 0 and side > 0):
                        c = "#f4f8ff"
                    elif i % 3 == 2 and side == -half:
                        c = "#9fb4d6"
                self.px(x + dx, yy, c, sway if i < hgt * .55 else "land")

    def palm(self, x, y, rng, sway):
        light = self.ldir
        th, lean = rng.randrange(8, 13), rng.choice((-1, 1))
        tx = x
        for i in range(th):
            tx = x + lean * (i * i // (th * 2))
            self.px(tx, y - 1 - i, "#9a7040" if i % 2 else "#6b4a28")
        ty = y - th
        upper = [(1, -1), (2, -2), (3, -2), (4, -2), (5, -1), (6, 0), (7, 1)]
        lower = [(1, 0), (2, 0), (3, 1), (4, 2), (5, 3), (5, 4)]
        for sx in (-1, 1):
            bright, dim = ("#5fd07a", "#2e9a52") if sx * light > 0 else ("#3fae5e", "#1f7a40")
            for dx, dy in lower:
                self.px(tx + sx * dx, ty + dy, dim, sway)
            for dx, dy in upper:
                self.px(tx + sx * dx, ty + dy, bright, sway)
                if dx >= 3 and dx % 2:
                    self.px(tx + sx * dx, ty + dy + 1, dim, sway)
        self.px(tx, ty - 1, "#5fd07a", sway)
        self.px(tx - light, ty - 2, "#5fd07a", sway)
        self.px(tx, ty, "#2e9a52", sway)
        self.px(tx - 1, ty + 1, "#5c3a20")
        self.px(tx + 1, ty + 1, "#3f2614")

    def tree(self, kind, x, y, rng):
        sway = f"sway{rng.randrange(1, 4)}"
        if kind in LEAVES:
            self.leafy(kind, x, y, rng, sway)
        elif kind in ("pine", "snowpine"):
            self.conifer(x, y, rng, kind == "snowpine", sway)
        elif kind == "palm":
            self.palm(x, y, rng, sway)
        elif kind == "cactus":
            hgt = rng.randrange(5, 9)
            lit = 0 if self.ldir < 0 else 1
            self.rect(x, y - hgt, 2, hgt, "#3f9a52")
            self.rect(x + lit, y - hgt, 1, hgt, "#5fc06e")
            for dx, dy in ((-2, -3), (-2, -4), (-1, -3)):
                self.px(x + dx, y + dy, "#3f9a52")
            if hgt > 5:
                for dx, dy in ((3, -4), (3, -5), (3, -6), (2, -4)):
                    self.px(x + dx, y + dy, "#2f7d42")
            if rng.random() < .5:
                self.px(x + lit, y - hgt - 1, "#ff8fb0")
        elif kind == "dead":
            hgt = rng.randrange(5, 9)
            self.rect(x, y - hgt, 1, hgt, "#1f1b24")
            for dx, dy in ((-1, -hgt + 1), (-2, -hgt), (-3, -hgt - 1), (1, -hgt + 2), (2, -hgt + 1), (2, -hgt),
                           (1, -hgt - 1), (-1, -hgt + 4), (-2, -hgt + 3)):
                self.px(x + dx, y + dy, "#1f1b24")

    def flora(self):
        rng, h, key = self.sub("flora"), self.h, self.biome_key
        site = self.site
        kinds = self.biome["trees"]
        if key == "meadow" and self.season == "spring":
            kinds = ("oak", "oak", "cherry")
        spots, last = [], -99
        for x in range(self.x0 + 6, self.x1 - 6):
            if h[x] < 3 or x - last < 4:
                continue
            if site and site[1] - 4 <= x <= site[1] + site[2] + 3:
                continue
            if self.stage and self.stage[0] - 3 <= x <= self.stage[0] + self.stage[1] + 2:
                continue
            if self.crater and abs(x - self.crater) < 9:
                continue
            if x in self.rocky and any(abs(x - p) < 6 and h[p] > 14 for p in self.peaks):
                continue                                        # bare summits
            steep = abs(h[x] - h[x + 1]) > 2
            chance = self.biome["density"] * .45 * (.35 if x in self.rocky and key != "volcanic" else 1)
            if not steep and rng.random() < chance:
                spots.append(x)
                last = x + rng.randrange(0, 4)
        for x in sorted(spots, key=lambda x: -h[x]):            # lower trees stand in front
            self.tree(rng.choice(kinds), x, SEA - h[x], rng)

        clear = lambda x, w: not any(z and z[0] - w <= x <= z[0] + z[1]
                                     for z in (site and site[1:3], self.stage))
        if key in ("meadow", "tropical", "autumn", "pine"):     # bushes
            leaf, hi, lo, _ = LEAVES["maple"][0] if key == "autumn" else LEAVES["oak"]
            for _ in range(rng.randrange(2, 7)):
                x, w = rng.randrange(self.x0 + 6, self.x1 - 9), rng.choice((3, 4, 5))
                if h[x] < 3 or x in self.rocky or not clear(x, w) or max(h[x:x + w]) - min(h[x:x + w]) > 1:
                    continue
                y = SEA - max(h[x:x + w])
                self.rect(x, y - 1, w, 1, leaf)
                self.rect(x + 1, y - 2, w - 2, 1, hi)
                self.px(x if self.ldir > 0 else x + w - 1, y - 1, lo)
                if rng.random() < .4:
                    self.px(x + 1 + rng.randrange(w - 2), y - 1, "#e8455a")
        tones = ("#aab1c4", "#8d94a8", "#5f667c")
        if key == "volcanic":
            tones = ("#6b6478", "#4a4352", "#2a2630")
        for _ in range(rng.randrange(2, 6)):                    # boulders
            x = rng.randrange(self.x0 + 4, self.x1 - 8)
            if h[x] < 2 or not clear(x, 4):
                continue
            y = SEA - min(h[x:x + 4])
            self.rect(x, y - 1, 4, 1, tones[1])
            self.rect(x + 1, y - 2, 2, 1, tones[1])
            self.px(x + 1 if self.ldir < 0 else x + 2, y - 2, tones[0])
            self.px(x if self.ldir < 0 else x + 3, y - 1, tones[0])
            self.px(x + 3 if self.ldir < 0 else x, y - 1, tones[2])

    # ------------------------------------------------------------ buildings
    def structure(self):
        self.building = None
        if not self.site:
            return
        rng, light, dark = self.sub("site"), self.ldir, self.dark
        kind, x, sw, level = self.site
        y = SEA - level                     # ground row; things stand on y-1
        self.building = kind
        window = "#ffd27a" if dark else "#5a6a8a"
        if kind == "lighthouse":
            self.rect(x, y - 2, 8, 2, "#6d7590")
            self.rect(x, y - 2, 8, 1, "#8a93ad")
            for i in range(16):
                inset = 1 if i < 9 else 2
                c = "#d9534f" if (i // 4) % 2 else "#eef2fb"
                self.rect(x + inset, y - 3 - i, 8 - 2 * inset, 1, c)
                self.px(x + (7 - inset if light < 0 else inset), y - 3 - i, mix(c, "#000000", .28))
                self.px(x + (inset if light < 0 else 7 - inset), y - 3 - i, mix(c, "#ffffff", .25))
            self.rect(x, y - 20, 8, 1, "#3a4163")
            self.px(x, y - 21, "#3a4163")
            self.px(x + 7, y - 21, "#3a4163")
            self.rect(x + 2, y - 23, 4, 3, "#2a2f45")
            self.rect(x + 3, y - 22, 2, 2, "#ffe45c", glow=True)
            self.rect(x + 1, y - 24, 6, 1, "#3a4163")
            self.rect(x + 2, y - 25, 4, 1, "#d9534f")
            self.rect(x + 3, y - 27, 2, 2, "#d9534f")
            self.rect(x + 3, y - 6, 2, 4, "#5a3a22")
            self.px(x + 3, y - 11, window, glow=dark)
            self.px(x + 4, y - 16, window, glow=dark)
            if dark:
                lx, ly = x + 4, y - 22

                def beam(f, side, length, spread):
                    for i in range(2, length):
                        half = int(i * spread)
                        xx = lx + side * (i + 1) - (side < 0)
                        for dy in range(-half, half + 1):
                            if dith(xx, ly + dy, .6 * (1 - i / length) + .2):
                                self.px(xx, ly + dy, "#fff3b0", f"lamp{f}", True)

                beam(0, 1, 34, .1)
                beam(1, 1, 16, .3)
                for dy in range(-5, 6):
                    for dx in range(-6, 6):
                        d = math.hypot(dx + .5, dy)
                        if d <= 5.5 and dith(lx + dx, ly + dy, 1 - d / 6):
                            self.px(lx + dx, ly + dy, "#fff3b0", "lamp2", True)
                beam(3, -1, 16, .3)
                beam(4, -1, 34, .1)
                for f in range(5):
                    self.rect(x + 2, y - 23, 4, 3, "#ffffff", f"lamp{f}", True)
        elif kind == "hut":
            snowed = self.biome_key == "snow" or self.weather == "snow"
            wall = "#a8744a" if self.biome_key != "snow" else "#8a5a3a"
            self.rect(x + 2, y - 7, 10, 7, wall)
            for i in range(1, 7, 2):
                self.rect(x + 2, y - i, 10, 1, mix(wall, "#000000", .1))
            self.rect(x + (11 if light < 0 else 2), y - 7, 1, 7, mix(wall, "#000000", .3))
            self.rect(x + 9, y - 14, 2, 5, "#6d7590")
            self.px(x + (10 if light < 0 else 9), y - 14, "#4f566e")
            roof = "#eef2fb" if snowed else "#8f3a34"
            for i in range(5):
                self.rect(x + 1 + i, y - 8 - i, 12 - 2 * i, 1, roof if i % 2 == 0 else mix(roof, "#000000", .18))
                self.px(x + (1 + i if light < 0 else 12 - i), y - 8 - i, mix(roof, "#ffffff", .3))
            self.rect(x + 1, y - 7, 12, 1, mix(wall, "#000000", .35))
            self.rect(x + 4, y - 5, 2, 5, "#5a3a22")
            self.px(x + 5, y - 3, "#d8b060")
            self.rect(x + 8, y - 5, 2, 2, window, glow=dark)
            if dark:
                self.rect(x + 7, y, 4, 1, mix(self.t(self.biome["hi"]), "#ffd27a", .45), glow=True)
            if self.event == "valentine":                       # the chimney puffs hearts
                for f in range(4):
                    for j in range(4):
                        q = j * 4 + f
                        hx, hy = x + 10 + round(q * .5 + math.sin(q * .9)), y - 17 - round(q * 1.6)
                        c = mix("#ff6f9c", self.sky_at(hy), q / 26)
                        for dx, dy in ((-1, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (0, 1)) if q > 2 else ((0, 0),):
                            self.px(hx + dx, hy + dy, c, f"smoke{f}", True)
                return
            self.smoke(x + 10, y - 16, puffs=4, r0=.8, grow=.11, rise=1, drift=.4, col="#c9cedd")
        elif kind == "windmill":
            body, shade, lite = "#d8cdb4", "#a89a7c", "#efe6d0"
            for i in range(13):
                inset = 1 + (i > 3) + (i > 9)
                xa, wd = x + inset, 10 - 2 * inset
                self.rect(xa, y - 1 - i, wd, 1, body)
                self.px(xa if light < 0 else xa + wd - 1, y - 1 - i, lite)
                self.px(xa + wd - 1 if light < 0 else xa, y - 1 - i, shade)
            self.rect(x + 3, y - 14, 4, 1, "#8f3a34")
            self.rect(x + 4, y - 15, 2, 1, "#b04a40")
            self.rect(x + 4, y - 4, 2, 4, "#5a3a22")
            self.px(x + 5, y - 8, window, glow=dark)
            hx, hy = x + 5, y - 12
            for f in range(4):                                  # a quarter turn in four frames
                for k in range(4):
                    a = f * math.pi / 8 + k * math.pi / 2
                    ca, sa = math.cos(a), math.sin(a)
                    for t in range(3, 9):
                        self.px(round(hx + ca * t - sa * 2.1), round(hy + sa * t + ca * 2.1), "#d8cdb4", f"mill{f}")
                        self.px(round(hx + ca * t - sa * 1.1), round(hy + sa * t + ca * 1.1), "#f4ecd8", f"mill{f}")
                    for t in range(1, 9):
                        self.px(round(hx + ca * t), round(hy + sa * t), "#6b4a2f", f"mill{f}")
                self.px(hx, hy, "#3f2614", f"mill{f}")
        elif kind == "camp":
            cloth = rng.choice(["#d9534f", "#e0b02a", "#4f8fd9", "#eef2fb"])
            for i in range(6):
                self.rect(x + 1 + i, y - 1 - i, 11 - 2 * i, 1, cloth if i % 2 == 0 else mix(cloth, "#000000", .15))
                self.px(x + (1 + i if light < 0 else 11 - i), y - 1 - i, mix(cloth, "#ffffff", .3))
            self.rect(x + 5, y - 4, 2, 4, "#2a2f45")
            self.px(x + 6, y - 7, "#5a3a22")
            fx = x + 12
            self.rect(fx - 1, y - 1, 4, 1, "#5a3a22")
            self.rect(fx, y - 2, 2, 1, "#ffc83d", glow=True)
            flames = (((0, -3), (1, -3), (0, -4)), ((0, -3), (1, -3), (1, -4), (1, -5)), ((0, -3), (1, -3), (0, -4), (0, -5)))
            for f, cells in enumerate(flames):
                for dx, dy in cells:
                    self.px(fx + dx, y + dy, "#ff7a1a" if dy < -3 else "#ffa02a", f"fire{f}", True)
                self.px(fx + (f * 2) % 3 - 1, y - 6 - f, "#ffc83d", f"fire{f}", True)
            if dark:
                self.rect(fx - 3, y, 8, 1, mix(self.t(self.biome["hi"]), "#ff9a3a", .45), glow=True)
            self.smoke(fx + 1, y - 8, puffs=3, r0=.5, grow=.09, rise=1, drift=.4, col="#9a9fb0")
        elif kind == "ruin":
            stone, shade, lite = "#b9c0d2", "#7f879e", "#d8deea"
            self.rect(x, y - 1, 14, 1, shade)
            for cx, hgt in ((1, rng.randrange(6, 11)), (5, rng.randrange(3, 7)), (9, rng.randrange(7, 12)),
                            (12, rng.randrange(2, 5))):
                self.rect(x + cx, y - 1 - hgt, 2, hgt, stone)
                self.rect(x + cx + (1 if light < 0 else 0), y - 1 - hgt, 1, hgt, shade)
                for k in range(2, hgt, 3):
                    self.px(x + cx + (0 if light < 0 else 1), y - 1 - k, lite)
                if hgt > 6:
                    self.rect(x + cx - 1, y - 2 - hgt, 4, 1, stone)
                    self.px(x + cx + (2 if light < 0 else -1), y - 2 - hgt, shade)
            for cx, hgt in ((7, 2), (3, 3), (10, 4)):
                for k in range(hgt):
                    self.px(x + cx, y - 2 - k, "#3a8a48" if k % 2 else "#4fae5a")

    # ------------------------------------------------------------ special days
    def celebrate(self):
        if self.event in ("eve", "christmas"):
            self.christmas()
        elif self.event in ("silvester", "newyear"):
            self.fireworks()
        elif self.event == "valentine":
            self.heart_balloon()
        elif self.event == "easter":
            self.easter_eggs()
        elif self.event == "halloween":
            self.halloween()
        elif self.event == "pirate" and self.stage:
            x, _, level = self.stage
            self.sprite(x + 2, SEA - level, "chest")
            for f, spots in enumerate((((3, -6), (8, -7)), ((6, -7), (10, -5)), ((4, -8), (7, -5)))):
                for dx, dy in spots:
                    self.px(x + dx, SEA - level + dy, "#fffbe0", f"xmas{f}", True)

    def christmas(self):
        light = self.ldir
        if self.stage:
            x, w, level = self.stage
            y, cx = SEA - level, x + 11
            self.rect(cx - 1, y - 3, 3, 3, "#5c3a22")
            lamps = 0
            for i in range(25):                                 # four tiers of boughs
                tier, k = divmod(i, 6) if i < 24 else (3, 6)
                half = round(tier * 1.5 + k * .95)
                yy = y - 27 + i
                for dx in range(-half, half + 1):
                    side = dx * light
                    c = "#2f8a58" if side > 0 else "#1f6b45"
                    if side > half * .5 and half > 2:
                        c = "#48a86c"
                    if k == 0 and i:
                        c = "#134a30"
                    if k >= 5 and abs(dx) >= half - 1 or side == half and k == 4:
                        c = "#f4f8ff" if side > 0 else "#b9c8e3"
                    self.px(cx + dx, yy, c, "land", c not in ("#f4f8ff", "#b9c8e3"))
                    if abs(dx) < half and k and (dx * 2 + i * 3) % 13 == 0:      # chain of lights
                        lamp = ("#ff5a5a", "#ffd24a", "#5ac8ff", "#ff8ad0")[lamps % 4]
                        self.px(cx + dx, yy, mix(lamp, "#1f6b45", .45), "land", True)
                        for f in range(3):
                            if f != lamps % 3:
                                self.px(cx + dx, yy, lamp, f"xmas{f}", True)
                        lamps += 1
            top = y - 29
            for dx, dy in ((0, -2), (0, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (1, 1), (0, 1)):
                self.px(cx + dx, top + dy, "#ffe27a", "land", True)
            self.px(cx, top, "#ffffff", "land", True)
            for dx, dy in ((-4, 0), (4, 0), (0, -4), (-3, -2), (3, -2)):
                self.px(cx + dx, top + dy, "#ffe27a", "xmas1", True)
            self.sprite(x + 1, y, "gift")
            self.sprite(x + 17, y, "present")
            if self.event == "christmas":
                self.sprite(x + 5, y, "gift", r="g", R="G", y="r")
                self.sprite(x + 25, y, "snowman")
        if self.event == "eve":
            sx, sy = self.light_x - 26, self.light_y + 6
            self.sprite(sx, sy, "santa", "santa", True)
            for i in range(3):
                dx, dy = sx + 17 + i * 11, sy - 2 - i
                for f in range(2):
                    self.sprite(dx, dy, f"deer{(f + i) % 2}", f"gait{f}", True)
                self.rect(dx - 4, dy - 4, 5, 1, "#c98a2a", "santa", True)
            for f in range(2):
                self.px(sx + 48, sy - 10, "#ff3a3a", f"gait{f}", True)      # Rudolph
                for i in range(9):                              # glitter left behind
                    self.px(sx - 2 - i * 2 - f, sy - 2 + (i * 5 + f * 3) % 7 - 2,
                            ("#fff3b0", "#ffd24a", "#c98a2a")[i // 3], f"gait{f}", True)
            self.travel("sleigh", sx + 24, 1, 48, 50)

    def fireworks(self):
        rng, n = self.sub("fireworks"), FRAMES["fw"][0]
        colours = ["#ff5a6a", "#ffd24a", "#5ad0ff", "#8aff9a", "#ff8af0", "#ffffff", "#ffa04a", "#a08aff"]
        rng.shuffle(colours)
        year = self.event == "newyear"
        slots = [24, 58, 168, 196, 40, 182, 72, 152] if year else [28, 112, 190, 66, 150, 40, 176, 92]
        if year:                                                # the new year, written in sparks
            s, x0 = str(self.date.year), W // 2 - 22
            for i, ch in enumerate(s):
                for k in range(15):
                    if FONT[ch][k] == "1":
                        for q in range(9):
                            x, y = x0 + (i * 4 + k % 3) * 3 + q % 3, 11 + k // 3 * 3 + q // 3
                            self.px(x, y, ("#ffc83d", "#ffe27a", "#f0a030")[int(noise(x, y, 51) * 3)], glow=True)
                            if noise(x, y, 52) < .2:
                                self.px(x, y, "#ffffff", f"xmas{int(noise(x, y, 53) * 3)}", True)
        for b, (slot, col) in enumerate(zip(slots, colours)):
            cx, cy = slot + rng.randrange(-6, 7), rng.randrange(13, 34)
            size, rays, start = rng.uniform(13, 19), rng.choice((18, 20, 24)), b * 2
            for age in range(10):
                lay = f"fw{(start + age) % n}"
                if age < 2:                                     # rocket climbing
                    y = cy + (22, 9)[age]
                    for k in range(5):
                        self.px(cx, y + k, mix("#fff3b0", self.sky_at(y + k), k / 5), lay, True)
                    continue
                t = (age - 1) / 8
                r, fade = size * (1 - (1 - t) ** 2.4), max(0, t - .5) * 1.5
                if age == 2:
                    self.disc(cx, cy, 2, "#ffffff", lay, True)
                for ring, tone in ((1, col), (.58, mix(col, "#ffffff", .55))):
                    for i in range(rays):
                        if fade > .4 and noise(i, age, b) < (fade - .4) * 1.4:
                            continue                            # sparks going out one by one
                        a = 2 * math.pi * (i + ring) / rays
                        for k in range(6 if t < .7 else 3):     # head and tail of each spark
                            q = r * ring - k * 1.2
                            if q < 1:
                                break
                            x, y = round(cx + q * math.cos(a)), round(cy + q * math.sin(a) * .95 + 5 * t * t)
                            if y < SEA - 1:
                                self.px(x, y, mix(tone, self.sky_at(y), min(.9, fade + k * .15)), lay, True)
                for _ in range(round(22 * (1 - fade))):         # colour thrown onto the water
                    y = SEA + rng.randrange(2, 30)
                    w = rng.randrange(1, 5)
                    x = round(rng.gauss(cx, 5 + (y - SEA) * .3))
                    self.rect(x, y, w, 1, mix(col, self.water[y - SEA], .35 + fade * .5), lay, True)

    def heart_balloon(self):
        cx, cy = 62 if self.ldir > 0 else W - 62, 27
        for y in range(-13, 15):
            for x in range(-15, 16):
                u, v = x / 11.5, -y / 11.5 + .12
                if (u * u + v * v - 1) ** 3 - u * u * v ** 3 > 0:
                    continue
                lum = u * self.ldir * .7 + v * .7
                c = "#ff9ac0" if lum > .62 else "#f0557f" if lum > -.1 else "#c93a68" if lum > -.6 else "#8f2650"
                if abs(x) in (4, 9) and lum <= .62:
                    c = mix(c, "#5a1238", .22)
                self.px(cx + x, cy + y, c, "heart", True)
        hx = cx + 6 * self.ldir
        self.rect(hx - 1, cy - 8, 3, 2, "#ffe0ec", "heart", True)
        for k in range(5):
            self.px(cx - 2, cy + 13 + k, "#6b4426", "heart", True)
            self.px(cx + 2, cy + 13 + k, "#6b4426", "heart", True)
        self.rect(cx - 3, cy + 18, 7, 1, "#d8a060", "heart", True)
        self.rect(cx - 2, cy + 19, 5, 3, "#a8703f", "heart", True)
        self.rect(cx - 2, cy + 20, 5, 1, "#7a4d2a", "heart", True)
        self.travel("balloon", cx, 1, 150, 18)

    def easter_eggs(self):
        if not self.stage:
            return
        x, _, level = self.stage
        y = SEA - level
        looks = (("#ff8fb0", "#ffffff", "#ffe45c"), ("#6ac8f0", "#ffe45c", "#ffffff"), ("#b48af0", "#8affb0", "#ffffff"))
        for i, (base, band, dots) in enumerate(looks):
            cx, hgt = x + (5, 17, 29)[i], (13, 16, 12)[i]
            for j in range(hgt):
                t = (j + .5) / hgt
                half = round(hgt * .39 * math.sin(math.pi * t ** .8) ** .62)
                for dx in range(-half, half + 1):
                    c = base
                    if .36 < t < .62:
                        c = band if (j + abs(dx) // 1 % 4 // 2) % 3 else base        # zigzag
                    elif (dx + j * 2) % 5 == 0 and j % 2:
                        c = dots
                    side = dx * self.ldir / max(1, half)
                    c = mix(c, "#ffffff", .3) if side > .3 and t < .4 else mix(c, "#3a2a6a", .28) if side < -.45 or t > .9 else c
                    self.px(cx + dx, y - hgt + j, c)
        for f in range(2):
            self.sprite(x + 9 + f, y - 1 + (1 - f), f"bunny{f}", f"hop{f}")
        for i in range(0, 34, 2):                               # grass in front of the eggs
            self.rect(x + i, y - 1 - i // 2 % 2, 1, 1 + i // 2 % 2, "#4fae5a" if i % 4 else "#7fd07a")

    def halloween(self):
        if self.stage:
            x, _, level = self.stage
            y = SEA - level
            for name, dx in (("gourd", 0), ("pumpkin", 6), ("gourd", 16), ("pumpkin", 21)):
                self.sprite(x + dx, y, name, "land", True)
                for j, row in enumerate(SPRITES[name]):
                    for i, ch in enumerate(row):
                        if ch == "y":                           # candle light
                            yy = y - len(SPRITES[name]) + j
                            self.px(x + dx + i, yy, "#ffc83d", glow=True)
                            self.px(x + dx + i, yy, "#fff3b0", f"xmas{dx % 3}", True)
            self.rect(x, y, 30, 1, mix(self.t(self.biome["hi"]), "#ff9a3a", .4), glow=True)
            gx, gy = x + 13, y - 13
            self.sprite(gx, gy, "ghost", "ghost", True, W="W")
        rng = self.sub("bats")
        for i, (dx, dy) in enumerate(((0, 0), (9, -5), (-10, 3), (17, 4), (-19, -4), (27, -2), (4, 10))):
            bx, by, flip = self.light_x + dx, self.light_y + dy, rng.randrange(2)
            for f in range(2):
                up = f == flip
                wing = ((-3, -2), (-2, -1), (2, -1), (3, -2)) if up else ((-3, 1), (-2, 0), (2, 0), (3, 1))
                for ox, oy in wing + ((-1, 0), (0, 0), (1, 0), (0, 1), (-1, -1), (1, -1)):
                    self.px(bx + ox, by + oy, "#3b2c5c", f"bird{f}", True)
        self.travel("flock", self.light_x, 1, 60, 40)

    def duck(self, x, y):
        """A rubber duck the size of a ship."""
        for dy in range(-22, 3):
            for dx in range(-3, 29):
                body = ((dx - 12) / 13) ** 2 + ((dy + 4) / 7.2) ** 2 <= 1
                tail = -2 <= dx <= 4 and -12 <= dy <= -4 and dx - 2 <= (-4 - dy) * .4 and dx >= -2 + (dy + 12) * .3
                head = (dx - 18) ** 2 + (dy + 15) ** 2 <= 42
                if not (body or tail or head):
                    continue
                lum = (((dx - 18) * self.ldir - (dy + 15)) / 6.5 if head and dy < -9 else
                       ((dx - 12) / 13 * self.ldir - (dy + 4) / 7) * .9)
                c = "#fff08a" if lum > .75 else "#ffd23a" if lum > -.45 else "#e8a522" if lum > -.95 else "#c07a18"
                self.px(x + dx, y + dy, c, "boat")
        for i in range(10):                                     # wing
            self.px(x + 5 + i, y - 4 + round(2.4 * math.sin(math.pi * i / 9)), "#c98a18", "boat")
        self.rect(x + 24, y - 15, 5, 1, "#ffa04a", "boat")
        self.rect(x + 24, y - 14, 6, 1, "#f07a1a", "boat")
        self.rect(x + 24, y - 13, 4, 1, "#b8541a", "boat")
        self.rect(x + 19, y - 18, 2, 3, "#1c1a26", "boat")
        self.px(x + 20, y - 18, "#ffffff", "boat")
        self.rect(x - 6, y + 3, 32, 1, "#cfe6ff", "wake0")
        self.rect(x - 9, y + 3, 33, 1, "#9cc8f5", "wake1")

    def birds(self):
        rng = self.sub("birds")
        if self.overcast or self.time == "night" or rng.random() > .7 \
                or self.event == "valentine":
            return
        bx, by, heading = rng.randrange(40, W - 40), rng.randrange(14, 42), rng.choice((-1, 1))
        for i in range(rng.randrange(2, 6)):                    # V formation
            rank = (i + 1) // 2
            x, y = bx - heading * rank * 6, by + rank * 3 * (1 if i % 2 else -1)
            flip = rng.randrange(2)
            for f in range(2):
                wing = -1 if f == flip else 1
                for dx, dy in ((-2, wing), (-1, 0), (0, 0), (1, 0), (2, wing)):
                    self.px(x + dx, y + dy, "#2a2f45", f"bird{f}")
        self.travel("flock", bx, heading, 70, 40)

    def fireflies(self):
        rng, h = self.sub("ffly"), self.h
        if self.overcast or self.time not in ("night", "dusk") or \
                self.biome_key not in ("meadow", "tropical", "pine", "autumn"):
            return
        for _ in range(rng.randrange(7, 13)):
            x = rng.randrange(self.x0 + 6, self.x1 - 6)
            y = SEA - h[x] - rng.randrange(2, 9)
            k = rng.randrange(4)
            self.px(x, y, "#e8ff8a", f"ffly{k}", True)
            self.px(x + rng.choice((-1, 1)), y - rng.randrange(2), "#b8e060", f"ffly{(k + 1) % 4}", True)

    def boat(self):
        rng = self.sub("boat")
        self.has_boat = False
        if self.event in ("fools", "pirate"):
            x, y = 24, SEA + 16
            if self.event == "fools":
                self.duck(x, y)
            else:
                self.sprite(x, y + 1, "ship", "boat")
                self.rect(x - 4, y + 1, 18, 1, "#cfe6ff", "wake0")
                self.rect(x - 7, y + 1, 20, 1, "#9cc8f5", "wake1")
            self.has_boat = True
            self.travel("sail", x, 1, 240, 34)
            return
        if self.weather == "storm" or rng.random() < .3:
            return
        x, y = rng.randrange(8, W - 20), SEA + rng.randrange(7, 15)
        self.has_boat = True
        sail = rng.choice(["#f4f8ff", "#f4ecd8", "#e86a5a"])
        self.rect(x, y, 10, 1, "#a06a3c", "boat")
        self.px(x + 10, y - 1, "#a06a3c", "boat")
        self.rect(x + 1, y + 1, 8, 1, "#5c3a20", "boat")
        self.rect(x + 4, y - 9, 1, 9, "#4d2f18", "boat")
        self.px(x + 5, y - 9, "#d9534f", "boat")
        for i in range(7):
            w = 1 + i * 2 // 3
            self.rect(x + 5, y - 8 + i, w, 1, sail, "boat")
            self.px(x + 4 + w, y - 8 + i, mix(sail, "#000000", .12), "boat")
        for i in range(5):
            self.rect(x + 3 - i // 2, y - 6 + i, 1 + i // 2, 1, mix(sail, "#000000", .18), "boat")
        if self.dark:                                           # lantern at the stern, and its shine
            self.px(x, y - 2, "#ffd27a", "boat", True)
            self.px(x, y - 1, "#c98a3a", "boat", True)
            self.px(x, y + 3, "#d9a050", "wake0", True)
            self.rect(x - 1, y + 4, 2, 1, "#a87838", "wake1", True)
        self.rect(x - 3, y + 1, 3, 1, "#cfe6ff", "wake0")
        self.rect(x + 1, y + 2, 7, 1, "#5a9be0", "wake0")
        self.rect(x - 6, y + 1, 4, 1, "#9cc8f5", "wake1")
        self.rect(x + 2, y + 2, 7, 1, "#5a9be0", "wake1")
        self.travel("sail", x, 1, 260, 16)

    # ------------------------------------------------------------ weather
    def cloud(self, x, y, w, tones, layer, rng, small):
        body, top, under = tones
        n = max(2 if small else 3, w // (4 if small else 6))
        puffs = []
        for i in range(n):
            env = math.sin(math.pi * (i + .5) / n)
            r = 1.2 + env * (2 if small else 5) * rng.uniform(.7, 1.1)
            px = (i + .5) * w / n + rng.uniform(-1, 1)
            puffs.append((px, -r * .35, r))
            if not small and env > .75 and rng.random() < .6:   # towers in the middle
                puffs.append((px + rng.uniform(-2, 2), -r * 1.05, r * .72))
        cells = {}
        for dx in range(-3, w + 3):
            for dy in range(-14, 1):
                near = min(puffs, key=lambda p: math.hypot(dx - p[0], dy - p[1]) / p[2])
                if math.hypot(dx - near[0], dy - near[1]) <= near[2]:
                    cells[(dx, dy)] = ((dx - near[0]) * self.ldir * .7 - (dy - near[1])) / near[2]
        half = mix(body, under, .5)
        for (dx, dy), lum in cells.items():
            if dy == 0:
                c = under
            elif lum > .5 or (dx, dy - 1) not in cells and lum > .1:
                c = top
            elif lum > -.05 and dy < -1:
                c = body
            else:
                c = half if dy < -1 or small or dith(x + dx, y, .5) else under
            for ox in (0, -W):
                self.px(x + dx + ox, y + dy, c, layer, True)

    def clouds(self):
        rng = self.sub("clouds")
        near, far = {"clear": (rng.randrange(0, 4), rng.randrange(2, 5)),
                     "cloudy": (rng.randrange(5, 8), rng.randrange(4, 7))}.get(self.weather, (10, 5))
        if self.overcast:
            tones = ("#5d6680", "#7a84a0", "#474e66")
        elif self.time == "night":
            tones = ("#3a4468", "#4d5880", "#2a3252")
        elif self.time == "day":
            tones = ("#f4f8ff", "#ffffff", "#c9d8ee")
        else:
            tones = ("#f0b8b0", "#ffd9c0", "#b8809a")
        if self.overcast and self.time == "night":
            tones = ("#2a3048", "#3a4160", "#1c2136")
        for _ in range(far):
            x, y = rng.randrange(W), rng.randrange(34, 62)
            self.cloud(x, y, rng.randrange(10, 24), [mix(c, self.sky_at(y), .55) for c in tones], "cloudfar", rng, True)
        if self.event in ("eve", "newyear", "silvester", "halloween", "valentine"):
            near = 0                                            # nothing may hide the show
        if self.overcast:                                       # closed deck; whole waves, so it wraps
            p, q = rng.uniform(0, 6), rng.uniform(0, 6)
            for x in range(W):
                a = 2 * math.pi * x / W
                deep = round(8 + 2.2 * math.sin(3 * a + p) + 1.4 * math.sin(8 * a + q))
                for y in range(deep):
                    c = tones[2] if y < deep - 4 else mix(tones[0], tones[2], .5) if y < deep - 1 else tones[0]
                    for ox in (0, -W):
                        self.px(x + ox, y, c, "cloud", True)
        for _ in range(near):
            w = rng.randrange(30, 62) if self.overcast else rng.randrange(16, 40)
            self.cloud(rng.randrange(W), rng.randrange(8, 18 if self.overcast else 28), w, tones, "cloud", rng, False)

    def precipitation(self):
        rng = self.sub("weather")
        span = W + 8                                            # wraps off-screen, so the loop is seamless
        if self.weather in ("rain", "storm"):
            heavy = 2 if self.weather == "storm" else 1
            for lay, n, fade in (("rain1", 30, .35), ("rain2", 22, .6)):
                c = mix("#a8c8f0", self.bands[2], fade)
                for _ in range(n * heavy):
                    x, y = rng.randrange(span), rng.randrange(24)
                    for k in range(-1, SCENE_H // 24 + 2):
                        xx, yy = (x + 6 * k) % span - 8, y + 24 * k
                        self.rect(xx, yy, 1, 2, c, lay, True)
                        if lay == "rain1":
                            self.rect(xx + 1, yy + 2, 1, 2, c, lay, True)
            for _ in range(26 * heavy):                         # splashes on the water
                self.px(rng.randrange(W), rng.randrange(SEA + 2, SCENE_H), "#c8dcf5", f"glint{rng.randrange(4)}")
        if self.weather == "snow" or self.event == "christmas":
            for lay, n in (("snow1", 30), ("snow2", 24)):
                for _ in range(n):
                    x, y = rng.randrange(W), rng.randrange(32)
                    for k in range(-2, SCENE_H // 32 + 1):
                        self.px(x, y + k * 32, "#ffffff" if lay == "snow1" else "#d5e0f2", lay, True)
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
            self.extras.append(f'<path fill="#fff" fill-opacity=".22" d="M0 0h{W}v{SCENE_H}h-{W}z"/>')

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
    def describe(self):
        weather = {"clear": "clear skies", "cloudy": "drifting clouds", "rain": "rain",
                   "storm": "a thunderstorm", "snow": "snowfall"}[self.weather]
        bits = [EVENTS[self.event]["title"]] if self.event else []
        bits += [f"{self.biome['label'].lower()} at {self.time}", weather]
        if self.time == "night" and not self.overcast:
            bits.append(phase_name(self.phase))
        if self.building:
            bits.append({"lighthouse": "a lighthouse", "hut": "a hut", "windmill": "a windmill",
                         "camp": "a camp", "ruin": "old ruins"}[self.building])
        bits += self.rare
        return ", ".join(bits)

    def styles(self):
        g = self.gust
        css = {
            "cloud": f"animation:drift {round(150 * g)}s steps({W}) infinite",
            "cloudfar": f"animation:drift {round(330 * g)}s steps({W}) infinite",
            "sway1": f"animation:sway {num(3.4 * g)}s steps(1) infinite",
            "sway2": f"animation:sway {num(4.6 * g)}s steps(1) {num(-1.3 * g)}s infinite",
            "sway3": f"animation:sway {num(5.8 * g)}s steps(1) {num(-2.9 * g)}s infinite",
            "shoot": "opacity:0;animation:shoot 11s steps(1) infinite",
            "bolt": "opacity:0;animation:strike 6s steps(1) infinite",
            "rain1": "animation:rain .42s steps(6) infinite",
            "rain2": "animation:rain .66s steps(6) infinite",
            "snow1": "animation:snow 5s steps(32) infinite",
            "snow2": "animation:snow 8s steps(32) infinite",
            "flutter": "animation:flutter 4s steps(1) infinite",
            "hover": "animation:hover 4s steps(1) infinite",
            "bob": "animation:bob 2.4s steps(1) infinite",
        }
        css.update(self.css)
        for name, (n, dur) in FRAMES.items():
            if name == "mill":
                dur *= g
            self.keyframes[f"f{n}"] = f"0%{{opacity:1}}{num(100 / n)}%,to{{opacity:0}}"
            for i in range(n):
                delay = f" {num(-(n - i) / n * dur)}s" if i else ""
                css[f"{name}{i}"] = ("opacity:0;" if i else "") + f"animation:f{n} {num(dur)}s steps(1){delay} infinite"
        return css

    @staticmethod
    def flat(items=None):
        """Layer names in paint order, frame sets expanded."""
        out = []
        for it in ORDER if items is None else items:
            if isinstance(it, tuple):
                out += Island.flat(it[1])
            elif it in FRAMES:
                out += [f"{it}{i}" for i in range(FRAMES[it][0])]
            else:
                out.append(it)
        return out

    @staticmethod
    def paths(pixels, underlay=False):
        if underlay:                                            # one bar per row, then only what differs
            rows = {}
            for (x, y), c in pixels.items():
                rows.setdefault(y, {}).setdefault(c, []).append(x)
            back, rest = {}, dict(pixels)
            for y, by_color in rows.items():
                c = max(by_color, key=lambda k: len(by_color[k]))
                xs = [x for v in by_color.values() for x in v]
                for x in range(min(xs), max(xs) + 1):
                    back[(x, y)] = c
                    if pixels.get((x, y)) == c:
                        del rest[(x, y)]
            return Island.paths(back) + Island.paths(rest)
        rows = {}
        for (x, y), c in pixels.items():
            rows.setdefault(y, []).append((x, c))
        boxes, open_runs, prev_y = {}, {}, None

        def flush(runs, y_end):
            for (sx, w, c), y_start in runs.items():
                boxes.setdefault(c, []).append((y_start, sx, w, y_end - y_start))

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

        out = []
        for c, items in sorted(boxes.items()):
            fill, stroke, at = [], [], None
            for y, x, w, hgt in sorted(items):
                if hgt > 1:
                    fill.append(f"M{x} {y}h{w}v{hgt}h-{w}z")
                elif at and at[0] == y:                         # single rows are cheaper as dashes
                    stroke.append(f"m{x - at[1]} 0h{w}")
                    at = (y, x + w)
                else:
                    stroke.append(f"M{x} {y}.5h{w}")
                    at = (y, x + w)
            if fill:
                out.append(f'<path fill="{short(c)}" d="{"".join(fill)}"/>')
            if stroke:
                out.append(f'<path stroke="{short(c)}" d="{"".join(stroke)}"/>')
        return "".join(out)

    def svg(self, label=True):
        height = H if label else SCENE_H
        css, used = self.styles(), []

        def render(items):
            out = []
            for it in items:
                if isinstance(it, tuple):
                    inner = render(it[1])
                    if inner:
                        used.append(it[0])
                        out.append(f'<g class="{it[0]}">{inner}</g>')
                    continue
                for n in self.flat([it]):
                    if n not in self.layers or (n == "top" and not label):
                        continue
                    body = self.paths(self.layers[n], underlay=n == "base")
                    if n == "bolt":
                        body += "".join(self.extras)
                    if n in css:
                        used.append(n)
                    out.append(f'<g class="{n}">{body}</g>' if n in css else body)
            return "".join(out)

        body = render(ORDER)
        rules = "".join(f".{n}{{{css[n]}}}" for n in used)
        names = {css[n].split("animation:")[1].split()[0] for n in used}
        rules += "".join(f"@keyframes {k}{{{v}}}" for k, v in self.keyframes.items() if k in names)
        rules += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W * 4}" '
                f'height="{height * 4}" shape-rendering="crispEdges"><style>{rules}</style>{body}</svg>')

    def raster(self, frame=0, label=True):
        """Rows of RGB tuples for one animation frame (moving groups stay where they were drawn)."""
        height = H if label else SCENE_H
        img = [[(0, 0, 0)] * W for _ in range(height)]
        hidden = {f"{name}{i}" for name, (n, _) in FRAMES.items() for i in range(n) if i != frame % n}
        hidden |= {"shoot", "bolt"}
        for n in self.flat():
            if n in hidden:
                continue
            for (x, y), c in self.layers.get(n, {}).items():
                if 0 <= x < W and 0 <= y < height:
                    img[y][x] = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        return img


def write_png(path, rows, scale=1):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    raw = bytearray()
    for row in rows:
        line = b"\0" + b"".join(bytes(p) * scale for p in row)
        raw += line * scale
    head = struct.pack(">IIBBBBB", len(rows[0]) * scale, len(rows) * scale, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
                chunk(b"IEND", b""))


def tile(images, cols):
    out = []
    for i in range(0, len(images), cols):
        group = images[i:i + cols]
        blank = [[(0, 0, 0)] * len(group[0][0])] * len(group[0])
        group += [blank] * (cols - len(group))
        out += [sum((img[y] for img in group), []) for y in range(len(group[0]))]
    return out


def write_outputs(today):
    assets = os.path.join(ROOT, "assets")
    os.makedirs(assets, exist_ok=True)
    island = Island(today)
    with open(os.path.join(assets, "island.svg"), "w", newline="\n") as f:
        f.write(island.svg(label=False))
    alt = f"{island.name}, {island.describe()}"
    with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(f'<img src="assets/island.svg" width="100%" alt="Pixel-art island of the day: {alt}" />\n')
    print(f"Island #{island.number} {island.name}: {island.describe()}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--sheet", nargs=2, metavar=("COUNT", "PNG"))
    ap.add_argument("--frames", metavar="PNG")
    ap.add_argument("--events", nargs=2, metavar=("YEAR", "PNG"))
    ap.add_argument("--svg", metavar="FILE", help="write only the SVG, to this file")
    args = ap.parse_args()
    today = dt.date.fromisoformat(args.date) if args.date else dt.datetime.now(dt.timezone.utc).date()
    if args.sheet:
        islands = [Island(today + dt.timedelta(days=i * 13)) for i in range(int(args.sheet[0]))]
        for isl in islands:
            print(isl.date, isl.name, "-", isl.describe())
        write_png(args.sheet[1], tile([isl.raster() for isl in islands], 3), 2)
    elif args.events:
        days = [dt.date(int(args.events[0]), 1, 1) + dt.timedelta(days=i) for i in range(366)]
        islands = [Island(d) for d in days if d.year == days[0].year and event_of(d)]
        for isl in islands:
            print(isl.date, isl.name, "-", isl.describe())
        write_png(args.events[1], tile([isl.raster(3, label=False) for isl in islands], 3), 3)
    elif args.frames:
        island = Island(today)
        write_png(args.frames, tile([island.raster(f, label=False) for f in range(4)], 2), 3)
    elif args.svg:
        with open(args.svg, "w", newline="\n") as f:
            f.write(Island(today).svg(label=False))
    else:
        write_outputs(today)


if __name__ == "__main__":
    main()
