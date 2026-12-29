"""Export the layers of わらわ (drawn in draw.py) as Android VectorDrawables.

A recording context stands in for cairo: it keeps the transform, turns every
fill and stroke into one absolute path, and writes them as <path> elements.
Output (argv[1] = repo root):
  app/src/main/res/drawable/warawa_bg_<sky>.xml, warawa_body.xml,
  warawa_tail_<n>.xml, warawa_face_<mood>_<n>.xml
  art/sequences.json
  art/svg/*.svg (same paths, for previews)
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draw

VIEW_W, VIEW_H = draw.X1 - draw.X0, 120 + draw.TOP


def mul(m, n):
    a, b, c, d, e, f = m; A, B, C, D, E, F = n
    return (a * A + c * B, b * A + d * B, a * C + c * D, b * C + d * D, a * E + c * F + e, b * E + d * F + f)


class Rec:
    """The subset of cairocffi.Context that draw.py uses."""
    def __init__(self):
        self.m = (1, 0, 0, 1, -draw.X0, draw.TOP)   # crop to the widget view
        self.stack = []; self.d = []; self.color = (0, 0, 0, 1); self.lw = 1; self.out = []; self.font = 10; self.cur = (0, 0)

    def pt(self, x, y):
        a, b, c, d, e, f = self.m; return (a * x + c * y + e, b * x + d * y + f)

    def save(self): self.stack.append(self.m)
    def restore(self): self.m = self.stack.pop()
    def translate(self, x, y): self.m = mul(self.m, (1, 0, 0, 1, x, y))
    def scale(self, x, y): self.m = mul(self.m, (x, 0, 0, y, 0, 0))
    def rotate(self, r): c, s = math.cos(r), math.sin(r); self.m = mul(self.m, (c, s, -s, c, 0, 0))

    def move_to(self, x, y): self.cur = (x, y); p = self.pt(x, y); self.d.append("M%.2f %.2f" % p)
    def line_to(self, x, y): self.cur = (x, y); p = self.pt(x, y); self.d.append("L%.2f %.2f" % p)
    def curve_to(self, x1, y1, x2, y2, x, y):
        self.cur = (x, y); ps = [self.pt(x1, y1), self.pt(x2, y2), self.pt(x, y)]
        self.d.append("C" + " ".join("%.2f %.2f" % p for p in ps))
    def close_path(self): self.d.append("Z")
    def new_sub_path(self): pass

    def arc(self, cx, cy, r, a1, a2):
        n = max(1, math.ceil(abs(a2 - a1) / (math.pi / 2) - 1e-9)); step = (a2 - a1) / n
        k = 4 / 3 * math.tan(step / 4)
        x0, y0 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        if not self.d or self.d[-1] == "Z": self.move_to(x0, y0)
        else: self.line_to(x0, y0)
        for i in range(n):
            t1, t2 = a1 + i * step, a1 + (i + 1) * step
            p1 = (cx + r * (math.cos(t1) - k * math.sin(t1)), cy + r * (math.sin(t1) + k * math.cos(t1)))
            p2 = (cx + r * (math.cos(t2) + k * math.sin(t2)), cy + r * (math.sin(t2) - k * math.cos(t2)))
            self.curve_to(*p1, *p2, cx + r * math.cos(t2), cy + r * math.sin(t2))

    arc_negative = arc   # arc() already follows the sign of a2 - a1

    def rectangle(self, x, y, w, h):
        self.move_to(x, y); self.line_to(x + w, y); self.line_to(x + w, y + h); self.line_to(x, y + h); self.close_path()

    def set_source_rgba(self, r, g, b, a=1.0): self.color = (r, g, b, a)
    def set_line_width(self, w): self.lw = w
    def set_line_cap(self, c): pass
    def set_line_join(self, j): pass

    def hexc(self):
        r, g, b, _ = self.color; return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))

    def fill(self):
        if self.d: self.out.append(dict(d=" ".join(self.d), fill=self.hexc(), alpha=self.color[3]))
        self.d = []

    def stroke(self):
        a, b, c, d, _, _ = self.m
        if self.d: self.out.append(dict(d=" ".join(self.d), stroke=self.hexc(), alpha=self.color[3], width=self.lw * math.sqrt(abs(a * d - b * c))))
        self.d = []

    def paint(self):
        self.out.append(dict(d="M0 0 L%d 0 L%d %d L0 %dZ" % (VIEW_W, VIEW_W, VIEW_H, VIEW_H), fill=self.hexc(), alpha=self.color[3]))

    def select_font_face(self, *a): pass
    def set_font_size(self, s): self.font = s
    def show_text(self, t):          # only "z" is used: draw it as a stroked glyph
        x, y = self.cur; s = self.font; col = self.color; lw = self.lw
        self.d = []; self.move_to(x, y - 0.55 * s); self.line_to(x + 0.5 * s, y - 0.55 * s); self.line_to(x, y); self.line_to(x + 0.5 * s, y)
        self.set_line_width(0.13 * s); self.stroke(); self.lw = lw; self.color = col


def record(fn):
    r = Rec(); fn(r); return r.out


def vd(paths):
    lines = ['<?xml version="1.0" encoding="utf-8"?>',
             '<vector xmlns:android="http://schemas.android.com/apk/res/android"',
             '    android:width="%ddp" android:height="%ddp"' % (VIEW_W, VIEW_H),
             '    android:viewportWidth="%d" android:viewportHeight="%d">' % (VIEW_W, VIEW_H)]
    for p in paths:
        a = ['    <path android:pathData="%s"' % p["d"]]
        if "fill" in p:
            a.append('        android:fillColor="%s"' % p["fill"])
            if p["alpha"] < 1: a.append('        android:fillAlpha="%.2f"' % p["alpha"])
        else:
            a.append('        android:strokeColor="%s" android:strokeWidth="%.2f"' % (p["stroke"], p["width"]))
            a.append('        android:strokeLineCap="round" android:strokeLineJoin="round"')
            if p["alpha"] < 1: a.append('        android:strokeAlpha="%.2f"' % p["alpha"])
        lines.append("\n".join(a) + " />")
    lines.append("</vector>")
    return "\n".join(lines) + "\n"


def svg(layers):
    body = []
    for paths in layers:
        for p in paths:
            if "fill" in p: body.append('<path d="%s" fill="%s" fill-opacity="%.2f"/>' % (p["d"], p["fill"], p["alpha"]))
            else: body.append('<path d="%s" fill="none" stroke="%s" stroke-width="%.2f" stroke-opacity="%.2f" stroke-linecap="round" stroke-linejoin="round"/>' % (p["d"], p["stroke"], p["width"], p["alpha"]))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">%s</svg>' % (VIEW_W * 3, VIEW_H * 3, VIEW_W, VIEW_H, "".join(body))


# mood name in the app -> (frames from draw.MOODS, tail angles)
M = draw.MOODS
CHOSEN = {
    "futsuu": (M["1d_futsuu"], [4, 18, 4, -10]),
    "hanasu": (M["2b_hanasu"], [4, 18, 4, -10]),
    "tereru_awawa": (M["3b_tereru"], draw.TAILS["3b_tereru"]),
    "tereru_pushu": (M["3c_tereru"], draw.TAILS["3c_tereru"]),
    "fufun": (M["4b_fufun"], draw.TAILS["4b_fufun"]),
    "doya": (M["4_doyaru"], draw.TAILS["4_doyaru"]),
    "aburaage": (M["5b_aburaage"], draw.TAILS["5b_aburaage"]),
    "utouto": (M["6b_utouto"][:12], draw.TAILS["6_utouto"]),
    "utouto_yodare": (M["6b_utouto"][12:], draw.TAILS["6_utouto"]),
    "sune": (M["7_sune"], draw.TAILS["7_sune"]),
}


def main(root):
    dr = os.path.join(root, "app/src/main/res/drawable"); sv = os.path.join(root, "art/svg")
    os.makedirs(dr, exist_ok=True); os.makedirs(sv, exist_ok=True)
    def write(name, paths):
        open(os.path.join(dr, name + ".xml"), "w").write(vd(paths))
    bg = record(draw.background); body = record(draw.body)
    for sky in draw.GROUND: write("warawa_bg_" + sky, record(lambda c: draw.background(c, sky))[1:])   # without the sky: the widget background is translucent
    write("warawa_body", body)
    tails = {}; seqs = {}
    for mood, (faces, tail_angles) in CHOSEN.items():
        tail_names = []
        for ang in tail_angles:
            if ang not in tails:
                tails[ang] = "warawa_tail_%d" % len(tails); write(tails[ang], record(lambda c, a=ang: draw.tail(c, a)))
            tail_names.append(tails[ang])
        uniq = {}; face_names = []
        for f in faces:
            paths = record(lambda c, f=f: draw.head(c, f)); key = json.dumps(paths)
            if key not in uniq:
                uniq[key] = "warawa_face_%s_%d" % (mood, len(uniq)); write(uniq[key], paths)
                open(os.path.join(sv, uniq[key] + ".svg"), "w").write(svg([bg, record(lambda c: draw.tail(c, tail_angles[0])), body, paths]))
            face_names.append(uniq[key])
        seqs[mood] = {"face": face_names, "faceIntervalMs": 500, "tail": tail_names, "tailIntervalMs": 1500}
    json.dump({"layers": ["warawa_bg_<sky>", "tail", "warawa_body", "face"], "viewport": [VIEW_W, VIEW_H], "moods": seqs},
              open(os.path.join(root, "art/sequences.json"), "w"), ensure_ascii=False, indent=2)
    print(len(os.listdir(dr)), "drawables")


if __name__ == "__main__":
    main(sys.argv[1])
