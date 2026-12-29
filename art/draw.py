"""わらわ: parts drawn in a 200 x 120 scene, layered as in the widget app plan.
Layers: background (fixed), tail (flips every 1.5 s), body+hair (fixed), face (flips every 0.5 s).
Writes one GIF per mood into the output folder given as argv[1]."""
import math, sys, os, re
import cairocffi as cairo
from PIL import Image

S = 3                     # pixels per scene unit
X0, X1 = 30, 170          # crop of the 200-wide scene
TOP = 8
W, H = (X1 - X0) * S, (120 + TOP) * S

GROUND = {"day": "#7DB4DC", "evening": "#A85F7C", "night": "#2E2656"}   # behind the previews only: the app paints its own sky
SUN = "#FFE08A"; SUNSET = "#FFC46B"; CLOUD_PINK = "#FFD3C2"; STAR = "#F6E7B8"; TORII = "#B8323F"
HAIR = "#F2B15C"; HAIR2 = "#DD9340"; SKIN = "#FCE3D5"; CREAM = "#FFF1DE"; RED = "#D33A45"
LID = "#4A2A22"; IRIS = "#C0303A"; PUPIL = "#5A1020"; BLUSH = "#F7A7A7"; ROBE = "#FFFFFF"; ROBE_SHADE = "#E6E1EE"
MOUTH = "#8A2E2A"; TOFU = "#E9A93E"; TOFU2 = "#C9822A"; PLATE = "#FFFFFF"

def rgb(h, a=1.0):
    h = h.lstrip("#"); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

def fill(c, color, a=1.0):
    c.set_source_rgba(*rgb(color, a)); c.fill()

def oval(c, x, y, w, h, color, a=1.0):
    c.save(); c.translate(x + w / 2, y + h / 2); c.scale(w / 2, h / 2); c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); fill(c, color, a)

def rect(c, x, y, w, h, color, r=0, a=1.0):
    r = min(r, w / 2, h / 2)
    if r <= 0: c.rectangle(x, y, w, h)
    else:
        c.new_sub_path()
        c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
    fill(c, color, a)

def path(c, d, color, a=1.0):
    """SVG path with absolute M L Q Z only."""
    toks = re.findall(r"[MLQZ]|-?[\d.]+", d); i = 0; cur = (0, 0); cmd = None
    while i < len(toks):
        t = toks[i]
        if t in "MLQZ": cmd = t; i += 1
        if cmd == "Z": c.close_path(); continue
        if cmd == "M": cur = (float(toks[i]), float(toks[i + 1])); c.move_to(*cur); i += 2; cmd = "L"
        elif cmd == "L": cur = (float(toks[i]), float(toks[i + 1])); c.line_to(*cur); i += 2
        elif cmd == "Q":
            qx, qy, x, y = map(float, toks[i:i + 4]); x0, y0 = cur
            c.curve_to(x0 + 2 / 3 * (qx - x0), y0 + 2 / 3 * (qy - y0), x + 2 / 3 * (qx - x), y + 2 / 3 * (qy - y), x, y)
            cur = (x, y); i += 4
    fill(c, color, a)

def poly(c, pts, color, a=1.0):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    c.close_path(); fill(c, color, a)

def stroke(c, pts, color, width, a=1.0, curve=None):
    c.set_line_width(width); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(*pts[0])
    if curve: c.curve_to(*curve)
    else:
        for p in pts[1:]: c.line_to(*p)
    c.set_source_rgba(*rgb(color, a)); c.stroke()

def rotated(c, deg, cx, cy, fn):
    c.save(); c.translate(cx, cy); c.rotate(math.radians(deg)); c.translate(-cx, -cy); fn(); c.restore()

def star4(c, x, y, r, color, a=1.0):
    k = r * 0.28
    poly(c, [(x, y - r), (x + k, y - k), (x + r, y), (x + k, y + k), (x, y + r), (x - k, y + k), (x - r, y), (x - k, y - k)], color, a)

# ---------- layers ----------
def crescent(c, x, y, r, x2, y2, r2, color):
    """The disc (x, y, r) minus the disc (x2, y2, r2), as one path so that whatever is behind shows through."""
    d = math.hypot(x2 - x, y2 - y); t = math.atan2(y2 - y, x2 - x)
    a = math.acos((d * d + r * r - r2 * r2) / (2 * d * r)); b = math.acos((d * d + r2 * r2 - r * r) / (2 * d * r2))
    c.arc(x, y, r, t + a, t + 2 * math.pi - a)
    c.arc_negative(x2, y2, r2, t + math.pi + b, t + math.pi - b)
    c.close_path(); fill(c, color)

