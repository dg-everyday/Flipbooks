"""The "lumen" look: a karaoke video over one animated background (make_karaoke.py ... <clip> --look lumen).

Every frame is drawn here (no subtitles file), so the words can move:
  lyrics  left-aligned, big, in Bricolage Grotesque, set on a soft halo of light (no panel, no box). Words wait in a
          faded ink; as each one is sung it lifts a little, glows, and fills with a crimson-to-amber gradient. A dotted
          path runs under each row, and a gold line with a glowing dot walks along it with the singer. The next line
          waits small underneath and grows into place; the finished line drifts up and fades.
  title   at the start: the title in Fraunces, its parts blooming into focus one by one over a gold path
  verse   at the end the picture softens into light and the KJV verse appears word by word, with its reference,
          an invitation to read the whole story, and the site
  logo    the Daily Grace logo, top right, with a white glow, all the way through
"""
import math
import os
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import make_karaoke as mk

W, H, FPS = mk.W, mk.H, mk.FPS
FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
LYRIC_FONT = os.path.join(FONTS, "Bricolage-ExtraBold.ttf")
LABEL_FONT = os.path.join(FONTS, "Bricolage-SemiBold.ttf")
TITLE_FONT = os.path.join(FONTS, "Fraunces-SemiBold.ttf")
TITLE_ITALIC = os.path.join(FONTS, "Fraunces-Italic.ttf")
VERSE_FONT = os.path.join(FONTS, "GermaniaOne-Regular.ttf")

SIZE = 100                  # lyric letters, px to the em: big, for poor eyesight
ROW = round(SIZE * 1.16)
X0, MAXW = 76, 928          # lyrics are left-aligned from X0
CUR_C = 1110                # middle of the line being sung
NEXT_GAP, NEXT_SCALE, NEXT_ALPHA = 54, 0.6, 0.92
GONE_DY = 230               # how far a finished line drifts up as it fades
MOVE = 0.42                 # seconds for a line to move from one place to the next
PAD = 110                   # room around a line for its halo
LOGO_W, LOGO_TOP, LOGO_LEFT = 300, 46, 46
VERSE_SIZE = 76

THEMES = {
    # Your Road Is My Road: cream light, navy ink, words turning pomegranate to amber, a gold road
    "harvest": {"cream": (255, 249, 236), "ink": (20, 36, 86), "wait": (24, 44, 104), "wait_a": 1.0, "next": (44, 70, 140),
                "sung": ((172, 18, 62), (212, 94, 6)), "gold": (232, 160, 24), "glow": (255, 204, 104),
                "halo_a": 0.94, "line_halo_a": 0.7},
    # Still Worth Finding: soft white light, deep teal-blue words turning violet to coral, a lamplight-gold road
    "lamplight": {"cream": (254, 250, 252), "ink": (8, 52, 86), "wait": (10, 58, 96), "wait_a": 1.0, "next": (52, 96, 136),
                  "sung": ((138, 34, 168), (236, 84, 62)), "gold": (238, 168, 40), "glow": (255, 210, 120),
                  "halo_a": 0.94},
    # Open Hands: deep indigo words turning royal blue to teal over a bright sunrise; set low, under the hands
    "dawn": {"cream": (255, 251, 244), "ink": (36, 28, 104), "wait": (36, 28, 104), "wait_a": 1.0, "next": (92, 86, 156),
             "sung": ((0, 104, 204), (0, 158, 148)), "gold": (236, 160, 40), "glow": (255, 214, 130),
             "halo_a": 0.94, "cur_c": 1345, "title_y": 1300},
    # A Hairline Away: deep wine words turning emerald to blue (a green light: the way opened), set under the toll gate
    "greenlight": {"cream": (255, 251, 246), "ink": (96, 16, 56), "wait": (96, 16, 56), "wait_a": 1.0, "next": (142, 82, 112),
                   "sung": ((0, 134, 110), (0, 102, 198)), "gold": (238, 164, 36), "glow": (255, 212, 124),
                   "halo_a": 0.94, "cur_c": 1240, "title_y": 1230},
    # Love Kneels Down: deep plum words turning cobalt to violet over a warm terracotta room; set low, under the basin
    "linen": {"cream": (255, 251, 246), "ink": (64, 18, 72), "wait": (64, 18, 72), "wait_a": 1.0, "next": (130, 90, 140),
              "sung": ((20, 96, 196), (128, 52, 200)), "gold": (236, 160, 36), "glow": (255, 212, 124),
              "halo_a": 0.94, "cur_c": 1400, "title_y": 1360, "title_k": 1},
}


