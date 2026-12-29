"""Showcase figures for the human guide (docs/guide.md): hero, skies, taps, chat, sizes.
The widgets are drawn with the app's own art, font, colors and measurements.
Run from the repo root: python art/promo_figures.py docs/img"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairocffi as cairo
import draw
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../app/src/main/res/font/zen_maru_gothic_medium.ttf")
K = 4        # pixels per dp while drawing; the files are saved at half of that
CREAM, INK, MUTE, RED, MARK, LAVENDER = "#FFF3E6", "#2E2340", "#6B6480", "#C9353F", "#F6B9A8", "#F4F1FA"
# widget background top / bottom (68%), bubble (62%), wallpaper top / bottom
SKIES = {
    "day": ("#5B9BD0", "#A9D3EA", "#1F4468", "#8CC4E8", "#E6F3EE"),
    "evening": ("#6A4A8C", "#D9785A", "#4A2747", "#5B4386", "#F2A272"),
    "night": ("#2E2656", "#2E2656", "#1C1638", "#15112E", "#4B4085"),
}
M = draw.MOODS
FUTSUU, HANASU, TERERU, FUFUN, DOYA = M["1d_futsuu"][0], M["2b_hanasu"][0], M["3b_tereru"][0], M["4b_fufun"][0], M["4_doyaru"][0]


def hexa(color, a=1.0):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)) + (round(255 * a),)


def font(size):
    return ImageFont.truetype(FONT, round(size * K))


class NoSky:
    """A cairo context whose paint() does nothing, so the scenery has no opaque sky (as in the app)."""
    def __init__(self, c): self.c = c
    def paint(self): pass
    def __getattr__(self, name): return getattr(self.c, name)


def warawa(height, face=FUTSUU, tail=4, sky=None):
    """わらわ as a transparent image, height in dp; with sky, the torii and that sky's sun or moon."""
    s = height * K / (120 + draw.TOP)
    w, h = round((draw.X1 - draw.X0) * s), round(height * K)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surf); c.scale(s, s); c.translate(-draw.X0, draw.TOP)
    if sky: draw.background(NoSky(c), sky)
    draw.tail(c, tail); draw.body(c); draw.head(c, face)
    # cairo keeps premultiplied colors
    return Image.frombuffer("RGBa", (w, h), bytes(surf.get_data()), "raw", "BGRa", surf.get_stride(), 1).convert("RGBA")


def gradient(w, h, top, bottom, a=1.0):
    t, b = hexa(top), hexa(bottom); im = Image.new("RGBA", (1, h))
    for y in range(h):
        k = y / max(1, h - 1); im.putpixel((0, y), tuple(round(t[i] + (b[i] - t[i]) * k) for i in range(3)) + (round(255 * a),))
    return im.resize((w, h))


def wrap(text, f, width):
    """Lines no wider than width pixels; no line starts with closing punctuation or a small kana."""
    lines = []
    for part in text.split("\n"):
        line = ""
        for ch in part:
            if line and f.getlength(line + ch) > width:
                cut, line = len(line), line + ch
                while cut > 1 and line[cut] in "、。！？…」）〜ーゃゅょっ": cut -= 1
                lines.append(line[:cut]); line = line[cut:]
            else: line += ch
        lines.append(line)
    return lines