def cloud(c, x, y, s, color, a=1.0):
    """A cloud with a flat bottom, (x, y) = bottom left, 24 * s wide."""
    c.move_to(x + 4 * s, y)
    c.arc(x + 4 * s, y - 4 * s, 4 * s, math.pi / 2, 1.4 * math.pi)
    c.arc(x + 11 * s, y - 7 * s, 6 * s, 1.1 * math.pi, 1.85 * math.pi)
    c.arc(x + 19 * s, y - 5 * s, 5 * s, 1.4 * math.pi, 2.5 * math.pi)
    c.close_path(); fill(c, color, a)

def background(c, sky="night"):
    c.set_source_rgba(*rgb(GROUND[sky])); c.paint()
    if sky == "night":
        for x, y in [(70, -4), (128, -6), (22, 14), (48, 6), (175, 34), (186, 18), (40, 44), (60, 26), (160, 48)]:
            oval(c, x, y, 2.5, 2.5, STAR)
        crescent(c, 150, 12, 10, 155, 8, 9, STAR)
    elif sky == "day":
        oval(c, 140, 2, 20, 20, SUN)
        cloud(c, 36, 20, 1, "#FFFFFF", 0.9); cloud(c, 146, 50, 0.8, "#FFFFFF", 0.9); cloud(c, 34, 48, 0.6, "#FFFFFF", 0.7)
    else:
        oval(c, 137, 26, 26, 26, SUNSET)
        cloud(c, 34, 24, 1, CLOUD_PINK, 0.8); cloud(c, 148, 52, 0.8, CLOUD_PINK, 0.9); cloud(c, 38, 50, 0.6, CLOUD_PINK, 0.6)
        oval(c, 128, -4, 2.5, 2.5, STAR)
    # torii: two posts, one tie beam, and the top lintel curving up a little at both ends
    rect(c, 46, 62, 6, 68, TORII); rect(c, 148, 62, 6, 68, TORII)
    rect(c, 40, 76, 120, 4, TORII)
    path(c, "M36 58.5Q100 61.5 164 58.5L164 63.5Q100 66.5 36 63.5Z", TORII)

def tail(c, deg):
    def draw():
        path(c, "M120 116Q150 108 143 72Q141 64 136 66Q138 96 116 104Z", HAIR)
        oval(c, 134.5, 57, 11, 11, CREAM)
    rotated(c, deg, 126, 112, draw)

def body(c):
    rect(c, 66, 24, 68, 92, HAIR2, 30)                       # back hair
    rect(c, 73.5, 92, 53, 30, ROBE, 12)                       # white robe
    rect(c, 95.5, 82, 9, 11, SKIN)                            # neck
    poly(c, [(86, 91), (100, 108), (114, 91)], RED)           # red under-collar
    poly(c, [(90.5, 91), (100, 102.5), (109.5, 91)], SKIN)
    stroke(c, [(84.5, 92), (100, 110), (115.5, 92)], ROBE_SHADE, 1.2)   # edge of the white collar
    rect(c, 99.5, 108, 1, 15, "#C8C0D0")

def ear(c, k, flick):
    def draw():
        poly(c, [(100 + k * 30, 0), (100 + k * 25, 41), (100 + k * 9, 25)], HAIR)
        poly(c, [(100 + k * 28.5, 8), (100 + k * 24, 34), (100 + k * 14, 26)], CREAM)
        poly(c, [(100 + k * 32, 33), (100 + k * 24.5, 31), (100 + k * 26.5, 41)], RED)
    rotated(c, k * flick, 100 + k * 18, 34, draw)

