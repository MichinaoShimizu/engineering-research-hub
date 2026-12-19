---
name: research-discovery
description: 候補探索と重複排除
---

# 候補探索と重複排除

入力は対象トピックと最新main。既存_postsの書誌情報・履歴・候補台帳を照合し、DOI/arXiv ID（版違いも照合）・正規URL・タイトルで重複を確認する。最新正本の探索範囲に従う。出力は確認済み書誌情報と候補トピックのみ。候補台帳は id,title,source_url,topics,status,attempts,blocker,published_path のみ。状態は discovered/retry/rejected/published。原文・未審査原稿・私的メモを保存しない。

共通の編集・品質基準は docs/editorial-standard.md と AGENTS.md を参照し、本スキルで上書きしない。
