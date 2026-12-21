"""Karaoke video (1080x1920, 9:16) from a song, its lyrics and a background picture or video.

    python tools/songs/make_karaoke.py "songs/Thine Is the Kingdom.mp3" "songs/Lyrics - Thine Is the Kingdom.txt" \
        "songs/backgrounds/916_Background_01.mp4" --title "Thine Is the Kingdom" --artist "Daily Grace Music" \
        --ref "Inspired by Matthew 6:9–13"

    # a Shorts cut (3:00 or less): keep only these stretches of the song, joined with a short crossfade
    ... --keep 0-2.64,32.64-116.39,153.05-end --suffix "Shorts"

Steps:
  1. Word timings: the song goes through faster-whisper (medium.en, word timestamps), with the lyrics as a
     prompt. Cached in songs/karaoke/<song>.words.json (delete it, or pass --force, to time again).
  2. The lyrics' words are paired with the words heard, in order. A lyric word that was not heard is placed
     between its neighbours; lyric words left over at the end (a quiet "Amen") are looked for again in the
     rest of the song. Whisper tends to start the first word of a section early (it takes in the music
     before it), so each section's first word is listened for again with the line before it as context
     (cached in <song>.starts.json). Each line prints its time, so a misplaced line shows up.
  3. --keep (optional) cuts the song: the kept stretches are joined with a short crossfade, and the lines
     sung inside them move with them; a line not wholly inside a kept stretch is left out. Put each cut
     on the same beat of the bar on both sides (and before any pickup note), or the rhythm stumbles.
  4. A title card picture (Cooper Black title with a cyan gradient and sparkles over the artist's name in a
     yellow-to-orange gradient) opens the video and closes it.
  5. An ASS subtitle file with big karaoke lyrics (Inter ExtraBold, from tools/microdramas/fonts): the line
     being sung fills from white to orange as each word is sung, and the next line waits underneath at the
     same size; three dots count in after a long instrumental gap.
  6. ffmpeg (libass) puts it all over the background with the song: songs/karaoke/<song> - Karaoke.mp4
     (or "<song> - Karaoke (<suffix>).mp4"). A background video is played forward then backward, over and
     over (cached as songs/karaoke/<name>.pingpong.mp4), so it never jumps back to its start.
With --scenes, the background is a set of pictures with slow zooms and pans that change with the lyrics
(see scenes.py), and the lyrics and title cards take the bright modern look in modern.py. When the song is in a folder called music/,
everything is written to the folder above it (songs/karaoke/<song>/).
The lyrics file: one sung line per line; a blank line starts a new section.
"""
import argparse
import difflib
import json
import os
import random
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
SRC_FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "microdramas", "fonts")
INTER = os.path.join(SRC_FONTS, "Inter.ttf")
PLEX = os.path.join(SRC_FONTS, "PlexMono-SemiBold.ttf")
PLEX_NAME = "IBM Plex Mono SemiBold"
TITLE_FONT = "C:/Windows/Fonts/COOPBL.TTF"
ARTIST_FONT = "C:/Windows/Fonts/arialbd.ttf"

LYRIC_SIZE = 88             # big, for poor eyesight
LYRIC_ROWS = 3              # a long line wraps onto up to this many rows
MAX_TEXT_W = 960
TIGHT_TEXT_W = 1010         # allowed only when a line does not fit otherwise
CUR_Y, NEXT_Y, DOTS_Y = 900, 1340, 640
LEAD = 2.5                  # a line appears up to this many seconds before it is sung
HOLD = 1.2                  # and stays up to this long after its last word
GAP_FOR_DOTS = 4.0
XFADE = 0.05                # crossfade at each --keep join, seconds

NAVY = "&H006A2A0E"         # ASS colours are &HAABBGGRR: navy #0E2A6A
ORANGE = "&H00008CFF"       # orange #FF8C00 (sung)
NEXT = "&H001A5FB0"         # dim brown-orange #B05F1A (the next line, as on a karaoke screen)
WHITE = "&H00FFFFFF"        # (not yet sung)
SHADOW = "&H803A1A0A"

_model = None


def norm(word):
    return re.sub(r"[^a-z0-9]", "", word.lower().replace("’", "'"))