# eyes: kinds open / blink / smile / squeeze / sparkle / smug / side
def eye(c, x, kind, lid=2, look=0, side=1, down=0):
    if kind == "blink":
        stroke(c, [(x - 6, 63), (x + 6, 63)], LID, 2.2, curve=(x - 2, 65.5, x + 2, 65.5, x + 6, 63)); return
    if kind == "smile":       # ^ ^
        stroke(c, [(x - 6, 65)], LID, 2.2, curve=(x - 3, 59, x + 3, 59, x + 6, 65)); return
    if kind == "smug":        # flat closed, a little lifted at the outer end
        o = 6 * side
        stroke(c, [(x - o, 64)], LID, 2.2, curve=(x - o / 2, 61.5, x + o / 2, 61.5, x + o, 62)); return
    if kind == "squeeze":     # > <
        o = 5 * side
        stroke(c, [(x - o, 58.5), (x + o, 63), (x - o, 67.5)], LID, 2.0); return
    if kind == "tight":       # shut hard, with little lashes at the outer corner
        o = 6 * side
        stroke(c, [(x - o, 64.5)], LID, 2.4, curve=(x - o / 2, 61, x + o / 2, 61, x + o, 64.5))
        stroke(c, [(x + o, 64.5), (x + o * 1.35, 62.5)], LID, 1.2); stroke(c, [(x + o * 0.9, 63.2), (x + o * 1.2, 60.8)], LID, 1.2); return
    big = 1.15 if kind in ("sparkle", "uru") else 1.0
    ew, eh = 14 * big, 13 * big
    oval(c, x - ew / 2, 62.5 - eh / 2, ew, eh, "#FFFFFF")
    ix = x + look
    oval(c, ix - 4.5 * big, 63 + down - 5.75 * big, 9 * big, 11.5 * big, IRIS)
    oval(c, ix - 2.5 * big, 64.5 + down - 3.5 * big, 5 * big, 7 * big, PUPIL)
    if kind == "sparkle":
        star4(c, ix - 1.2, 61, 3.0, "#FFFFFF"); oval(c, ix + 1.2, 65.5, 1.8, 1.8, "#FFFFFF")
    elif kind == "uru":
        oval(c, ix - 3.6, 58, 4.2, 4.2, "#FFFFFF"); oval(c, ix + 0.6, 64.5, 2.2, 2.2, "#FFFFFF"); oval(c, ix - 2.4, 66.2, 1.3, 1.3, "#FFFFFF")
    else:
        oval(c, ix - 3 + look * 0.2, 58 + down, 3, 3, "#FFFFFF")
    if lid > 0: rect(c, x - 8, 50, 16, 6 + lid, SKIN)
    rect(c, x - 7.8, 55.4 + max(lid, 0), 15.6, 1.7, LID, 0.85)

