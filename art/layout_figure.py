"""Draw the widget layout figure for the human guide (docs/guide.md).
Run: python art/layout_figure.py docs/img/widget-layout.png"""
import sys
from PIL import Image, ImageDraw, ImageFont

R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
f = lambda s, bold=False: ImageFont.truetype(B if bold else R, s, index=0)
SKY, CARD, INK, BTN, LINE, PAGE, MUTE = "#2E2656", "#FFF8EE", "#2E2340", "#C9353F", "#5A4E96", "#FFFFFF", "#6B6480"
img = Image.new("RGB", (1280, 760), PAGE); d = ImageDraw.Draw(img)

def widget(x, y, w, h, title):
    d.text((x, y - 44), title, fill=INK, font=f(26, True))
    d.rounded_rectangle((x, y, x + w, y + h), 14, fill=SKY)

def stage(x, y, w, h):
    d.rounded_rectangle((x, y, x + w, y + h), 14, outline=LINE, width=3, fill="#3A3168")
    d.text((x + w / 2, y + h / 2 - 16), "ステージ", fill="#FFF3E6", font=f(24, True), anchor="mm")
    d.text((x + w / 2, y + h / 2 + 18), "（わらわ本体）", fill="#D2C6E6", font=f(18), anchor="mm")

def bubble(x, y, w, h, size):
    d.rounded_rectangle((x, y, x + w, y + h), 14, fill=CARD)
    d.text((x + 16, y + h / 2), "吹き出し（%s）" % size, fill=INK, font=f(22), anchor="lm")
    d.text((x + w - 14, y + h - 8), "▼", fill=BTN, font=f(18), anchor="rs")

def chat(x, y, w):
    d.rounded_rectangle((x, y, x + w, y + 38), 14, outline=CARD, width=3)
    d.text((x + w / 2, y + 19), "詳しく話す", fill=CARD, font=f(18), anchor="mm")

# 横長 4x2
x, y = 40, 80; widget(x, y, 640, 300, "横長 4×2（既定）")
stage(x + 20, y + 20, 292, 212); chat(x + 20, y + 242, 292)
bubble(x + 328, y + 20, 292, 260, "自動で調整")

# 小 2x2
x, y = 740, 80; widget(x, y, 300, 300, "小 2×2")
stage(x + 20, y + 20, 260, 150)
bubble(x + 20, y + 186, 260, 94, "高さ60dp")

# 縦長・大
x, y = 40, 450; widget(x, y, 640, 280 , "縦長・大（高さ3セル以上）")
stage(x + 20, y + 16, 600, 120)
bubble(x + 20, y + 146, 600, 76, "高さ112dp"); chat(x + 20, y + 230, 600)

# notes
nx, ny = 740, 470
notes = ["タップ先", "・ステージ … リアクション（照れる／ふふん）", "・吹き出し … 次の話題を出す", "・詳しく話す … Claudeの新しいチャットを開く", "",
         "サイズは RemoteViews(Map<SizeF, RemoteViews>)", "で出し分ける（2×2〜4×4 でリサイズ可）"]
for i, t in enumerate(notes):
    d.text((nx, ny + i * 36), t, fill=INK if i == 0 else MUTE, font=f(24 if i == 0 else 20, i == 0))
img.save(sys.argv[1])
