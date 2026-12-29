# わらわの窓（warawa-window）

人里離れた神社に宿る妖狐「わらわ」が、Androidのホーム画面の小窓に住むウィジェットアプリ。
わらわはパラパラ漫画の要領で少しずつ動き、時間が経つと、またはタップすると、持ち主の好きなものにちなんだ話題を振る。
持ち主1人が自分の端末（Galaxy S24）にサイドロードして使う。ストア公開はしない。

## 技術構成

| 項目 | 採用 |
| --- | --- |
| 言語 | Kotlin（Gradle Kotlin DSL） |
| 対応OS | minSdk 31（Android 12）、targetSdk は最新安定版 |
| ウィジェット | `AppWidgetProvider` + `RemoteViews`（XMLレイアウト） |
| アプリ画面 | Jetpack Compose（Material 3） |
| 定期処理 | WorkManager（`PeriodicWorkRequest`、15分周期） |
| 一時的な気分の解除 | AlarmManager（`setAndAllowWhileIdle`。数秒のずれは許容） |
| 保存 | DataStore（Preferences）。履歴は JSON 文字列で保持 |
| 話題生成（任意） | Anthropic Messages API（OkHttp + kotlinx.serialization） |

- ウィジェットに Jetpack Glance は使わない。Glance では `ViewFlipper` を使えず、パラパラ表示ができないため。
- 自由なアニメーション（`Animator`、GIF、動画）はウィジェットでは動かない。動きはすべて `ViewFlipper` の自動めくりで表す。

## 絵の仕組み

```
[ステージ]（4枚を同じ大きさで重ねる。下から順に）
 1. warawa_bg ……………… ImageView（夜空・月・鳥居。固定）
 2. 尻尾 …………………… ViewFlipper（tailIntervalMs ごとにめくる）
 3. warawa_body ………… ImageView（後ろ髪・装束。固定）
 4. 顔 ……………………… ViewFlipper（faceIntervalMs ごとにめくる。耳・前髪・表情・小物を含む）
```

- 絵はすべて VectorDrawable（`app/src/main/res/drawable/warawa_*.xml`）。ビューポートは全レイヤー共通で 140×128。
- 気分ごとのコマの順番と間隔は `art/sequences.json` が正。アプリはビルド時にこれを読み込む（assets にコピーするか、Gradle タスクで Kotlin の定数に変換する）。
  - `face`：顔フリッパーに並べる drawable 名の列（同じ名前の繰り返しで「一瞬だけのまばたき」等を表す）
  - `tail`：尻尾フリッパーに並べる drawable 名の列
- 尻尾と顔は別の間隔でめくるため、組み合わせが毎回ずれて単調なループに見えにくい。
- 画面が消えている間はめくりが止まる。これは仕様どおり。

### 絵の作り直し

- 絵の元は `art/draw.py`（Python + cairocffi）。drawable の XML は手で編集しない。
- 気分の追加・変更は `draw.py` の `MOODS` / `TAILS` を直し、`art/export_vd.py` の `CHOSEN` で採用する気分名を対応づけてから再生成する。

```sh
pip install cairocffi pillow
python art/export_vd.py .        # drawable と art/sequences.json、art/svg/ を再生成
python art/draw.py /tmp/warawa_gifs   # 全気分の確認用 GIF を書き出す（任意。リポジトリの外へ）
```

## 気分

| 気分 | 出る条件 | 長さ | 吹き出し |
| --- | --- | --- | --- |
| `futsuu` ふだん | 既定 | — | 現在の話題 |
| `hanasu` 話す | 新しい話題が出たとき（ボタン・定期どちらも） | 20秒 | 新しい話題 |
| `doya` ドヤる（本気） | 話題のタグに `doya` があるとき、話し終えた直後 | 10秒 | そのまま |
| `aburaage` 油揚げ | 話題のタグに `food` があるとき話し終えた直後（10秒）／毎日15:00〜15:30（おやつ時） | 10秒／時間帯 | そのまま |
| `tereru_awawa` / `tereru_pushu` 照れる | わらわ本体をタップ（70%。2種は等確率） | 8秒 | 照れセリフ |
| `fufun` ふふん | わらわ本体をタップ（30%） | 8秒 | 得意げセリフ |
| `utouto` うとうと | 3:00〜6:00（端末のタイムゾーン） | 時間帯 | 寝言セリフ |
| `utouto_yodare` うとうと（よだれ） | うとうと中、更新のたびに 1/4 の確率で `utouto` の代わりに | 次の更新まで | 寝言セリフ |
| `sune` 拗ね | 最後の操作（タップ）から24時間 | 次の操作まで | 拗ねセリフ |

- 優先順位：一時的な気分（話す・照れる・ふふん・ドヤる・食後の油揚げ） ＞ 拗ね ＞ うとうと ＞ おやつ時の油揚げ ＞ ふだん。
- 拗ね中に操作されたら、拗ねを解いて `tereru_awawa` を8秒出し、吹き出しを `lines.json` の `sune_end` にする。
- 一時的な気分は、終了時刻を DataStore に保存し、AlarmManager で戻す。
- 照れ・得意げ・寝言・拗ねのセリフは、それぞれ数個を `app/src/main/assets/lines.json` に持ち、ランダムに選ぶ。

