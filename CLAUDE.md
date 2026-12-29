# CLAUDE.md

わらわウィンドウ（warawa-window）を実装・保守するための指示書。人向けの説明は `docs/guide.md` にあり、このファイルとは独立している。仕様はこのファイルが正。

## 概要

- Android のホーム画面ウィジェットアプリ。神社に宿る妖狐「わらわ」が小窓にいて、パラパラ漫画の要領で動き、時間経過とタップで話題を振る。
- 持ち主1人が自分の端末（Galaxy S24、Android 14 以降）にサイドロードして使う。ストア公開はしない。
- パッケージ名・applicationId：`com.nagiurrrr.warawa`

## 技術構成

- Kotlin、Gradle Kotlin DSL、バージョンは `gradle/libs.versions.toml` で一元管理。
- minSdk 31、compileSdk / targetSdk 35。
- ウィジェット：`AppWidgetProvider` + `RemoteViews`（XML レイアウト）。Jetpack Glance は使わない（`ViewFlipper` が使えないため）。
- アプリ画面：Jetpack Compose（Material 3）。
- 定期処理：WorkManager の `PeriodicWorkRequest`（15分周期、一意名 `warawa-tick`）。
- 一時的な気分の終了：AlarmManager の `setAndAllowWhileIdle`（正確さは不要。正確なアラームの権限は取らない）。
- 保存：DataStore（Preferences）。状態全体を `WarawaState` の JSON 1件として保存する。
- 話題生成（任意）：Anthropic Messages API を OkHttp で呼ぶ。JSON は kotlinx.serialization。

## コードの地図

- `app/src/main/java/com/nagiurrrr/warawa/`
  - `Warawa.kt`：状態を変える操作の入口（`talk` / `react` / `tick` / `onMoodEnd` / `test`）。最後に必ず `refresh` でウィジェットを描き直す。
  - `data/Models.kt`：`Topic`、`HistoryEntry`、`MoodFrames`、`Sequences`、`Lines`、`WarawaState`。
  - `data/Mood.kt`：気分名の定数と、状態と時刻から表示を決める `resolveScene`、時刻から空を決める `skyAt`。
  - `data/AppAssets.kt`：assets の読み込みと、drawable 名から resource id への変換。
  - `data/StateStore.kt`：DataStore への読み書き。
  - `topic/TopicPicker.kt`：次の話題の選択と履歴への記録。
  - `topic/ClaudeTopics.kt`：Claude による話題生成。モデル名は定数 `TOPIC_MODEL`。
  - `widget/WidgetRenderer.kt`：サイズ別 RemoteViews の組み立て。
  - `widget/BubbleImage.kt`：吹き出しの画像を描く。
  - `widget/WarawaWidgetProvider.kt`、`widget/WidgetActionReceiver.kt`：ウィジェットの更新とタップの受け口。
  - `work/Schedules.kt`：定期処理の登録、アラーム、`TickWorker`。
  - `ui/MainActivity.kt`：アプリ画面。
- `app/src/main/res/layout/`：`widget_wide.xml`、`widget_small.xml`、`widget_tall.xml`、共通の `widget_stage.xml`、フリッパーの1コマ `widget_frame.xml`。
- `app/src/main/res/drawable/warawa_*.xml`：わらわの絵（生成物。手で編集しない）。
- `app/src/main/res/mipmap-anydpi/ic_launcher.xml`：アプリのアイコン（アダプティブアイコン。背景は `icon_bg`、絵は `drawable/ic_launcher_foreground`）。
- `app/src/main/assets/topics.json`：内蔵の話題。`lines.json`：気分ごとのセリフ。
- `art/`：絵の元と書き出し（後述）。`art/sequences.json` はビルド時に Gradle タスク `copySequences` で assets にコピーされる。
- `docs/`：人向けの資料と図。実装には使わない。

## 絵

- わらわは4層を同じ大きさで重ねて描く。下から順に：
  1. `warawa_bg_<空>`（ImageView `scenery`、時間帯で差し替え。鳥居と、太陽・雲／夕日・雲／月・星。空の色は塗らず、ウィジェットの半透明の背景を透かす）
  2. 尻尾（ViewFlipper `tail_flipper`、`tailIntervalMs` ごとにめくる）
  3. `warawa_body`（ImageView、固定。後ろ髪・装束）
  4. 顔（ViewFlipper `face_flipper`、`faceIntervalMs` ごとにめくる。耳・前髪・表情・小物を含む）
- 全レイヤーのビューポートは 140×128。すべて `scaleType="fitCenter"` で重ねるので位置がずれない。
- 気分ごとのコマ列と間隔は `art/sequences.json` の `moods.<気分名>` が正。
  - `face` / `tail`：drawable 名の列。同じ名前を並べると、そのコマが長く表示される。
  - `faceIntervalMs`：500、`tailIntervalMs`：1500。
