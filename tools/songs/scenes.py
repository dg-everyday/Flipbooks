"""Animated picture background for a karaoke video: still pictures with slow zooms and pans (make_karaoke.py --scenes).

Each picture fills the top of the frame; under it is a bright panel of slowly drifting colour, where the lyrics go,
so the words never cover a face. The pictures change with the lyrics and crossfade into each other.

scenes.json, beside the song's images/ folder:
  {"logo": "docs/ebooks/daily-grace-logo.png",          (optional; path from the repo root)
   "scenes": [{"image": "01-road.png", "line": 0, "from": [0.5, 0.5, 1.0], "to": [0.5, 0.4, 1.25]}, ...]}
  (and "theme": one of the colour themes in themes.py)
  line       the sung line (1 = first) the picture arrives with; 0 = the start of the video, "end" = the end card
  delay      seconds later than that, for a second picture on the same line
  from / to  where the camera starts and stops: centre x, centre y (0 to 1 across the picture) and zoom
             (1 = as much of the picture as fits). A camera that would leave the picture is kept inside it.
  flip       true to mirror the picture, e.g. to keep a face out from under the logo (from / to are then
             measured on the mirrored picture)
"""
import json
import os
import subprocess

import cv2
import numpy as np

import themes

PIC_H = 950                 # height of the picture
CROSSFADE = 0.8
EARLY = 0.5                 # a picture arrives this long before its line is sung
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def load(path, flag=cv2.IMREAD_COLOR):
    img = cv2.imdecode(np.fromfile(path, np.uint8), flag)      # imread can't open every Windows path
    if img is None:
        raise SystemExit(f"cannot read picture: {path}")
    return img


