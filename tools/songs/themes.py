"""Colour themes for the bright karaoke look. A song picks one in its scenes.json: "theme": "morning".

All are light: the panel stays pale and the words dark, so they are easy to read (never a dark or grey panel).
  panel   base colour of the lyric panel       lights  the soft colours drifting through it: (rgb, x, y, radius, seconds)
  text    the line being sung                  sung    the colour its words turn as they are sung
  next    the line waiting below               warm    start of the title's gradient, which ends in `sung`
  pill    gradient of the artist's label       spark   the little bars on it
"""
THEMES = {
    # Let the Children Come: cream, peach, gold, sky and rose; navy words turning coral
    "sunrise": {
        "panel": (255, 248, 236),
        "lights": (((255, 214, 176), 0.15, 0.25, 0.42, 23), ((255, 231, 158), 0.85, 0.55, 0.40, 31),
                   ((206, 232, 255), 0.25, 0.85, 0.42, 27), ((255, 218, 214), 0.75, 0.05, 0.36, 37)),
        "text": (16, 38, 92), "sung": (224, 52, 48), "next": (92, 108, 142), "warm": (245, 112, 24),
        "pill": ((16, 38, 92), (34, 74, 160)), "spark": (255, 196, 61)},
    # And the Father Ran: fresh mint, aqua and pale lemon; deep teal words turning burnt orange
    "morning": {
        "panel": (240, 252, 246),
        "lights": (((176, 236, 216), 0.15, 0.25, 0.42, 23), ((255, 243, 178), 0.85, 0.55, 0.38, 31),
                   ((176, 228, 246), 0.25, 0.85, 0.42, 27), ((206, 244, 206), 0.75, 0.05, 0.36, 37)),
        "text": (4, 66, 78), "sung": (208, 66, 0), "next": (62, 112, 120), "warm": (240, 138, 0),
        "pill": ((4, 78, 90), (10, 132, 134)), "spark": (255, 206, 84)},
    # Not Alone in the Fire: lavender, peach and soft pink; deep indigo words turning raspberry
    "lavender": {
        "panel": (251, 247, 255),
        "lights": (((222, 208, 255), 0.15, 0.25, 0.42, 23), ((255, 222, 192), 0.85, 0.55, 0.40, 31),
                   ((208, 222, 255), 0.25, 0.85, 0.42, 27), ((255, 212, 228), 0.75, 0.05, 0.36, 37)),
        "text": (44, 28, 112), "sung": (206, 16, 88), "next": (104, 90, 152), "warm": (240, 100, 40),
        "pill": ((44, 28, 112), (108, 64, 186)), "spark": (255, 200, 80)},
    # When God Says Go: sky blue and soft gold; royal blue words turning the gold of a lit lamp
    "sky": {
        "panel": (241, 249, 255),
        "lights": (((178, 220, 255), 0.15, 0.25, 0.42, 23), ((255, 232, 150), 0.85, 0.55, 0.42, 31),
                   ((190, 238, 250), 0.25, 0.85, 0.40, 27), ((255, 240, 196), 0.75, 0.05, 0.38, 37)),
        "text": (0, 52, 138), "sung": (192, 84, 0), "next": (74, 108, 156), "warm": (244, 158, 0),
        "pill": ((0, 60, 150), (0, 116, 204)), "spark": (255, 208, 70)},
    # Help Me Believe: blush pink, apricot and butter; deep plum words turning bright blue
    "blossom": {
        "panel": (255, 247, 248),
        "lights": (((255, 208, 220), 0.15, 0.25, 0.42, 23), ((255, 224, 190), 0.85, 0.55, 0.42, 31),
                   ((255, 238, 190), 0.25, 0.85, 0.40, 27), ((236, 222, 255), 0.75, 0.05, 0.36, 37)),
        "text": (92, 14, 72), "sung": (0, 98, 200), "next": (142, 92, 130), "warm": (0, 158, 196),
        "pill": ((92, 14, 72), (170, 40, 120)), "spark": (255, 206, 110)},
    # You Don't Have to Hide: spring green, lemon and a little aqua; deep leaf-green words turning violet
    "garden": {
        "panel": (247, 254, 240),
        "lights": (((200, 240, 178), 0.15, 0.25, 0.42, 23), ((255, 244, 160), 0.85, 0.55, 0.40, 31),
                   ((186, 240, 220), 0.25, 0.85, 0.42, 27), ((234, 226, 255), 0.75, 0.05, 0.36, 37)),
        "text": (10, 72, 40), "sung": (128, 24, 196), "next": (74, 122, 92), "warm": (206, 50, 160),
        "pill": ((10, 80, 44), (40, 140, 70)), "spark": (255, 222, 90)},
}
DEFAULT = "sunrise"


def get(spec):
    return THEMES[spec.get("theme", DEFAULT)]