class Fig:
    """An image measured in dp."""
    def __init__(self, w, h, top="#FFFFFF", bottom=None):
        self.w, self.h = w, h
        self.im = gradient(w * K, h * K, top, bottom or top)

    def paste(self, im, x, y): self.im.alpha_composite(im, (round(x * K), round(y * K)))

    def panel(self, x, y, w, h, r, color, bottom=None, a=1.0, outline=None, line=1.5):
        px, py = round(w * K), round(h * K)
        mask = Image.new("L", (px, py), 0); d = ImageDraw.Draw(mask)
        d.rounded_rectangle((0, 0, px - 1, py - 1), r * K, fill=0 if outline else 255, outline=255 if outline else None, width=round(line * K))
        im = gradient(px, py, outline or color, outline or bottom or color)
        im.putalpha(mask.point(lambda v: round(v * a))); self.paste(im, x, y)

    def shadow(self, x, y, w, h, r, a=0.28, blur=10):
        im = Image.new("L", self.im.size, 0)
        ImageDraw.Draw(im).rounded_rectangle([v * K for v in (x, y + 5, x + w, y + h + 5)], r * K, fill=round(255 * a))
        dark = Image.new("RGBA", self.im.size, hexa("#1C1638")); dark.putalpha(im.filter(ImageFilter.GaussianBlur(blur * K))); self.im.alpha_composite(dark)

    def text(self, x, y, s, size, color=INK, anchor="la", bold=False):
        ImageDraw.Draw(self.im).text((x * K, y * K), s, font=font(size), fill=color, anchor=anchor, stroke_width=round(size * K * 0.025) if bold else 0, stroke_fill=color)

    def pill(self, x, y, s, size=13, fill=RED, ink="#FFFFFF", center=False):
        w = font(size).getlength(s) / K + size * 1.8; h = size * 2
        if center: x -= w / 2
        self.panel(x, y, w, h, h / 2, fill); self.text(x + w / 2, y + h / 2, s, size, ink, "mm"); return w

    def line(self, pts, color=RED, width=2): ImageDraw.Draw(self.im).line([(x * K, y * K) for x, y in pts], fill=color, width=round(width * K), joint="curve")

    def arrow(self, x, y, size=14, color=RED):
        ImageDraw.Draw(self.im).polygon([(x * K, (y - size) * K), ((x + size * 1.2) * K, y * K), (x * K, (y + size) * K)], fill=color)

    def badge(self, x, y, s, r=12):
        ImageDraw.Draw(self.im).ellipse([v * K for v in (x - r - 2, y - r - 2, x + r + 2, y + r + 2)], fill="#FFFFFF")
        ImageDraw.Draw(self.im).ellipse([v * K for v in (x - r, y - r, x + r, y + r)], fill=RED); self.text(x, y, s, r * 1.2, "#FFFFFF", "mm", True)

    def bubble(self, x, y, w, h, text, sky, left, a=0.62, sizes=range(18, 11, -1), pad=12):
        """The app's speech bubble: x, y, w, h include the 8 dp tail, which points left or up."""
        im = Image.new("L", (round(w * K), round(h * K)), 0); d = ImageDraw.Draw(im); t = 8
        ox, oy = (t, 0) if left else (0, t)
        d.rounded_rectangle((ox * K, oy * K, w * K - 1, h * K - 1), 12 * K, fill=255)
        tri = [(t, h / 2 - t), (0, h / 2), (t, h / 2 + t)] if left else [(w / 2 - t, t), (w / 2, 0), (w / 2 + t, t)]
        d.polygon([(px * K, py * K) for px, py in tri], fill=255)
        fillc = Image.new("RGBA", im.size, hexa(SKIES[sky][2])); fillc.putalpha(im.point(lambda v: round(v * a))); self.paste(fillc, x, y)
        r, b = x + w - 10, y + h - 6
        ImageDraw.Draw(self.im).polygon([(px * K, py * K) for px, py in [(r - 13, b - 10), (r, b - 10), (r - 6.5, b)]], fill=MARK)
        for size in sizes:
            lines = wrap(text, font(size), (w - ox - 20) * K); lh = size * 1.45
            if lh * len(lines) <= h - oy - 2 * pad: break
        ty = y + oy + (h - oy - lh * len(lines)) / 2
        for i, s in enumerate(lines): self.text(x + ox + 10, ty + lh * (i + 0.5), s, size, CREAM, "lm")

    def stage(self, x, y, w, h, sky, face, tail):
        self.panel(x, y, w, h, 12, SKIES[sky][2], a=0.62)
        size = min(h, w * (120 + draw.TOP) / (draw.X1 - draw.X0)); im = warawa(size, face, tail, sky)
        mask = Image.new("L", im.size, 0); ox = (im.size[0] - w * K) / 2; oy = (im.size[1] - h * K) / 2
        ImageDraw.Draw(mask).rounded_rectangle((ox, oy, ox + w * K - 1, oy + h * K - 1), 12 * K, fill=255)
        out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.paste(im, (0, 0), mask)
        self.paste(out, x + w / 2 - im.size[0] / K / 2, y + h / 2 - size / 2)

    def button(self, x, y, w, sky):
        ink = SKIES[sky][2] if sky == "day" else CREAM
        self.panel(x, y, w, 34, 12, ink, outline=ink); self.text(x + w / 2, y + 17, "詳しく話す", 16, ink, "mm")

    def widget(self, x, y, w, h, kind, sky, text, face=FUTSUU, tail=4):
        """Draws the widget and returns the boxes (x, y, w, h) of its touchable parts."""
        self.panel(x, y, w, h, 12, SKIES[sky][0], SKIES[sky][1], a=0.68)
        if kind == "wide":
            half = w / 2 - 10
            box = dict(stage=(x + 10, y + 10, half - 8, h - 60), chat=(x + 10, y + h - 44, half - 8, 34), bubble=(x + 10 + half, y + 10, half, h - 20))
        elif kind == "tall":
            box = dict(stage=(x + 10, y + 10, w - 20, h - 174), bubble=(x + 10, y + h - 164, w - 20, 112), chat=(x + 10, y + h - 44, w - 20, 34))
        else:
            box = dict(stage=(x + 8, y + 8, w - 16, h - 76), bubble=(x + 8, y + h - 68, w - 16, 60))
        self.stage(*box["stage"], sky, face, tail)
        self.bubble(*box["bubble"], text, sky, kind == "wide", pad=6 if kind == "small" else 12)
        if "chat" in box: self.button(*box["chat"][:3], sky)
        return box

    def phone(self, x, y, w, h, top, bottom):
        self.shadow(x, y, w, h, 34); self.panel(x, y, w, h, 34, "#1B1826"); self.panel(x + 7, y + 7, w - 14, h - 14, 28, top, bottom)
        self.panel(x + w / 2 - 5, y + 15, 10, 10, 5, "#1B1826")

    def save(self, path):
        self.im.convert("RGB").resize((self.w * K // 2, self.h * K // 2), Image.LANCZOS).save(path, optimize=True)


def torii(f, x, y, w, color, a):
    """A big torii behind the hero, x = center, y = top."""
    im = Image.new("L", f.im.size, 0); d = ImageDraw.Draw(im)
    for bx, by, bw, bh in [(-0.5, 0, 1, 0.055), (-0.43, 0.15, 0.86, 0.04), (-0.38, 0.03, 0.055, 2), (0.325, 0.03, 0.055, 2)]:
        d.rectangle([v * K for v in (x + bx * w, y + by * w, x + (bx + bw) * w, y + (by + bh) * w)], fill=round(255 * a))
    layer = Image.new("RGBA", f.im.size, hexa(color)); layer.putalpha(im); f.im.alpha_composite(layer)


def hero(path):
    f = Fig(800, 400, "#1E1840", "#C9695C"); d = ImageDraw.Draw(f.im)
    for x, y, r in [(40, 60, 1.6), (120, 28, 1.2), (215, 46, 1.8), (330, 24, 1.3), (398, 70, 1.6), (452, 30, 1.2), (560, 20, 1.6), (770, 120, 1.5), (28, 150, 1.2), (690, 24, 1.3), (424, 140, 1.2)]:
        d.ellipse([v * K for v in (x - r, y - r, x + r, y + r)], fill=draw.STAR)
    torii(f, 600, 92, 370, draw.TORII, 1)
    im = warawa(340, FUFUN, 10); f.paste(im, 600 - im.size[0] / K / 2, 60)
    f.text(44, 92, "ホーム画面に、妖狐がひとり。", 19, MARK)
    f.text(42, 122, "わらわウィンドウ", 44, CREAM, bold=True)
    f.text(44, 192, "動いて、照れて、話しかけてくる。", 17, CREAM); f.text(44, 219, "そなただけの、小さな神社じゃ。", 17, CREAM)
    x = 44
    for s in ("気分は8種類", "空が移ろう", "Claudeと話せる"): x += f.pill(x, 268, s, 13, CREAM, INK) + 8
    f.save(path)


def skies(path):
    f = Fig(800, 500, LAVENDER)
    f.text(400, 24, "朝も、夕も、夜も。空はそなたの時計とともに。", 23, INK, "ma", True)
    for i, (sky, clock, label, hours, text, face, tail) in enumerate([
            ("day", "10:00", "日中", "6時〜16時", "水晶は六角の柱に育つ。自然はよくもあんな形を作るものじゃ。", DOYA, 6),
            ("evening", "17:30", "夕方", "16時〜19時", "油揚げは甘く煮るのが一番じゃ。…べ、別にねだってなどおらぬぞ。", HANASU, 18),
            ("night", "21:00", "夜", "19時〜翌6時", "今宵は何のゲームをするのじゃ？わらわも横で眺めておってやろう。", FUTSUU, 4)]):
        x = 28 + i * 252; _, _, _, top, bottom = SKIES[sky]
        f.phone(x, 74, 240, 372, top, bottom); ink = SKIES[sky][2] if sky == "day" else CREAM
        f.text(x + 120, 106, clock, 30, ink, "ma")
        f.widget(x + 15, 154, 210, 278, "tall", sky, text, face, tail)
        f.text(x + 120, 470, label + "　" + hours, 16, INK, "mm", True)
    f.save(path)


TOPIC = "セレスタイトは天青石とも呼ぶ。空色の石じゃ。日の光に長く当てると色が抜けるぞ。"


def taps(path):
    f = Fig(800, 430, LAVENDER)
    f.text(400, 24, "触れるところで、返事が変わる", 23, INK, "ma", True)
    x, y, w, h = 210, 132, 380, 190
    f.shadow(x, y, w, h, 12); f.panel(x, y, w, h, 12, *SKIES["night"][3:]); box = f.widget(x, y, w, h, "wide", "night", TOPIC)
    f.badge(box["stage"][0] + 8, box["stage"][1] + 8, "1"); f.badge(x + w - 18, box["bubble"][1] + 8, "2"); f.badge(box["chat"][0] + 8, box["chat"][1] + 17, "3")
    # 1: わらわ
    f.panel(20, 92, 172, 270, 16, "#FFFFFF"); f.badge(40, 114, "1"); f.text(60, 114, "わらわに触れる", 14, INK, "lm", True)
    for i, (face, s) in enumerate([(TERERU, "照れる"), (FUFUN, "ふふん、と得意顔")]):
        f.panel(50, 136 + i * 112, 112, 84, 10, SKIES["night"][0]); f.stage(50, 136 + i * 112, 112, 84, "night", face, 4)
        f.text(106, 231 + i * 112, s, 12, MUTE, "mm")
    # 2: bubble
    f.panel(608, 92, 172, 270, 16, "#FFFFFF"); f.badge(628, 114, "2"); f.text(648, 114, "吹き出しに触れる", 14, INK, "lm", True)
    for i, s in enumerate(["水晶は六角の柱に育つ。", "今宵は何のゲームをするのじゃ？", "油揚げは甘く煮るのが一番じゃ。"]):
        f.bubble(622, 134 + i * 66, 144, 58, s, "night", False, a=1, sizes=(12,), pad=4)
    f.text(694, 344, "次の話を始める", 12, MUTE, "mm")
    # 3: button
    f.panel(210, 348, 380, 58, 16, "#FFFFFF"); f.badge(232, 377, "3"); f.text(254, 377, "「詳しく話す」に触れると、Claude とのチャットへ", 13.5, INK, "lm", True)
    f.save(path)


def chat(path):
    f = Fig(800, 470, "#2E2656", "#8A5078")
    f.text(400, 24, "気になった話は、Claude ともっと深く", 23, CREAM, "ma", True)
    x, y, w, h = 28, 152, 360, 184
    f.shadow(x, y, w, h, 12); f.panel(x, y, w, h, 12, "#15112E", "#4B4085"); box = f.widget(x, y, w, h, "wide", "night", TOPIC, HANASU, 18)
    bx, by, bw, bh = box["chat"]; f.panel(bx - 4, by - 4, bw + 8, bh + 8, 15, RED, outline=MARK, line=3)
    f.badge(44, 118, "1"); f.text(64, 118, "「詳しく話す」に触れる", 16, CREAM, "lm")
    f.text(208, 364, "アプリの「話題の履歴」からも開ける", 13, MARK, "mm")
    f.arrow(404, 244, 14, MARK)
    px = 446; f.phone(px, 72, 222, 372, "#FBF9F6", "#FBF9F6")
    f.text(px + 111, 112, "Claude の新しいチャット", 13, MUTE, "mm")
    f.panel(px + 17, 226, 188, 200, 16, "#FFFFFF"); f.panel(px + 17, 226, 188, 200, 16, INK, outline="#D9D3E4", line=1.2)
    msg = wrap("「" + TOPIC + "」\n\nこの話について、もっと話したい。", font(12), 164 * K)
    for i, s in enumerate(msg): f.text(px + 29, 246 + i * 18, s, 12, INK, "lm")
    ImageDraw.Draw(f.im).ellipse([v * K for v in (px + 169, 390, px + 197, 418)], fill=RED)
    f.line([(px + 183, 411), (px + 183, 398)], "#FFFFFF", 2.2); f.line([(px + 177, 403), (px + 183, 397), (px + 189, 403)], "#FFFFFF", 2.2)
    for ty, n, a, b in [(262, "2", "話はもう", "入っている"), (394, "3", "書き足して", "自分で送信")]:
        f.badge(692, ty, n); f.text(710, ty - 9, a, 14, CREAM, "lm"); f.text(710, ty + 11, b, 14, CREAM, "lm")
    f.save(path)


def sizes(path):
    f = Fig(800, 450, "#8CC4E8", "#E6F3EE")
    f.text(400, 22, "置き場所に合わせて、3つの姿", 23, SKIES["day"][2], "ma", True)
    f.widget(26, 100, 330, 172, "wide", "day", "水晶は六角の柱に育つ。自然はよくもあんな形を作るものじゃ。", FUTSUU, 18)
    f.widget(382, 100, 156, 186, "small", "day", "石は実物を見ると格別じゃぞ。", HANASU, 4)
    f.widget(564, 80, 210, 306, "tall", "day", "油揚げは甘く煮るのが一番じゃ。…べ、別にねだってなどおらぬぞ。", M["5b_aburaage"][0], 10)
    for x, y, a, b in [(191, 304, "横長 4×2", "はじめの大きさ"), (460, 318, "小 2×2", "すき間にちょこんと"), (669, 414, "縦長（高さ3マス以上）", "")]:
        f.pill(x, y - 14, a, 13, SKIES["day"][2], CREAM, center=True)
        if b: f.text(x, y + 28, b, 13, SKIES["day"][2], "mm")
    f.save(path)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for name, fn in [("hero", hero), ("skies", skies), ("taps", taps), ("chat", chat), ("sizes", sizes)]: fn(os.path.join(out, name + ".png"))
    print("ok")