## ウィジェット

![ウィジェットのレイアウト](docs/widget-layout.png)

- 横長 4×2（既定）：左にステージ、右に「わらわ」の名札と[話して]、その下に吹き出し（3行）。
- 小 2×2：ステージの横に[話して]のアイコンボタン、下に吹き出し（2行）。
- 縦長・大（高さ3セル以上）：上からステージ、吹き出し（3行）、幅いっぱいの[話して]。
- サイズごとのレイアウトは `RemoteViews(Map<SizeF, RemoteViews>)` で出し分ける。リサイズ可能（2×2〜4×4）。
- 気分が変わったら、その気分の `face` / `tail` の列で ImageView を子に持つフリッパーを組み直し（`removeAllViews` → `addView`）、`updateAppWidget` する。
- タップ先：
  - ステージ（わらわ本体）：リアクション（照れる／ふふん）。ブロードキャスト `PendingIntent` で受ける。
  - [話して]：次の話題を出して `hanasu` にする。
  - 吹き出し：アプリを開き、話題履歴を表示する。
- 吹き出しは最大3行で末尾を省略（`…`）する。全文はアプリで読める。
- 色は、夜空 `#2E2656`、吹き出し `#FFF8EE`（文字 `#2E2340`）、ボタン `#C9353F`（文字 白）。ダークモードでも同じ。

## 話題

- 内蔵の話題は `app/src/main/assets/topics.json`（`text` と `tags`）。
- タグ：`ore`（鉱石）、`game`、`hobby`、`oshi`（推し活）、`manga`、`outing`、`food`、`doya`（知識を披露する話題）。
- 定期：WorkManager が15分ごとに起き、前の話題から90分以上経っていれば次の話題を出す。
- 順番：生成済みの話題があればそれを先に、なければ内蔵の話題を順に巡回する。同じ話題が24時間以内に続けて出ないようにする。
- 履歴：直近50件を保存する。

### Claude による話題生成（任意）

- APIキーが設定されているときだけ有効。キーは `local.properties` の `ANTHROPIC_API_KEY` から `BuildConfig` に渡す。キーは端末外に出さず、リポジトリにも含めない。
- 6時間ごとに3件をまとめて生成して待ち行列に入れる。[話して] のとき待ち行列が空なら、その場で1件生成する。
- 失敗・タイムアウト（15秒）・キー未設定のときは、黙って内蔵の話題を使う。
- モデル名は定数 `TOPIC_MODEL` にまとめ、差し替えられるようにする。
- system プロンプトの内容：
  - わらわの人物像：寂れた神社に宿る妖狐。一人称「わらわ」、相手は「そなた」。尊大で少しからかう古風な口調（〜じゃ、〜のう、〜ぞ）。
  - 好きなものの一覧：ゲーム（ポケモン、ドラクエモンスターズ、ファイアーエムブレム、モンハン、テラリア、リムワールド、スレイ・ザ・スパイア、ハクスラの装備集め）、鉱石・原石、ベイブレードやプラコロ等のホビー、配信者の推し活、宝石の国のような考えさせられる漫画、博物館、季節の話。
  - 形式：1話題は2文、1文24字以内。確かな事実だけ。出力は1行1件の JSON（`{"text": "...", "tags": ["..."]}`）。
- user メッセージには今日の日付と曜日、生成件数だけを入れる。それ以外の個人情報は送らない。

## アプリ画面（Compose）

- わらわのプレビュー：ウィジェットと同じ4レイヤーを重ね、同じ `sequences.json` でコマを送る。
- 気分の試し表示：各気分のボタン。押すとプレビューとウィジェットの両方がその気分になる。
- 話題履歴：新しい順。タグも表示する。
- 状態表示：APIキーの有無、次の定期話題までの時間。

## ディレクトリ

```
app/
  src/main/
    res/drawable/warawa_*.xml   … 生成された絵（手で編集しない）
    assets/topics.json          … 内蔵の話題
    assets/lines.json           … 照れ・得意げ・寝言・拗ねのセリフ
art/
  draw.py                       … 絵の元（パーツと気分の定義）
  export_vd.py                  … VectorDrawable と sequences.json の書き出し
  sequences.json                … 気分ごとのコマ順と間隔（生成物）
  svg/                          … 確認用の SVG（生成物）
  previews/                     … 確認用 GIF
```

## 方針

- 動きはパラパラ（ViewFlipper）だけで作る。電池を食う常駐サービスや短い間隔の再描画は使わない。
- 絵の差分を増やすときは、まず `draw.py` で GIF を書き出して見た目を決めてから、`export_vd.py` で書き出す。
- 時刻の判定は端末のタイムゾーンで行う。
- 文言はすべてわらわの口調で書く（敬語は使わない）。