# ---------- small helpers ----------

def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def clamp(x, lo=0.0, hi=1.0):
    return min(hi, max(lo, x))


class Layer:
    """Premultiplied RGB (float32, h x w x 3) and alpha (h x w), placed with its own (ox, oy) as the anchor."""

    def __init__(self, rgb, a, ox=0, oy=0):
        self.rgb, self.a, self.ox, self.oy = rgb, a, ox, oy

    @staticmethod
    def of_mask(mask, colour, alpha=1.0, ox=0, oy=0):
        a = mask.astype(np.float32) * alpha
        return Layer(a[..., None] * np.array(colour, np.float32), a, ox, oy)

    def copy(self):
        return Layer(self.rgb.copy(), self.a.copy(), self.ox, self.oy)

    def paint(self, other, x, y):
        """Lay another layer over this one, its anchor at (x, y) in this layer's pixels."""
        x, y = round(x - other.ox), round(y - other.oy)
        h, w = other.a.shape
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, self.a.shape[1]), min(y + h, self.a.shape[0])
        if x1 <= x0 or y1 <= y0:
            return
        sa = other.a[y0 - y:y1 - y, x0 - x:x1 - x]
        keep = 1 - sa
        self.rgb[y0:y1, x0:x1] = self.rgb[y0:y1, x0:x1] * keep[..., None] + other.rgb[y0 - y:y1 - y, x0 - x:x1 - x]
        self.a[y0:y1, x0:x1] = self.a[y0:y1, x0:x1] * keep + sa

    def scaled(self, s):
        if abs(s - 1) < 1e-3:
            return self
        h, w = self.a.shape
        size = (max(1, round(w * s)), max(1, round(h * s)))
        return Layer(cv2.resize(self.rgb, size, interpolation=cv2.INTER_AREA),
                     cv2.resize(self.a, size, interpolation=cv2.INTER_AREA), self.ox * s, self.oy * s)

    def faded(self, k):
        if k >= 0.999:
            return self
        return Layer(self.rgb * k, self.a * k, self.ox, self.oy)

    def blurred(self, sigma):
        if sigma < 0.3:
            return self
        return Layer(cv2.GaussianBlur(self.rgb, (0, 0), sigma), cv2.GaussianBlur(self.a, (0, 0), sigma),
                     self.ox, self.oy)


def put(frame, layer, x, y):
    """Lay a layer onto the frame (uint8 RGB), its anchor at (x, y)."""
    x, y = round(x - layer.ox), round(y - layer.oy)
    h, w = layer.a.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    sa = layer.a[y0 - y:y1 - y, x0 - x:x1 - x, None]
    roi = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = np.clip(roi * (1 - sa) + layer.rgb[y0 - y:y1 - y, x0 - x:x1 - x], 0, 255).astype(np.uint8)


def text_mask(text, font, anchor="ls", pad=24):
    """A mask of the text and where its anchor point lies in it."""
    l, t, r, b = font.getbbox(text, anchor=anchor)
    img = Image.new("L", (r - l + 2 * pad, b - t + 2 * pad), 0)
    ImageDraw.Draw(img).text((pad - l, pad - t), text, font=font, fill=255, anchor=anchor)
    return np.asarray(img, np.float32) / 255, pad - l, pad - t


