"""Render one microdrama episode (a 9:16 motion comic) from its edit list.

    python tools/microdramas/render_episode.py microdramas/01-framed/render/ep1.json [--shots 1,16]

The edit list (JSON) names, shot by shot, the still(s), the camera move, the narration clip,
the caption, the effects and the sound effects, plus the music cues. Paths in it are relative to
the drama folder (the parent of render/). It writes, beside the edit list:

    ep1.mp4   1080x1920, 30 fps, H.264 + AAC, loudness -14 LUFS / -1 dBTP
    ep1.srt   the burned-in captions as a subtitle file

and the narration-only stem to <drama>/audio/ep1-vo-stem.wav. With --shots it renders only
those shots, silent, to render/<name>-preview.mp4 (quick to check a move or an effect).

Shot length is the narration length plus a lead-in (vo_at) and a tail, unless the shot gives
"dur". Times inside a shot are seconds from the shot's start, or "vo+1.2" for seconds from the
start of its narration. Times in music cues are "s8" (start of shot 8), "e8" (end of shot 8),
optionally with +/- seconds ("s8+1.5", "e14-0.6"). A music cue's "lowpass": 600 keeps only
what is below 600 Hz (music heard from far away); its "lufs" is still measured on the unfiltered
track, so a filtered cue comes out quieter than the number says.

Pictures
  move      {"z": [z0, z1], "c": [[x0, y0], [x1, y1]], "ease", "span", "shake"}: camera zoom and
            centre (fractions of the still) from the start of the layer to its end.
  parallax  2.5D depth from render/depth/<still>.png (made by make_depth.py): near things slide
            and grow more than far things as the camera moves. Automatic; "par": {"x", "y",
            "dolly"} overrides it, "par": false turns it off.
  fx        effects on the frame (positions are fractions of the 9:16 frame):
            particles  dust, sand, glints: region, n, size, vel, color, alpha, twinkle
            flicker    firelight: at, radius, amount, color
            haze       heat shimmer: band [y0, y1], amp, speed
            drift      the far background (sky) slides slowly: max_depth, speed
  clips     an AI-animated clip at <drama>/clips/<still name>.mp4 replaces the still
            automatically (camera move still applies; parallax and fx do not). A short clip is
            slowed to fill its shot. "clip_at": "vo+0" instead starts the clip with the shot's
            voice at real speed (for lip-sync clips made from that voice's recording).
            "still_only": true keeps the still even when a clip exists. "clip_speed": 1.4 plays
            the clip at that speed instead (to fit its action into a shorter shot).
            "clip_map": [[voice_t, clip_t], ...] retimes a lip-sync clip whose own audio was a
            different take: at voice_t seconds into the shot's recording, show the clip at clip_t
            (piecewise linear between anchors, real speed outside them). Anchors come from
            matching the same words in both recordings.
  grade     "flashforward" (cold, drained), "lie" (mirrored and washed red: her version of what
            happened), "title" (blurred and dark, used by title cards).

Captions
  "cap" is the shot's caption; "quote · reference" puts the reference on a line of its own. It
  appears with the narration, or at "cap_at". By default captions are white type with a dark
  outline. "caption_style": "glass" at the top of the edit list puts them instead on a panel of
  clear, lightly tinted LCD glass that shows the moving picture behind it, only slightly softened,
  with a dark halo behind the letters so they stay readable (Inter and IBM Plex Mono, from
  tools/microdramas/fonts). Glass captions also take, per shot:
    speaker    a name shown in a chip in that speaker's colour ("speakers": {"NADI": [92, 200, 255]}
               at the top sets the colours; others get a fixed colour of their own). A shot that
               keeps the previous shot's speaker keeps the panel up instead of fading it in again.
    lang       the language spoken, when the caption is a translation: "TAGALOG" shows TAGALOG → EN
    world      the glass tint: "house" (cool, the default), "outside" (smoke) or "tent" (warm);
               "world" at the top sets the default
    cap_words  when each word is spoken, seconds from the start of the narration, one per word.
               Without it the times come from render/<name>.words.json, made from the recordings
               by time_words.py (Whisper); failing that, the words are spread evenly over the
               narration. "cap_light": false shows them all at once.

Lenses (Escaping Valthoria: "the House is seen through its own machines")
  "lens": {"type": ...} on a shot changes how the picture is seen and adds that machine's readouts.
  Lens text is small mono type, kept inside the safe zones; captions sit on top of it.
    cctv       cold, drained, scan lines, the picture stutters at "fps" (12). "cam": "CAM 07",
               "place": "BLOCK C · CORRIDOR", "clock": "02:47:13" (ticks with the shot)
    bodycam    a wide, curved lens, white type, a blinking REC dot, corner brackets. "unit": "UNIT 14 · KHOI",
               "clock"
    drone      crosshair and flight readouts. "alt": [42, 38] metres over the shot, "heading": 118,
               "turn": degrees a second, "battery": 64
    livestream a LIVE badge, a viewer count and comments rising up the left side. "handle",
               "viewers": [1200000, 2100000] over the shot, "comments": ["name: text", ...],
               "every": 0.7 (seconds between comments), "stop_at": "vo+2" (the comments stop and
               fade: what the stream has just shown silenced them)
    phone      a card on glass at the top: "kind": "message" | "voice" | "call", "from", "text",
               "at" (when it arrives), "len" (a voice note's length, its waveform plays through)
  "alert": {"at": "vo+1", "title": "SERVER ROOM", "text": "BACKUP SYNC COMPLETE", "hold": 0.6}
  is the House delivering bad news: a red-edged glass card drops in, and with "hold" the picture
  freezes for that many seconds as it lands (the signal, instead of a whoosh-zoom).

Verse cards
  {"type": "verse", "verse": "Exod 34:6-7"} freezes the last frame of the shot before it (or the
  still in "bg"), drains its colour and settles it into an LCD grid, then raises the verse on warm
  glass: the whole verse at once, with its reference and KJV. The text is read from
  assets/db/dailygrace.db, the app's own KJV, so it is always word for word; it cannot be typed in.
  Unless the shot gives "dur", it lasts long enough to read slowly (about three words a second,
  8 to 22 seconds); a "vo" (a reading of the verse) lengthens it if needed. Music fades out for it.
  "verse_y": 0.40 is the panel's centre as a fraction of H; "fade_out": 0.6 fades to black at the end.
"""
import json, math, os, re, subprocess, sys, tempfile, zlib
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 48000
FONTS = "C:/Windows/Fonts/"
CAPTION_BOTTOM = 1450          # captions sit above the platform UI at the bottom (a shot's
                               # "cap_bottom": 0.45 moves its caption up, as a fraction of H)
CAPTION_WIDTH = 860            # and clear of the button column on the right
OWN_FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
KJV_DB = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                       "assets", "db", "dailygrace.db"))
GLASS_X, GLASS_W, GLASS_PAD = 80, 820, 38          # glass captions: left-aligned, clear of the buttons
GLASS_TINT = {"house": (14, 26, 38, 55), "outside": (22, 22, 22, 50), "tent": (60, 38, 14, 50)}
GLASS_BLUR, GLASS_DIM = 4, 0.86   # clear glass: the picture shows through, lightly softened;
                                  # a dark halo behind the letters keeps the type readable
GLASS_COLOURS = [(92, 200, 255), (232, 196, 120), (255, 128, 150), (120, 230, 170), (190, 160, 255),
                 (255, 170, 90), (150, 220, 255), (240, 230, 140)]
UPSCALE = 2                    # stills are upscaled once so slow zooms stay sharp


# ---------------------------------------------------------------- timing

def probe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


_kjv = {}


def kjv(ref):
    """'Exod 34:6-7' -> ('EXODUS 34:6\u20137', verse text), from the app's KJV."""
    if ref not in _kjv:
        import sqlite3
        m = re.fullmatch(r"(\w+) (\d+):(\d+)(?:-(\d+))?", ref.strip())
        if not m:
            raise SystemExit(f"bad verse reference: {ref}")
        book, ch, v1 = m.group(1), int(m.group(2)), int(m.group(3))
        v2 = int(m.group(4) or v1)
        db = sqlite3.connect(KJV_DB)
        rows = db.execute("select text from verses where book=? and chapter=? and verse between ? and ? "
                          "order by verse", (book, ch, v1, v2)).fetchall()
        name = db.execute("select book_name from books where book_id=?", (book,)).fetchone()
        db.close()
        if len(rows) != v2 - v1 + 1 or not name:
            raise SystemExit(f"no such verse in the KJV: {ref}")
        disp = f"{name[0].upper()} {ch}:{v1}" + (f"\u2013{v2}" if v2 != v1 else "")
        _kjv[ref] = (disp, " ".join(r[0].strip() for r in rows))
    return _kjv[ref]


