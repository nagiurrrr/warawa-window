![わらわウィンドウ。ホーム画面に、妖狐がひとり。](img/hero.png)

# わらわウィンドウ

神社に宿る妖狐「わらわ」が、Android のホーム画面の小窓に住みつく。しっぽを揺らし、ときどき話しかけ、放っておくと拗ねる。

**[最新のアプリをダウンロード](https://github.com/nagiurrrr/warawa-window/releases/latest/download/warawa-window.apk)**　｜　[入れ方を見る](#迎え方)

## くるくる変わる、8つの気分

| ふだん | 話す | 照れる | ふふん |
| :---: | :---: | :---: | :---: |
| ![](../art/previews/futsuu.gif) | ![](../art/previews/hanasu.gif) | ![](../art/previews/tereru_awawa.gif) | ![](../art/previews/fufun.gif) |
| **ドヤる** | **油揚げ** | **うとうと** | **拗ね** |
| ![](../art/previews/doya.gif) | ![](../art/previews/aburaage.gif) | ![](../art/previews/utouto.gif) | ![](../art/previews/sune.gif) |

知識を披露すればドヤ顔、15時には油揚げ、明け方はうとうと。丸1日触れずにいると拗ねてしまう。

## 時間帯で、背景の空が変わる

![日中は水色の空に太陽、夕方は橙の空に夕日、夜は紺の空に月と星](img/skies.png)

背景も、吹き出しの色も、スマホの時計に合わせて着替える。切り替わりは15分ほど遅れることがある。

## 触れると、返事をする

![わらわに触れると照れるか得意顔、吹き出しに触れると次の話、「詳しく話す」に触れると Claude とのチャット](img/taps.png)

触れなくても、スマホを使っている間は10分おきくらいに、鉱石・ゲーム・ホビー・推し活などの話を振ってくる。

## 話の続きは、Claude と

![「詳しく話す」に触れると、その話が入力欄に入った Claude の新しいチャットが開く。書き足して自分で送信する](img/chat.png)

Claude アプリがあればアプリで、なければブラウザで開く。勝手に送られることはない。過去の話も、アプリの「話題の履歴」で触れれば同じように続けられる。

## 好きな大きさで置ける

![横長 4×2、小 2×2、縦長の3つの形](img/sizes.png)

2×2 から 4×4 まで伸び縮みする。2×2 では「詳しく話す」のボタンは出ない。

## 迎え方

1. スマホのブラウザで [最新のアプリ](https://github.com/nagiurrrr/warawa-window/releases/latest/download/warawa-window.apk) をダウンロードする。
2. 開いてインストールする（初回だけ、ブラウザからのインストールを許可する）。
3. ホーム画面を長押しし、「ウィジェット」から「わらわウィンドウ」を置く。

> …べ、別に待ってなどおらぬぞ。来たいなら、来ればよかろう。

---

## もっと知りたい人へ

### 気分が出る条件

![気分の一覧と、出る条件](img/moods.png)

### 動くしくみ

ウィジェットは自由に動く絵を出せない。そこで、絵を4枚に分けて重ね、尻尾と顔だけをパラパラ漫画のようにめくっている。めくる間隔をずらしてあるので、同じ動きの繰り返しに見えにくい。

![4枚の重ね方](img/layers.png)

### レイアウトの寸法

![ウィジェットのレイアウト](img/widget-layout.png)

### 絵を描き直すには

1. `art/draw.py` を直し、`python art/draw.py /tmp/warawa_gifs` で GIF を書き出して見た目を確かめる。
2. よければ `python art/export_vd.py .` でアプリ用の絵に書き出す。
3. この資料の図は、次の3つで作り直せる。
   - 紹介の図：`python art/promo_figures.py docs/img`
   - しくみの図：`python art/docs_figures.py docs/img`
   - レイアウトの寸法：`python art/layout_figure.py docs/img/widget-layout.png`

### 話題の出どころ

![話題の流れ](img/topic-flow.png)

内蔵の話題は14件。これとは別に、Claude が考えた話題を GitHub の [claude/topics ブランチ](https://github.com/nagiurrrr/warawa-window/tree/claude/topics) に置いていて、アプリは1時間ごとに見に行き、そちらを先に話す。アプリ画面で定期タスクの URL とトークンを貼っておくと、残りが5件を切った時に、アプリから Claude に続きを頼む。

![話題が届くまで。Claude Duet が好きなものを GitHub に書き、Claude の定期タスクがそれを読んで話題を置き、わらわウィンドウが取りに行って吹き出しに出す。残りが5件を切ったら続きを頼む](img/topic-sequence.png)
