# CLAUDE.md

わらわウィンドウ（warawa-window）を実装・保守するための指示書。人向けの説明は `docs/guide.md` にあり、このファイルとは独立している。規則とその理由はこのファイル、色・寸法・部品などの値はコードが正。コードを読めば分かる値は、ここに書き写さない。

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
- 話題の取得：GitHub に置いた JSON を `HttpURLConnection` で読む。天気は Open-Meteo（鍵は不要）。JSON は kotlinx.serialization。
- 位置：Android 標準の `LocationManager`。Google Play services は使わない。

## コードの地図

Kotlin は `app/src/main/java/com/nagiurrrr/warawa/` にあり、各ファイルの役割はファイル名と KDoc で分かる。ここには、コードだけでは気づきにくいことを書く。

- 状態を変える操作は、すべて `Warawa.kt` を通す。最後に必ず `refresh` でウィジェットを描き直す。
- `app/src/main/res/drawable/warawa_*.xml` と `art/sequences.json` は生成物。手で編集しない（「絵」を参照）。
- `art/sequences.json` は、ビルド時に Gradle タスク `copySequences` で assets にコピーされる。
- `app/src/main/assets/topics.json` は内蔵の話題、`lines.json` は気分ごとのセリフ。
- `docs/` は人向けの資料と図。実装には使わない。図は `art/promo_figures.py`（紹介用）、`art/layout_figure.py`、`art/docs_figures.py` で描く PNG にする（共通のスキル `docs-with-diagrams` の「PNG を使わない」の例外）。

## 絵

- わらわは4層を同じ大きさで重ねて描く。下から順に：
  1. `warawa_bg_<空>`（ImageView `scenery`、時間帯で差し替え。鳥居と、太陽・雲／夕日・雲／月・星。空の色は塗らず、ウィジェットの半透明の背景を透かす）
  2. 尻尾（ViewFlipper `tail_flipper`、`tailIntervalMs` ごとにめくる）
  3. `warawa_body`（ImageView、固定。後ろ髪・装束）
  4. 顔（ViewFlipper `face_flipper`、`faceIntervalMs` ごとにめくる。耳・前髪・表情・小物を含む）
- 全レイヤーのビューポートは 140×128。すべて `scaleType="fitCenter"` で重ねるので位置がずれない。
- 気分ごとのコマ列と間隔は `art/sequences.json` の `moods.<気分名>` に入る。`art/export_vd.py` が丸ごと書き出す生成物なので、手で直しても次の書き出しで消える。
  - `face` / `tail`：drawable 名の列。同じ名前を並べると、そのコマが長く表示される。
  - 間隔（`faceIntervalMs` / `tailIntervalMs`）は `art/export_vd.py` で変える。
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

色は `res/values/colors.xml`、寸法は `res/layout/` と `WidgetRenderer.kt` / `BubbleImage.kt` が正。

- 高さ 250dp 以上は `widget_tall`、それ以外で幅 250dp 以上は `widget_wide`、残りは `widget_small`。2×2〜4×4 にリサイズできる。大きさはランチャーが渡す実際の値を使い、変わったら描き直す。
- 吹き出しの画像の大きさは、レイアウトの余白と比率から `WidgetRenderer.layout` で計算している。レイアウトの寸法を変えるときは、両方を直す。
- 吹き出しとボタンは `BubbleImage` が画像に描く。ウィジェットの TextView は同梱の書体を読めないため。読み上げ用に `contentDescription` へ文を入れる。
- 吹き出しの文字は、枠に収まる最大の大きさにする。最小でも入らなければ末尾を `…` で省略する。
- `widget_wide` は上下に透明な余白を取り、ステージと吹き出しを、しっぽを除いて同じ幅にする。しっぽはわらわの方へ向ける。
- 角の丸さは、すべて `dimen/corner` で揃える。背景には `clipToOutline` を付け、ランチャーに丸め直させない。
- 名札は置かない。タップできる印として、吹き出しの右下に小さな ▼ を出す。「詳しく話す」ボタンは、場所がない `widget_small` には置かない。
- タップ：わらわは反応（照れる／ふふん）、吹き出しは次の話題、「詳しく話す」は吹き出しの文を入力欄に入れた Claude の新しいチャット。送信は持ち主が押す。
- 空は `day`（6:00〜16:00）、`evening`（16:00〜19:00）、`night`（19:00〜6:00）。背景・吹き出し・ステージの枠の色が変わる。`tick` の描き直しで切り替わるので、最大15分ほど遅れる。
- 背景と吹き出しは、壁紙が見えるよう半透明にする。ダークモードでも色は同じ。`day` のボタンだけは、空が明るいので濃い色にする。
- 画面が消えている間はフリッパーが止まる。これは仕様どおり。

## 話題

