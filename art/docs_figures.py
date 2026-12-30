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
    sx = px + 20
    box(d, sx - 20, y + 260, 120, 70, "Claudeが", "#FFF8EE", sub="考えた話題")
    box(d, sx + 130, y + 260, 120, 70, "内蔵の", "#FFF8EE", sub="話題14件")
    d.text((px + bw / 2, y + 350), "考えた話題が先、なければ内蔵を順番に", fill=MUTE, font=font(16), anchor="mt")
    d.text((px + bw / 2, y + 374), "（24時間以内に出たものは飛ばす）", fill=MUTE, font=font(16), anchor="mt")
    arrow(d, sx + 40, y + 260, px + 70, y + 85 + bh + 4); arrow(d, sx + 190, y + 260, px + bw - 60, y + 85 + bh + 4)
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
    d.text((tx + 20, y + 376), "定期タスクがGitHubに置き、アプリが1時間ごとに取りに行く", fill=MUTE, font=font(17))
    img.save(path)


def sequence_figure(path):
    W, H = 1360, 900
    img = Image.new("RGB", (W, H), PAGE); d = ImageDraw.Draw(img)
    d.text((40, 24), "Claudeが考えた話題が届くまで", fill=INK, font=font(34, True))
    duet, hub, task, app = 170, 510, 850, 1190
    for x, name, sub, fill, ink in ((duet, "Claude Duet", "好きなものを聞く", "#E8E3F4", INK), (hub, "GitHub", "claude/topics ブランチ", "#E8E3F4", INK),
                                    (task, "Claudeの定期タスク", "話題を考える", "#E8E3F4", INK), (app, "わらわウィンドウ", "話題を話す", RED, "#FFFFFF")):
        for y in range(190, H - 30, 16): d.line((x, y, x, y + 8), fill=LINE, width=3)
        box(d, x - 130, 100, 260, 86, name, fill, ink=ink, sub=sub)

    def label(x, y, text, sub):
        for dy, t, f, color in ((-44, text, font(20, True), INK), (-18, sub, font(17), MUTE)):
            half = d.textlength(t, font=f) / 2 + 6
            d.rectangle((x - half, y + dy - 13, x + half, y + dy + 12), fill=PAGE)
            d.text((x, y + dy), t, fill=color, font=f, anchor="mm")

    def send(x0, x1, y, text, sub, at=None):
        label(at or (x0 + x1) / 2, y, text, sub)
        arrow(d, x0, y, x1, y)

    send(duet, hub, 270, "① 好きなものを書く", "LIKES.md")
    send(hub, task, 350, "② 好きなものを読む", "LIKES.md")
    box(d, task - 130, 380, 260, 70, "③ 話題を5件考える", CARD)
    send(task, hub, 520, "④ 話題を置く", "topics.json")
    send(hub, app, 610, "⑤ 話題を取りに行く", "1時間ごと", at=(hub + task) / 2)
    box(d, app - 130, 640, 260, 70, "⑥ 吹き出しに出す", CARD, sub="約10分ごと、またはタップ")
    send(app, task, 790, "⑦ 続きを頼む", "残りが5件を切ったら")
    d.rectangle((task - 44, 808, task + 44, 836), fill=PAGE)
    d.text((task, 822), "②へ戻る", fill=RED, font=font(18, True), anchor="mm")
    img.save(path)


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    layers_figure(os.path.join(out, "layers.png"))
    moods_figure(os.path.join(out, "moods.png"))
    topic_figure(os.path.join(out, "topic-flow.png"))
    sequence_figure(os.path.join(out, "topic-sequence.png"))
    print("ok")