def mouth(c, kind):
    if kind == "smirk": path(c, "M95 73Q100 77.5 105 72Q100 75.5 95 73Z", "#6B2A22")
    elif kind == "open": path(c, "M95.5 72L104.5 72Q104 79 100 79Q96 79 95.5 72Z", MOUTH); oval(c, 97.5, 75.5, 5, 3, "#FF8A8A")
    elif kind == "shut": stroke(c, [(97, 73.5), (103, 73.5)], "#6B2A22", 1.4)
    elif kind == "wavy": stroke(c, [(95.5, 74), (98, 72.5), (100, 74), (102, 72.5), (104.5, 74)], "#6B2A22", 1.3)
    elif kind == "smug": path(c, "M95.8 72.4Q100 76.6 104.2 71.8Q100 75.3 95.8 72.4Z", "#6B2A22")
    elif kind == "drool":
        path(c, "M94.5 71L105.5 71Q105 80 100 80Q95 80 94.5 71Z", MOUTH); oval(c, 97, 75.5, 6, 3.5, "#FF8A8A")
        path(c, "M103.5 78Q104.5 82 103.5 83.5Q102.5 82 103.5 78Z", "#BFE3FF")
    elif kind == "pout": path(c, "M96 74.5Q100 71 104 74.5Q100 73 96 74.5Z", "#6B2A22")
    elif kind == "sleep": oval(c, 98.5, 73, 3, 2.5, MOUTH)
    elif kind == "munyu": stroke(c, [(97, 74), (98.5, 73), (100, 74), (101.5, 73), (103, 74)], "#6B2A22", 1.3)
    elif kind == "awa1": path(c, "M97 72.5Q100 71 103 72.5Q103.5 77 100 77Q96.5 77 97 72.5Z", MOUTH)
    elif kind == "awa2": path(c, "M97.5 73Q100 72 102.5 73Q103 75.5 100 75.5Q97 75.5 97.5 73Z", MOUTH)
    elif kind == "fufun": path(c, "M95.5 73.6Q101 75.6 105.5 72Q101 74.2 95.5 73.6Z", "#6B2A22")
    elif kind == "pursed":
        stroke(c, [(97, 73.5)], "#6B2A22", 1.4, curve=(98.5, 75, 101.5, 75, 103, 73.5))
        path(c, "M102.5 74.5Q103.6 78.5 102.5 80Q101.4 78.5 102.5 74.5Z", "#BFE3FF")
    elif kind == "lick":
        path(c, "M95 72.5Q100 77.5 105 72.5Q100 75.5 95 72.5Z", "#6B2A22")
        path(c, "M101.5 74.6Q104.5 74 105 76.5Q104 79 101.8 77.2Z", "#FF7B8A")
    elif kind == "paa":
        path(c, "M93.5 71L106.5 71Q106 81 100 81Q94 81 93.5 71Z", MOUTH); oval(c, 96.5, 76, 7, 4, "#FF8A8A")
    # ふだん variants
    elif kind == "smirk_thin": path(c, "M95.5 73Q100 76.4 104.5 72.3Q100 75 95.5 73Z", "#6B2A22")
    elif kind == "flat": stroke(c, [(96.5, 73.4)], "#6B2A22", 1.1, curve=(98.5, 74.6, 101.5, 74.6, 103.5, 73.4))
    elif kind == "tiny": stroke(c, [(98, 73.6)], "#6B2A22", 1.1, curve=(99.2, 74.4, 100.8, 74.4, 102, 73.6))
    elif kind == "side": stroke(c, [(96, 74)], "#6B2A22", 1.1, curve=(99, 74.8, 102, 74.4, 104, 72.6))
    # 話す variants (open frame)
    elif kind == "open_s": path(c, "M96.5 72.5L103.5 72.5Q103.2 76.5 100 76.5Q96.8 76.5 96.5 72.5Z", MOUTH); oval(c, 98.2, 74.6, 3.6, 1.8, "#FF8A8A")
    elif kind == "open_o": oval(c, 97.8, 71.8, 4.4, 4.8, MOUTH); oval(c, 98.6, 74.2, 2.8, 1.8, "#FF8A8A")
    elif kind == "open_w": path(c, "M96 72.8Q100 72 104 72.8Q103.6 75.4 100 75.4Q96.4 75.4 96 72.8Z", MOUTH)
    # うとうと variants
    elif kind == "sleep_v": path(c, "M98.3 73L101.7 73Q101.2 75.6 100 75.6Q98.8 75.6 98.3 73Z", MOUTH)
    elif kind == "sleep_line": stroke(c, [(97.5, 73.8)], "#6B2A22", 1.1, curve=(99, 74.8, 101, 74.8, 102.5, 73.8))
    elif kind == "sleep_w": stroke(c, [(96.8, 73.2), (98.4, 74.6), (100, 73.4), (101.6, 74.6), (103.2, 73.2)], "#6B2A22", 1.0)
    elif kind == "sleep_drool":
        stroke(c, [(97.5, 73.8)], "#6B2A22", 1.1, curve=(99, 74.8, 101, 74.8, 102.5, 73.8))
        path(c, "M102.2 74.2Q103.4 78 102.2 79.4Q101 78 102.2 74.2Z", "#BFE3FF")
    elif kind == "mu": stroke(c, [(96.5, 75), (98, 73.3), (102, 73.3), (103.5, 75)], "#6B2A22", 1.5)

def blush(c, strong=False, lines=False):
    if strong:
        oval(c, 74.5, 70, 12, 5.5, BLUSH, 0.95); oval(c, 113.5, 70, 12, 5.5, BLUSH, 0.95)
        if lines:
            for bx in (76.5, 115.5):
                for j in range(3): stroke(c, [(bx + j * 3.2, 74.5), (bx + j * 3.2 + 2, 70.5)], "#E46F7A", 0.8)
    else:
        oval(c, 78, 68, 9, 4, BLUSH); oval(c, 113, 68, 9, 4, BLUSH)