def read_lyrics(path):
    """[(text, starts_section)] for each sung line."""
    lines, new_section = [], True
    with open(path, encoding="utf-8") as f:
        for raw in f:
            text = raw.strip()
            if not text:
                new_section = True
                continue
            text = re.sub(r'(^|\s)"', r"\1“", text).replace('"', "”").replace("'", "’")
            lines.append((text, new_section))
            new_section = False
    return lines


# ---------- fonts ----------

def inter_instance(weight, out_dir):
    """A static Inter at this weight (display optical size), named "Inter K<weight>" so libass finds it."""
    name = f"Inter K{weight}"
    path = os.path.join(out_dir, f"InterK{weight}.ttf")
    if os.path.exists(path):
        return name, path
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    font = instancer.instantiateVariableFont(TTFont(INTER), {"wght": weight, "opsz": 32})
    table = font["name"]
    for nid in (16, 17, 21, 22):
        table.removeNames(nameID=nid)
    for rec in list(table.names):
        if rec.nameID == 1:
            rec.string = name
        elif rec.nameID == 2:
            rec.string = "Regular"
        elif rec.nameID == 4:
            rec.string = name
        elif rec.nameID == 6:
            rec.string = f"InterK{weight}-Regular"
    font["OS/2"].usWeightClass = 400
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~0b1100001) | 0b1000000   # REGULAR only
    font["head"].macStyle = 0
    font.save(path)
    return name, path


def prepare_fonts(out_dir):
    fonts_dir = os.path.join(out_dir, "fonts")
    os.makedirs(fonts_dir, exist_ok=True)
    fonts = {"lyric": inter_instance(800, fonts_dir)}
    plex = os.path.join(fonts_dir, "PlexMono-SemiBold.ttf")
    if not os.path.exists(plex):
        with open(PLEX, "rb") as src, open(plex, "wb") as dst:
            dst.write(src.read())
    fonts["label"] = (PLEX_NAME, plex)
    return fonts


# ---------- word timing ----------

