---
name: web-quality-review
description: Web品質審査
---

# Web品質審査

## 入力
承認済みの作業範囲、最新 main の規程、対象成果物と確認可能な根拠。

## 手順・責務
変更前後の表示、リンク、キーボード操作、コントラスト、レスポンシブ、性能、SEO、RSS、ビルドを適用範囲に応じ検査する。未実施を明記し、重大な不合格は公開を阻止する。テストにEconomics記事を使わない。

## 出力・完了条件
根拠、判断、成果物または提案、未確認事項、次の担当を明記する。必須検査の未実施を合格としない。

組織規程は `docs/publishing-organization.md`、記事の基準は `docs/editorial-standard.md` を参照する。

評価方法・公開阻止条件は `docs/product-quality-standard.md` を参照する。

隔離ビルドに `tests/browser-quality/check.mjs` を適用する。合成サイトでの成功と実サイトでの成功を区別し、一覧二カラムは実サイトのセレクタ指定で確認する。
