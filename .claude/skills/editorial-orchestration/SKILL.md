---
name: editorial-orchestration
description: 日次編集の実行制御
---

# 日次編集の実行制御

毎回最新main SHAを取得し、同一SHAの AGENTS.md、CLAUDE.md、docs/editorial-standard.md、対象トピック、権利審査と関連手順を読む。候補台帳と実記事を照合し、再試行候補を優先しつつ新着を探索する。候補単位で discovery → review → writing → rights-review → publishing を実行する。合格記事は即時公開し、件数で審査を緩めない。中断時は公開可能な書誌情報と阻害要因のみ台帳へ記録し、次回は原文・審査を再確認する。実行ログは日時、対象、件数、阻害要因の集計のみ。台帳更新失敗は報告し、記事の必須ゲートを省略しない。頻度・権限・配信先は変更しない。

共通の編集・品質基準は docs/editorial-standard.md と AGENTS.md を参照し、本スキルで上書きしない。

執筆後、権利審査・公開前に `fact-checking` と `editorial-quality-review` を別工程として実施する。組織規程に従い、重要な不一致・未確認の必須条件があれば公開しない。

公開前に `article-preflight` を必須実行する。既存記事の変更は `article-change-review` も必須。audit/dry-run では公開しない。詳細は `docs/article-preflight.md`。