def transcribe(audio, prompt, offset=0.0, end=None, verbose=True):
    global _model
    from faster_whisper import WhisperModel
    if _model is None:
        _model = WhisperModel("medium.en", device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    clip = audio
    if offset or end:
        clip = os.path.join(os.path.dirname(os.path.abspath(audio)), "_clip.wav")
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{offset:.3f}"]
        if end:
            cmd += ["-to", f"{end:.3f}"]
        subprocess.run(cmd + ["-i", audio, clip], check=True)
    segments, _ = _model.transcribe(clip, word_timestamps=True, beam_size=5, condition_on_previous_text=False,
                                    initial_prompt=prompt[:600])
    words = []
    for seg in segments:
        if verbose:
            print(f"  {seg.start + offset:7.2f}  {seg.text.strip()}", flush=True)
        for w in seg.words:
            words.append({"w": w.word.strip(), "s": round(w.start + offset, 3), "e": round(w.end + offset, 3)})
    if clip != audio:
        os.remove(clip)
    return words


def heard_tokens(words, lyric):
    """Whisper's words as normalised tokens, joined or split to match how the lyrics write them
    ("forever" for "for ever", "grown" + "-ups" for "grown-ups")."""
    names = [w["n"] for w in lyric]
    vocab = set(names)
    joined = {a + b: (a, b) for a, b in zip(names, names[1:])}
    raw = [{"n": norm(w["w"]), "s": w["s"], "e": w["e"]} for w in words if norm(w["w"])]
    out, i = [], 0
    while i < len(raw):
        w = raw[i]
        nxt = raw[i + 1] if i + 1 < len(raw) else None
        if w["n"] not in vocab and w["n"] in joined:
            a, b = joined[w["n"]]
            mid = (w["s"] + w["e"]) / 2
            out += [{"n": a, "s": w["s"], "e": mid}, {"n": b, "s": mid, "e": w["e"]}]
        elif nxt and w["n"] + nxt["n"] in vocab and (w["n"] not in vocab or nxt["n"] not in vocab):
            out.append({"n": w["n"] + nxt["n"], "s": w["s"], "e": nxt["e"]})
            i += 1
        else:
            out.append(w)
        i += 1
    return out


def pair(lyric, heard, times, start_index=0):
    """Fill times[i] = (start, end) for the lyric words (from start_index) matched in heard."""
    want = [w["n"] for w in lyric[start_index:]]
    got = [h["n"] for h in heard]
    sm = difflib.SequenceMatcher(a=want, b=got, autojunk=False)
    for tag, a1, a2, b1, b2 in sm.get_opcodes():
        if tag == "equal" or (tag == "replace" and a2 - a1 == b2 - b1):
            for k in range(a2 - a1):
                times[start_index + a1 + k] = (heard[b1 + k]["s"], heard[b1 + k]["e"])


def time_words(lyric, words, audio, duration):
    times = [None] * len(lyric)
    pair(lyric, heard_tokens(words, lyric), times)
    last = max((i for i, t in enumerate(times) if t), default=-1)
    if last < len(lyric) - 1:
        rest = lyric[last + 1:]
        print(f"Looking again for the last {len(rest)} word(s): {' '.join(w['t'] for w in rest)}")
        start = times[last][1] if last >= 0 else 0.0
        # start the clip a little earlier: Whisper misplaces a word that follows a clip-opening silence
        before = " ".join(w["t"] for w in lyric[max(0, last - 5):last + 1])
        more = transcribe(audio, before + " " + " ".join(w["t"] for w in rest), offset=max(0.0, start - 8.0))
        more = [w for w in more if w["s"] >= start - 0.2]
        pair(lyric, heard_tokens(more, lyric), times, start_index=last + 1)
    # words still unheard sit between their neighbours, spread by length
    i = 0
    while i < len(times):
        if times[i]:
            i += 1
            continue
        j = i
        while j < len(times) and not times[j]:
            j += 1
        lo = times[i - 1][1] if i > 0 else 0.0
        hi = times[j][0] if j < len(times) else min(lo + 0.6 * (j - i), duration)
        weights = [len(lyric[k]["t"]) + 2 for k in range(i, j)]
        acc = lo
        for k, wt in zip(range(i, j), weights):
            step = (hi - lo) * wt / sum(weights)
            times[k] = (acc, acc + step)
            acc += step
        print(f"  not heard, placed between neighbours: {' '.join(lyric[k]['t'] for k in range(i, j))}")
        i = j
    return times


def refine_section_starts(lines, audio, cache_path):
    """Listen again for the first word of each section, with the line before it as context."""
    cache = {}
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as f:
            cache = json.load(f)
    changed = False
    for i, ln in enumerate(lines):
        if i == 0 or not ln["section"]:
            continue
        key = f"{i}|{ln['text']}|{ln['s']:.2f}"
        if key not in cache:
            prev = lines[i - 1]
            heard = transcribe(audio, prev["text"] + " " + ln["text"], offset=max(0.0, prev["s"] - 0.5),
                               end=ln["s"] + 6.0, verbose=False)
            first = norm(ln["words"][0]["t"])
            found = None
            for w in heard:
                if norm(w["w"]) == first and w["s"] > prev["words"][-1]["s"] and ln["s"] - 1.0 <= w["s"] <= ln["s"] + 1.5:
                    found = w["s"]
                    break
            cache[key] = found
            changed = True
        found = cache[key]
        w0 = ln["words"][0]
        if found is not None and found > w0["s"] + 0.15:
            print(f"  section start moved {w0['s']:.2f} -> {found:.2f}: {ln['text']}")
            w0["s"] = min(found, w0["e"] - 0.1) if len(ln["words"]) > 1 else found
            ln["s"] = w0["s"]
    if changed:
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=1)


# ---------- cuts ----------

def parse_keep(spec, duration):
    spans = []
    for part in spec.split(","):
        a, b = part.split("-")
        spans.append((float(a), duration if b.strip() == "end" else float(b)))
    return spans


def remap(lines, spans):
    """Lines moved onto the cut timeline; a line not wholly inside one kept span is left out. A first word
    that is timed a little early may begin before the span, as long as it ends well inside it."""
    out, offset = [], 0.0
    for a, b in spans:
        for n, ln in enumerate(lines, 1):
            if ln["s"] >= a - 0.6 and ln["words"][0]["e"] >= a + 0.3 and ln["e"] <= b + 0.3:
                shift = offset - a
                out.append({"text": ln["text"], "n": n, "s": max(ln["s"], a) + shift, "e": ln["e"] + shift,
                            "words": [{"t": w["t"], "s": max(w["s"], a) + shift, "e": w["e"] + shift}
                                      for w in ln["words"]]})
        offset += (b - a) - XFADE
    return out