def halo(mask, theme, grow=40, sigma=26, strength=2.4, alpha=None):
    """Soft light behind text: the text grown, blurred, and lifted to a gentle plateau."""
    m = cv2.dilate((mask > 0.25).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow)))
    a = np.minimum(1, cv2.GaussianBlur(m.astype(np.float32), (0, 0), sigma) * strength) * (theme["halo_a"] if alpha is None else alpha)
    return Layer.of_mask(a, theme["cream"])


def glow_dot(theme, r=9):
    size = 96
    yy, xx = np.mgrid[:size, :size] - size / 2 + 0.5
    d = np.sqrt(xx ** 2 + yy ** 2)
    glow = np.exp(-(d / 16) ** 2) * 0.9
    core = np.clip(r - d + 0.5, 0, 1)
    a = np.maximum(glow, core).astype(np.float32)
    rgb = (glow[..., None] * np.array(theme["glow"], np.float32) * (1 - core[..., None]) +
           core[..., None] * np.array((255, 255, 250), np.float32))
    return Layer(rgb.astype(np.float32), a, size / 2, size / 2)


def gradient(theme, x, width):
    a, b = (np.array(c, np.float32) for c in theme["sung"])
    k = np.clip(x / width, 0, 1)[..., None]
    return a * (1 - k) + b * k


# ---------- lyric lines ----------

class Word:
    pass


def wrap(tokens, font, max_rows=3):
    """The fewest rows that fit MAXW; among those, break at commas and keep the rows even (no stub like "I just")."""
    import itertools
    n = len(tokens)
    for count in range(1, max_rows + 1):
        best = None
        for cuts in itertools.combinations(range(1, n), count - 1):
            parts = [" ".join(tokens[a:b]) for a, b in zip((0,) + cuts, cuts + (n,))]
            widths = [font.getlength(p) for p in parts]
            if max(widths) > MAXW:
                continue
            score = (max(widths) + 0.3 * (max(widths) - min(widths))
                     - sum(220 for c in cuts if tokens[c - 1][-1] in ",;:")
                     + sum(160 for p in parts for w in p.split()[:-1] if w[-1] in ",;:"))
            if best is None or score < best[0]:
                best = (score, parts)
        if best:
            return best[1]
    raise SystemExit("This line is too long for the screen; split it in the lyrics file: " + " ".join(tokens))


