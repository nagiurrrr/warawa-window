"""Figures for the human guide (docs/guide.md): layers, moods, topic flow, topic sequence.
Run: python art/docs_figures.py docs/img"""
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cairocffi as cairo
import draw
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = "/usr/share/fonts/opentype/noto/"
def font(size, bold=False):
    return ImageFont.truetype(FONT_DIR + ("NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc"), size, index=0)

PAGE, INK, MUTE, SKY, CARD, RED, LINE = "#FFFFFF", "#2E2340", "#6B6480", "#2E2656", "#FFF8EE", "#C9353F", "#B9B2CF"
S = 2  # pixels per scene unit in these figures


def layer(fn, transparent=True):
    """Render one layer of わらわ (same crop as the widget) to an RGBA image."""
    w, h = (draw.X1 - draw.X0) * S, (120 + draw.TOP) * S
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(surf); c.scale(S, S); c.translate(-draw.X0, draw.TOP)
    fn(c)
    return Image.frombuffer("RGBA", (w, h), bytes(surf.get_data()), "raw", "BGRA", 0, 1).copy()


def checker(w, h, cell=12):
    im = Image.new("RGBA", (w, h), "#EEEAF5"); d = ImageDraw.Draw(im)
    for y in range(0, h, cell):
        for x in range(0, w, cell):
            if (x // cell + y // cell) % 2: d.rectangle((x, y, x + cell - 1, y + cell - 1), fill="#E0DAEC")
    return im


def rounded(im, r=18):
    mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), r, fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.paste(im, (0, 0), mask); return out


def arrow(d, x0, y0, x1, y1, color=MUTE, width=4, head=12):
    d.line((x0, y0, x1, y1), fill=color, width=width)
    a = math.atan2(y1 - y0, x1 - x0)
    d.polygon([(x1, y1), (x1 - head * math.cos(a - 0.45), y1 - head * math.sin(a - 0.45)), (x1 - head * math.cos(a + 0.45), y1 - head * math.sin(a + 0.45))], fill=color)


def layers_figure(path):
    face = dict(eyes="open", mouth="tiny")
    parts = [("① 背景", "固定", lambda c: draw.background(c)),
             ("② 尻尾", "1.5秒ごとにめくる", lambda c: draw.tail(c, 18)),
             ("③ 体・後ろ髪", "固定", lambda c: draw.body(c)),
             ("④ 顔", "0.5秒ごとにめくる", lambda c: draw.head(c, face))]
    tiles = [layer(fn) for _, _, fn in parts]
    tw, th = tiles[0].size
    full = Image.new("RGBA", (tw, th)); [full.alpha_composite(t) for t in tiles]
    gap, plus = 26, 40
    W = 40 * 2 + 4 * tw + 3 * (gap * 2 + plus) + gap * 2 + plus + tw
    H = th + 200
    img = Image.new("RGBA", (W, H), PAGE); d = ImageDraw.Draw(img)
    d.text((40, 24), "わらわは4枚の絵を重ねてできている", fill=INK, font=font(34, True))
    x, y = 40, 100
    for i, ((name, note, _), t) in enumerate(zip(parts, tiles)):
        base = checker(tw, th) if i else Image.new("RGBA", (tw, th), PAGE)
        base.alpha_composite(t); img.alpha_composite(rounded(base), (x, y))
        d.text((x + tw / 2, y + th + 22), name, fill=INK, font=font(24, True), anchor="mt")
        d.text((x + tw / 2, y + th + 56), note, fill=RED if "めくる" in note else MUTE, font=font(19), anchor="mt")
        x += tw
        sym = "+" if i < 3 else "="
        d.text((x + gap + plus / 2, y + th / 2), sym, fill=MUTE, font=font(44, True), anchor="mm")
        x += gap * 2 + plus
    img.alpha_composite(rounded(full), (x, y))
    d.text((x + tw / 2, y + th + 22), "ウィジェット", fill=INK, font=font(24, True), anchor="mt")
    d.text((x + tw / 2, y + th + 56), "めくる間隔がずれて自然に動く", fill=MUTE, font=font(19), anchor="mt")
    img.convert("RGB").save(path)


