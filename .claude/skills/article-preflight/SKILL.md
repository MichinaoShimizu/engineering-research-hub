---
name: article-preflight
description: 公開前の総合審査を制御し、各必須ゲートの結果と対象差分を照合する。
---

公開前の総合審査を制御し、各必須ゲートの結果と対象差分を照合する。
入力: 最新SHA、実行モード、承認範囲、対象差分、審査根拠。
手順: docs/article-preflight.md と編集基準に従う。既存記事差分は check_article_change.py を実行する。必須検査未確認なら停止。
出力: 合否、対象SHA、根拠、未確認事項。公開権限を付与しない。

公開前に docs/article-preflight.md の証跡を隔離環境で作成し、`check_preflight_receipt.py` で最新mainと公開予定treeを照合する。失敗時は停止し、コミットのparent/treeも照合する。証跡を公開リポジトリに保存しない。

Git CLI環境では `run_preflight_checks.py` で glossary、ratings、metrics の証拠を実行結果から生成する。残るゲートは別途審査する。

隔離Jekyllビルド後に `check_rendered_site.py` を使用し、HTMLとAtom構造を確認する。視覚審査と公開後確認は別途必要。