class Line:
    """One sung line, laid out left-aligned; draw(t) gives its look at time t."""

    def __init__(self, ln, font, theme, dot):
        self.theme, self.dot = theme, dot
        tokens = [w["t"] for w in ln["words"]]
        rows = wrap(tokens, font)
        counts = [len(r.split()) for r in rows]
        if sum(counts) != len(tokens) or max(font.getlength(r) for r in rows) > MAXW + 4:
            raise SystemExit(f"This line does not fit; split it in the lyrics file: {ln['text']}")
        self.h = len(rows) * ROW
        cw, ch = MAXW + 2 * PAD, self.h + 2 * PAD
        full = np.zeros((ch, cw), np.float32)
        self.words, self.rows = [], []
        space = font.getlength(" ")
        k = 0
        for r, n in enumerate(counts):
            base = PAD + r * ROW + round(ROW * 0.76)
            x = PAD
            first = len(self.words)
            for _ in range(n):
                src = ln["words"][k]
                wd = Word()
                wd.mask, ax, ay = text_mask(src["t"], font)
                wd.x, wd.y = round(x - ax), round(base - ay)      # top-left of its mask in the line
                wd.left, wd.right = x, x + font.getlength(src["t"])
                wd.s = src["s"]
                wd.end = ln["words"][k + 1]["s"] if k + 1 < len(ln["words"]) else src["e"]
                wd.end = max(wd.end, wd.s + 0.08)
                wd.row = r
                hgt, wid = wd.mask.shape
                full[wd.y:wd.y + hgt, wd.x:wd.x + wid] = np.maximum(full[wd.y:wd.y + hgt, wd.x:wd.x + wid], wd.mask)
                cols = np.arange(wid, dtype=np.float32) + wd.x - PAD
                wd.colour = gradient(theme, cols, MAXW)            # (wid, 3)
                g = cv2.GaussianBlur(wd.mask, (0, 0), 9) * 2.2
                wd.glow = Layer.of_mask(np.minimum(g, 1) * 0.75, theme["glow"])
                self.words.append(wd)
                x += font.getlength(src["t"]) + space
                k += 1
            row_w = font.getlength(rows[r])
            self.rows.append({"y": base + 26, "left": PAD, "right": PAD + row_w,
                              "words": self.words[first:]})
        self.base = halo(full, theme)
        dots = np.zeros_like(full)
        for row in self.rows:
            for xx in np.arange(row["left"] + 4, row["right"], 19.0):
                cv2.circle(dots, (int(round(xx * 4)), row["y"] * 4), 13, 1.0, -1, cv2.LINE_AA, shift=2)
        self.base.paint(Layer.of_mask(dots, theme["ink"], 0.34), 0, 0)
        self.s = ln["words"][0]["s"]
        self._still = {}

    def draw(self, t, road=True, light=True):
        th = self.theme
        out = self.base.copy() if light else Layer(np.zeros_like(self.base.rgb), np.zeros_like(self.base.a))
        for wd in self.words:
            f = clamp((t - wd.s) / (wd.end - wd.s))
            # the word being sung lifts a little and glows; it settles once it is done
            up = ease((t - wd.s) / 0.12) if t >= wd.s else 0.0
            down = ease((t - wd.end) / 0.25) if t >= wd.end else 0.0
            lift = 9 * up * (1 - down)
            if lift > 0.3:
                out.paint(wd.glow.faded(lift / 9), wd.x, wd.y - lift)
            hgt, wid = wd.mask.shape
            cols = np.arange(wid, dtype=np.float32) - (wd.left - wd.x)
            ramp = np.clip((f * (wd.right - wd.left) - cols) / 10 + 0.5, 0, 1) if f > 0 else np.zeros(wid, np.float32)
            colour = (np.array(th["wait"], np.float32) * (1 - ramp[:, None]) + wd.colour * ramp[:, None])
            alpha = th["wait_a"] * (1 - ramp) + ramp
            a = wd.mask * alpha[None, :]
            out.paint(Layer(a[..., None] * colour[None, :, :], a), wd.x, wd.y - lift)
        if road:
            self._road(out, t)
        return out

    def _road(self, out, t):
        th = self.theme
        head = None
        for row in self.rows:
            ws = row["words"]
            if t < ws[0].s:
                reach = row["left"]
            elif t >= ws[-1].end:
                reach = row["right"]
            else:
                reach = row["left"]
                for wd in ws:
                    if t >= wd.s:
                        f = clamp((t - wd.s) / (wd.end - wd.s))
                        reach = wd.left + f * (wd.right - wd.left)
                if head is None:
                    head = (reach, row["y"])
            if reach > row["left"] + 1:
                y, x0, x1 = row["y"], int(row["left"]), int(round(reach))
                out.rgb[y - 2:y + 3, x0:x1] = th["gold"]
                out.a[y - 2:y + 3, x0:x1] = 1.0
        if head is None:
            first = self.rows[0]
            if t < self.s:                       # waiting to start: the dot breathes at the start of the road
                pulse = 0.55 + 0.45 * math.sin((t - self.s) * 2 * math.pi / 1.2)
                out.paint(self.dot.faded(pulse), first["left"], first["y"])
            return
        out.paint(self.dot, *head)

    def still(self, which):
        """Its look before it is sung ("wait") or after ("done"), without the moving dot."""
        if which not in self._still:
            if which == "next":
                keep = self.theme
                self.theme = dict(keep, wait=keep["next"])
                self._still[which] = self.draw(-1e9, road=False)
                self.theme = keep
            else:
                self._still[which] = self.draw(-1e9 if which == "wait" else 1e9, road=(which == "done"))
        return self._still[which]