def head(c, f):
    """f: dict with eyes, mouth, tilt, flickL, flickR, blush, extra."""
    def draw():
        ear(c, -1, f.get("flickL", 0)); ear(c, 1, f.get("flickR", 0))
        oval(c, 73, 28, 54, 58, SKIN)
        if f.get("puff"): oval(c, 108, 64, 20, 18, SKIN)          # puffed cheek
        path(c, "M73 50Q73 20 100 19Q127 20 127 50L122 58L116 45L110 56L103 43L97 54L90 44L84 56L78 46Z", HAIR)
        rect(c, 67, 40, 10, 58, HAIR, 5); rect(c, 123, 40, 10, 58, HAIR, 5)
        el, er = f["eyes"] if isinstance(f["eyes"], tuple) else (f["eyes"], f["eyes"])
        eye(c, 88, el, f.get("lid", 2), f.get("look", 0), -1, f.get("down", 0)); eye(c, 112, er, f.get("lid", 2), f.get("look", 0), 1, f.get("down", 0))
        blush(c, f.get("blush", 0) >= 1, f.get("blush", 0) >= 2)
        mouth(c, f["mouth"])
        if f.get("sweat"): path(c, "M128 40Q132 47 128 49Q124 47 128 40Z", "#BFE3FF")
    rotated(c, f.get("tilt", 0), 100, 84, draw)
    for e in f.get("extra", []): e(c)

# extras drawn on top of everything
def sparkles(phase):
    def draw(c):
        pts = [(140, 30, 5), (150, 44, 3), (58, 36, 3.5)] if phase == 0 else [(144, 36, 4), (136, 24, 2.5), (54, 30, 4.5)]
        for x, y, r in pts: star4(c, x, y, r, "#FFE27A")
    return draw

def aburaage(dy):
    def draw(c):
        oval(c, 38, 103 + dy, 34, 9, PLATE)                         # plate
        rect(c, 42, 92 + dy, 26, 13, TOFU, 4)                      # deep-fried tofu
        for j in range(4): oval(c, 46 + j * 5.5, 96 + dy + (j % 2) * 3, 2.2, 1.6, TOFU2)
        rect(c, 43.5, 93 + dy, 10, 2.5, "#F6CB78", 1.2)           # shine
        for x, y in [(47, 84), (57, 80), (66, 85)]:
            stroke(c, [(x, y + dy), (x, y + dy - 4)], "#FFFFFF", 0.9, 0.7)   # steam
    return draw

def steam(phase):
    def draw(c):
        pts = [(78, 12, 5), (122, 10, 6)] if phase == 0 else [(74, 6, 6.5), (126, 4, 5)]
        for x, y, r in pts:
            oval(c, x - r, y - r * 0.7, r * 2, r * 1.4, "#FFFFFF", 0.85); oval(c, x - r * 0.3, y - r * 1.1, r * 1.4, r * 1.2, "#FFFFFF", 0.85)
    return draw

def huff(phase):
    def draw(c):
        if phase: 
            for dx, dy in [(0, 0), (3.5, 2.5)]:
                stroke(c, [(108 + dx, 70 + dy), (112 + dx, 68.5 + dy)], CREAM, 1.2)
    return draw

def anger(big):
    def draw(c):
        x, y, r = 120, 30, 4.5 if big else 3.8
        for a in range(4):
            def arm(a=a):
                path(c, f"M{x - 0.8} {y - r}Q{x - 0.8} {y - 1.2} {x - r} {y - 0.8}L{x - r} {y + 0.8}Q{x + 0.8} {y + 0.8} {x + 0.8} {y - r}Z", "#E0414B")
            rotated(c, a * 90, x, y, arm)
    return draw

def udon(dy):
    def draw(c):
        c.save(); c.translate(60, 100); c.scale(1.2, 1.2); c.translate(-54, -100); _udon(c, dy); c.restore()
    return draw

