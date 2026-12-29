# わらわの窓

神社に宿る妖狐「わらわ」がホーム画面の小窓に住む、Android のウィジェットアプリ。
パラパラ漫画で少し動き、時間が経つかタップすると、好きなものにちなんだ話題を振ってくれる。

| ふだん | 話す | 照れる | ふふん | ドヤる |
| --- | --- | --- | --- | --- |
| ![](art/previews/futsuu.gif) | ![](art/previews/hanasu.gif) | ![](art/previews/tereru_awawa.gif) | ![](art/previews/fufun.gif) | ![](art/previews/doya.gif) |

| 照れる（ぷしゅー） | 油揚げ | うとうと | 拗ね |
| --- | --- | --- | --- |
| ![](art/previews/tereru_pushu.gif) | ![](art/previews/aburaage.gif) | ![](art/previews/utouto.gif) | ![](art/previews/sune.gif) |

しくみは図解つきで [docs/guide.md](docs/guide.md) にまとめてある。

## ビルド

1. Android Studio でこのフォルダを開く（Gradle の同期で必要なものが落ちてくる）。
2. Claude に話題を考えさせたいときだけ、`local.properties` に `ANTHROPIC_API_KEY=...` を書く（なければ内蔵の話題だけで動く）。
3. 端末をつないで `app` を実行し、ホーム画面の長押し →「ウィジェット」→「わらわの窓」を置く。

## 開発する人（と Claude）へ

実装の仕様は [CLAUDE.md](CLAUDE.md) にある。