def cut_audio(audio, spans, path):
    parts, labels = [], []
    for k, (a, b) in enumerate(spans):
        fade = ",afade=t=in:d=0.15" if k == 0 and a > 0 else ""
        parts.append(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS{fade}[s{k}]")
        labels.append(f"s{k}")
    cur = labels[0]
    for k in range(1, len(labels)):
        nxt = f"x{k}"
        parts.append(f"[{cur}][{labels[k]}]acrossfade=d={XFADE}:c1=qsin:c2=qsin[{nxt}]")
        cur = nxt
    length = sum(b - a for a, b in spans) - XFADE * (len(spans) - 1)
    if spans[-1][1] < duration_of(audio) - 0.01:
        parts.append(f"[{cur}]afade=t=out:st={length - 0.5:.3f}:d=0.5[end]")
        cur = "end"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", audio,
                    "-filter_complex", ";".join(parts), "-map", f"[{cur}]", "-c:a", "pcm_s16le", path], check=True)


# ---------- background and title card ----------

def prepare_background(path, out_dir):
    """ffmpeg input args for the background: a still, or a video looped forward-then-backward."""
    if os.path.splitext(path)[1].lower() in (".jpg", ".jpeg", ".png", ".webp"):
        return ["-loop", "1", "-framerate", str(FPS), "-i", os.path.abspath(path)]
    loop = os.path.join(out_dir, os.path.splitext(os.path.basename(path))[0] + ".pingpong.mp4")
    if not os.path.exists(loop) or os.path.getmtime(loop) < os.path.getmtime(path):
        graph = (f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},split[f][b];"
                 f"[b]reverse,trim=start_frame=1,setpts=PTS-STARTPTS[r];[f][r]concat=n=2:v=1:a=0[v]")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", os.path.abspath(path),
                        "-filter_complex", graph, "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "16",
                        "-preset", "medium", "-pix_fmt", "yuv420p", loop], check=True)
    return ["-stream_loop", "-1", "-i", loop]


def gradient_text(img, xy, text, font, top, bottom, stroke, stroke_fill, sparkles=0, shadow=True):
    """Draw text at xy (left, top) filled with a vertical gradient, outlined, with a soft drop shadow."""
    x, y = xy
    bbox = font.getbbox(text, stroke_width=stroke)
    w, h = bbox[2] - bbox[0] + 40, bbox[3] - bbox[1] + 40
    ox, oy = 20 - bbox[0], 20 - bbox[1]
    if shadow:
        sh = Image.new("L", (w, h), 0)
        ImageDraw.Draw(sh).text((ox, oy), text, font=font, fill=150, stroke_width=stroke, stroke_fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(7))
        img.paste((10, 20, 50, 255), (x - 20 + 4, y - 20 + 9), sh)
    outline = Image.new("L", (w, h), 0)
    ImageDraw.Draw(outline).text((ox, oy), text, font=font, fill=255, stroke_width=stroke, stroke_fill=255)
    img.paste(stroke_fill + (255,), (x - 20, y - 20), outline)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).text((ox, oy), text, font=font, fill=255)
    fill = Image.new("RGBA", (w, h))
    top_y, bot_y = oy + font.getbbox(text)[1], oy + font.getbbox(text)[3]
    px = fill.load()
    for yy in range(h):
        t = min(1.0, max(0.0, (yy - top_y) / max(1, bot_y - top_y)))
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,)
        for xx in range(w):
            px[xx, yy] = c
    if sparkles:
        rnd = random.Random(7)
        d = ImageDraw.Draw(fill)
        for _ in range(sparkles):
            sx, sy = rnd.randrange(w), rnd.randrange(h)
            r = rnd.choice((1, 1, 1.5, 2))
            d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 255, 255, rnd.randrange(150, 255)))
    img.paste(fill, (x - 20, y - 20), mask)