MOODS = [
    ("ふだん", dict(eyes="open", mouth="tiny"), "いつも", "", None),
    ("話す", dict(eyes="open", mouth="open_s"), "新しい話題が出た", "20秒", None),
    ("照れる", dict(eyes="open", lid=5, down=1.5, look=-1, mouth="awa1", blush=2, flickL=24, flickR=24, tilt=-2), "本体をタップ（7割）", "8秒", None),
    ("ふふん", dict(eyes="open", lid=6, look=2.5, mouth="fufun", tilt=-7, flickL=-4, flickR=-4), "本体をタップ（3割）", "8秒", None),
    ("ドヤる", dict(eyes="smug", mouth="smug", tilt=4, flickL=-6, extra=[draw.sparkles(0)]), "知識の話題のあと", "10秒", None),
    ("油揚げ", dict(eyes="sparkle", lid=1, mouth="pursed", blush=1, extra=[draw.aburaage(0)]), "食べ物の話題のあと\n毎日15:00〜15:30", "10秒／時間帯", None),
    ("うとうと", dict(eyes="blink", mouth="sleep", tilt=7, flickL=14, flickR=14, extra=[draw.zzz(2)]), "3:00〜6:00", "時間帯", None),
    ("拗ね", dict(eyes=("open", "open"), look=-2.5, lid=4, mouth="pout", tilt=-6, puff=True, flickL=12, flickR=8), "丸1日タップされない", "次にタップされるまで", None),
]