- 絵を変えるときは `art/draw.py`（パーツと気分の定義 `MOODS` / `TAILS`）を直し、`art/export_vd.py` の `CHOSEN`（アプリの気分名と `MOODS` のキーの対応）を合わせてから、リポジトリ直下で `python art/export_vd.py .` を実行する。drawable、`art/sequences.json`、`art/svg/` が作り直される。
- 依存：`pip install cairocffi pillow`。

## 気分

気分名は `art/sequences.json` のキーと一致させる。

| 気分名 | 出る条件 | 長さ | 吹き出しの文 |
| --- | --- | --- | --- |
| `futsuu` | 既定 | なし | 現在の話題 |
| `hanasu` | 新しい話題が出たとき（吹き出しのタップ・定期のどちらも） | 20秒 | 新しい話題 |
| `doya` | `hanasu` 終了直後、話題のタグに `doya` があるとき | 10秒 | 現在の話題 |
| `aburaage` | `hanasu` 終了直後、話題のタグに `food` があるとき（10秒）。または毎日 15:00〜15:30 | 10秒、または時間帯 | 現在の話題 |
| `tereru_awawa` / `tereru_pushu` | わらわ本体のタップ。70% の確率で照れ、2種は等確率 | 8秒 | `lines.tereru` からランダム |
| `fufun` | わらわ本体のタップ。30% の確率 | 8秒 | `lines.fufun` からランダム |
| `utouto` | 3:00〜6:00 | 時間帯 | `lines.utouto` から1時間ごとに選ぶ |
| `utouto_yodare` | `utouto` の時間帯のうち、15分ごとの区切りの4回に1回 | 15分 | `lines.utouto` から1時間ごとに選ぶ |
| `sune` | 最後のタップ（`lastInteraction`）から24時間 | 次のタップまで | `lines.sune` から1時間ごとに選ぶ |

- 優先順位：一時的な気分（`tempMood` が有効な間） ＞ `sune` ＞ `utouto` / `utouto_yodare` ＞ おやつ時の `aburaage` ＞ `futsuu`。
- `sune` 中にタップされたら（本体でも吹き出しでも）、`tereru_awawa` を8秒出し、吹き出しを `lines.sune_end` にする。その回は話題を進めない。
- 一時的な気分は `tempMood` / `tempUntil` / `tempText` に保存し、`tempUntil` にアラームを掛ける。続けて出す気分（`doya` / `aburaage`）は `after` に入れておき、アラームで切り替える。
- 時刻の判定は端末のタイムゾーンで行う。

## ウィジェット

- サイズ別のレイアウトを `RemoteViews(Map<SizeF, RemoteViews>)` で出し分ける。キーはランチャーが渡す実際の大きさ（`OPTION_APPWIDGET_SIZES`）。高さ 250dp 以上は `widget_tall`、それ以外で幅 250dp 以上は `widget_wide`、残りは `widget_small`。大きさが変わったら描き直す。
- 既定サイズは 4×2（`targetCellWidth=4`、`targetCellHeight=2`）。2×2〜4×4 にリサイズできる。
- `widget_wide`（4×2）：横並び。上下は高さの1割ずつを透明な余白にする。左にステージ（幅は半分、余白なしでウィジェットの端まで）、右に吹き出し（幅は半分、高さ全部）。
- `widget_small`（2×2）：上にステージ、下に吹き出し（高さ 60dp）。
- `widget_tall`（高さ3セル以上）：縦並び。ステージ（残りの高さ全部）、吹き出し（高さ 112dp）。
- 吹き出しは形・文字・▼ をまとめて `BubbleImage` が画像に描き、`setImageViewBitmap` で渡す。ウィジェットの TextView は同梱の書体を読めないため。読み上げ用に `contentDescription` へ文を入れる。
- 書体は Zen丸ゴシック Medium（`res/font/`、SIL OFL。ライセンスは `assets/licenses/`）。文字は 12〜18sp で、枠に収まる最大の大きさにする。12sp でも入らなければ末尾を `…` で省略する。
- 吹き出しにはわらわの方を向くしっぽを付ける（`widget_wide` は左向き、ほかは上向き）。
- 名札やボタンは置かない。タップできる印として、吹き出しの右下に小さな ▼ を出す。
- 全文と履歴はアプリ（ランチャーのアイコンから開く）で読める。
- view id：ステージは `stage`、吹き出しは `bubble`。
- タップ：
  - `stage`：`WidgetActionReceiver.ACTION_REACT`（照れる／ふふん）。
  - `bubble`：`ACTION_TALK`（次の話題）。
