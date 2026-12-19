---
name: article-preflight
description: 公開前の総合審査を制御し、各必須ゲートの結果と対象差分を照合する。
---

公開前の総合審査を制御し、各必須ゲートの結果と対象差分を照合する。
入力: 最新SHA、実行モード、承認範囲、対象差分、審査根拠。
手順: docs/article-preflight.md と編集基準に従う。既存記事差分は check_article_change.py を実行する。必須検査未確認なら停止。
出力: 合否、対象SHA、根拠、未確認事項。公開権限を付与しない。