def layout(edit, root):
    t = 0.0
    for shot in edit["shots"]:
        vo_len = 0.0
        if shot.get("vo"):
            shot["_vo_path"] = os.path.join(root, shot["vo"])
            vo_len = probe_duration(shot["_vo_path"])
        shot["_vo_len"] = vo_len
        lead = shot.get("vo_at", 0.25)
        if "dur" in shot:
            dur = shot["dur"]
        elif shot.get("type") == "verse":          # long enough to read slowly, about 3 words a second
            words = len(kjv(shot["verse"])[1].split())
            dur = max(min(max(words / 3 + 2.5, 8.0), 22.0), lead + vo_len + shot.get("tail", 1.0))
        else:
            dur = max(shot.get("min", 0.0), lead + vo_len + shot.get("tail", 0.35))
        shot["_t0"], shot["_dur"] = t, dur
        t += dur
    return t


def local_time(shot, value):
    """A time inside a shot: seconds, or 'vo+x' for seconds after its narration starts."""
    if isinstance(value, str) and value.startswith("vo"):
        return shot.get("vo_at", 0.25) + float(value[2:] or 0)
    return float(value)


def global_time(edit, ref):
    m = re.fullmatch(r"([se])(\w+?)([+-][\d.]+)?", ref)
    if not m:
        raise SystemExit(f"bad time reference: {ref}")
    shot = next(s for s in edit["shots"] if str(s["id"]) == m.group(2))
    base = shot["_t0"] if m.group(1) == "s" else shot["_t0"] + shot["_dur"]
    return base + (float(m.group(3)) if m.group(3) else 0.0)


def frame_range(shot):
    return int(round(shot["_t0"] * FPS)), int(round((shot["_t0"] + shot["_dur"]) * FPS))


def ease(p, kind):
    p = min(max(p, 0.0), 1.0)
    if kind == "linear":
        return p
    if kind == "out":
        return 1 - (1 - p) ** 3
    if kind == "in":
        return p ** 3
    return 0.5 - 0.5 * math.cos(math.pi * p)


# ---------------------------------------------------------------- stills, depth, clips

def apply_grade(arr, grade):
    """Colour grade on a float32 RGB array (stills and clips alike)."""
    if grade == "flashforward":              # cold, drained: the prison is the future
        grey = arr.mean(axis=2, keepdims=True)
        return (grey + (arr - grey) * 0.35) * np.array([0.82, 0.90, 1.0], np.float32) * 0.92
    if grade == "title":
        return cv2.GaussianBlur(arr, (0, 0), 14 * UPSCALE / 2) * 0.45
    if grade == "lie":                       # mirrored and washed red: the story told backwards
        arr = np.ascontiguousarray(arr[:, ::-1])
        grey = arr.mean(axis=2, keepdims=True)
        washed = grey * np.array([1.25, 0.42, 0.36], np.float32)
        out = washed * 0.8 + arr * np.array([0.35, 0.12, 0.1], np.float32)
        return (out - 128) * 1.15 + 128 - 6
    return arr


def clip_time(clip_map, vt):
    """Clip time for voice time vt through the anchors; slope 1 outside them."""
    xs = [p[0] for p in clip_map]
    ys = [p[1] for p in clip_map]
    if vt <= xs[0]:
        return ys[0] + (vt - xs[0])
    if vt >= xs[-1]:
        return ys[-1] + (vt - xs[-1])
    return float(np.interp(vt, xs, ys))


class Assets:
    def __init__(self, root):
        self.root = root
        self.stills = {}

    def still(self, name, grade=None):
        key = (name, grade)
        if key not in self.stills:
            img = Image.open(os.path.join(self.root, name)).convert("RGB")
            img = img.resize((img.width * UPSCALE, img.height * UPSCALE), Image.LANCZOS)
            arr = apply_grade(np.asarray(img).astype(np.float32), grade)
            depth = None
            dpath = os.path.join(self.root, "render", "depth",
                                 os.path.splitext(os.path.basename(name))[0] + ".png")
            if grade != "title" and os.path.exists(dpath):
                d = np.asarray(Image.open(dpath)).astype(np.float32) / 65535.0
                d = cv2.resize(d, (img.width, img.height), interpolation=cv2.INTER_CUBIC)
                if grade == "lie":
                    d = np.ascontiguousarray(d[:, ::-1])
                depth = cv2.GaussianBlur(d, (0, 0), 6 * UPSCALE)   # soft edges stretch, not tear
            self.stills[key] = (np.clip(arr, 0, 255).astype(np.uint8), depth,
                                float(np.median(depth)) if depth is not None else 0.5)
        return self.stills[key]

    def clip_for(self, name):
        path = os.path.join(self.root, "clips", os.path.splitext(os.path.basename(name))[0] + ".mp4")
        return path if os.path.exists(path) else None


class ClipReader:
    """Reads an animated clip in order at its own frame rate and blends between neighbouring
    frames, so a 24 fps clip plays smoothly at 30 fps (or slowed down). Holds the last frame."""

    def __init__(self, path):
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                             capture_output=True, text=True, check=True)
        info = json.loads(out.stdout)
        stream = info["streams"][0]
        self.w, self.h = stream["width"], stream["height"]
        num, den = stream["r_frame_rate"].split("/")
        self.fps = float(num) / float(den)
        self.duration = float(info["format"]["duration"])
        self.proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo",
                                      "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL)
        self.index, self.prev, self.cur, self.ended = -1, None, None, False

    def _advance(self):
        raw = self.proc.stdout.read(self.w * self.h * 3)
        if len(raw) < self.w * self.h * 3:
            self.ended = True
            return
        self.prev = self.cur
        self.cur = np.frombuffer(raw, np.uint8).reshape(self.h, self.w, 3).astype(np.float32)
        self.index += 1

    def get(self, fi):
        """The frame at fractional index fi (only ever increasing)."""
        while not self.ended and self.index < math.floor(fi) + 1:
            self._advance()
        if self.ended or self.prev is None:
            return self.cur
        frac = min(max(fi - (self.index - 1), 0.0), 1.0)
        return self.prev + (self.cur - self.prev) * frac


# ---------------------------------------------------------------- camera and effects

GRID_U, GRID_V = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))


def camera(move, p, t):
    if not move:
        return 1.0, 0.5, 0.5, 0.0, 0.0, 0.0
    a, b = move.get("span", [0.0, 1.0])
    q = ease((p - a) / (b - a) if b > a else 1.0, move.get("ease", "inout"))
    z0, z1 = move.get("z", [1.0, 1.0])
    (x0, y0), (x1, y1) = move.get("c", [[0.5, 0.5], [0.5, 0.5]])
    dx = dy = 0.0
    shake = move.get("shake")
    if shake:
        k = t - shake.get("at", 0.0)
        if k >= 0:
            amp = shake.get("amp", 20) * math.exp(-k / shake.get("decay", 0.4))
            dx = amp * math.sin(2 * math.pi * 17 * k)
            dy = amp * 0.7 * math.sin(2 * math.pi * 23 * k + 1.3)
    return z0 + (z1 - z0) * q, x0 + (x1 - x0) * q, y0 + (y1 - y0) * q, dx, dy, q


def parallax_for(layer):
    """How much depth parallax a layer gets: lateral px (x, y) and dolly scale, signed by its move."""
    par = layer.get("par", {})
    if par is False:
        return None
    move = layer.get("move") or {}
    z0, z1 = move.get("z", [1.0, 1.0])
    (x0, y0), (x1, y1) = move.get("c", [[0.5, 0.5], [0.5, 0.5]])
    auto = {"x": 0.0, "y": 0.0, "dolly": 0.0}
    if abs(x1 - x0) > 0.02:
        auto["x"] = 46.0 * math.copysign(1, x1 - x0)
    if abs(y1 - y0) > 0.02:
        auto["y"] = 46.0 * math.copysign(1, y1 - y0)
    if abs(z1 - z0) > 0.02:
        auto["dolly"] = 0.07 * math.copysign(1, z1 - z0)
    if not any(auto.values()):
        auto["x"] = 28.0                     # a still shot still breathes a little
    auto.update(par)
    return auto


def noise(t, seed):
    """Smooth flicker in about -1..1 from a few unrelated sines."""
    return (0.5 * math.sin(t * 9.1 + seed) + 0.3 * math.sin(t * 17.3 + seed * 2.1)
            + 0.2 * math.sin(t * 31.7 + seed * 3.7))


