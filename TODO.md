# TODO

## 次にやること
- [ ] `--orientation landscape|portrait|square` オプション（3サービスとも検索APIが対応）
- [ ] 画像サイズの選択（Pexels: original / large2x / medium、Pixabay: webformat / largeImage、Unsplash: regular / full）
- [ ] Pixabay の動画検索（`https://pixabay.com/api/videos/`）
- [ ] クレジット一覧の書き出し（`--credits` で Markdown / CSV）
- [ ] レート制限（HTTP 429）のときの待機とやり直し（模擬APIに 429 を返すモードを足して確かめる）
- [ ] ダウンロードの並列化

## いずれ
- [ ] `--json` で結果を機械可読に出力
- [ ] Python から使うための API を整える（`collect()` 関数を公開）
- [ ] PyPI への公開
