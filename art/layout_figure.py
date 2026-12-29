"""Draw the widget layout figure for CLAUDE.md (docs/widget-layout.png)."""
import sys
from PIL import Image, ImageDraw, ImageFont

R = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
f = lambda s, bold=False: ImageFont.truetype(B if bold else R, s, index=0)
SKY, CARD, INK, BTN, LINE, PAGE, MUTE = "#2E2656", "#FFF8EE", "#2E2340", "#C9353F", "#5A4E96", "#FFFFFF", "#6B6480"
img = Image.new("RGB", (1280, 760), PAGE); d = ImageDraw.Draw(img)

def widget(x, y, w, h, title):
    d.text((x, y - 44), title, fill=INK, font=f(26, True))
    d.rounded_rectangle((x, y, x + w, y + h), 28, fill=SKY)

def stage(x, y, w, h):
    d.rounded_rectangle((x, y, x + w, y + h), 14, outline=LINE, width=3, fill="#3A3168")
    d.text((x + w / 2, y + h / 2 - 16), "ステージ", fill="#FFF3E6", font=f(24, True), anchor="mm")
    d.text((x + w / 2, y + h / 2 + 18), "（わらわ本体）", fill="#D2C6E6", font=f(18), anchor="mm")

def bubble(x, y, w, h, lines):
    d.rounded_rectangle((x, y, x + w, y + h), 16, fill=CARD)
    d.text((x + 16, y + h / 2), "吹き出し（%d行）" % lines, fill=INK, font=f(22), anchor="lm")

def pill(x, y, w, h, text):
    d.rounded_rectangle((x, y, x + w, y + h), h / 2, fill=BTN)
    d.text((x + w / 2, y + h / 2), text, fill="#FFFFFF", font=f(22, True), anchor="mm")

def disc(x, y, r):
    d.ellipse((x - r, y - r, x + r, y + r), fill=BTN)
    d.text((x, y), "話", fill="#FFFFFF", font=f(22, True), anchor="mm")

# 横長 4x2
x, y = 40, 80; widget(x, y, 640, 300, "横長 4×2（既定）")
stage(x + 20, y + 20, 240, 260)
d.text((x + 284, y + 50), "わらわ", fill="#FFF3E6", font=f(24, True), anchor="lm")
pill(x + 490, y + 26, 130, 48, "話して")
bubble(x + 280, y + 92, 340, 188, 3)

# 小 2x2
x, y = 740, 80; widget(x, y, 300, 300, "小 2×2")
stage(x + 20, y + 20, 200, 150)
disc(x + 256, y + 52, 28)
bubble(x + 20, y + 186, 260, 94, 2)

# 縦長・大
x, y = 40, 450; widget(x, y, 640, 280 , "縦長・大（高さ3セル以上）")
stage(x + 20, y + 20, 600, 120)
bubble(x + 20, y + 152, 600, 64, 3)
pill(x + 20, y + 226, 600, 40, "話して")

# notes
nx, ny = 740, 470
notes = ["タップ先", "・ステージ … リアクション（照れる／ふふん）", "・話して … 次の話題を出す", "・吹き出し … アプリの話題履歴を開く", "",
         "サイズは RemoteViews(Map<SizeF, RemoteViews>)", "で出し分ける（2×2〜4×4 でリサイズ可）"]
for i, t in enumerate(notes):
    d.text((nx, ny + i * 36), t, fill=INK if i == 0 else MUTE, font=f(24 if i == 0 else 20, i == 0))
img.save(sys.argv[1])
