# stockgrab

[English](README.md)

**Pexels**・**Pixabay**・**Unsplash** から、フリー素材の画像と動画をキーワードでまとめて集めるコマンドラインツールです。

- APIキーを設定したサービスだけを検索します。キーのないサービスは飛ばします。
- すでに持っているファイルは、URLと中身（SHA-256）の両方で見分けて取り直しません。何度実行しても大丈夫です。
- ファイルごとに、撮影者・撮影者のページ・元のページを `metadata.json` に残します。クレジット表記に使えます。
- Windows・macOS・Linux、Python 3.10 以上で動きます。

## インストール

[uv](https://docs.astral.sh/uv/) を使います。

```console
uv tool install git+https://github.com/mitsuhikohara/stockgrab
```

clone して使う場合：

```console
git clone https://github.com/mitsuhikohara/stockgrab
cd stockgrab
uv sync
uv run stockgrab --help
```

## APIキー

| サービス | キーの取得先 | 環境変数 |
|----------|--------------|----------|
| Pexels   | https://www.pexels.com/api/ | `PEXELS_API_KEY` |
| Pixabay  | https://pixabay.com/api/docs/ | `PIXABAY_API_KEY` |
| Unsplash | https://unsplash.com/developers （Access Key） | `UNSPLASH_ACCESS_KEY` |

環境変数に設定するか、[.env.example](.env.example) を `.env` という名前でコピーして、`stockgrab` を実行するフォルダに置いてください。`.env` は git にコミットしないでください。

## 使い方

```console
stockgrab キーワード [キーワード ...] [オプション]
```

| オプション | 説明 |
|------------|------|
| `--num-images N` | キーワード・サービスごとの画像の数（既定 10。`STOCKGRAB_NUM_IMAGES` でも指定可） |
| `--num-videos N` | キーワード・サービスごとの動画の数（既定 5。`STOCKGRAB_NUM_VIDEOS` でも指定可）。動画は Pexels のみ |
| `-o, --output-dir DIR` | 保存先（既定 `./media`） |
| `--list` | 取得したファイルをクレジット付きで一覧表示 |
| `--summary` | サービスごとの件数を表示 |
| `--debug` | デバッグ用のログを表示 |

保存先は `media/images/<キーワード>/` と `media/videos/<キーワード>/` で、それぞれに `metadata.json` ができます。

## 素材のライセンスとクレジット

取得したファイルには、このツールのライセンスではなく、各サービスのライセンスとAPI規約が適用されます。公開する前に必ず確認してください：
[Pexels](https://www.pexels.com/license/) ・
[Pixabay](https://pixabay.com/service/license-summary/) ・
[Unsplash](https://unsplash.com/license)（[APIガイドライン](https://help.unsplash.com/en/articles/2511245-unsplash-api-guidelines)）

stockgrab は、撮影者と元ページをファイルごとに記録します。また、Unsplash のAPIガイドラインに従って、ダウンロードのたびに Unsplash へ通知します。

## 開発

```console
uv sync
uv run pytest
```

テストでは実際のAPIを呼ばず、HTTP通信を偽物に置き換えています。

## ライセンス

[MIT](LICENSE)
