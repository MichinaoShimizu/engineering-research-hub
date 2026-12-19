# 共有プレビュー（OGP）画像の生成

`assets/og/` の画像（1200×630 PNG）を再生成するためのソース。

- `og.html`：サイト共通画像（→ `assets/og/site.png`）
- `og-topic.html`：トピック別画像（クエリ `t`＝トピック名、`d`＝説明、`fg`＝`_topics/*.md` の `tag_color.fg`）
- `render-og.js`：上記を Playwright の Chromium で書き出す。出力はこのディレクトリ（`og-image.png`、`og-<slug>.png`、確認用 `preview.png`）

```bash
node scripts/og/render-og.js
cp scripts/og/og-image.png assets/og/site.png
cp scripts/og/og-<slug>.png assets/og/<slug>.png
rm scripts/og/*.png
```

フォント：Liberation Sans（SIL OFL 1.1）、IPAGothic（IPAフォントライセンス v1.0）。文字は画像にラスタ化され、フォントファイルは配布しない。

トピックを追加したら、`render-og.js` の `topics` に1行足して画像を作り、`_topics/<slug>.md` に `social_image: /assets/og/<slug>.png` を書く。書かない場合はサイト共通画像が使われる。