class Panel:
    """The bright area under the picture: a pale colour with soft light drifting through it (see themes.py)."""

    def __init__(self, w, h, theme):
        self.w, self.h = w, h
        self.base, self.lights = theme["panel"], theme["lights"]
        self.yy, self.xx = np.mgrid[0:h // 20, 0:w // 20].astype(np.float32)
        self.yy /= h // 20
        self.xx /= w // 20
        self.grain = np.random.default_rng(3).uniform(-0.5, 0.5, (h, w, 1)).astype(np.float32)   # hides banding
        depth = np.arange(h, dtype=np.float32)[:, None, None]
        self.shadow = 1 - 0.16 * np.exp(-depth / 16)

    def at(self, now):
        out = np.empty(self.xx.shape + (3,), np.float32)
        out[:] = self.base[::-1]
        for n, (rgb, x, y, r, period) in enumerate(self.lights):
            turn = 2 * np.pi * now / period + n
            d2 = (self.xx - x - 0.16 * np.cos(turn)) ** 2 + (self.yy - y - 0.14 * np.sin(turn)) ** 2
            k = np.exp(-d2 / (r * r))[..., None]
            out = out * (1 - k) + np.float32(rgb[::-1]) * k
        return cv2.resize(out, (self.w, self.h), interpolation=cv2.INTER_CUBIC) * self.shadow + self.grain


def camera(shape, pose, w):
    """Affine matrix that shows the picture at this pose in a w x PIC_H window."""
    ih, iw = shape[:2]
    cx, cy, zoom = pose
    vw = min(iw, ih * w / PIC_H) / zoom
    vh = vw * PIC_H / w
    x = min(max(cx * iw - vw / 2, 0), iw - vw)
    y = min(max(cy * ih - vh / 2, 0), ih - vh)
    s = w / vw
    return np.float32([[s, 0, -x * s], [0, s, -y * s]])


def load_logo(path, size=230):
    """The logo on its own transparent background, with a white glow behind it so the navy letters
    stay readable over dark hair and cloth, as (colour, alpha)."""
    logo = load(path, cv2.IMREAD_UNCHANGED)
    ys, xs = np.where(logo[..., 3] > 20)
    logo = logo[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    fit = size / max(logo.shape[:2])
    logo = cv2.resize(logo, None, fx=fit, fy=fit, interpolation=cv2.INTER_AREA)
    logo = cv2.copyMakeBorder(logo, 50, 50, 50, 50, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)).astype(np.float32)
    a = logo[..., 3:] / 255
    thick = cv2.dilate(a[..., 0], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    near = cv2.GaussianBlur(thick, (0, 0), 5)           # bright, close around the letters
    far = cv2.GaussianBlur(thick, (0, 0), 16) * 0.9     # soft, fading out into the picture
    haze = (1 - (1 - np.clip(near, 0, 1) * 0.92) * (1 - np.clip(far, 0, 1)))[..., None]
    alpha = a + haze * (1 - a)
    colour = (logo[..., :3] * a + np.float32([255, 255, 255]) * haze * (1 - a)) / np.maximum(alpha, 1e-4)
    return colour, alpha


class Show:
    """The animated pictures; frame(now) is the whole picture at that second."""

    def __init__(self, spec, images, lines, duration, end_start, size):
        self.w, self.h = size
        self.scenes = []
        sung = [sc["line"] for sc in spec["scenes"] if sc["line"] != "end"] + [10 ** 6]
        for sc in spec["scenes"]:
            if sc["line"] == "end":
                if end_start is None:
                    continue
                start = end_start
            elif sc["line"] == 0:
                start = 0.0
            else:       # its first line that is still in the song (a --keep cut leaves lines out)
                until = min(n for n in sung if n > sc["line"])
                left = [ln["s"] for n, ln in enumerate(lines, 1) if sc["line"] <= ln.get("n", n) < until]
                if not left:
                    continue
                start = max(0.0, left[0] - EARLY) + sc.get("delay", 0)
            img = load(os.path.join(images, sc["image"]))
            if sc.get("flip"):
                img = cv2.flip(img, 1)
            img = cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
            self.scenes.append({"start": start, "img": img, "from": sc["from"], "to": sc["to"], "name": sc["image"]})
        for sc, nxt in zip(self.scenes, self.scenes[1:] + [None]):
            sc["end"] = duration if nxt is None else nxt["start"] + CROSSFADE
        self.panel = Panel(self.w, self.h - PIC_H, themes.get(spec))
        self.logo = load_logo(os.path.join(REPO, spec["logo"])) if spec.get("logo") else None

    def picture(self, sc, now):
        p = min(1.0, max(0.0, (now - sc["start"]) / max(0.1, sc["end"] - sc["start"])))
        pose = [a + (b - a) * p for a, b in zip(sc["from"], sc["to"])]
        return cv2.warpAffine(sc["img"], camera(sc["img"].shape, pose, self.w), (self.w, PIC_H), flags=cv2.INTER_CUBIC,
                              borderMode=cv2.BORDER_REPLICATE)

    def frame(self, now):
        k = max(i for i, sc in enumerate(self.scenes) if sc["start"] <= now)
        top = self.picture(self.scenes[k], now)
        mix = (now - self.scenes[k]["start"]) / CROSSFADE
        if k > 0 and mix < 1:
            top = cv2.addWeighted(self.picture(self.scenes[k - 1], now), 1 - mix, top, mix, 0)
        if self.logo:
            colour, alpha = self.logo
            spot = top[:alpha.shape[0], :alpha.shape[1]]
            spot[:] = np.clip(colour * alpha + spot * (1 - alpha), 0, 255)
        out = np.empty((self.h, self.w, 3), np.uint8)
        out[:PIC_H] = top
        out[PIC_H:] = np.clip(self.panel.at(now), 0, 255)
        return out


def render(spec_path, lines, duration, end_start, out, size=(1080, 1920), fps=30):
    with open(spec_path, encoding="utf-8") as f:
        spec = json.load(f)
    # the animation takes minutes: keep it when nothing that shapes it has changed
    key = json.dumps([spec, [round(ln["s"], 2) for ln in lines], duration, end_start, size, fps,
                      PIC_H, CROSSFADE, EARLY, "light panel 4"]
                     + ([themes.get(spec)["panel"], themes.get(spec)["lights"]] if "theme" in spec else []))
    key_path = out + ".key.json"
    if os.path.exists(out) and os.path.exists(key_path):
        with open(key_path, encoding="utf-8") as f:
            if f.read() == key:
                print("  (unchanged, reusing it)")
                return
        os.remove(key_path)     # so a render stopped halfway is never reused
    w, h = size
    show = Show(spec, os.path.join(os.path.dirname(os.path.abspath(spec_path)), "images"), lines, duration, end_start, size)
    for sc in show.scenes:
        print(f"  {int(sc['start'] // 60)}:{sc['start'] % 60:05.2f}  {sc['name']}")
    enc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                            "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                            "-crf", "14", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for n in range(int(duration * fps) + 2):
        enc.stdin.write(show.frame(n / fps).tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        raise SystemExit("could not write the animated background")
    with open(key_path, "w", encoding="utf-8") as f:
        f.write(key)
