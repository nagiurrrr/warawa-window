# わらわウィンドウのしくみ

ホーム画面の小窓に、神社に宿る妖狐「わらわ」が住みつく。ときどき動き、時間が経つかタップすると話題を振ってくれる。

![気分の一覧](img/moods.png)

## わらわはどう動く？

ウィジェットは自由に動く絵を出せない。そこで、絵を4枚に分けて重ね、尻尾と顔だけをパラパラ漫画のようにめくっている。めくる間隔を尻尾と顔でずらしてあるので、同じ動きの繰り返しに見えにくい。

![4枚の重ね方](img/layers.png)

| ふだん | 話す | 照れる（あわわ） | 照れる（ぷしゅー） | ふふん |
| --- | --- | --- | --- | --- |
| ![](../art/previews/futsuu.gif) | ![](../art/previews/hanasu.gif) | ![](../art/previews/tereru_awawa.gif) | ![](../art/previews/tereru_pushu.gif) | ![](../art/previews/fufun.gif) |

| ドヤる | 油揚げ | うとうと | 拗ね |
| --- | --- | --- | --- |
| ![](../art/previews/doya.gif) | ![](../art/previews/aburaage.gif) | ![](../art/previews/utouto.gif) | ![](../art/previews/sune.gif) |

背景の空も時刻で変わる。6時からは日中、16時からは夕方、19時からは夜になる。

## 話題はどこから来る？

![話題の流れ](img/topic-flow.png)

内蔵の話題は鉱石・ゲーム・ホビー・推し活などから14件。これとは別に、Claude が考えた話題を GitHub の [claude/topics ブランチ](https://github.com/nagiurrrr/warawa-window/tree/claude/topics) に置いていて、アプリは1時間ごとに見に行き、そちらを先に話す。アプリ画面で定期タスクの URL とトークンを貼っておくと、残りが5件を切った時に、アプリから Claude に続きを頼む。

## ウィジェットの置き方

![ウィジェットのレイアウト](img/widget-layout.png)

わらわに触れると照れ、吹き出しに触れると次の話をする。左下の「Claudeと話す」に触れると、その話題を入れた Claude の新しいチャットが開く（2×2 の大きさでは出ない）。これまでの話は、アプリのアイコンから開いて読め、触れればそこからも Claude と話せる。

## 絵を描き直すには

1. `art/draw.py` を直し、`python art/draw.py /tmp/warawa_gifs` で GIF を書き出して見た目を確かめる。
2. よければ `python art/export_vd.py .` でアプリ用の絵に書き出す。
3. この資料の図は `python art/docs_figures.py docs/img` と `python art/layout_figure.py docs/img/widget-layout.png` で作り直せる。