class Particles:
    def __init__(self, spec, seed):
        rng = np.random.default_rng(seed)
        n = spec.get("n", 60)
        x0, y0, x1, y1 = spec.get("region", [0, 0, 1, 1])
        self.box = (x0 * W, y0 * H, x1 * W, y1 * H)
        self.pos = np.column_stack([rng.uniform(self.box[0], self.box[2], n),
                                    rng.uniform(self.box[1], self.box[3], n)])
        (vx0, vx1), (vy0, vy1) = spec.get("vel", [[-5, 5], [-5, 5]])
        self.vel = np.column_stack([rng.uniform(vx0, vx1, n), rng.uniform(vy0, vy1, n)])
        self.size = rng.uniform(*spec.get("size", [1.0, 2.5]), n)
        self.alpha = rng.uniform(*spec.get("alpha", [0.2, 0.6]), n)
        self.phase = rng.uniform(0, 2 * math.pi, n)
        self.twinkle = spec.get("twinkle", 0.5)
        self.rate = spec.get("rate", 0.8)        # twinkles per second
        self.color = np.array(spec.get("color", [255, 245, 225]), np.float32)
        self.sprites = {}

    def sprite(self, sigma):
        key = round(sigma * 4) / 4
        if key not in self.sprites:
            r = int(math.ceil(key * 3)) + 1
            yy, xx = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
            self.sprites[key] = np.exp(-(xx ** 2 + yy ** 2) / (2 * key ** 2))[..., None]
        return self.sprites[key]

    def draw(self, frame, t):
        bx0, by0, bx1, by1 = self.box
        bw, bh = max(bx1 - bx0, 1), max(by1 - by0, 1)
        wob = np.column_stack([np.sin(t * 0.9 + self.phase), np.cos(t * 0.7 + self.phase)]) * 6
        p = self.pos + self.vel * t + wob
        p[:, 0] = bx0 + (p[:, 0] - bx0) % bw
        p[:, 1] = by0 + (p[:, 1] - by0) % bh
        edge = np.minimum.reduce([(p[:, 0] - bx0) / bw, (bx1 - p[:, 0]) / bw,
                                  (p[:, 1] - by0) / bh, (by1 - p[:, 1]) / bh])
        fade = np.clip(edge / 0.12, 0, 1)
        tw = 1 - self.twinkle * (0.5 + 0.5 * np.sin(t * 2 * math.pi * self.rate + self.phase * 3))
        for (x, y), a, s in zip(p, self.alpha * fade * tw, self.size):
            if a < 0.01:
                continue
            spr = self.sprite(s)
            r = spr.shape[0] // 2
            xi, yi = int(x), int(y)
            ya, yb, xa, xb = yi - r, yi + r + 1, xi - r, xi + r + 1
            if ya < 0 or xa < 0 or yb > H or xb > W:
                continue
            frame[ya:yb, xa:xb] += spr * (self.color * a)


class Effects:
    """The fx list of one layer: warps (haze, drift) feed the remap; light and particles go on top."""

    def __init__(self, specs, seed):
        self.particles, self.flickers, self.haze, self.drift = [], [], [], []
        for i, spec in enumerate(specs or []):
            kind = spec["type"]
            if kind == "particles":
                self.particles.append(Particles(spec, seed * 31 + i))
            elif kind == "flicker":
                cx, cy = spec["at"]
                r = spec.get("radius", 0.4) * H
                mask = np.exp(-(((GRID_U - cx * W) ** 2 + (GRID_V - cy * H) ** 2) / (r * r)))
                tint = np.array(spec.get("color", [255, 190, 110]), np.float32) / 255.0
                self.flickers.append((mask[..., None] * tint, spec.get("amount", 0.12), seed + i * 7.3))
            elif kind == "haze":
                y0, y1 = spec.get("band", [0.6, 1.0])
                band = np.clip(np.minimum((GRID_V / H - y0) / 0.08, (y1 - GRID_V / H) / 0.08), 0, 1)
                self.haze.append((band, spec.get("amp", 1.5), spec.get("speed", 2.0)))
            elif kind == "drift":
                self.drift.append((spec.get("max_depth", 0.15), spec.get("speed", 6.0)))

    def warp(self, mx, my, depth_view, s, t):
        for band, amp, speed in self.haze:
            mx += (amp / s) * band * np.sin(GRID_V * 0.045 + t * speed * 2 * math.pi)
            my += (amp * 0.5 / s) * band * np.sin(GRID_U * 0.03 + t * speed * 1.3 * 2 * math.pi)
        for max_depth, speed in self.drift:
            if depth_view is not None:
                far = np.clip((max_depth - depth_view) / max(max_depth, 1e-3) * 3, 0, 1)
                mx -= (speed * t / s) * far

    def light(self, frame, t):
        for mask, amount, seed in self.flickers:
            frame *= 1 + amount * noise(t, seed) * mask
        for parts in self.particles:
            parts.draw(frame, t)


def render_layer(assets, layer, lt, l_len, state):
    """One frame of a picture layer as float32 RGB (H, W, 3)."""
    move = layer.get("move")
    z, cx, cy, sdx, sdy, q = camera(move, lt / l_len, lt)
    clip_path = None
    if not layer.get("still_only"):
        clip_path = assets.clip_for(layer["img"])
    if clip_path:
        if ("clip", clip_path) not in state:
            state[("clip", clip_path)] = ClipReader(clip_path)
        reader = state[("clip", clip_path)]
        if "_clip_vo" in layer:              # a lip-sync clip retimed to the recording
            src = reader.get(max(clip_time(layer["clip_map"], lt - layer["_clip_vo"]), 0.0) * reader.fps)
        elif "_clip_offset" in layer:        # a lip-sync clip: starts with its voice, real speed
            src = reader.get(max(lt - layer["_clip_offset"], 0.0) * reader.fps)
        else:
            speed = 1.0                      # slow a short clip to fill its shot (up to ~1.67x)
            if l_len > reader.duration and reader.duration / l_len >= 0.6:
                speed = reader.duration / l_len
            if "clip_speed" in layer:        # or play it faster to fit a short shot
                speed = layer["clip_speed"]
            src = reader.get(lt * reader.fps * speed)
        sharp = cv2.GaussianBlur(src, (0, 0), 1.2)
        src = np.clip(apply_grade(cv2.addWeighted(src, 1.6, sharp, -0.6, 0), layer.get("grade")),
                      0, 255).astype(np.uint8)
        depth, focus, par = None, 0.5, None
    else:
        src, depth, focus = assets.still(layer["img"], layer.get("grade"))
        par = parallax_for(layer) if depth is not None else None
    h, w = src.shape[:2]
    if par:
        z *= 1.07                            # room for near things to slide without showing an edge
    s = max(W / w, H / h) * z
    vw, vh = W / s, H / s
    x0 = min(max(cx * w - vw / 2 + sdx / s, 0), w - vw)
    y0 = min(max(cy * h - vh / 2 + sdy / s, 0), h - vh)
    mx = GRID_U / s + x0
    my = GRID_V / s + y0
    key = ("fx", layer["img"], str(layer.get("from", 0)))
    if key not in state:
        state[key] = Effects(layer.get("fx"), zlib.crc32(layer["img"].encode()) % 1000)
    fx = state[key]
    depth_view = None
    if depth is not None:
        depth_view = cv2.remap(depth, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if par:
        rel = (depth_view - focus) * 2 * (q - 0.5)
        mx += (par["x"] / s) * rel - (GRID_U - W / 2) / s * par["dolly"] * rel
        my += (par["y"] / s) * rel - (GRID_V - H / 2) / s * par["dolly"] * rel
    if not clip_path:
        fx.warp(mx, my, depth_view, s, lt)
    frame = cv2.remap(src, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    if not clip_path:
        fx.light(frame, lt)
    return frame


# ---------------------------------------------------------------- text

def font(name, size, weight=None):
    """A font from tools/microdramas/fonts, else from Windows; weight sets a variable font's weight."""
    own = os.path.join(OWN_FONTS, name)
    fnt = ImageFont.truetype(own if os.path.exists(own) else FONTS + name, size)
    if weight is not None:
        axes = fnt.get_variation_axes()
        fnt.set_variation_by_axes([min(max(size, a["minimum"]), a["maximum"]) if a["name"] == b"Optical size"
                                   else weight for a in axes])
    return fnt


def wrap(draw, text, fnt, width):
    lines, line = [], ""
    for word in text.split(" "):
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def curly(text):
    out, opened = [], False
    for ch in text:
        if ch == '"':
            out.append("\u201d" if opened else "\u201c")
            opened = not opened
        elif ch == "'":
            out.append("\u2019")
        else:
            out.append(ch)
    return "".join(out)


def text_block(rows, width=W, pad=40):
    """rows: (text, font, fill, stroke, line_gap). Returns an RGBA image with a soft shadow."""
    scratch = ImageDraw.Draw(Image.new("L", (1, 1)))
    laid, height = [], pad
    for text, fnt, fill, stroke, gap in rows:
        for line in wrap(scratch, text, fnt, CAPTION_WIDTH):
            box = scratch.textbbox((0, 0), line, font=fnt, stroke_width=stroke)
            laid.append((line, fnt, fill, stroke, height - box[1]))
            height += box[3] - box[1] + gap
    height += pad
    shadow = Image.new("L", (width, height), 0)
    sd = ImageDraw.Draw(shadow)
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for line, fnt, fill, stroke, y in laid:
        x = (width - scratch.textlength(line, font=fnt)) / 2
        sd.text((x, y + 6), line, font=fnt, fill=200, stroke_width=stroke + 4)
        d.text((x, y), line, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=(10, 8, 6))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    base = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    base.putalpha(shadow)
    return Image.alpha_composite(base, img)


def caption_image(cap):
    main, sub = cap, None
    if " · " in cap:
        main, sub = cap.split(" · ", 1)
    main = curly(main)
    quoted = main.startswith("\u201c")
    rows = [(main, font("georgiaz.ttf" if quoted else "segoeuib.ttf", 64 if quoted else 68),
             (255, 244, 220) if quoted else (255, 255, 255), 5, 10)]
    if sub:
        rows.append((curly(sub), font("georgiaz.ttf", 46), (240, 205, 120), 5, 0))
    return text_block(rows)


def title_image(title, sub):
    size = 190
    big = font("TrajanPro-Bold.otf", size)
    scratch = ImageDraw.Draw(Image.new("L", (1, 1)))
    while scratch.textlength(title, font=big) > CAPTION_WIDTH:     # text_block wraps at this width
        size -= 6
        big = font("TrajanPro-Bold.otf", size)
    return text_block([(title, big, (255, 250, 240), 6, 26),
                       (curly(sub), font("AGaramondPro-Italic.otf", 80), (236, 199, 110), 4, 0)])


def card_image(lines):
    rows = []
    for item in lines:
        rows.append((curly(item["text"]), font(item.get("font", "segoeuib.ttf"), item.get("size", 60)),
                     tuple(item.get("color", [255, 255, 255])), 0, item.get("gap", 24)))
    return text_block(rows)


def rgba(img):
    return np.asarray(img).astype(np.float32)


def word_times(shot, words):
    """When each word of a glass caption lights up (shot-local seconds), or None for all at once."""
    vo_at = shot.get("vo_at", 0.25)
    if "cap_words" in shot:
        if len(shot["cap_words"]) != len(words):
            raise SystemExit(f"shot {shot['id']}: cap_words has {len(shot['cap_words'])} times "
                             f"for {len(words)} words")
        return [vo_at + float(t) for t in shot["cap_words"]]
    if shot.get("cap_light", True) is False or not shot.get("_vo_len"):
        return None
    if shot.get("_cap_words") and len(shot["_cap_words"]) == len(words):   # heard by time_words.py
        return [vo_at + float(t) for t in shot["_cap_words"]]
    weights = [len(w) + 2 for w in words]            # longer words take longer to say
    span, total, t, out = shot["_vo_len"] * 0.92, sum(weights), vo_at, []
    for w in weights:
        out.append(t)
        t += span * w / total
    return out


def lcd_grid(w, h, strength=1.0):
    """Sub-pixel stripes and faint scan lines, as an RGBA image: the 'LCD' in the glass."""
    tex = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(tex)
    for x in range(w):
        td.line([(x, 0), (x, h)], fill=((255, 60, 60), (60, 255, 90), (70, 110, 255))[x % 3] + (int(7 * strength),))
    for y in range(0, h, 4):
        td.line([(0, y), (w, y)], fill=(0, 0, 0, int(26 * strength)))
    return tex


def glass_layers(w, h, tint, radius=26, accent=None):
    """The fixed parts of a glass panel: skin (tint, LCD grid, top light, edge) as RGBA, the rounded
    mask, and a soft shadow (RGBA, `pad` larger on every side)."""
    skin = Image.alpha_composite(Image.new("RGBA", (w, h), tint), lcd_grid(w, h))
    hi = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hi)
    for y in range(int(h * 0.45)):
        hd.line([(0, y), (w, y)], fill=(255, 255, 255, int(30 * (1 - y / (h * 0.45)))))
    skin = Image.alpha_composite(skin, hi)
    ed = ImageDraw.Draw(skin)
    ed.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, outline=(255, 255, 255, 58), width=2)
    ed.line([(radius, 1), (w - radius, 1)], fill=(255, 255, 255, 120), width=1)
    if accent:
        ed.rounded_rectangle([0, 18, 5, h - 18], radius=3, fill=tuple(accent) + (255,))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    pad = 60
    sh = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(sh).rounded_rectangle([pad + 6, pad, pad + w + 6, pad + h], radius=radius, fill=60)
    sh = sh.filter(ImageFilter.GaussianBlur(26))
    shadow = np.zeros((h + 2 * pad, w + 2 * pad, 4), np.float32)
    shadow[..., 3] = np.asarray(sh).astype(np.float32)
    return rgba(skin), (np.asarray(mask).astype(np.float32) / 255.0)[..., None], shadow, pad