- 内蔵の話題は `assets/topics.json`（`text` と `tags`）。`on`（`MM-dd`）を付けたものは、毎年その日だけ出す。日付が年で動く行事（節分、十五夜など）は入れず、Claude の話題に任せる。
- タグ：`ore`（鉱石）、`game`、`hobby`、`oshi`（推し活）、`anime`、`manga`、`outing`、`food`、`doya`（知識を披露する話題）。
- 定期：`Warawa.tick` を `TickWorker` が15分ごとに、`tickAt` のアラームが前の話題の8分後に呼ぶ。アラームは端末を起こさない種類（`RTC`）で、眠っている間は待ち、次に使い始めた時に届く。
- `tick` は、画面が点いていて、前の話題から8分以上経ち、気分が `futsuu` か `aburaage` のときだけ次の話題を出す。アラームは遅れて届くことがあるので、実際は8〜14分おき。
- 選び方：今日の日付の `on` が付いた話題で、24時間以内に出ていないものが最優先。次に待ち行列（Claude が考えた話題）の先頭から。空なら `on` のない内蔵の話題を `builtinNext` から順に巡回し、24時間以内に出たものと現在の話題は飛ばす。
- 履歴は新しい順に最大100件。

### Claude が考えた話題

- 持ち主のサブスクリプションで動くクラウドの Claude Code（Routine「わらわウィンドウの話題を足す」）が話題を書き、ブランチ `claude/topics` の `topics.json` に置く。APK に API キーは入れない。
- `claude/topics` は main と履歴を共有しない。`topics.json`（新しいものが先頭、最大40件）、題材にする好きなもの `LIKES.md`（持ち主が Claude Duet で更新する）、Routine が従う指示 `PROMPT.md` を置く。題材を変えるときは `LIKES.md`、人物像・形式を変えるときは `PROMPT.md` を直す。
- `tick` のたび、前回の取得から1時間以上経っていれば raw.githubusercontent.com から取得し、履歴にないものだけで待ち行列を作り直す。
- 取得に失敗したら何も表示せず、待ち行列をそのまま使い、次の `tick` でまた試す。
- リポジトリは公開なので、話題に持ち主個人のことを書かない。
- 前に頼んでから6時間経つか、待ち行列が5件を切ったら（この場合も1時間に1回まで）、`AskWorker` がまず取得し直し、それでもまだ頼む時なら Routine の API トリガー（`/fire`）を呼ぶ。判定は `Warawa.shouldAsk` で、`talk` と `tick` のたびに行う。失敗しても自動で再送しない（成功のたびに新しい実行が始まるため）。成功したら7分後に `FetchWorker` が取得する。
- Routine は時計では動かさず、アプリの API トリガーだけで動かす。Routine を消すと、URL とトークンが使えなくなる。
- 頼む直前に天気を取り、`/fire` の `text` に今日と明日の予報を1日1行で添える。`text` は Routine に `<routine-fire-payload>` として届き、Routine の指示文で「使う」と書いておかないと読まれない。
- 位置は `ACCESS_COARSE_LOCATION`（裏で動くので「常に許可」も要る）で取り、小数第1位（約10km）に丸める。取れない時は最後に分かった位置を使う。送り先は Open-Meteo だけで、Claude・GitHub・ログには出さない。位置も天気も取れなければ、天気なしで頼む。
- 呼び出しに使うタスク ID とトークンは、持ち主がアプリ画面で貼り、端末内の `WarawaState` だけに置く。リポジトリ・ログ・画面に出さない。未設定ならこの機能は動かない。

## アプリ画面

画面の部品は `ui/MainActivity.kt` が正。

- プレビューと吹き出しは、ウィジェットと同じ絵・コマ・文・書体・空の色を使う。背景が濃いので、色は透かさない。
- [話して] は吹き出しのタップ、[撫でる] は本体のタップと同じ。
- 保存したトークンは、二度と画面に出さない。
- 位置の許可は、Android の決まりで「使用中」→「常に許可」の2段階で取る。

## ビルドと配布

- main への push で `.github/workflows/build.yml` が `./gradlew testReleaseUnitTest assembleRelease` を実行し（テストが落ちたらリリースしない）、`build-<実行番号>` のリリースに `warawa-window.apk` を添付する。最新は `releases/latest/download/warawa-window.apk` で取れる。
- GitHub Actions はコミットハッシュで、Gradle 本体は `distributionSha256Sum` で固定する。上げるときは両方の値も更新する。
- `versionCode` は環境変数 `GITHUB_RUN_NUMBER`（なければ 1）。
- 署名はすべてのビルドで `app/warawa.keystore`（別名 `warawa`、パスワード `android`）を使う。上書きインストールのための固定鍵で、秘密ではない。
- ビルドが失敗したら、GitHub の Actions のログを読んで直す。

## 方針

- 動きは ViewFlipper の自動めくりだけで表す。常駐サービスや、画面が消えている間の短い間隔の処理は使わない。
- drawable は名前で引く（`getIdentifier`）。そのためリソースの縮小（`isShrinkResources`）は使わない。
- 文言はすべてわらわの口調で書く（一人称「わらわ」、相手は「そなた」、敬語は使わない）。
- 動作確認は、CI が作った APK を実機に入れて行う。
- 気分の優先順位・時刻の境目・話題の選び方・話題を頼む間隔・天気の文・同梱の JSON は `app/src/test/` の `RulesTest` で守る。これらの規則を変えるときは、テストも合わせて直す。