def render_title_card(title, artist, path):
    """The opening/closing card: the title big in two gradient rows, the artist's name under it."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    words = title.split()
    size = 170
    while True:
        font = ImageFont.truetype(TITLE_FONT, size)
        best = None
        for k in range(1, len(words) + 1):
            rows = [" ".join(words[:k]), " ".join(words[k:])] if k < len(words) else [title]
            widest = max(font.getlength(r) for r in rows if r)
            if widest <= MAX_TEXT_W and (best is None or widest < best[0]):
                best = (widest, [r for r in rows if r])
        if best:
            rows = best[1]
            break
        size -= 6
    line_h = int(size * 1.08)
    afont = ImageFont.truetype(ARTIST_FONT, 92)
    block_h = line_h * len(rows) + 40 + 110
    y = CUR_Y + 120 - block_h // 2
    for row in rows:
        x = (W - int(font.getlength(row))) // 2
        gradient_text(img, (x, y), row, font, (40, 240, 255), (20, 170, 255), 9, (14, 42, 106), sparkles=260)
        y += line_h
    y += 40
    x = (W - int(afont.getlength(artist))) // 2
    gradient_text(img, (x, y), artist, afont, (255, 242, 0), (255, 120, 0), 6, (14, 42, 106))
    img.save(path)
    return y + 110


# ---------- subtitles ----------

def wrap(text, font, max_rows=LYRIC_ROWS, spacing=0.0, limit=MAX_TEXT_W):
    """Text in the fewest rows (up to max_rows) that fit, breaking where rows come out most even."""
    words = text.split()

    def width(s):
        return font.getlength(s) + spacing * len(s)

    best = None
    for rows in range(1, max_rows + 1):
        if rows > len(words):
            break
        for cuts in _cuts(len(words), rows):
            parts = [" ".join(words[a:b]) for a, b in zip((0,) + cuts, cuts + (len(words),))]
            widest = max(width(p) for p in parts)
            bonus = sum(120 for c in cuts if words[c - 1][-1] in ",;:")
            # a comma inside a row (not at its end) is a break that was missed
            missed = sum(100 for p in parts for w in p.split()[:-1] if w[-1] in ",;:")
            lonely = sum(150 for p in parts if len(parts) > 1 and len(p.split()) == 1)
            score = widest - bonus + missed + lonely
            if widest <= limit and (best is None or score < best[0]):
                best = (score, parts)
        if best:
            return best[1]
    if limit < TIGHT_TEXT_W:
        return wrap(text, font, max_rows, spacing, TIGHT_TEXT_W)
    raise SystemExit(f"This line is too long for the screen; split it in the lyrics file: {text}")


def _cuts(n, rows):
    if rows == 1:
        yield ()
        return
    import itertools
    yield from itertools.combinations(range(1, n), rows - 1)


def ts(t):
    t = max(0.0, t)
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def esc(text):
    return text.replace("{", "(").replace("}", ")")


def plan_title(lines, duration):
    """When the opening card shows (until title_end) and when the closing card starts."""
    first = lines[0]["s"]
    title_end = max(0.0, first - 0.8) if first >= 2.0 else 0.0
    last_hide = min(lines[-1]["e"] + 2.5, duration)
    end_start = last_hide + 0.2 if duration - last_hide >= 2.5 else None
    return title_end, end_start


def ass_size(path, size):
    """libass sizes a font by its whole Windows line height (ascent + descent), not by its em; this is the
    ASS Fontsize that gives letters `size` pixels to the em, as PIL measures them."""
    from fontTools.ttLib import TTFont
    font = TTFont(path)
    os2 = font["OS/2"]
    return round(size * (os2.usWinAscent + os2.usWinDescent) / font["head"].unitsPerEm, 1)


def build_ass(lines, ref, site, duration, fonts, title_end, end_start, card_bottom):
    lfont = ImageFont.truetype(fonts["lyric"][1], LYRIC_SIZE)
    lyric, lab = fonts["lyric"][0], fonts["label"][0]
    big, dots, small = (ass_size(fonts["lyric"][1], LYRIC_SIZE), ass_size(fonts["lyric"][1], 60),
                        ass_size(fonts["label"][1], 40))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cur,{lyric},{big},{ORANGE},{WHITE},{NAVY},{SHADOW},0,0,0,0,100,100,1,0,1,6,3,5,0,0,0,1
Style: Next,{lyric},{big},{NEXT},{NEXT},{NAVY},{SHADOW},0,0,0,0,100,100,1,0,1,6,3,5,0,0,0,1
Style: Dots,{lyric},{dots},{ORANGE},{ORANGE},{NAVY},{SHADOW},0,0,0,0,100,100,0,0,1,5,2,5,0,0,0,1
Style: Label,{lab},{small},{WHITE},{WHITE},{NAVY},{SHADOW},0,0,0,0,100,100,3,0,1,4,2,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []

    def add(start, end, style, text, layer=0):
        if end > start + 0.02:
            ev.append(f"Dialogue: {layer},{ts(start)},{ts(end)},{style},,0,0,0,,{text}")

    shows, hides = [], []
    for i, ln in enumerate(lines):
        prev_hide = hides[-1] if hides else title_end
        shows.append(max(ln["s"] - LEAD, prev_hide))
        if i + 1 < len(lines):
            hides.append(min(ln["e"] + HOLD, lines[i + 1]["s"] - 0.25))
        else:
            hides.append(min(ln["e"] + 2.5, duration))
        hides[-1] = max(hides[-1], ln["e"] + 0.1)

    for i, ln in enumerate(lines):
        rows = wrap(ln["text"], lfont, spacing=1.0)
        # karaoke: wait until the first word, then sweep each word over its sung time
        parts = [f"{{\\pos({W // 2},{CUR_Y})\\fad(150,150)\\blur0.8\\k{int(round((ln['s'] - shows[i]) * 100))}}}"]
        row_of_word = []
        for r, row in enumerate(rows):
            row_of_word += [r] * len(row.split())
        for k, w in enumerate(ln["words"]):
            end = ln["words"][k + 1]["s"] if k + 1 < len(ln["words"]) else w["e"]
            dur = max(8, int(round((end - w["s"]) * 100)))
            if k > 0 and row_of_word[k] != row_of_word[k - 1]:
                sep = "\\N"
            elif k > 0:
                sep = " "
            else:
                sep = ""
            parts.append(f"{sep}{{\\kf{dur}}}{esc(w['t'])}")
        add(shows[i], hides[i], "Cur", "".join(parts), layer=1)

        # the next line waits underneath, the same size, in a deeper orange
        if i + 1 < len(lines):
            nxt = "\\N".join(esc(r) for r in wrap(lines[i + 1]["text"], lfont, spacing=1.0))
            add(shows[i], hides[i], "Next", f"{{\\pos({W // 2},{NEXT_Y})\\fad(150,0)\\blur0.8}}{nxt}")

        # count-in dots after a long gap
        gap_start = hides[i - 1] if i > 0 else title_end
        if ln["s"] - gap_start >= GAP_FOR_DOTS:
            for n, dots in enumerate(("●  ●  ●", "●  ●", "●")):
                a = ln["s"] - 3 + n
                add(max(a, shows[i]), a + 1, "Dots", f"{{\\pos({W // 2},{DOTS_Y})}}{dots}", layer=2)

    if end_start is not None:
        y = card_bottom + 60
        for k, text in enumerate(t for t in (ref, site) if t):
            add(end_start + 0.6 + 0.3 * k, duration, "Label",
                f"{{\\pos({W // 2},{y + 70 * k})\\fad(500,600)}}{esc(text.upper())}", layer=2)
    return head + "\n".join(ev) + "\n"


def duration_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def preview(args, lines, duration, title_end, end_start, card, end_card, ass_path, out_dir):
    """A sheet of finished frames, to check the look without the long render."""
    import cv2
    import scenes
    with open(args.scenes, encoding="utf-8") as f:
        spec = json.load(f)
    show = scenes.Show(spec, os.path.join(os.path.dirname(os.path.abspath(args.scenes)), "images"), lines, duration,
                       end_start, (W, H))
    shots = []
    still = os.path.join(out_dir, "_preview.png")
    for t in (float(x) for x in args.preview.split(",")):
        img = Image.fromarray(cv2.cvtColor(show.frame(t), cv2.COLOR_BGR2RGB)).convert("RGBA")
        if t <= title_end:
            img.alpha_composite(Image.open(card))
        elif end_start is not None and t >= end_start + 0.6:
            img.alpha_composite(Image.open(end_card))
        img.convert("RGB").save(still)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "_preview.png", "-vf",
                              f"setpts=PTS+{t}/TB,subtitles=filename='{os.path.basename(ass_path)}':fontsdir=fonts",
                              "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             cwd=out_dir, capture_output=True, check=True).stdout
        shots.append(Image.frombytes("RGB", (W, H), raw))
    os.remove(still)
    sheet = Image.new("RGB", (len(shots) * (W // 2), H // 2))
    for n, shot in enumerate(shots):
        sheet.paste(shot.resize((W // 2, H // 2), Image.LANCZOS), (n * (W // 2), 0))
    path = os.path.join(out_dir, "preview.png")
    sheet.save(path)
    print(f"Preview: {path}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("lyrics")
    ap.add_argument("background", nargs="?", help="a picture or a video (looped forward and backward)")
    ap.add_argument("--scenes", help="scenes.json: animated pictures instead of one background")
    ap.add_argument("--title", required=True)
    ap.add_argument("--artist", default="Daily Grace Music")
    ap.add_argument("--ref", default="", help="shown on the closing card, e.g. Inspired by Matthew 6:9–13")
    ap.add_argument("--site", default="dailygrace.faith")
    ap.add_argument("--keep", help="stretches of the song to keep, e.g. 0-2.64,32.64-116.39,153.05-end")
    ap.add_argument("--suffix", help='added to the file name, e.g. "Shorts"')
    ap.add_argument("--out")
    ap.add_argument("--force", action="store_true", help="time the words again")
    ap.add_argument("--preview", help="with --scenes: only make a picture of these seconds, e.g. 3,28,101")
    ap.add_argument("--ass-only", action="store_true", help="write the subtitle file and card but do not render")
    ap.add_argument("--look", choices=("classic", "lumen"), default="classic",
                    help="lumen: lyrics drawn in light over one animated background (see lumen.py)")
    ap.add_argument("--theme", default="harvest", help="with --look lumen: a theme from lumen.THEMES")
    ap.add_argument("--verse", help="with --look lumen: the KJV verse shown at the end")
    ap.add_argument("--verse-ref", default="", help='with --verse, e.g. "Ruth 1:16 · KJV"')
    ap.add_argument("--invite", default="", help='with --verse, e.g. "Read the whole story in the Book of Ruth"')
    ap.add_argument("--logo", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "songs",
                                                   "daily-grace-two-lines.png"))
    args = ap.parse_args()
    if not args.background and not args.scenes:
        ap.error("give a background, or --scenes")

    song = os.path.splitext(os.path.basename(args.audio))[0]
    audio_dir = os.path.dirname(os.path.abspath(args.audio))
    if os.path.basename(audio_dir).lower() == "music":
        out_dir = os.path.dirname(audio_dir)
    else:
        out_dir = os.path.join(audio_dir, "karaoke")
    os.makedirs(out_dir, exist_ok=True)
    tag = f" ({args.suffix})" if args.suffix else ""
    out = args.out or os.path.join(out_dir, f"{song} - Karaoke{tag}.mp4")
    cache = os.path.join(out_dir, f"{song}.words.json")
    duration = duration_of(args.audio)

    lyric_lines = read_lyrics(args.lyrics)
    lyric = []
    for li, (text, _) in enumerate(lyric_lines):
        for t in text.split():
            if norm(t):
                lyric.append({"t": t, "n": norm(t), "line": li})
            elif lyric:
                lyric[-1]["t"] += " " + t   # a lone mark stays with the word before it

    if args.force or not os.path.exists(cache):
        print("Timing the words (Whisper)…")
        words = transcribe(args.audio, "Song lyrics: " + " ".join(t for t, _ in lyric_lines))
        with open(cache, "w", encoding="utf-8") as f:
            json.dump(words, f, indent=0)
    with open(cache, encoding="utf-8") as f:
        words = json.load(f)

    times = time_words(lyric, words, args.audio, duration)
    lines = []
    for li, (text, section) in enumerate(lyric_lines):
        ws = [{"t": w["t"], "s": t[0], "e": t[1]} for w, t in zip(lyric, times) if w["line"] == li]
        lines.append({"text": " ".join(w["t"] for w in ws), "words": ws, "s": ws[0]["s"], "e": ws[-1]["e"],
                      "section": section})
    starts_cache = os.path.join(out_dir, f"{song}.starts.json")
    if args.force and os.path.exists(starts_cache):
        os.remove(starts_cache)
    refine_section_starts(lines, args.audio, starts_cache)

    audio_in = os.path.abspath(args.audio)
    if args.keep:
        spans = parse_keep(args.keep, duration)
        lines = remap(lines, spans)
        audio_in = os.path.join(out_dir, f"{song}{tag}.cut.wav")
        cut_audio(args.audio, spans, audio_in)
        duration = duration_of(audio_in)
        print(f"Cut to {int(duration // 60)}:{duration % 60:05.2f}")
    for ln in lines:
        m, s = divmod(ln["s"], 60)
        print(f"  {int(m)}:{s:05.2f}  {ln['text']}")

    title_end, end_start = plan_title(lines, duration)
    if args.look == "lumen":
        import lumen
        show = lumen.Show(args.background, out_dir, lines, duration, title_end, args.title, args.artist, args.ref,
                          args.verse, args.verse_ref, args.invite, args.site, args.logo, args.theme)
        if args.preview:
            lumen.preview(show, [float(x) for x in args.preview.split(",")], os.path.join(out_dir, "preview.png"))
        elif not args.ass_only:
            print(f"Drawing {show.length:.1f} s of video…")
            lumen.render(show, audio_in, duration, os.path.abspath(out))
            print(f"Video: {out}")
        return
    card = os.path.join(out_dir, f"{song}.title.png")
    end_card = card
    ass_path = os.path.join(out_dir, f"{song}{tag}.ass".replace("'", ""))    # ffmpeg's filter can't take an apostrophe
    if args.scenes:
        import modern
        import themes
        with open(args.scenes, encoding="utf-8") as f:
            theme = themes.get(json.load(f))
        end_card = os.path.join(out_dir, f"{song}.end.png")
        modern.render_card(args.title, args.artist, card, theme)
        modern.render_card(args.title, args.artist, end_card, theme, args.ref, args.site)
        ass = modern.build_ass(lines, duration, modern.prepare_fonts(out_dir), title_end, theme)
    else:
        fonts = prepare_fonts(out_dir)
        card_bottom = render_title_card(args.title, args.artist, card)
        ass = build_ass(lines, args.ref, args.site, duration, fonts, title_end, end_start, card_bottom)
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass)
    print(f"Subtitles: {ass_path}\nTitle card: {card}")
    if args.ass_only:
        return
    if args.preview:
        preview(args, lines, duration, title_end, end_start, card, end_card, ass_path, out_dir)
        return

    if args.scenes:
        import scenes
        animated = os.path.join(out_dir, f"{song}{tag}.background.mp4")
        print("Animating the pictures…")
        scenes.render(args.scenes, lines, duration, end_start, animated, (W, H), FPS)
        bg_args = ["-i", animated]
    else:
        bg_args = prepare_background(args.background, out_dir)
    graph = [f"[0:v]scale={W}:{H}:flags=lanczos,setsar=1,fps={FPS},format=yuv420p[bg]",
             "[2:v]format=rgba[ca]", "[3:v]format=rgba[cb]"]
    rise = "0"
    if args.scenes:     # the cards glide up as they appear
        rise = "60*pow(max(0,1-(t-{0:.2f})/0.7),3)"
    cur = "bg"
    if title_end > 0.6:
        graph.append(f"[ca]fade=t=in:st=0.1:d=0.4:alpha=1,fade=t=out:st={title_end - 0.4:.2f}:d=0.4:alpha=1[c1]")
        graph.append(f"[{cur}][c1]overlay=0:'{rise.format(0.1)}':enable='lte(t,{title_end:.2f})'[v1]")
        cur = "v1"
    else:
        graph.append("[ca]nullsink")
    if end_start is not None:
        graph.append(f"[cb]fade=t=in:st={end_start:.2f}:d=0.6:alpha=1[c2]")
        graph.append(f"[{cur}][c2]overlay=0:'{rise.format(end_start)}':enable='gte(t,{end_start:.2f})'[v2]")
        cur = "v2"
    else:
        graph.append("[cb]nullsink")
    # libass reads the .ass and fonts by relative paths (no drive-letter escaping), so run in their folder
    graph.append(f"[{cur}]subtitles=filename='{os.path.basename(ass_path)}':fontsdir=fonts[v]")
    cmd = (["ffmpeg", "-hide_banner", "-loglevel", "warning", "-stats", "-y"] + bg_args +
           ["-i", audio_in, "-loop", "1", "-framerate", str(FPS), "-i", card,
            "-loop", "1", "-framerate", str(FPS), "-i", end_card,
            "-filter_complex", ";".join(graph), "-map", "[v]", "-map", "1:a", "-t", f"{duration:.3f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", os.path.abspath(out)])
    subprocess.run(cmd, check=True, cwd=out_dir)
    if args.keep:
        os.remove(audio_in)
    print(f"Video: {out}")


if __name__ == "__main__":
    sys.exit(main())
