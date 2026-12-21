"""The bright look for karaoke videos with pictures (make_karaoke.py --scenes): Poppins, a light panel, no outlines.

  lyrics   dark on a light panel, changing colour as they are sung; the next line waits below in a softer colour and
           glides up into place when its turn comes
  colours  from themes.py
  cards    opening: a small "Daily Grace Music" pill over the title; closing: the same with the reference and site
"""
import os

from PIL import Image, ImageDraw, ImageFont

import make_karaoke as mk

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
LYRIC_SIZE = 86
LINE = 1.2                  # row height, in ems
CUR_Y, NEXT_Y, DOTS_Y = 1170, 1490, 992
CARD_TOP = 1060


def ass_colour(rgb):
    return "&H00%02X%02X%02X" % rgb[::-1]


def prepare_fonts(out_dir):
    """Poppins Bold for libass, with its row height set to LINE (as shipped, its rows sit too far apart)."""
    from fontTools.ttLib import TTFont
    fonts_dir = os.path.join(out_dir, "fonts")
    os.makedirs(fonts_dir, exist_ok=True)
    name, path = "Poppins Karaoke", os.path.join(fonts_dir, "PoppinsKaraoke.ttf")
    font = TTFont(os.path.join(FONTS, "Poppins-Bold.ttf"))
    for nid in (16, 17, 21, 22):
        font["name"].removeNames(nameID=nid)
    for rec in font["name"].names:
        if rec.nameID in (1, 4):
            rec.string = name
        elif rec.nameID == 2:
            rec.string = "Regular"
        elif rec.nameID == 6:
            rec.string = "PoppinsKaraoke"
    em = font["head"].unitsPerEm
    up, down = round(em * LINE * 0.76), round(em * LINE * 0.24)
    os2, hhea = font["OS/2"], font["hhea"]
    os2.usWinAscent, os2.usWinDescent = up, down
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = up, -down, 0
    hhea.ascent, hhea.descent, hhea.lineGap = up, -down, 0
    os2.usWeightClass = 400
    os2.fsSelection = (os2.fsSelection & ~0b1100001) | 0b1000000
    font["head"].macStyle = 0
    font.save(path)
    return name, path


def rounded_gradient(size, radius, left, right):
    w, h = size
    ramp = Image.new("RGB", (w, 1))
    ramp.putdata([tuple(round(a + (b - a) * x / max(1, w - 1)) for a, b in zip(left, right)) for x in range(w)])
    mask = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), radius * 4, fill=255)
    out = ramp.resize((w, h)).convert("RGBA")
    out.putalpha(mask.resize((w, h), Image.LANCZOS))
    return out


def text_mask(text, font, pad=20):
    box = font.getbbox(text)
    mask = Image.new("L", (box[2] - box[0] + 2 * pad, box[3] - box[1] + 2 * pad), 0)
    ImageDraw.Draw(mask).text((pad - box[0], pad - box[1]), text, font=font, fill=255)
    return mask


def spaced(draw, centre, y, text, font, fill, gap):
    x = centre - (sum(font.getlength(c) + gap for c in text) - gap) / 2
    for c in text:
        draw.text((x, y), c, font=font, fill=fill, anchor="lm")
        x += font.getlength(c) + gap


