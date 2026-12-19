# Editorial agent skills

ChatGPT・Claude・Codex が共通の編集手順を参照するためのスキル群。入口は `editorial-orchestration/SKILL.md`。編集基準の正本は `docs/editorial-standard.md` と `AGENTS.md`。

## スキル連携

```mermaid
flowchart TD
    T[ChatGPT 日次タスク] --> O[editorial-orchestration]
    R[最新 main の編集ルール] --> O
    O --> D[research-discovery]
    Q[(候補台帳 YAML)] <--> D
    D --> V[research-review]
    V -->|合格| W[article-writing]
    W --> C[rights-review]
    C -->|合格| P[article-publishing]
    P --> G[最新ルール照合・必須検査]
    G -->|合格| M[GitHub main へ原子的コミット]
    M --> F[Pages・CI・RSS 確認]
    F --> O
    V -->|不採用・中断| O
    C -->|疑義あり| W
    G -->|不合格・競合| O
    O --> Q
    O --> L[実行ログ JSONL]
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