def with_halo(*imgs, strength=0.62):
    """Put a soft dark halo, taken from the first image's letters, under every image (PIL RGBA), so
    type reads on clear glass over a bright picture. One halo for all keeps dim/lit swaps seamless."""
    halo = imgs[0].getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(7))
    halo = halo.point(lambda v: int(v * strength))
    base = Image.new("RGBA", imgs[0].size, (0, 0, 0, 0))
    base.putalpha(halo)
    return [Image.alpha_composite(base, img) for img in imgs]


def glass_pane(frame, x, y, w, h, skin, sigma=GLASS_BLUR, dim=GLASS_DIM):
    """The picture behind (x, y, w, h), lightly softened and tinted (a float array of that size)."""
    pane = cv2.GaussianBlur(frame[y:y + h, x:x + w], (0, 0), sigma) * dim
    sa = skin[..., 3:4] / 255.0
    return pane * (1 - sa) + skin[..., :3] * sa


class GlassCaption:
    """A caption on frosted, tinted LCD glass. The panel blurs whatever is behind it on every frame,
    so it changes with the scene's light; words light up as they are spoken."""

    def __init__(self, edit, index):
        shot = edit["shots"][index]
        main, ref = shot["cap"], None
        if " · " in main:
            main, ref = main.split(" · ", 1)
        words = curly(main).split()
        speaker, lang = shot.get("speaker"), shot.get("lang")
        colour = tuple(edit.get("speakers", {}).get(speaker, ())) or \
            GLASS_COLOURS[zlib.crc32((speaker or "").encode()) % len(GLASS_COLOURS)]
        body, mono = font("Inter.ttf", 50, 600), font("PlexMono-SemiBold.ttf", 25)
        scratch = ImageDraw.Draw(Image.new("L", (1, 1)))
        lines, line = [], []
        for w in words:
            if line and scratch.textlength(" ".join(line + [w]), font=body) > GLASS_W - 2 * GLASS_PAD:
                lines.append(line)
                line = []
            line.append(w)
        lines.append(line)
        chips = bool(speaker or lang)
        line_h, y_text = 66, 30 + (62 if chips else 6)
        w, h = GLASS_W, y_text + line_h * len(lines) + (44 if ref else 0) + 24
        self.w, self.h = w, h

        self.skin, self.mask, self.shadow, self.pad = glass_layers(
            w, h, GLASS_TINT[shot.get("world", edit.get("world", "house"))], accent=colour)

        # the type: everything drawn twice, waiting (half bright) and lit, so words can light in turn
        dim, lit = (Image.new("RGBA", (w, h), (0, 0, 0, 0)) for _ in range(2))
        for img in (dim, lit):
            d = ImageDraw.Draw(img)
            x = GLASS_PAD
            for label, filled in ((speaker, True), (f"{lang} \u2192 EN" if lang else None, False)):
                if not label:
                    continue
                tw = sum(d.textlength(c, font=mono) + 3 for c in label) - 3
                box = [x, 30, x + tw + 28, 70]
                if filled:
                    d.rounded_rectangle(box, radius=10, fill=colour + (235,))
                else:
                    d.rounded_rectangle(box, radius=10, outline=(255, 255, 255, 120), width=2)
                cx = x + 14
                for c in label:
                    d.text((cx, 36), c, font=mono, fill=(12, 14, 18, 255) if filled else (235, 240, 245, 230))
                    cx += d.textlength(c, font=mono) + 3
                x = box[2] + 12
            if ref:
                cx, ry = GLASS_PAD, y_text + line_h * len(lines) + 8
                for c in curly(ref).upper():
                    d.text((cx, ry), c, font=mono, fill=(240, 200, 130, 255))
                    cx += d.textlength(c, font=mono) + 4
        self.boxes = []
        dd, ld = ImageDraw.Draw(dim), ImageDraw.Draw(lit)
        y = y_text
        for line in lines:
            x = GLASS_PAD
            for word in line:
                wl = ld.textlength(word, font=body)
                dd.text((x, y), word, font=body, fill=(255, 255, 255, 165))
                ld.text((x, y), word, font=body, fill=(255, 255, 255, 255))
                self.boxes.append((int(x) - 2, y, int(x + wl) + 3, y + line_h))
                x += wl + ld.textlength(" ", font=body)
            y += line_h
        lit, dim = with_halo(lit, dim)
        self.dim, self.lit, self.colour = rgba(dim), rgba(lit), np.array(colour, np.float32)

        self.times = word_times(shot, words)
        self.c0 = local_time(shot, shot.get("cap_at", "vo+0"))
        prev = edit["shots"][index - 1] if index > 0 else {}
        self.held = bool(speaker) and bool(prev.get("cap")) and prev.get("speaker") == speaker \
            and "cap_at" not in shot
        if self.held:                                  # same speaker: the panel stays up
            self.c0 = 0.0
        self.bottom = int(shot["cap_bottom"] * H) if "cap_bottom" in shot else CAPTION_BOTTOM

    def text_at(self, lt):
        if self.times is None:
            return self.lit
        out = self.dim.copy()
        n = sum(1 for t in self.times if t <= lt)
        for x0, y0, x1, y1 in self.boxes[:n]:
            out[y0:y1, x0:x1] = self.lit[y0:y1, x0:x1]
        if 0 < n and lt < self.times[-1] + 0.6:        # a line in the speaker's colour under the word
            x0, y0, x1, y1 = self.boxes[n - 1]
            out[y0 + 59:y0 + 63, x0 + 2:x1 - 3, :3] = self.colour
            out[y0 + 59:y0 + 63, x0 + 2:x1 - 3, 3] = 255
        return out

    def draw(self, frame, lt):
        if lt < self.c0:
            return
        a = 1.0 if self.held else ease(min((lt - self.c0) / 0.2, 1.0), "out")
        x, y = GLASS_X, self.bottom - self.h + int(round(12 * (1 - a)))
        overlay(frame, self.shadow, x - self.pad, y - self.pad + 18, a)
        region = frame[y:y + self.h, x:x + self.w]
        pane = glass_pane(frame, x, y, self.w, self.h, self.skin)
        text = self.text_at(lt)
        ta = text[..., 3:4] / 255.0
        pane = pane * (1 - ta) + text[..., :3] * ta
        m = self.mask * a
        frame[y:y + self.h, x:x + self.w] = region * (1 - m) + pane * m


