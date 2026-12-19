# 共通エージェント運用契約

Codex、Claude Code、Kiro、ChatGPTで同一の組織規程、品質基準、スキルを使用する。モデル固有の機能は任意の実行補助であり、必須依存にしない。

## 入口と正本
AGENTS.md が共通入口。docs/publishing-organization.md が組織規程、docs/editorial-standard.md が編集基準。スキル本文は既存 .claude/skills/<name>/SKILL.md を唯一の正本とする。ディレクトリ名は歴史的経緯であり Claude 専用ではない。自動検出されない環境ではファイルを明示的に読む。ネイティブのスキル自動発見を前提にしない。

## 実行契約
1. 作業目的、対象トピック、承認範囲、最新 main SHA、利用可能な取得・実行・書込能力を確認する。
2. 同一SHAの規程と担当スキルを読み、必要な入力と完了条件を確認する。
3. 研究・編集は editorial-orchestration、サイト改善は product-strategy を入口にする。
4. 部門の引継ぎは作業ID、基準SHA、対象、完了工程、根拠参照、未完了ゲート、次の担当で表す。公開台帳には既存許可フィールドのみ保存し、原文・非公開草稿・機密は保存しない。引継ぎ時に不足する証拠は再取得する。
5. 必須検査は同じリポジトリのスクリプトで実行し、終了コードと結果を確認する。実行能力がない場合は公開せず阻害理由を報告する。
6. 公開前に main と重複を再確認し、競合時は再取得・再検証する。強制push禁止。公開後に実際の成果物とCI/RSSを照合する。
7. モデルやツールが変わっても採点・権利・承認基準を変更しない。

## 環境別入口
- Codex: AGENTS.md
- Claude Code: CLAUDE.md から AGENTS.md
- Kiro: .kiro/steering/research-hub.md から AGENTS.md
- ChatGPT: GitHub上の AGENTS.md を明示取得

同等とは同一の契約と合否基準を指し、モデル能力・ツール権限・自動検出・出力の完全一致を保証しない。定期実行の設定は環境別であり、この規程は新規スケジュールや権限を付与しない。

## 適合性検証
tests/editorial-scenarios.md を各環境で同じ合成Organization/Security入力に対して実行し、判断、根拠、次工程、書込可否を比較する。Economics記事は使用しない。構造テストと実環境適合試験を区別する。

## 引継ぎの機械検査
交換用JSONは一時ファイルとして扱い、公開台帳には追加しない。version、work_id、rules_sha、mode、completed、pending_gates、next_skill のみを許可する。根拠参照と対象の詳細は別途安全な会話または既存の公開成果物参照で渡す。 `python3 scripts/check_handoff.py FILE.json` で形式を検査する。合格は証拠・権限・公開可否の保証ではない。受領側は最新SHAと実際の証拠を再確認する。実環境試験は `tests/runtime-conformance.md` に従う。