def timeline(lines, duration, title_end):
    shows, hides = [], []
    for i, ln in enumerate(lines):
        shows.append(max(ln["s"] - mk.LEAD, hides[-1] if hides else title_end))
        if i + 1 < len(lines):
            hides.append(max(min(ln["e"] + mk.HOLD, lines[i + 1]["s"] - 0.3), ln["e"] + 0.1))
        else:
            hides.append(min(ln["e"] + 2.5, duration))
    return shows, hides


class Lyrics:
    def __init__(self, lines, duration, title_end, theme):
        font = ImageFont.truetype(LYRIC_FONT, SIZE)
        dot = glow_dot(theme)
        self.lines = [Line(ln, font, theme, dot) for ln in lines]
        self.shows, self.hides = timeline(lines, duration, title_end)
        self.cur_c = theme.get("cur_c", CUR_C)

    def top(self, i):
        return self.cur_c - self.lines[i].h / 2

    def follows(self, i):
        return i > 0 and self.shows[i] - self.hides[i - 1] < 0.05

    def draw(self, frame, t):
        L, shows, hides = self.lines, self.shows, self.hides
        cur = next((i for i in range(len(L)) if shows[i] <= t < hides[i]), None)
        if cur is None:
            # between lines: the last one drifts away
            done = [i for i in range(len(L)) if hides[i] <= t < hides[i] + MOVE]
            for i in done:
                p = ease((t - hides[i]) / MOVE)
                self._place(frame, L[i].still("done"), self.top(i) - GONE_DY * p, 1 - 0.2 * p, 1 - p)
            return
        ln = L[cur]
        p = ease((t - shows[cur]) / MOVE)
        if self.follows(cur):
            # it waited below the last line: grow up into place while the last one drifts away
            prev = cur - 1
            from_top = self.top(prev) + L[prev].h + NEXT_GAP
            if p < 1:
                q = 1 - p
                self._place(frame, L[prev].still("done"), self.top(prev) - GONE_DY * p, 1 - 0.2 * p, q)
            s = NEXT_SCALE + (1 - NEXT_SCALE) * p
            self._place(frame, ln.draw(t), from_top + (self.top(cur) - from_top) * p, s, NEXT_ALPHA + (1 - NEXT_ALPHA) * p)
        else:
            self._place(frame, ln.draw(t), self.top(cur) + 40 * (1 - p), 1.0, p)
        if cur + 1 < len(L):
            k = ease((t - shows[cur] - 0.15) / 0.35) * NEXT_ALPHA
            if not self.follows(cur + 1):
                k *= clamp((hides[cur] - t) / 0.25)
            if k > 0.01:
                self._place(frame, L[cur + 1].still("next"), self.top(cur) + ln.h + NEXT_GAP + 30 * (1 - k), NEXT_SCALE, k)

    @staticmethod
    def _place(frame, layer, top, scale, alpha):
        if alpha <= 0.01:
            return
        lay = layer.scaled(scale).faded(alpha)
        put(frame, lay, X0 - PAD * scale, top - PAD * scale)


# ---------- logo ----------

def logo_layer(path):
    img = Image.open(path).convert("RGBA")
    img = img.resize((LOGO_W, round(img.height * LOGO_W / img.width)), Image.LANCZOS)
    pad = 40
    arr = np.zeros((img.height + 2 * pad, img.width + 2 * pad, 4), np.float32)
    arr[pad:pad + img.height, pad:pad + img.width] = np.asarray(img, np.float32) / 255
    a = arr[..., 3]
    g = cv2.GaussianBlur(cv2.dilate(a, np.ones((9, 9), np.uint8)), (0, 0), 11)
    g = np.minimum(1, g * 1.5) * 0.92
    out = Layer.of_mask(g, (255, 255, 255))
    out.paint(Layer(arr[..., :3] * a[..., None] * 255, a), 0, 0)
    return out, LOGO_LEFT - pad, LOGO_TOP - pad


# ---------- title and verse cards ----------