def _udon(c, dy):
    if True:
        for x, y in [(42, 76), (51, 71), (60, 77)]:
            stroke(c, [(x, y + dy)], "#FFFFFF", 1.1, 0.75, curve=(x - 2.5, y - 3 + dy, x + 2.5, y - 5 + dy, x, y - 8 + dy))
        oval(c, 32, 84, 44, 8, "#E9C98F")                                  # broth
        path(c, "M32 88Q33 104 54 105Q75 104 76 88Z", "#9B2335")            # bowl
        rect(c, 46, 103, 16, 4, "#7A1A29", 1.5)
        path(c, "M35 87Q37 79 46 80Q55 78 62 81Q70 79 72 86Q63 90 54 89Q44 91 35 87Z", "#D8952F")   # fried tofu on top
        path(c, "M38 85Q44 81.5 52 82.5Q60 81 67 83Q60 85.5 52 85Q44 86.5 38 85Z", "#EDB24E")
        for x, y in [(43, 84), (49, 83), (55, 84.5), (61, 83.2), (66, 85)]: oval(c, x, y, 2, 1.3, "#C27C22")
        for x, y in [(70, 86.5), (73, 87.5), (36, 87.8)]: oval(c, x, y, 2.4, 1.6, "#6DBB5A")   # green onion

def zzz(phase):
    def draw(c):
        c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for i, (x, y, s) in enumerate([(58, 46, 8), (50, 36, 10), (40, 24, 13)]):
            if i <= phase:
                c.set_font_size(s); c.move_to(x, y); c.set_source_rgba(*rgb(CREAM)); c.show_text("z")
    return draw

def heart(c, x, y, r, color):
    path(c, f"M{x} {y + r}Q{x - 2 * r} {y - 0.2 * r} {x - r} {y - r}Q{x} {y - 1.4 * r} {x} {y - 0.4 * r}Q{x} {y - 1.4 * r} {x + r} {y - r}Q{x + 2 * r} {y - 0.2 * r} {x} {y + r}Z", color)