class VerseCard:
    """The episode's last word: the frozen frame drains and settles into the LCD grid, and the KJV
    verse rises on warm glass, whole, with its reference."""
    DRAIN, RISE_AT, RISE = 0.6, 0.45, 0.7

    def __init__(self, shot):
        disp, verse = kjv(shot["verse"])
        size, line_h = 46, 62
        scratch = ImageDraw.Draw(Image.new("L", (1, 1)))
        inner = GLASS_W - 2 * 55
        while True:
            body = font("Inter.ttf", size, 400)
            lines = wrap(scratch, "\u201c" + verse + "\u201d", body, inner)
            if len(lines) <= 10 or size <= 38:
                break
            size, line_h = size - 4, line_h - 5
        mono = font("PlexMono-SemiBold.ttf", 26)
        w, h = GLASS_W, 58 + line_h * len(lines) + 92
        self.w, self.h = w, h
        self.skin, self.mask, self.shadow, self.pad = glass_layers(w, h, (90, 58, 20, 70), radius=30)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        y = 52
        for line in lines:
            d.text(((w - d.textlength(line, font=body)) / 2, y), line, font=body, fill=(255, 244, 222, 255))
            y += line_h
        label = f"{disp}  \u00b7  KJV"
        tw = sum(d.textlength(c, font=mono) + 4 for c in label) - 4
        cx = (w - tw) / 2
        for c in label:
            d.text((cx, y + 24), c, font=mono, fill=(240, 200, 130, 255))
            cx += d.textlength(c, font=mono) + 4
        self.text = rgba(with_halo(img)[0])
        centre = int(shot.get("verse_y", 0.40) * H)
        self.top = min(max(centre - h // 2, 250), CAPTION_BOTTOM - h)
        tex = np.asarray(lcd_grid(W, H, 2.2)).astype(np.float32)
        self.grid_rgb, self.grid_a = tex[..., :3], tex[..., 3:4] / 255.0
        self.fade_out, self.dur = shot.get("fade_out", 0.0), shot["_dur"]
        self.settled = None

    def backdrop(self, base, lt):
        """The frozen frame, draining to a third of its colour and settling into the grid."""
        if self.settled is not None and lt >= self.DRAIN:
            return self.settled.copy()
        k = ease(min(lt / self.DRAIN, 1.0), "out")
        grey = base.mean(axis=2, keepdims=True)
        out = (grey + (base - grey) * (1 - 0.65 * k)) * (1 - 0.45 * k)
        a = self.grid_a * k
        out = out * (1 - a) + self.grid_rgb * a
        if k >= 1.0:
            self.settled = out
            return out.copy()
        return out

    def frame(self, base, lt):
        frame = self.backdrop(base, lt)
        r = (lt - self.RISE_AT) / self.RISE
        if r > 0:
            a = ease(min(r, 1.0), "out")
            x, y = GLASS_X, self.top + int(round(20 * (1 - a)))
            overlay(frame, self.shadow, x - self.pad, y - self.pad + 18, a)
            region = frame[y:y + self.h, x:x + self.w]
            pane = glass_pane(frame, x, y, self.w, self.h, self.skin, 6)
            ta = self.text[..., 3:4] / 255.0
            pane = pane * (1 - ta) + self.text[..., :3] * ta
            m = self.mask * a
            frame[y:y + self.h, x:x + self.w] = region * (1 - m) + pane * m
        if self.fade_out and lt > self.dur - self.fade_out:
            frame *= max(0.0, (self.dur - lt) / self.fade_out)
        return frame


def overlay(frame, over, x, y, alpha=1.0):
    """Alpha-blend an RGBA float array onto the frame at (x, y), clipped to the frame."""
    h, w = over.shape[:2]
    xa, ya = max(x, 0), max(y, 0)
    xb, yb = min(x + w, W), min(y + h, H)
    if xb <= xa or yb <= ya:
        return
    o = over[ya - y:yb - y, xa - x:xb - x]
    a = o[..., 3:4] / 255.0 * alpha
    frame[ya:yb, xa:xb] = frame[ya:yb, xa:xb] * (1 - a) + o[..., :3] * a


# ---------------------------------------------------------------- shots (one worker each)

def vignette():
    r = np.sqrt(((GRID_U - W / 2) / (W * 0.62)) ** 2 + ((GRID_V - H / 2) / (H * 0.62)) ** 2)
    dark = np.clip((r - 0.55) / 0.6, 0, 1) ** 1.6 * (150 / 255)
    return (1 - dark)[..., None].astype(np.float32)


_labels = {}


def mono_label(text, size=28, fill=(120, 230, 255, 235), tracking=3, name="PlexMono-SemiBold.ttf"):
    """A line of tracked type as an RGBA float array (cached: clocks and counters repeat).

    A soft dark halo sits behind the letters so they read on a bright picture too."""
    key = (text, size, fill, tracking, name)
    if key not in _labels:
        fnt = font(name, size, 600 if name == "Inter.ttf" else None)
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        pad = 6
        w = int(sum(d0.textlength(c, font=fnt) + tracking for c in text)) + 4 + 2 * pad
        img = Image.new("RGBA", (max(w, 1), int(size * 1.4) + 2 * pad), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        x = pad
        for c in text:
            d.text((x, pad), c, font=fnt, fill=fill)
            x += d.textlength(c, font=fnt) + tracking
        halo = img.getchannel("A").filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(4))
        halo = halo.point(lambda v: int(v * 0.55))
        base = Image.new("RGBA", img.size, (0, 0, 0, 0))
        base.putalpha(halo)
        _labels[key] = rgba(Image.alpha_composite(base, img))
    return _labels[key]


def overlay_label(frame, label, x, y, alpha=1.0):
    """Place a mono_label so its letters, not its halo margin, start at (x, y)."""
    overlay(frame, label, x - 6, y - 6, alpha)


def tick_clock(start, seconds):
    h, m, sec = (int(x) for x in start.split(":"))
    t = h * 3600 + m * 60 + sec + int(seconds)
    return f"{t // 3600 % 24:02}:{t // 60 % 60:02}:{t % 60:02}"


def compact(n):
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1000:.0f}K"
    return f"{int(n):,}"


class Card:
    """A glass card at the top of the frame: a phone notification, a voice note, a call, or an alert."""

    def __init__(self, title, text, accent, kind="message", length=0.0, y=300):
        body = font("Inter.ttf", 44, 700 if kind == "alert" else 600)
        scratch = ImageDraw.Draw(Image.new("L", (1, 1)))
        lines = wrap(scratch, curly(text), body, GLASS_W - 2 * GLASS_PAD) if text else []
        extra = {"voice": 70, "call": 110}.get(kind, 0)
        w, h = GLASS_W, 34 + 40 + 56 * len(lines) + extra + 26
        self.w, self.h, self.y, self.kind, self.length = w, h, y, kind, length
        self.skin, self.mask, self.shadow, self.pad = glass_layers(
            w, h, (40, 8, 10, 85) if kind == "alert" else (14, 22, 32, 65), radius=22, accent=accent)
        img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        mono = font("PlexMono-SemiBold.ttf", 26)
        x = GLASS_PAD
        for c in title.upper():
            d.text((x, 32), c, font=mono, fill=tuple(accent) + (255,))
            x += d.textlength(c, font=mono) + 4
        y0 = 74
        for line in lines:
            d.text((GLASS_PAD, y0), line, font=body, fill=(255, 255, 255, 255))
            y0 += 56
        if kind == "call":
            for cx, col in ((GLASS_PAD + 40, (235, 70, 70)), (w - GLASS_PAD - 40, (60, 200, 110))):
                d.ellipse([cx - 36, y0 + 14, cx + 36, y0 + 86], fill=col + (255,))
        self.text = rgba(with_halo(img)[0])
        self.wave_y = y0 + 10
        rng = np.random.default_rng(len(title) + len(text))
        self.bars = (0.25 + 0.75 * rng.random(46)) * 40

    def draw(self, frame, t_in):
        """t_in: seconds since the card arrived."""
        if t_in < 0:
            return
        a = ease(min(t_in / 0.25, 1.0), "out")
        x, y = GLASS_X, self.y - int(round(24 * (1 - a)))
        overlay(frame, self.shadow, x - self.pad, y - self.pad + 18, a)
        region = frame[y:y + self.h, x:x + self.w]
        pane = glass_pane(frame, x, y, self.w, self.h, self.skin)
        ta = self.text[..., 3:4] / 255.0
        pane = pane * (1 - ta) + self.text[..., :3] * ta
        if self.kind == "voice":                   # the waveform plays through as the note is heard
            done = min(max(t_in / self.length, 0.0), 1.0) if self.length else 0.0
            for i, bh in enumerate(self.bars):
                bx = GLASS_PAD + i * 15
                lit = i / len(self.bars) < done
                col = np.array((255, 255, 255) if lit else (140, 150, 160), np.float32)
                y0, y1 = int(self.wave_y + 25 - bh / 2), int(self.wave_y + 25 + bh / 2)
                pane[y0:y1, bx:bx + 8] = pane[y0:y1, bx:bx + 8] * 0.1 + col * 0.9
        m = self.mask * a
        frame[y:y + self.h, x:x + self.w] = region * (1 - m) + pane * m


class Lens:
    """How one of the House's machines sees the shot: a grade on the picture and its readouts."""
    CYAN = (120, 230, 255, 235)

    def __init__(self, shot):
        self.spec, self.shot = shot["lens"], shot
        self.kind = self.spec["type"]
        if self.kind not in ("cctv", "bodycam", "drone", "livestream", "phone"):
            raise SystemExit(f"shot {shot['id']}: unknown lens {self.kind}")
        self.dur = shot["_dur"]
        if self.kind == "cctv":
            rows = np.ones((H, 1, 1), np.float32)
            rows[::3] = 0.9
            self.scan = rows
        if self.kind == "bodycam":                 # barrel distortion, zoomed so no corner goes empty
            k = self.spec.get("curve", 0.12)
            nx, ny = (GRID_U - W / 2) / (W / 2), (GRID_V - H / 2) / (W / 2)
            r2 = nx * nx + ny * ny
            scale = (1 + k * r2) / (1 + k * (1 + (H / W) ** 2))
            self.map_x = (W / 2 + nx * scale * (W / 2)).astype(np.float32)
            self.map_y = (H / 2 + ny * scale * (W / 2)).astype(np.float32)
        if self.kind == "phone":
            sp = self.spec
            self.card = Card(sp.get("from", "UNKNOWN NUMBER"), sp.get("text", ""), (92, 200, 255),
                             kind=sp.get("kind", "message"), length=float(sp.get("len", 0)))
            self.at = local_time(shot, sp.get("at", 0))
        if self.kind == "livestream":
            sp = self.spec
            self.comments = []
            for c in sp.get("comments", []):
                who, _, what = c.partition(": ")
                self.comments.append((mono_label(who, 22, (190, 200, 210, 230), 1),
                                      mono_label(curly(what), 30, (255, 255, 255, 245), 0, "Inter.ttf")))
            self.every = sp.get("every", 0.7)
            self.stop = local_time(shot, sp["stop_at"]) if "stop_at" in sp else None

    def picture_time(self, lt):
        if self.kind == "cctv":
            fps = self.spec.get("fps", 12)
            # a shot can start a hair before its first frame (lt slightly negative): rounding that
            # down would ask a clip for a frame before its first one, so never go below zero
            return max(math.floor(lt * fps) / fps, 0.0)
        return lt

    def grade(self, frame):
        if self.kind == "cctv":
            grey = frame.mean(axis=2, keepdims=True)
            out = (grey + (frame - grey) * 0.25) * np.array([0.82, 0.98, 1.06], np.float32)
            return ((out - 128) * 1.12 + 128) * self.scan
        if self.kind == "bodycam":
            out = cv2.remap(frame, self.map_x, self.map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            grey = out.mean(axis=2, keepdims=True)
            return (grey + (out - grey) * 1.12 - 128) * 1.08 + 128
        if self.kind == "drone":
            grey = frame.mean(axis=2, keepdims=True)
            return grey + (frame - grey) * 1.1
        return frame

    def corners(self, frame, colour, top=250, bottom=1480, inset=60, arm=70, width=4):
        col = np.array(colour[:3], np.float32)
        a = colour[3] / 255.0
        for x, y, dx, dy in ((inset, top, 1, 1), (W - inset, top, -1, 1),
                             (inset, bottom, 1, -1), (W - inset, bottom, -1, -1)):
            xs = sorted((x, x + arm * dx))
            ys = sorted((y, y + arm * dy))
            frame[y - width // 2:y + width // 2, xs[0]:xs[1]] = frame[y - width // 2:y + width // 2, xs[0]:xs[1]] * (1 - a) + col * a
            frame[ys[0]:ys[1], x - width // 2:x + width // 2] = frame[ys[0]:ys[1], x - width // 2:x + width // 2] * (1 - a) + col * a

    def dot(self, frame, cx, cy, r, colour):
        yy, xx = np.ogrid[cy - r:cy + r, cx - r:cx + r]
        inside = ((xx - cx) ** 2 + (yy - cy) ** 2 <= r * r)[..., None]
        patch = frame[cy - r:cy + r, cx - r:cx + r]
        frame[cy - r:cy + r, cx - r:cx + r] = np.where(inside, np.array(colour, np.float32), patch)

    def draw(self, frame, lt):
        sp, C = self.spec, self.CYAN
        if self.kind == "cctv":
            overlay_label(frame, mono_label(sp.get("cam", "CAM 07"), fill=C), 80, 262)
            if "clock" in sp:
                lab = mono_label(tick_clock(sp["clock"], lt), fill=C)
                overlay_label(frame, lab, W - 170 - lab.shape[1], 262)
            if "place" in sp:
                overlay_label(frame, mono_label(sp["place"], 24, (200, 240, 255, 200)), 80, 1468)
        elif self.kind == "bodycam":                # white type, as on real body cameras
            C = (245, 248, 250, 240)
            self.corners(frame, C)
            if int(lt * 2) % 2 == 0:
                self.dot(frame, 104, 300, 12, (255, 70, 70))
            overlay_label(frame, mono_label("REC", fill=C), 128, 282)
            overlay_label(frame, mono_label(sp.get("unit", "UNIT 14"), fill=C), 230, 282)
            if "clock" in sp:
                overlay_label(frame, mono_label(tick_clock(sp["clock"], lt), 26, (225, 230, 235, 220)), 92, 326)
        elif self.kind == "drone":
            white = (240, 248, 255, 230)
            p = min(lt / max(self.dur, 0.01), 1.0)
            alt = sp.get("alt", [42, 42])
            altitude = alt[0] + (alt[-1] - alt[0]) * p
            heading = (sp.get("heading", 118) + sp.get("turn", 0) * lt) % 360
            overlay_label(frame, mono_label(f"ALT {altitude:5.1f} M", fill=white), 80, 262)
            rec = mono_label(f"REC {int(lt) // 60:02}:{int(lt) % 60:02}", fill=white)
            overlay_label(frame, rec, W - 170 - rec.shape[1], 262)
            overlay_label(frame, mono_label(f"HDG {heading:03.0f}\u00b0   BAT {sp.get('battery', 64)}%", 24,
                                      (220, 235, 245, 210)), 80, 1468)
            cx, cy, col = W // 2, H // 2 - 100, np.array(white[:3], np.float32)
            arms = ((cx - 60, cx - 18, cy - 1, cy + 2), (cx + 18, cx + 60, cy - 1, cy + 2),
                    (cx - 1, cx + 2, cy - 60, cy - 18), (cx - 1, cx + 2, cy + 18, cy + 60))
            for x0, x1, y0, y1 in arms:            # a dark outline first, so the cross shows on sky or sand
                frame[y0 - 2:y1 + 2, x0 - 2:x1 + 2] *= 0.45
            for x0, x1, y0, y1 in arms:
                frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * 0.2 + col * 0.8
        elif self.kind == "livestream":
            v = sp.get("viewers", [0, 0])
            viewers = v[0] + (v[-1] - v[0]) * min(lt / max(self.dur, 0.01), 1.0)
            pill = Image.new("RGBA", (96, 44), (0, 0, 0, 0))
            ImageDraw.Draw(pill).rounded_rectangle([0, 0, 95, 43], radius=8, fill=(230, 40, 60, 240))
            overlay(frame, rgba(pill), 80, 256)
            overlay_label(frame, mono_label("LIVE", 26, (255, 255, 255, 255)), 94, 262)
            overlay_label(frame, mono_label(f"{compact(viewers)} WATCHING", 26, (255, 255, 255, 235), 2), 192, 262)
            if "handle" in sp:
                overlay_label(frame, mono_label(sp["handle"], 24, (230, 235, 240, 220), 1), 80, 316)
            n_total = len(self.comments)
            if n_total:
                now = lt if self.stop is None else min(lt, self.stop)
                shown = min(int(now / self.every) + 1, n_total)
                fade = 1.0 if self.stop is None or lt < self.stop else max(0.0, 1 - (lt - self.stop) / 1.0)
                y = 1230
                for i in range(shown - 1, max(shown - 6, -1), -1):
                    who, what = self.comments[i]
                    age = now - i * self.every
                    rise = ease(min(age / 0.3, 1.0), "out")
                    alpha = fade * rise * (1.0 - 0.15 * (shown - 1 - i))
                    y -= what.shape[0] + who.shape[0] - 10
                    yy = y + int(20 * (1 - rise))
                    overlay_label(frame, who, 80, yy, alpha)
                    overlay_label(frame, what, 80, yy + who.shape[0] - 16, alpha)
        elif self.kind == "phone":
            self.card.draw(frame, lt - self.at)


def held_time(shot, lt):
    """The picture's own time: an alert with "hold" freezes the picture as it lands."""
    al = shot.get("alert")
    if not al or not al.get("hold"):
        return lt
    at, hold = local_time(shot, al.get("at", 0)), float(al["hold"])
    if lt < at:
        return lt
    return at if lt < at + hold else lt - hold


def shot_picture(assets, shot, lt, state, vig):
    """The picture of an ordinary shot at shot-local time lt, before captions and grain."""
    layers = shot["images"]
    starts = [local_time(shot, layer.get("from", 0)) for layer in layers]
    li = 0
    for i, s0 in enumerate(starts):
        if lt >= s0:
            li = i
    l0 = starts[li]
    l1 = starts[li + 1] if li + 1 < len(layers) else shot["_dur"]
    if "clip_at" in layers[li]:
        layers[li]["_clip_offset"] = local_time(shot, layers[li]["clip_at"]) - l0
    if "clip_map" in layers[li]:
        layers[li]["_clip_vo"] = local_time(shot, "vo+0") - l0
    frame = render_layer(assets, layers[li], lt - l0, l1 - l0, state) * vig
    flash = layers[li].get("flash", 0)
    if flash and lt - l0 < 0.1:
        frame += (255 - frame) * flash * (1 - (lt - l0) / 0.1)
    return frame


def close_clips(state):
    for key, value in state.items():          # stop clip decoders that still have frames left
        if key[0] == "clip":
            value.proc.stdout.close()
            value.proc.kill()
            value.proc.wait()


def verse_base(edit, assets, index, vig):
    """What a verse card freezes: its "bg" still, or the last frame of the shot before it."""
    shot = edit["shots"][index]
    if shot.get("bg"):
        layer = {"img": shot["bg"], "still_only": True, "par": False, "move": {"z": [1.0, 1.0]}}
        return render_layer(assets, layer, 0.0, 1.0, {}) * vig
    prev = edit["shots"][index - 1] if index > 0 else None
    if not prev or prev.get("type", "shot") != "shot":
        raise SystemExit(f"verse shot {shot['id']} needs an ordinary shot before it, or a \"bg\" still")
    state = {}
    frame = shot_picture(assets, prev, prev["_dur"] - 1.0 / FPS, state, vig)
    close_clips(state)
    return frame


def render_shot(job):
    edit, root, index, out_path, grain = job
    cv2.setNumThreads(1)                     # the shots already run in parallel
    shot = edit["shots"][index]
    assets = Assets(root)
    vig = vignette()
    rng = np.random.default_rng(index)
    grains = [rng.normal(0, grain, (H // 2, W // 2, 1)).astype(np.float32) for _ in range(6)] if grain else []
    grains = [cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] for g in grains]
    enc = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-x264-params", "threads=2", "-pix_fmt", "yuv420p", out_path],
                           stdin=subprocess.PIPE)
    kind = shot.get("type", "shot")
    glass = edit.get("caption_style") == "glass"
    cap = None
    if shot.get("cap"):
        cap = GlassCaption(edit, index) if glass else rgba(caption_image(shot["cap"]))
    title = rgba(title_image(shot["title"], shot["sub"])) if kind == "title" else None
    card = rgba(card_image(shot["lines"])) if kind == "card" else None
    verse = VerseCard(shot) if kind == "verse" else None
    lens = Lens(shot) if shot.get("lens") else None
    alert = None
    if shot.get("alert"):
        al = shot["alert"]
        alert = (Card(al.get("title", ""), al.get("text", ""), (255, 90, 90), kind="alert", y=al.get("y", 400)),
                 local_time(shot, al.get("at", 0)))
    base = verse_base(edit, assets, index, vig) if kind == "verse" else None
    state = {}
    f0, f1 = frame_range(shot)
    for f in range(f0, f1):
        lt = f / FPS - shot["_t0"]
        if kind == "card":
            frame = np.zeros((H, W, 3), np.float32)
            k = (lt - shot.get("black", 0.5)) / shot.get("fade", 0.6)
            if k > 0:
                overlay(frame, card, 0, (H - card.shape[0]) // 2 - 60, min(k, 1.0))
        elif kind == "title":
            layer = {"img": shot["bg"], "grade": "title", "still_only": True,
                     "move": {"z": [1.04, 1.10], "ease": "linear"}, "par": False}
            frame = render_layer(assets, layer, lt, shot["_dur"], state) * vig
            snap = min(lt / 0.18, 1.0)
            ti = title
            if snap < 1.0:
                sc = 1.35 - 0.35 * ease(snap, "out")
                ti = cv2.resize(title, (int(title.shape[1] * sc), int(title.shape[0] * sc)),
                                interpolation=cv2.INTER_CUBIC)
            overlay(frame, ti, (W - ti.shape[1]) // 2, (H - ti.shape[0]) // 2 - 80, snap)
            if lt < 0.12:
                frame += (255 - frame) * 0.55 * (1 - lt / 0.12)
        elif kind == "verse":
            frame = verse.frame(base, lt)
        else:
            pt = held_time(shot, lt)
            if lens:
                pt = lens.picture_time(pt)
            frame = shot_picture(assets, shot, pt, state, vig)
            if lens:
                frame = lens.grade(frame)
                lens.draw(frame, lt)
            if alert:
                alert[0].draw(frame, lt - alert[1])
            if glass and cap is not None:
                cap.draw(frame, lt)
            elif cap is not None:
                c0 = local_time(shot, shot.get("cap_at", "vo+0"))
                if lt >= c0:
                    a = min((lt - c0) / 0.15, 1.0)
                    bottom = int(shot["cap_bottom"] * H) if "cap_bottom" in shot else CAPTION_BOTTOM
                    overlay(frame, cap, 0, bottom - cap.shape[0] + int(10 * (1 - a)), a)
        if grains and kind != "card":
            frame += grains[f % len(grains)]
        enc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close()
    close_clips(state)
    if enc.wait() != 0:
        raise RuntimeError(f"encode failed for shot {shot['id']}")
    return shot["id"]


def render_video(edit, root, indices, out_path, tmp):
    jobs = [(edit, root, i, os.path.join(tmp, f"shot{i:02}.mp4"), edit.get("grain", 0)) for i in indices]
    workers = max(1, min(len(jobs), (os.cpu_count() or 4) - 2))
    with Pool(workers) as pool:
        for sid in pool.imap_unordered(render_shot, jobs):
            print(f"  shot {sid} rendered", flush=True)
    listing = os.path.join(tmp, "shots.txt")
    with open(listing, "w", encoding="utf-8") as f:
        for _, _, _, path, _ in jobs:
            f.write(f"file '{path.replace(os.sep, '/')}'\n")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", listing,
                    "-c", "copy", out_path], check=True)


# ---------------------------------------------------------------- sound

def load_audio(path):
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2",
                          "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(out.stdout, dtype=np.float32).reshape(-1, 2).copy()


def save_wav(arr, path, codec="pcm_s16le"):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ac", "2", "-ar", str(SR),
                    "-i", "-", "-c:a", codec, path], input=arr.astype(np.float32).tobytes(), check=True)


def lufs(arr):
    out = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ac", "2", "-ar", str(SR),
                          "-i", "-", "-af", "ebur128", "-f", "null", "-"],
                         input=arr.astype(np.float32).tobytes(), capture_output=True)
    found = re.findall(r"I:\s+(-?[\d.]+) LUFS", out.stderr.decode("utf-8", "replace"))
    return float(found[-1])


def db(x):
    return 10 ** (x / 20)


def place(track, clip, t0, gain=1.0, fade_in=0.0, fade_out=0.0):
    clip = clip * gain
    n = len(clip)
    if fade_in > 0:
        k = min(int(fade_in * SR), n)
        clip[:k] *= np.linspace(0, 1, k, dtype=np.float32)[:, None]
    if fade_out > 0:
        k = min(int(fade_out * SR), n)
        clip[n - k:] *= np.linspace(1, 0, k, dtype=np.float32)[:, None]
    a = int(round(t0 * SR))
    if a < 0:
        clip, a = clip[-a:], 0
    b = min(a + len(clip), len(track))
    if b > a:
        track[a:b] += clip[:b - a]


def fit(clip, seconds, start=0.0):
    """Take `seconds` of a clip from `start`, looping it if it is too short."""
    n = int(round(seconds * SR))
    clip = clip[int(start * SR):]
    if len(clip) < n:
        clip = np.tile(clip, (n // max(len(clip), 1) + 1, 1))
    return clip[:n].copy()


def trim_head(clip, floor_db=-40):
    loud = np.nonzero(np.abs(clip).max(axis=1) > db(floor_db))[0]
    return clip[max(loud[0] - int(0.005 * SR), 0):] if len(loud) else clip


_audio = {}


def audio(root, name):
    if name not in _audio:
        _audio[name] = load_audio(os.path.join(root, name))
    return _audio[name]


def duck_curve(vo, amount_db):
    """Gain that drops the music by amount_db while the narrator speaks (fast attack, slow release)."""
    hop = SR // 100
    frames = len(vo) // hop + 1
    env = np.zeros(frames, dtype=np.float32)
    mono = np.abs(vo).max(axis=1)
    for i in range(frames):
        seg = mono[i * hop:(i + 1) * hop]
        env[i] = seg.max() if len(seg) else 0
    talking = (env > db(-42)).astype(np.float32)
    g = np.zeros(frames, dtype=np.float32)
    level = 0.0
    for i in range(frames):                    # look ahead 80 ms so the dip lands before the word
        target = talking[i:i + 8].max()
        rate = 0.25 if target > level else 0.025
        level += (target - level) * rate
        g[i] = level
    gain = db(-amount_db * g)
    return np.repeat(gain, hop)[:len(vo)][:, None]


def render_audio(edit, root, total, mix_path, stem_path):
    n = int(math.ceil(total * SR)) + SR
    vo = np.zeros((n, 2), np.float32)
    music = np.zeros((n, 2), np.float32)
    sfx = np.zeros((n, 2), np.float32)
    mix = edit["mix"]

    for shot in edit["shots"]:
        if "_vo_path" in shot:
            place(vo, load_audio(shot["_vo_path"]), shot["_t0"] + shot.get("vo_at", 0.25))
    vo *= db(mix["vo_lufs"] - lufs(vo[:int(total * SR)]))

    for cue in edit["music"]:
        clip = audio(root, cue["file"])
        t0, t1 = global_time(edit, cue["start"]), global_time(edit, cue["end"])
        offset = t0 if cue.get("offset") == "sync" else float(cue.get("offset", 0))
        part = fit(clip, t1 - t0, offset)
        if cue.get("lowpass"):                 # heard from far off: only the low end carries
            from scipy.signal import butter, sosfilt
            sos = butter(2, cue["lowpass"], "lowpass", fs=SR, output="sos")
            part = sosfilt(sos, part, axis=0).astype(np.float32)
        gain = db(cue["lufs"] - lufs(clip[:min(len(clip), 60 * SR)]))
        place(music, part, t0, gain, cue.get("fade_in", 0), cue.get("fade_out", 0))
    music *= duck_curve(vo, mix["duck_db"])
    for shot in edit["shots"]:                     # the verse is heard in quiet: the music bows out
        if shot.get("type") == "verse":
            a = int(shot["_t0"] * SR)
            b = min(int((shot["_t0"] + shot["_dur"]) * SR), len(music))
            k = min(int(0.4 * SR), b - a)
            music[a:a + k] *= np.linspace(1, 0, k, dtype=np.float32)[:, None]
            music[a + k:b] = 0

    for shot in edit["shots"]:
        end = shot["_t0"] + shot["_dur"]
        for fx in shot.get("sfx", []):
            clip = audio(root, fx["file"])
            t0 = shot["_t0"] + local_time(shot, fx.get("at", 0))
            if "rms" in fx:                    # a bed: fill to the end of the shot or to "until"
                t1 = global_time(edit, fx["until"]) if "until" in fx else end
                part = fit(clip, t1 - t0, fx.get("from", 0))
                rms = math.sqrt(float(np.mean(part ** 2))) or 1e-9
                gain = db(fx["rms"]) / rms
                fades = (fx.get("fade_in", 0.3), fx.get("fade_out", 0.3))
            else:                              # a hit: normalised to its peak
                part = trim_head(clip[int(fx.get("from", 0) * SR):]).copy()
                if "dur" in fx:
                    part = part[:int(fx["dur"] * SR)]
                gain = db(fx.get("peak", -6)) / (float(np.abs(part).max()) or 1e-9)
                fades = (0.0, fx.get("fade_out", 0.02))
            place(sfx, part, t0, gain, *fades)

    out = vo + music + sfx
    cut = int(global_time(edit, mix["silence_from"]) * SR) if mix.get("silence_from") else None
    if cut is not None:                          # the cliffhanger: everything stops dead
        out[cut:] = 0
    out = out[:int(round(total * SR))]
    save_wav(vo[:len(out)], stem_path)

    raw = mix_path + ".raw.wav"
    save_wav(out, raw, "pcm_f32le")
    target = f"I={mix['lufs']}:TP={mix['true_peak']}:LRA=11"
    p1 = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", raw, "-af",
                         f"loudnorm={target}:print_format=json", "-f", "null", "-"],
                        capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = json.loads(p1.stderr[p1.stderr.rindex("{"):p1.stderr.rindex("}") + 1])
    second = (f"loudnorm={target}:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
              f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
              f":offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", second, "-ar", str(SR),
                    "-c:a", "pcm_s16le", mix_path], check=True)
    os.remove(raw)


# ---------------------------------------------------------------- captions file

def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def write_srt(edit, path):
    rows = []
    glass = edit.get("caption_style") == "glass"
    for i, shot in enumerate(edit["shots"]):
        if shot.get("type") == "verse":
            disp, verse = kjv(shot["verse"])
            a = shot["_t0"] + VerseCard.RISE_AT
            b = shot["_t0"] + shot["_dur"]
            rows.append(f"{len(rows) + 1}\n{srt_time(a)} --> {srt_time(b)}\n\u201c{verse}\u201d\n{disp} \u00b7 KJV\n")
            continue
        if not shot.get("cap"):
            continue
        a = shot["_t0"] + local_time(shot, shot.get("cap_at", "vo+0"))
        prev = edit["shots"][i - 1] if i > 0 else {}
        if glass and shot.get("speaker") and prev.get("cap") and prev.get("speaker") == shot["speaker"] \
                and "cap_at" not in shot:
            a = shot["_t0"]                        # the panel stayed up from the shot before
        b = shot["_t0"] + shot["_dur"]
        text = curly(shot["cap"]).replace(" · ", "\n", 1)
        if glass and shot.get("speaker"):
            text = f"{shot['speaker']}: {text}"
        rows.append(f"{len(rows) + 1}\n{srt_time(a)} --> {srt_time(b)}\n{text}\n")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(rows))