class Piece:
    """A part of a card: a layer, where it goes, and when it blooms into view."""

    def __init__(self, layer, x, y, at, rise=26, blur=9, dur=0.6):
        self.layer, self.x, self.y, self.at, self.rise, self.blur, self.dur = layer, x, y, at, rise, blur, dur

    def draw(self, frame, t, out=1.0):
        p = ease((t - self.at) / self.dur)
        k = p * out
        if k <= 0.01:
            return
        lay = self.layer.blurred(self.blur * (1 - p)).faded(k)
        put(frame, lay, self.x, self.y + self.rise * (1 - p) - 30 * (1 - out))


def mask_layer(text, font, colour, anchor="ls"):
    m, ax, ay = text_mask(text, font, anchor)
    return Layer.of_mask(m, colour, 1.0, ax, ay)


def gradient_text(text, font, theme, anchor="ls"):
    m, ax, ay = text_mask(text, font, anchor)
    cols = gradient(theme, np.arange(m.shape[1], dtype=np.float32), m.shape[1])
    return Layer(m[..., None] * cols[None, :, :], m, ax, ay)


def spaced_label(text, size, colour, gap=0.18):
    font = ImageFont.truetype(LABEL_FONT, size)
    width = sum(font.getlength(c) for c in text) + gap * size * (len(text) - 1)
    img = Image.new("L", (round(width) + 40, round(size * 1.6)), 0)
    d = ImageDraw.Draw(img)
    x = 20
    for c in text:
        d.text((x, size * 1.15), c, font=font, fill=255, anchor="ls")
        x += font.getlength(c) + gap * size
    return Layer.of_mask(np.asarray(img, np.float32) / 255, colour, 1.0, 20, size * 1.15)


def road_piece(theme, length, at, dur=1.0):
    """A gold line that draws itself left to right, with the dot at its head."""
    class Road:
        def draw(self, frame, t, out=1.0, x=0, y=0):
            p = ease((t - at) / dur)
            if p <= 0 or out <= 0.01:
                return
            lay = Layer(np.zeros((6, round(length) + 2, 3), np.float32), np.zeros((6, round(length) + 2), np.float32))
            n = max(1, round(length * p))
            lay.rgb[1:5, :n] = np.array(theme["gold"], np.float32) * out
            lay.a[1:5, :n] = out
            put(frame, lay, x, y - 3 - 30 * (1 - out))
            put(frame, glow_dot(theme).faded(out), x + n, y - 30 * (1 - out))
    return Road()


class TitleCard:
    def __init__(self, title, artist, ref, theme, end):
        self.end, self.theme = end, theme
        words = title.split()
        # "Your Road / Is My Road": the first part upright in ink, the rest in italic light
        k = theme.get("title_k") or max(1, (len(words) + 1) // 2)     # how many words on the first row
        if "is" in [w.lower() for w in words[1:]]:
            k = [w.lower() for w in words].index("is", 1)
        size = 176
        while True:
            f1, f2 = ImageFont.truetype(TITLE_FONT, size), ImageFont.truetype(TITLE_ITALIC, size)
            r1, r2 = " ".join(words[:k]), " ".join(words[k:])
            if max(f1.getlength(r1), f2.getlength(r2)) <= MAXW:
                break
            size -= 4
        y = theme.get("title_y", 980)
        self.pieces = []
        label = spaced_label(artist.upper(), 34, theme["ink"])
        self.pieces.append(Piece(label, X0 + 4, y - size - 70, 0.35))
        self.pieces.append(Piece(mask_layer(r1, f1, theme["ink"]), X0, y, 0.7))
        self.pieces.append(Piece(gradient_text(r2, f2, theme), X0 + 6, y + round(size * 1.02), 1.05))
        self.road_y = y + round(size * 1.02) + 64
        self.road = road_piece(theme, min(MAXW, f2.getlength(r2)), 1.5, 1.3)
        self.ref = Piece(spaced_label(ref.upper(), 30, theme["sung"][0]), X0 + 4, self.road_y + 78, 2.3) if ref else None
        # one shared halo behind the whole card
        canvas = Layer(np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32))
        for pc in self.pieces:
            canvas.paint(pc.layer, pc.x, pc.y)
        if self.ref:
            canvas.paint(self.ref.layer, self.ref.x, self.ref.y)
        cv2.rectangle(canvas.a, (X0, self.road_y - 3), (X0 + int(min(MAXW, f2.getlength(r2))), self.road_y + 3), 1, -1)
        self.light = halo(canvas.a, theme, grow=40, sigma=44, strength=1.6)

    def draw(self, frame, t):
        if t >= self.end:
            return
        out = clamp((self.end - t) / 0.55)
        put(frame, self.light.faded(ease(t / 0.8) * out), 0, 0)
        for pc in self.pieces:
            pc.draw(frame, t, out)
        self.road.draw(frame, t, out, X0, self.road_y)
        if self.ref:
            self.ref.draw(frame, t, out)