- 気分が変わったら、その気分の `face` / `tail` の列で `widget_frame` を子に持つようにフリッパーを組み直し（`removeAllViews` → `addView`）、`setFlipInterval` を設定して `updateAppWidget` する。
- 背景は時間帯で変わる。上から下へのグラデーションで、不透明度は 68%。`tick` の描き直しで切り替わるので、最大15分ほど遅れる。

  | 空 | 時間 | 背景（上 → 下） | 吹き出し（不透明度 62%） |
  | --- | --- | --- | --- |
  | `day` | 6:00〜16:00 | `#5B9BD0` → `#A9D3EA` | `#1F4468` |
  | `evening` | 16:00〜19:00 | `#6A4A8C` → `#D9785A` | `#4A2747` |
  | `night` | 19:00〜6:00 | `#2E2656` | `#1C1638` |

- 色：吹き出しの文字 `#FFF3E6`、▼ `#F6B9A8`。ダークモードでも同じ。
- 画面が消えている間はフリッパーが止まる。これは仕様どおり。

## 話題

- 内蔵の話題は `assets/topics.json`（`text` と `tags`）。
- タグ：`ore`（鉱石）、`game`、`hobby`、`oshi`（推し活）、`manga`、`outing`、`food`、`doya`（知識を披露する話題）。
- 定期：`TickWorker` が15分ごとに `Warawa.tick` を呼ぶ。一時的な気分の最中でなく、前の話題から90分以上経っていれば次の話題を出す。
- 選び方：待ち行列（Claude が考えた話題）の先頭から。空なら内蔵の話題を `builtinNext` から順に巡回し、24時間以内に出たものと現在の話題は飛ばす。
- 履歴は新しい順に最大50件。

### Claude による話題生成

- `local.properties` の `ANTHROPIC_API_KEY` が空でないときだけ有効。値は `BuildConfig.ANTHROPIC_API_KEY` に入る。キーをリポジトリやログに出さない。
- `tick` のたび、前回の生成から6時間以上経っていれば3件を生成して待ち行列に足す。
- 吹き出しのタップ（アプリでは[話して]）のとき待ち行列が空なら、その場で1件を生成する（タイムアウト7秒。ブロードキャストの持ち時間に収めるため）。
- 失敗・タイムアウト（既定15秒）・キー未設定のときは、何も表示せず内蔵の話題を使う。
- system プロンプト：わらわの人物像（寂れた神社に宿る妖狐、一人称「わらわ」、相手は「そなた」、尊大で少しからかう古風な口調、敬語なし）、話題の元になる好きなものの一覧、形式（1話題2文、1文24字以内、確かな事実だけ、1行1件の `{"text": ..., "tags": [...]}`）。
- user メッセージには今日の日付と曜日、件数だけを入れる。それ以外の個人情報は送らない。

## アプリ画面

- わらわのプレビュー：ウィジェットと同じ4層を重ね、同じ `sequences.json` でコマを送る。
- 吹き出し：ウィジェットと同じ文・書体・空ごとの色で、上向きのしっぽを付ける。背景が濃いので色は透かさない。
- [話して]（吹き出しのタップと同じ）と [撫でる]（本体タップと同じ）。
- 状態：Claude の話題生成を使うかどうか、次の定期の話題までの分数。
- 気分を試すボタン：押すとその気分が1分間、ウィジェットとプレビューの両方に出る。
- 話題の履歴：新しい順、日時とタグつき。

## ビルドと配布

- main への push で `.github/workflows/build.yml` が `./gradlew assembleRelease` を実行し、`build-<実行番号>` のリリースに `warawa-window.apk` を添付する。最新は `releases/latest/download/warawa-window.apk` で取れる。
- `versionCode` は環境変数 `GITHUB_RUN_NUMBER`（なければ 1）。
- 署名はすべてのビルドで `app/warawa.keystore`（別名 `warawa`、パスワード `android`）を使う。上書きインストールのための固定鍵で、秘密ではない。
- CI のビルドは公開されるので、`ANTHROPIC_API_KEY` を入れない。キーを使うのはローカルでビルドしたときだけ。
- ビルドが失敗したら、GitHub の Actions のログを読んで直す。

## 方針

- 動きは ViewFlipper の自動めくりだけで表す。常駐サービスや短い間隔の再描画は使わない。
- drawable は名前で引く（`getIdentifier`）。そのためリソースの縮小（`isShrinkResources`）は使わない。
- 文言はすべてわらわの口調で書く（一人称「わらわ」、相手は「そなた」、敬語は使わない）。
- 動作確認は、CI が作った APK を実機に入れて行う。