# ---------------------------------------------------------------- main

def attach_word_times(edit, edit_path):
    """Use render/<name>.words.json (from time_words.py) for shots whose caption and voice are unchanged."""
    path = os.path.splitext(edit_path)[0] + ".words.json"
    if edit.get("caption_style") != "glass" or not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        timed = json.load(f)
    used, stale = 0, []
    for shot in edit["shots"]:
        entry = timed.get(str(shot["id"]))
        if not entry or not shot.get("cap") or not shot.get("_vo_path"):
            continue
        with open(shot["_vo_path"], "rb") as f:
            same = entry.get("cap") == shot["cap"] and entry.get("crc") == zlib.crc32(f.read())
        if same:
            shot["_cap_words"] = entry["times"]
            used += 1
        else:
            stale.append(str(shot["id"]))
    print(f"  word timings for {used} shot(s)" +
          (f"; out of date for shot(s) {', '.join(stale)} (run time_words.py again)" if stale else ""))


def main():
    edit_path = os.path.abspath(sys.argv[1])
    only = None
    if "--shots" in sys.argv:
        only = sys.argv[sys.argv.index("--shots") + 1].split(",")
    with open(edit_path, encoding="utf-8") as f:
        edit = json.load(f)
    render_dir = os.path.dirname(edit_path)
    root = os.path.dirname(render_dir)
    name = os.path.splitext(os.path.basename(edit_path))[0]
    total = layout(edit, root)
    print(f"{name}: {len(edit['shots'])} shots, {total:.2f} s")
    attach_word_times(edit, edit_path)
    indices = [i for i, s in enumerate(edit["shots"]) if only is None or str(s["id"]) in only]

    with tempfile.TemporaryDirectory() as tmp:
        video = os.path.join(tmp, "video.mp4")
        if only is not None:
            render_video(edit, root, indices, os.path.join(render_dir, f"{name}-preview.mp4"), tmp)
            print(f"wrote {name}-preview.mp4 (shots {', '.join(only)}, no sound)")
            return
        mix = os.path.join(tmp, "mix.wav")
        render_audio(edit, root, total, mix, os.path.join(root, "audio", f"{name}-vo-stem.wav"))
        print("  audio mixed")
        render_video(edit, root, indices, video, tmp)
        out = os.path.join(render_dir, f"{name}.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-i", mix, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                        "-movflags", "+faststart", out], check=True)
    write_srt(edit, os.path.join(render_dir, f"{name}.srt"))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