class VerseCard:
    """At the end: the picture softens into light, and the verse appears word by word."""

    def __init__(self, verse, verse_ref, invite, site, theme, start):
        self.start, self.theme = start, theme
        size = VERSE_SIZE
        while True:             # a long verse gets smaller letters, to stay on the card
            font = ImageFont.truetype(VERSE_FONT, size)
            lead = round(size * 1.34)
            rows, row = [], []
            for w in verse.split():
                if row and font.getlength(" ".join(row + [w])) > MAXW:
                    rows.append(row)
                    row = []
                row.append(w)
            rows.append(row)
            if len(rows) * lead <= 840 or size <= 50:
                break
            size -= 2
        block = len(rows) * lead
        top = 560 + max(0, (980 - block) // 2)
        quote = ImageFont.truetype(TITLE_ITALIC, 220)
        self.quote = Piece(mask_layer("\u201c", quote, theme["gold"]), X0 - 8, top + 40, start + 0.7, rise=20, blur=12)
        self.words = []
        at = start + 1.1
        space = font.getlength(" ")
        for r, ws in enumerate(rows):
            x, y = X0, top + 110 + r * lead
            for w in ws:
                self.words.append(Piece(mask_layer(w, font, theme["ink"]), x, y, at, rise=18, blur=7, dur=0.5))
                x += font.getlength(w) + space
                at += 0.085
        y = top + 110 + (len(rows) - 1) * lead + 70
        self.road_y = y
        self.road = road_piece(theme, MAXW * 0.62, at + 0.2, 1.0)
        small = ImageFont.truetype(LABEL_FONT, 44)
        self.tail = [Piece(spaced_label(verse_ref.upper(), 34, theme["sung"][0]), X0 + 2, y + 84, at + 0.9),
                     Piece(mask_layer(invite, small, theme["ink"]), X0, y + 172, at + 1.4),
                     Piece(mask_layer(site, ImageFont.truetype(LYRIC_FONT, 50), theme["sung"][1]), X0, y + 250, at + 1.8)]
        self.ready = at + 2.4             # everything is up by then

    def wash(self, frame, t):
        """Soften the picture into light."""
        k = ease((t - self.start) / 1.4)
        if k <= 0:
            return frame
        small = cv2.resize(frame, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        soft = cv2.resize(cv2.GaussianBlur(small, (0, 0), 2.2), (W, H), interpolation=cv2.INTER_LINEAR)
        out = frame.astype(np.float32) * (1 - k) + soft.astype(np.float32) * k
        out = out * (1 - 0.6 * k) + np.array(self.theme["cream"], np.float32) * 0.6 * k
        return np.clip(out, 0, 255).astype(np.uint8)

    def draw(self, frame, t):
        if t < self.start:
            return
        self.quote.draw(frame, t)
        for pc in self.words:
            pc.draw(frame, t)
        self.road.draw(frame, t, 1.0, X0, self.road_y)
        for pc in self.tail:
            pc.draw(frame, t)


# ---------- the background ----------

def pingpong(clip, out_dir):
    """The clip at 1080x1920 and 30 fps (motion-interpolated), played forward then backward."""
    loop = os.path.join(out_dir, os.path.splitext(os.path.basename(clip))[0] + ".lumen-loop.mp4")
    if os.path.exists(loop) and os.path.getmtime(loop) >= os.path.getmtime(clip):
        return loop
    graph = (f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1,minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,"
             f"unsharp=5:5:0.5,split[f][b];[b]reverse,trim=start_frame=1,setpts=PTS-STARTPTS[r];"
             f"[f][r]concat=n=2:v=1:a=0[v]")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", os.path.abspath(clip),
                    "-filter_complex", graph, "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "14",
                    "-preset", "medium", "-pix_fmt", "yuv420p", loop], check=True)
    return loop


