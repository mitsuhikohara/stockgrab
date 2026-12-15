# CLAUDE.md

このリポジトリは**公開（OSS, MIT）**です。ここに書く内容も、コミットするものも、すべて誰でも読めます。

## 概要
stockgrab は、Pexels・Pixabay・Unsplash からフリー素材の画像・動画をキーワードで集める CLI です。
使い方と構成は README.md、今後の作業は TODO.md を参照してください。

## 技術スタック
- Python 3.10 以上をサポート（開発は 3.14）。3.11 以降でしか使えない構文・標準ライブラリは使わない
- uv / pytest / requests / python-dotenv

## 必須ルール
- Python の実行は必ず `uv run` を使う（例: `uv run pytest`、`uv run stockgrab ...`）
- `.env` と `.venv/` は読まない。APIキーの値を調べたり、表示したり、コード・テスト・ログ・コミットに入れたりしない
- テストで実際のAPIを呼ばない。HTTPは `tests/conftest.py` の `FakeHttp` に置き換える
- 個人情報（実名・メールアドレス・ローカルのパス・個人のアカウントIDなど）をコミットしない
- 変更は必ずブランチで行う。ブランチ名は内容がわかるように付ける
  `feature/***` `bugfix/***` `refactoring/***` `docs/***`
- main へのマージと GitHub への push は、ユーザーの許可を得てから行う
- コードを変えたら関連するテストを追加・更新し、最後に `uv run pytest` が全て通ることを確認する
- 利用者に見える変更をしたら README.md と README.ja.md の両方を更新する

## 実装方針
- コードは `src/stockgrab/` の下に機能ごとに分ける。既存の設計に合わせる
  - `cli.py`: コマンドライン / `config.py`: 環境変数 / `storage.py`: 保存先・metadata.json・重複判定
  - `collectors/`: サービスごとに1モジュール。`Collector` を継承して `search()` だけを実装する
- HTTP は `requests.Session` を引数で受け取り（`http`）、必ず `timeout` を付ける
- 各サービスのAPI規約（クレジット表記、Unsplash のダウンロード通知など）を守る
- 新しいサービスを足すときは、そのサービスのライセンスとAPI規約を README に追記する