def moods_figure(path):
    cols, cw, ch = 4, 300, 410
    W, H = 40 * 2 + cols * cw + (cols - 1) * 24, 100 + 2 * ch + 24 + 60
    img = Image.new("RGBA", (W, H), PAGE); d = ImageDraw.Draw(img)
    d.text((40, 24), "気分と、出るとき", fill=INK, font=font(34, True))
    for i, (name, face, when, howlong, _) in enumerate(MOODS):
        x = 40 + (i % cols) * (cw + 24); y = 100 + (i // cols) * (ch + 24)
        d.rounded_rectangle((x, y, x + cw, y + ch), 22, fill="#F4F1FA")
        pic = Image.new("RGBA", layer(lambda c: None).size)
        for fn in (draw.background, lambda c: draw.tail(c, 4), draw.body, lambda c, f=face: draw.head(c, f)): pic.alpha_composite(layer(fn))
        pic = pic.resize((cw - 32, int((cw - 32) * pic.size[1] / pic.size[0])))
        img.alpha_composite(rounded(pic, 16), (x + 16, y + 16))
        ty = y + 16 + pic.size[1] + 14
        d.text((x + 20, ty), name, fill=INK, font=font(26, True))
        d.multiline_text((x + 20, ty + 40), when, fill=MUTE, font=font(18), spacing=6)
        by = ty + 40 + 26 * (when.count("\n") + 1) + 8
        if howlong:
            d.rounded_rectangle((x + 20, by, x + 20 + d.textlength(howlong, font=font(16)) + 20, by + 28), 14, fill=RED)
            d.text((x + 30, by + 14), howlong, fill="#FFFFFF", font=font(16, True), anchor="lm")
    d.text((40, H - 46), "重なったときは  一時的な気分（話す・照れる・ふふん・ドヤる・食後の油揚げ） ＞ 拗ね ＞ うとうと ＞ おやつ時の油揚げ ＞ ふだん", fill=MUTE, font=font(19))
    img.convert("RGB").save(path)


def box(d, x, y, w, h, text, fill, ink=INK, sub=None, bold=True):
    d.rounded_rectangle((x, y, x + w, y + h), 18, fill=fill)
    if sub:
        d.text((x + w / 2, y + h / 2 - 14), text, fill=ink, font=font(22, bold), anchor="mm")
        d.text((x + w / 2, y + h / 2 + 18), sub, fill=ink if ink != INK else MUTE, font=font(17), anchor="mm")
    else:
        d.text((x + w / 2, y + h / 2), text, fill=ink, font=font(22, bold), anchor="mm")


def topic_figure(path):
    W, H = 1360, 560
    img = Image.new("RGB", (W, H), PAGE); d = ImageDraw.Draw(img)
    d.text((40, 24), "話題が出るまで", fill=INK, font=font(34, True))
    bw, bh, y = 230, 96, 120
    # triggers
    box(d, 40, y, bw, bh, "スマホを使っている間", "#E8E3F4", sub="約10分ごと")
    box(d, 40, y + 170, bw, bh, "吹き出しをタップ", "#FBE3E4", sub="すぐに")
    # picker
    px = 360
    box(d, px, y + 85, bw, bh, "次の話題を選ぶ", "#E8E3F4")
    arrow(d, 40 + bw, y + bh / 2, px, y + 85 + 30); arrow(d, 40 + bw, y + 170 + bh / 2, px, y + 85 + bh - 30)
    # sources
    box(d, px, y + 290, bw, 70, "Claudeが考えた話題", "#FFF8EE", sub="まだ話していないもの")
    top, bottom, mid = y + 85 + bh + 4, y + 286, px + bw / 2
    arrow(d, mid - 22, top, mid - 22, bottom); arrow(d, mid + 22, bottom, mid + 22, top)
    d.text((mid - 36, (top + bottom) / 2), "見に行く", fill=MUTE, font=font(17), anchor="rm")
    d.text((mid + 36, (top + bottom) / 2), "1件もらう", fill=MUTE, font=font(17), anchor="lm")
    # talking
    tx = px + bw + 90
    box(d, tx, y + 85, bw, bh, "話す", RED, ink="#FFFFFF", sub="20秒・吹き出しに新しい話題")
    arrow(d, px + bw, y + 85 + bh / 2, tx, y + 85 + bh / 2)
    # after
    ax = tx + bw + 90
    box(d, ax, y - 35, bw, bh, "ドヤる 10秒", "#FFF1C9", sub="タグ doya（知識の話題）")
    box(d, ax, y + 85, bw, bh, "油揚げ 10秒", "#FFF1C9", sub="タグ food（食べ物の話題）")
    box(d, ax, y + 205, bw, bh, "ふだん", "#E8E3F4", sub="それ以外")
    for ty in (y - 35, y + 85, y + 205): arrow(d, tx + bw, y + 85 + bh / 2, ax, ty + bh / 2)
    # generation note
    d.rounded_rectangle((tx, y + 330, W - 40, y + 410), 18, outline=LINE, width=3)
    d.text((tx + 20, y + 344), "Claudeが考えた話題の届き方", fill=INK, font=font(18, True))
    d.text((tx + 20, y + 376), "クラウドのClaudeがGitHubに置き、アプリが1時間ごとに取りに行く", fill=MUTE, font=font(17))
    img.save(path)


def actor_icon(kind, color, size):
    """A picture for one actor of the sequence figure, on a 76-unit square. Drawn large, then shrunk to smooth the edges."""
    m = 8
    im = Image.new("RGBA", (76 * m, 76 * m), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    z = lambda *p: [v * m for v in p]
    if kind == "bubble":
        d.rounded_rectangle(z(6, 12, 70, 56), 14 * m, fill=color)
        d.polygon(z(20, 52, 40, 52, 20, 70), fill=color)
        for x in (24, 38, 52): d.ellipse(z(x - 4, 30, x + 4, 38), fill="#FFFFFF")
    elif kind == "cloud":
        d.rounded_rectangle(z(4, 38, 72, 64), 13 * m, fill=color)
        d.ellipse(z(12, 24, 42, 54), fill=color); d.ellipse(z(27, 12, 63, 48), fill=color)
    elif kind == "store":
        d.rectangle(z(12, 17, 64, 61), fill=color)
        d.ellipse(z(12, 50, 64, 72), fill=color); d.ellipse(z(12, 6, 64, 28), fill=color)
        for y in (6, 21, 36): d.arc(z(12, y, 64, y + 22), 0, 180, fill="#FFFFFF", width=3 * m)
    elif kind == "phone":
        d.rounded_rectangle(z(15, 0, 61, 76), 9 * m, fill=color)
        face = Image.new("RGBA", (38 * m, 60 * m), SKY)
        pic = Image.new("RGBA", layer(lambda c: None).size)
        for fn in (lambda c: draw.tail(c, 4), draw.body, lambda c: draw.head(c, dict(eyes="open", mouth="tiny"))): pic.alpha_composite(layer(fn))
        pic = pic.crop(pic.getbbox())
        h = 46 * m; pic = pic.resize((pic.size[0] * h // pic.size[1], h), Image.LANCZOS)
        face.paste(pic, ((face.size[0] - pic.size[0]) // 2, face.size[1] - h), pic)
        im.alpha_composite(rounded(face, 4 * m), (19 * m, 6 * m))
        d.rounded_rectangle(z(31, 70, 45, 72), m, fill="#FFFFFF")
    elif kind == "plug":
        for x in (26, 44): d.rounded_rectangle(z(x, 6, x + 6, 30), 3 * m, fill=color)
        d.rounded_rectangle(z(16, 24, 60, 34), 4 * m, fill=color)
        d.pieslice(z(19, 10, 57, 58), 0, 180, fill=color)
        d.rectangle(z(35, 54, 41, 74), fill=color)
    return im.resize((size, size), Image.LANCZOS)


def sequence_figure(path):
    """How Claude's topics arrive. Drawn at twice its size, in the app's own rounded font."""
    k, W, INDIGO = 2, 1125, "#2E2656"
    zen = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../app/src/main/res/font/zen_maru_gothic_medium.ttf")
    zf = lambda size: ImageFont.truetype(zen, size * k)
    duet, claude, hub, app, sky = range(5)
    actors = [("Claude Duet", "好きなものを聞く係", INDIGO, "bubble"), ("話題を書く係", "クラウドのClaude", INDIGO, "cloud"),
              ("GitHub", "話題の置き場", INDIGO, "store"), ("わらわウィンドウ", "スマホ", RED, "phone"), ("外部API", "例：天気予報", INDIGO, "plug")]
    at = lambda i: W / len(actors) * (i + 0.5)
    # (text,) heads a part, (actor, text) is done alone, (from, to, text) is sent; a leading "<" marks an answer.
    rows = [("好きなものを話した時",),
            (duet, "好きなものを聞き取る"), (duet, hub, "好きなものの一覧を更新する"),
            ("6時間ごと、または残り5件を切った時",),
            (app, "今いる場所を調べる"), (app, sky, "例：ここの天気は？"), (sky, app, "<例：天気を返す"),
            (app, claude, "天気などを添えて「書いておくれ」"), (hub, claude, "<好きなものを読む"),
            (claude, "話題を10件書く"), (claude, hub, "話題を置く"),
            ("1時間ごと",),
            (app, hub, "新しい話題は？"), (hub, app, "<話題を渡す"), (app, "吹き出しに出す")]
    heights = {1: 78, 2: 60, 3: 58}
    H = 230 + sum(heights[len(r)] for r in rows) + 20
    img = Image.new("RGB", (W * k, H * k), "#FBF8FF"); d = ImageDraw.Draw(img)

    def words(x, y, text, size, fill=INDIGO, anchor="mm"):
        d.text((x * k, y * k), text, fill=fill, font=zf(size), anchor=anchor)

    def panel(x0, y0, x1, y1, fill, outline=None):
        d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), 11 * k, fill=fill, outline=outline, width=2 * k)

    words(28, 34, "Claudeが考えた話題が届くまで", 27, anchor="lm")
    for i, (name, sub, fill, icon) in enumerate(actors):
        d.line((at(i) * k, 200 * k, at(i) * k, (H - 12) * k), fill="#C3BBDC", width=2 * k)
        panel(at(i) - 98, 146, at(i) + 98, 206, fill)
        words(at(i), 166, name, 19, "#FFFFFF"); words(at(i), 190, sub, 14, "#FFFFFF")
        pic = actor_icon(icon, fill, 76 * k); img.paste(pic, (int((at(i) - 38) * k), 62 * k), pic)
    y = 230
    for row in rows:
        text = row[-1].lstrip("<")
        if len(row) == 1:
            panel(20, y + 12, W - 20, y + 56, "#E8E3F4"); words(38, y + 34, text, 20, anchor="lm")
        elif len(row) == 2:
            panel(at(row[0]) - 100, y, at(row[0]) + 100, y + 42, "#FFFFFF", "#8D83B5"); words(at(row[0]), y + 21, text, 18)
        else:
            x0, x1 = at(row[0]), at(row[1]); way = 1 if x1 > x0 else -1; mid = (x0 + x1) / 2
            half = d.textlength(text, font=zf(19)) / k / 2 + 6
            d.rectangle(((mid - half) * k, y * k, (mid + half) * k, (y + 26) * k), fill="#FBF8FF")
            words(mid, y + 14, text, 19)
            line, end = y + 36, x1 - way * 10
            if row[-1].startswith("<"):
                for n in range(0, int(abs(end - x0)), 14):
                    d.line(((x0 + way * n) * k, line * k, (x0 + way * min(n + 8, abs(end - x0))) * k, line * k), fill=INDIGO, width=3 * k)
            else:
                d.line((x0 * k, line * k, end * k, line * k), fill=INDIGO, width=3 * k)
            d.polygon([((x1 - way * 2) * k, line * k), ((x1 - way * 15) * k, (line - 8) * k), ((x1 - way * 15) * k, (line + 8) * k)], fill=INDIGO)
        y += heights[len(row)]
    img.save(path)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    layers_figure(os.path.join(out, "layers.png"))
    moods_figure(os.path.join(out, "moods.png"))
    topic_figure(os.path.join(out, "topic-flow.png"))
    sequence_figure(os.path.join(out, "topic-sequence.png"))
    print("ok")
