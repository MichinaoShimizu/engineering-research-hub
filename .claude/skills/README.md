# Research Hub agent skills

ChatGPT・Claude・Codex が共通の編集手順を参照するためのスキル群。入口は `editorial-orchestration/SKILL.md`。編集基準の正本は `docs/editorial-standard.md` と `AGENTS.md`。

## 1. 全体像

ChatGPT が研究候補を探索し、品質条件を満たした記事だけを公開する。

```mermaid
flowchart TD
    A[ChatGPT 定期実行] --> B[候補探索]
    B --> C[精読・採点]
    C --> D[記事執筆]
    D --> E[権利審査]
    E --> F[品質検査・公開]
    F --> G[GitHub Pages / RSS]
```

## 2. スキル間の連携

```mermaid
flowchart TD
    R[編集ルールの正本] --> O["実行制御<br/>editorial-orchestration"]
    O --> A["探索<br/>research-discovery"]
    A --> B["精読・採点<br/>research-review"]
    B --> C["執筆<br/>article-writing"]
    C --> D["権利審査<br/>rights-review"]
    D --> E["公開<br/>article-publishing"]
    Q[(候補台帳 YAML)] <--> A
    Q <--> O
    O --> L[(実行ログ JSONL)]
    E --> P[(公開記事)]
    E -->|公開確認結果| O
```

## 3. 異常時の復旧

```mermaid
flowchart TD
    A[候補の処理・審査] --> B{品質条件を満たすか}
    B -->|はい| C[公開]
    B -->|いいえ| D{解消可能か}
    D -->|修正可能| E[修正・再審査]
    E --> B
    D -->|一時的な阻害| F[次回再試行]
    D -->|採用条件を満たせない| G[不採用]
    F --> H[最新ルール・原文の再確認]
    H --> A
    C --> I{公開・配信確認}
    I -->|成功| J[完了]
    I -->|競合・未確認| K[最新状態を照合]
    K -->|未公開| A
    K -->|公開済み| I
```

## 責務

| スキル | 入力 | 出力 |
| --- | --- | --- |
| [editorial-orchestration](editorial-orchestration/SKILL.md) | 対象トピック・最新ルール | 実行計画・再試行・実行ログ |
| [research-discovery](research-discovery/SKILL.md) | トピック・既出記事・候補台帳 | 重複確認済み候補 |
| [research-review](research-review/SKILL.md) | 候補・正規原文 | 精読・根拠・トピック別採点 |
| [article-writing](article-writing/SKILL.md) | 合格した研究評価 | 独自分析原稿・関連データ |
| [rights-review](rights-review/SKILL.md) | 原稿・原文 | 権利審査結果 |
| [article-publishing](article-publishing/SKILL.md) | 審査済み原稿・関連データ | コミット・公開確認結果 |

## 運用上の制約

- 図は論理的な呼び出し順序を示す。別エージェントの起動や並列実行を前提としない。
- 候補台帳とログには公開可能な情報のみを保存する。原文・未審査原稿・私的審査メモはコミットしない。
- 中断後は最新ルールと原文を再確認する。台帳の状態は品質審査の代替にならない。
- 合格記事は速やかに公開し、件数目標によって品質基準を緩和しない。
- 競合時は最新 main を取得し再検査する。強制上書きしない。

## 出版組織と専門スキル

[組織規程・組織図・プロダクト開発フロー](../../docs/publishing-organization.md)

- [editorial-strategy](editorial-strategy/SKILL.md)：編集戦略
- [editorial-quality-review](editorial-quality-review/SKILL.md)：独立編集審査
- [fact-checking](fact-checking/SKILL.md)：事実検証
- [editorial-observability](editorial-observability/SKILL.md)：編集工程計測
- [editorial-improvement](editorial-improvement/SKILL.md)：編集組織改善
- [publication-correction](publication-correction/SKILL.md)：訂正・撤回管理
- [product-strategy](product-strategy/SKILL.md)：プロダクト企画
- [information-architecture](information-architecture/SKILL.md)：情報設計
- [ui-design](ui-design/SKILL.md)：UIデザイン
- [ux-research](ux-research/SKILL.md)：UX評価
- [web-engineering](web-engineering/SKILL.md)：Web開発
- [web-quality-review](web-quality-review/SKILL.md)：Web品質審査
- [product-improvement](product-improvement/SKILL.md)：プロダクト改善

## 実行環境の共通化

[共通エージェント運用契約](../../docs/agent-runtime-contract.md) に従う。Codex、Claude Code、Kiro、ChatGPTは同じ19スキルを明示参照する。スキルの自動発見は必須としない。

## 組織開発と変更審査

- [organization-design](organization-design/SKILL.md)：責任分界・組織再編案を設計し、組織図と所属台帳の差分を提示する。
- [capability-discovery](capability-discovery/SKILL.md)：実行ログ・障害・未達から能力不足を特定し、既存スキル改善との比較を行う。
- [skill-development](skill-development/SKILL.md)：承認済みの能力要件を入力・手順・出力・完了条件・失敗時処理を持つSKILL.mdとテストに変換する。
- [skill-lifecycle](skill-lifecycle/SKILL.md)：重複、利用実績、保守負荷を評価し、改善・統合・廃止案と移行計画を作る。
- [topic-discovery](topic-discovery/SKILL.md)：読者課題、研究供給、既存領域との重複を一次資料に基づき調査する。
- [topic-development](topic-development/SKILL.md)：承認済み領域の定義、独立採点、テーマ、編集責任、サイト導線、RSS、検査、運用設定の変更案を作る。
- [organizational-change-review](organizational-change-review/SKILL.md)：品質・統治本部として変更案の必要性、権限、重複、互換性、テスト、復旧を別工程で審査する。自ら承認しない。

[組織開発規程](../../docs/organization-development.md)

```mermaid
flowchart TD
 A[能力不足] --> B[組織開発本部]
 B --> C[変更提案]
 C --> D[品質・統治本部の審査]
 D --> E[発行責任者承認]
 E --> F[実装・検証]
 F --> G[効果評価]
 G --> A
```
