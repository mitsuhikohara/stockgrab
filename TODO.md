# TODO

## 次にやること
- [ ] `--orientation landscape|portrait|square` オプション。値はサービスごとに読み替える
  - Pexels: `orientation=landscape|portrait|square`
  - Unsplash: `orientation=landscape|portrait|squarish`（正方形は `squarish`）
  - Pixabay: `orientation=horizontal|vertical` のみ。正方形は結果の `imageWidth` / `imageHeight` で手元で絞り込む
  - 模擬API（`mock_api.py`）も `orientation` に応じた縦横の結果を返すようにする（今は無視して横長のみ）
- [ ] 画像サイズの選択（`--size small|medium|large|original` のような共通の指定を、サービスごとに読み替える）
  - Pexels: `src` の original / large2x / large / medium / small。検索時の `size=large|medium|small` で最低解像度の絞り込みも可
  - Pixabay: previewURL（150px）/ webformatURL（640px）/ largeImageURL（1280px）。原寸はフルアクセスのアカウントのみ。`min_width` / `min_height` で絞り込み可
  - Unsplash: `urls` の raw / full / regular（1080px）/ small / thumb。raw は `w` などのパラメータで任意サイズ。検索時のサイズ絞り込みはない
  - 模擬APIはサイズ違いのURLをすでに返す。絞り込み用のパラメータ（`size`、`min_width` など）に応じた結果は未対応
  - 実装前に各サービスの公式ドキュメントで値を確認する
- [ ] Pixabay の動画検索（`https://pixabay.com/api/videos/`）
- [ ] クレジット一覧の書き出し（`--credits` で Markdown / CSV）
- [ ] レート制限（HTTP 429）のときの待機とやり直し（模擬APIに 429 を返すモードを足して確かめる）
- [ ] ダウンロードの並列化

## いずれ
- [ ] `--json` で結果を機械可読に出力
- [ ] Python から使うための API を整える（`collect()` 関数を公開）
- [ ] PyPI への公開
