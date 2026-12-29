# わらわウィンドウ

神社に宿る妖狐「わらわ」がホーム画面の小窓に住む、Android のウィジェットアプリ。
パラパラ漫画で少し動き、時間が経つかタップすると、好きなものにちなんだ話題を振ってくれる。

| ふだん | 話す | 照れる | ふふん | ドヤる |
| --- | --- | --- | --- | --- |
| ![](art/previews/futsuu.gif) | ![](art/previews/hanasu.gif) | ![](art/previews/tereru_awawa.gif) | ![](art/previews/fufun.gif) | ![](art/previews/doya.gif) |

| 照れる（ぷしゅー） | 油揚げ | うとうと | 拗ね |
| --- | --- | --- | --- |
| ![](art/previews/tereru_pushu.gif) | ![](art/previews/aburaage.gif) | ![](art/previews/utouto.gif) | ![](art/previews/sune.gif) |

しくみは図解つきで [docs/guide.md](docs/guide.md) にまとめてある。

## スマホに入れる

1. スマホのブラウザで [最新のAPK](https://github.com/nagiurrrr/warawa-window/releases/latest/download/warawa-window.apk) をダウンロードする。
2. 開いてインストールする（初回だけ、ブラウザからのインストールを許可する）。
3. ホーム画面の長押し →「ウィジェット」→「わらわウィンドウ」を置く。

main に push するたびに GitHub Actions がビルドし、[リリース](https://github.com/nagiurrrr/warawa-window/releases) に新しい APK を置く。同じ鍵で署名しているので、上書きでインストールできる。

話題は、内蔵のものと、Claude が考えて [claude/topics ブランチ](https://github.com/nagiurrrr/warawa-window/tree/claude/topics) に置いたものを使う。APK に API キーは入っていない。

## 開発する人（と Claude）へ

実装の仕様は [CLAUDE.md](CLAUDE.md) にある。