class Background:
    def __init__(self, path):
        self.path = path
        self.cap = cv2.VideoCapture(path)
        self.frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.pos = 0

    def at(self, n):
        """Frame n of the endless loop (read in order; a jump seeks)."""
        want = n % self.frames
        if want != self.pos:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, want)
        ok, img = self.cap.read()
        if not ok:
            self.cap.release()
            self.cap = cv2.VideoCapture(self.path)
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, want)
            ok, img = self.cap.read()
        self.pos = want + 1
        return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


# ---------- the whole video ----------

class Show:
    def __init__(self, clip, out_dir, lines, duration, title_end, title, artist, ref, verse, verse_ref, invite,
                 site, logo, theme_name):
        theme = THEMES[theme_name]
        self.bg = Background(pingpong(clip, out_dir))
        self.lyrics = Lyrics(lines, duration, title_end, theme)
        self.title = TitleCard(title, artist, ref, theme, title_end) if title_end > 1.5 else None
        verse_start = self.lyrics.hides[-1] + 0.3
        if verse:       # the verse comes in soon after the last word, while the music plays out
            verse_start = min(verse_start, lines[-1]["e"] + 0.9)
            self.lyrics.hides[-1] = min(self.lyrics.hides[-1], verse_start)
        self.verse = VerseCard(verse, verse_ref, invite, site, theme, verse_start) if verse else None
        self.logo, self.logo_x, self.logo_y = logo_layer(logo)
        # long enough for the verse to be read
        self.length = max(duration, (self.verse.ready + 5.0) if self.verse else duration)

    def frame(self, n):
        t = n / FPS
        img = self.bg.at(n)
        if self.verse:
            img = self.verse.wash(img, t)
        img = np.ascontiguousarray(img)
        if self.title:
            self.title.draw(img, t)
        self.lyrics.draw(img, t)
        if self.verse:
            self.verse.draw(img, t)
        put(img, self.logo, self.logo_x, self.logo_y)
        return img


def render(show, audio, duration, out):
    frames = int(math.ceil(show.length * FPS))
    fade = f"afade=t=out:st={duration - 0.05:.2f}:d=0.05," if show.length > duration + 0.1 else ""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", audio, "-map", "0:v", "-map", "1:a", "-af", f"{fade}apad", "-t", f"{frames / FPS:.3f}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for n in range(frames):
        proc.stdin.write(show.frame(n).tobytes())
        if n % (FPS * 10) == 0:
            print(f"  {n / FPS:6.1f} s of {show.length:.1f}", flush=True)
    proc.stdin.close()
    if proc.wait():
        raise SystemExit("ffmpeg failed")


def preview(show, times, path):
    shots = [Image.fromarray(show.frame(round(t * FPS))) for t in times]
    if len(shots) == 1:            # one moment: full size
        shots[0].save(path)
        print(f"Preview: {path}")
        return
    sheet = Image.new("RGB", (len(shots) * (W // 2), H // 2))
    for n, shot in enumerate(shots):
        sheet.paste(shot.resize((W // 2, H // 2), Image.LANCZOS), (n * (W // 2), 0))
    sheet.save(path)
    print(f"Preview: {path}")
