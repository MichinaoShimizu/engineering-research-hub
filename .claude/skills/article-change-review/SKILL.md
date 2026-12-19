---
name: article-change-review
description: 既存記事の変更目的、意味、出典、識別子、品質劣化を独立審査する。
---

既存記事の変更目的、意味、出典、識別子、品質劣化を独立審査する。
入力: 最新SHA、実行モード、承認範囲、対象差分、審査根拠。
手順: docs/article-preflight.md と編集基準に従う。既存記事差分は check_article_change.py を実行する。必須検査未確認なら停止。
出力: 合否、対象SHA、根拠、未確認事項。公開権限を付与しない。