# ---------- moods: 12 face steps of 0.5 s, tail flips every 3 steps ----------
B = dict(eyes="open", mouth="smirk")
MOODS = {
    "1d_futsuu": [dict(eyes="open", mouth="tiny")] * 5 + [dict(eyes="blink", mouth="tiny")] + [dict(eyes="open", mouth="tiny")] * 3 + [dict(eyes="open", mouth="tiny", flickL=-18)] + [dict(eyes="open", mouth="tiny")] * 2,
    "1e_futsuu": [dict(eyes="open", mouth="side")] * 5 + [dict(eyes="blink", mouth="side")] + [dict(eyes="open", mouth="side")] * 3 + [dict(eyes="open", mouth="side", flickL=-18)] + [dict(eyes="open", mouth="side")] * 2,
    "2b_hanasu": [dict(eyes="open", mouth="open_s"), dict(eyes="open", mouth="tiny")] * 2 + [dict(eyes="open", mouth="open_s"), dict(eyes="blink", mouth="tiny")] + [dict(eyes="open", mouth="open_s"), dict(eyes="open", mouth="tiny")] * 3,
    "6b_utouto": [dict(eyes="blink", mouth="sleep" if i < 16 else "sleep_drool", tilt=7 if (i // 2) % 2 == 0 else 11, flickL=14, flickR=14, extra=[zzz(i % 3)]) for i in range(24)],

    "1_futsuu": [B] * 5 + [dict(B, eyes="blink")] + [B] * 3 + [dict(B, flickL=-18)] + [B] * 2,
    "2_hanasu": [dict(B, mouth="open"), dict(B, mouth="shut")] * 2 + [dict(B, mouth="open"), dict(B, eyes="blink", mouth="shut")] + [dict(B, mouth="open"), dict(B, mouth="shut")] * 3,
    "4_doyaru": [dict(eyes="smug", mouth="smug", tilt=4, flickL=-6, extra=[sparkles(i % 2)]) for i in range(12)],
    "6_utouto": [dict(eyes="blink", mouth="sleep", tilt=7 if (i // 2) % 2 == 0 else 11, flickL=14, flickR=14, extra=[zzz(i % 3)]) for i in range(12)],
    "7_sune": [dict(eyes=("open", "open"), look=-2.5, lid=4, mouth="pout", tilt=-6, puff=True, flickL=12, flickR=8)] * 7 +
              [dict(eyes="blink", mouth="pout", tilt=-6, puff=True, flickL=12, flickR=8)] + [dict(eyes="open", look=-2.5, lid=4, mouth="pout", tilt=-6, puff=True, flickL=12, flickR=8)] * 4,
    "3_tereru": ([dict(eyes="open", look=-2.2, lid=1, mouth="munyu", blush=2, flickL=20, flickR=20, tilt=-3)] * 4 +
                 [dict(eyes="tight", mouth="munyu", blush=2, flickL=26, flickR=26, tilt=-5)] * 2) * 2,
    "3b_tereru": [dict(eyes="open", lid=5, down=1.5, look=[-1.6, -1.6, -1.6, 1.4, 1.4, -1.6][i % 6], mouth="awa1" if i % 2 == 0 else "awa2", blush=2, flickL=24 + (4 if i % 3 == 0 else 0), flickR=24 + (4 if i % 3 == 1 else 0), tilt=-2) for i in range(12)],
    "3c_tereru": [dict(eyes="open", lid=5, down=1.5, look=-1, mouth="awa1" if i % 2 == 0 else "awa2", blush=2, flickL=24, flickR=24, tilt=-2, extra=[steam(i % 2)] if i % 6 < 4 else []) for i in range(12)],
    "4b_fufun": [dict(eyes="open", lid=6, look=2.5, mouth="fufun", tilt=-7, flickL=-4, flickR=-4, extra=[huff(i % 3 == 0)]) for i in range(12)],
    "5a_aburaage": [dict(eyes="sparkle", lid=-1, mouth="drool" if i % 4 < 2 else "open", blush=1, flickL=-10 if i % 2 else 0, flickR=-10 if i % 2 else 0,
                        extra=[aburaage(-1.5 if i % 2 else 0)]) for i in range(12)],
    "5b_aburaage": [dict(eyes="sparkle", lid=1, mouth="pursed", blush=1, flickL=-10 if i % 2 else 0, flickR=-10 if i % 2 else 0,
                        extra=[aburaage(-1.5 if i % 2 else 0)]) for i in range(12)],
    "5c_aburaage": [dict(eyes="sparkle", lid=-1, mouth="lick" if i % 4 < 2 else "smirk", blush=1, flickL=-10 if i % 2 else 0, flickR=-10 if i % 2 else 0,
                        extra=[aburaage(-1.5 if i % 2 else 0)]) for i in range(12)],
    "5d_aburaage": [dict(eyes="uru", lid=-1, mouth="paa", blush=1, flickL=-14 if i % 2 else -4, flickR=-14 if i % 2 else -4,
                        extra=[aburaage(-1.5 if i % 2 else 0)]) for i in range(12)],
    "7b_mutto": [dict(eyes="open", lid=4, mouth="mu", blush=1, flickL=14, flickR=14, extra=[anger(i % 2 == 0)]) for i in range(5)] +
                [dict(eyes="blink", mouth="mu", blush=1, flickL=14, flickR=14, extra=[anger(True)])] +
                [dict(eyes="open", lid=4, mouth="mu", blush=1, flickL=14, flickR=14, extra=[anger(i % 2 == 0)]) for i in range(6)],
}
TAILS = {"3c_tereru": [0, 6, 0, -4], "5a_aburaage": [10, 28, 10, -14], "5b_aburaage": [10, 28, 10, -14], "5c_aburaage": [10, 28, 10, -14], "5d_aburaage": [14, 32, 14, -16], "7b_mutto": [-2, 4, -2, 4], "4b_fufun": [10, 24, 10, -6], "3b_tereru": [0, 6, 0, -4], "6_utouto": [2, 4, 2, 0], "7_sune": [-4, 2, -4, 2], "5_aburaage": [10, 28, 10, -14], "4_doyaru": [6, 20, 6, -8]}

def frame(face, tail_deg):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf); c.scale(S, S); c.translate(-X0, TOP)
    background(c); tail(c, tail_deg); body(c); head(c, face)
    buf = surf.get_data()
    img = Image.frombuffer("RGBA", (W, H), bytes(buf), "raw", "BGRA", 0, 1).convert("RGB")
    return img

def main(out):
    os.makedirs(out, exist_ok=True)
    for name, faces in MOODS.items():
        tails = TAILS.get(name, [4, 18, 4, -10])
        imgs = [frame(f, tails[(i // 3) % 4]) for i, f in enumerate(faces)]
        pal = imgs[0].quantize(colors=128, method=Image.MEDIANCUT)
        frames = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
        frames[0].save(os.path.join(out, name + ".gif"), save_all=True, append_images=frames[1:], duration=500, loop=0, disposal=1)
        imgs[0].save(os.path.join(out, name + "_still.png"))
    print("done")

if __name__ == "__main__":
    main(sys.argv[1])
