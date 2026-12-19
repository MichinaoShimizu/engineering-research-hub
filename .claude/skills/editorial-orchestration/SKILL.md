---
name: editorial-orchestration
description: 日次編集の実行制御
---

# 日次編集の実行制御

毎回最新main SHAを取得し、同一SHAの AGENTS.md、CLAUDE.md、docs/editorial-standard.md、対象トピック、権利審査と関連手順を読む。候補台帳と実記事を照合し、再試行候補を優先しつつ新着を探索する。候補単位で discovery → review → writing → fact-checking → editorial-quality-review → trial-reading → rights-review → publishing を実行する。合格記事は即時公開し、件数で審査を緩めない。中断時は公開可能な書誌情報と阻害要因のみ台帳へ記録し、次回は原文・審査を再確認する。実行ログは日時、対象、件数、阻害要因の集計のみ。台帳更新失敗は報告し、記事の必須ゲートを省略しない。頻度・権限・配信先は変更しない。

共通の編集・品質基準は docs/editorial-standard.md と AGENTS.md を参照し、本スキルで上書きしない。

執筆後、権利審査・公開前に `fact-checking`、`editorial-quality-review`、`trial-reading`（立場別の試読、必須）を別工程として実施する。組織規程に従い、重要な不一致・未確認の必須条件があれば公開しない。

公開前に `article-preflight` を必須実行する。既存記事の変更は `article-change-review` も必須。audit/dry-run では公開しない。詳細は `docs/article-preflight.md`。

## 実行の観測と振り返り（毎回）

調査開始時から editorial-observability を使用し、可能な環境では実時間の観測を記録する。成功、0件、阻害、audit/dry-runを含む終了時に集計し、editorial-improvement を呼んで最重要の改善機会（なければなし）を評価・報告する。公開権限内の合格記事は先に既存の公開手順で処理し、振り返りで待たせない。中断で完了できなければ次回冒頭で確認可能な状態のみ点検する。計測失敗は未計測として報告し、必須品質ゲートを省かない。根拠・受入条件・復旧方法・次回評価を明記し、既存の承認範囲を超える変更は行わない。詳細は docs/organization-performance.md と docs/organization-development.md。