def render_card(title, artist, path, theme, ref="", site=""):
    img = Image.new("RGBA", (mk.W, mk.H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    mid = mk.W // 2

    # pill: equaliser bars and the artist
    label = ImageFont.truetype(os.path.join(FONTS, "Poppins-SemiBold.ttf"), 40)
    pw, ph = round(label.getlength(artist)) + 170, 84
    px, py = mid - pw // 2, CARD_TOP
    img.alpha_composite(rounded_gradient((pw, ph), ph // 2, *theme["pill"]), (px, py))
    for k, bar in enumerate((20, 38, 28, 14)):
        x = px + 42 + k * 13
        draw.rounded_rectangle((x, py + ph // 2 - bar // 2, x + 7, py + ph // 2 + bar // 2), 3, fill=theme["spark"])
    draw.text((px + 112, py + ph // 2 + 1), artist, font=label, fill="white", anchor="lm")

    # title: first row in the text colour, the rest in the warm gradient
    words, size = title.split(), 160
    while True:
        font = ImageFont.truetype(os.path.join(FONTS, "Poppins-ExtraBold.ttf"), size)
        splits = [[" ".join(words[:k]), " ".join(words[k:])] for k in range(1, len(words))] or [[title]]
        rows = min(splits, key=lambda r: max(font.getlength(x) for x in r))
        if max(font.getlength(x) for x in rows) <= 960:
            break
        size -= 4
    y = py + ph + 40 + size // 2
    for n, row in enumerate(rows):
        mask = text_mask(row, font)
        if n == 0 and len(rows) > 1:
            fill = Image.new("RGBA", mask.size, theme["text"] + (255,))
        else:
            fill = rounded_gradient(mask.size, 0, theme["warm"], theme["sung"])
        fill.putalpha(mask)
        box = font.getbbox(row, anchor="lm")
        img.alpha_composite(fill, (mid - mask.width // 2, round(y + box[1]) - 20))
        y += round(size * 1.08)
    y += 10 - size // 2 + 30

    if ref:
        small = ImageFont.truetype(os.path.join(FONTS, "Poppins-SemiBold.ttf"), 42)
        draw.text((mid, y + 20), ref, font=small, fill=theme["text"], anchor="mm")
        y += 70
    if site:
        small = ImageFont.truetype(os.path.join(FONTS, "Poppins-Bold.ttf"), 42)
        draw.text((mid, y + 20), site, font=small, fill=theme["sung"], anchor="mm")
    img.save(path)


def build_ass(lines, duration, font, title_end, theme):
    name, path = font
    pil = ImageFont.truetype(path, LYRIC_SIZE)
    size = mk.ass_size(path, LYRIC_SIZE)
    styles = "\n".join(
        f"Style: {s},{name},{z},{ass_colour(a)},{ass_colour(b)},&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1"
        for s, z, a, b in (("Cur", size, theme["sung"], theme["text"]), ("Next", size, theme["next"], theme["next"]),
                           ("Dots", 44, theme["sung"], theme["sung"])))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {mk.W}
PlayResY: {mk.H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
{styles}

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    mid = mk.W // 2

    def add(start, end, style, text, layer=0):
        if end > start + 0.02:
            ev.append(f"Dialogue: {layer},{mk.ts(start)},{mk.ts(end)},{style},,0,0,0,,{text}")

    shows, hides = [], []
    for i, ln in enumerate(lines):
        shows.append(max(ln["s"] - mk.LEAD, hides[-1] if hides else title_end))
        if i + 1 < len(lines):
            hides.append(max(min(ln["e"] + mk.HOLD, lines[i + 1]["s"] - 0.3), ln["e"] + 0.1))
        else:
            hides.append(min(ln["e"] + 2.5, duration))

    for i, ln in enumerate(lines):
        rows = mk.wrap(ln["text"], pil)
        breaks, n = set(), 0
        for row in rows[:-1]:
            n += len(row.split())
            breaks.add(n)
        # it was waiting below until now: glide up from there; otherwise rise a little as it fades in
        follows = i > 0 and shows[i] - hides[i - 1] < 0.05
        start_y, fade_in = (NEXT_Y, 60) if follows else (CUR_Y + 50, 250)
        text = [f"{{\\move({mid},{start_y},{mid},{CUR_Y},0,280)\\fad({fade_in},140)"
                f"\\k{round((ln['s'] - shows[i]) * 100)}}}"]
        for k, w in enumerate(ln["words"]):
            end = ln["words"][k + 1]["s"] if k + 1 < len(ln["words"]) else w["e"]
            gap = "" if k == 0 else ("\\N" if k in breaks else " ")
            text.append(f"{gap}{{\\kf{max(8, round((end - w['s']) * 100))}}}{mk.esc(w['t'])}")
        add(shows[i], hides[i], "Cur", "".join(text), 1)
        if i + 1 < len(lines):
            nxt = "\\N".join(mk.esc(r) for r in mk.wrap(lines[i + 1]["text"], pil))
            add(shows[i] + 0.12, hides[i], "Next",
                f"{{\\move({mid},{NEXT_Y + 50},{mid},{NEXT_Y},0,280)\\fad(250,0)}}{nxt}")
        gap_start = hides[i - 1] if i > 0 else title_end
        if ln["s"] - gap_start >= mk.GAP_FOR_DOTS:
            for n in range(3):
                a = ln["s"] - 3 + n
                add(max(a, gap_start), a + 1, "Dots", f"{{\\pos({mid},{DOTS_Y})}}" + "  ".join("●" * (3 - n)), 2)
    return head + "\n".join(ev) + "\n"
