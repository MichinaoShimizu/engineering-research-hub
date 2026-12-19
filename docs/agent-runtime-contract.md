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

## 実行状態・競合・中断復旧（P0隔離ハーネス）

現在の公開手順を置き換えない隔離実装として `scripts/runtime_coordination.py` を用意する。日次タスク・本番ブランチ・実記事を変更せず、独立したGitクライアントと一時bareリポジトリで検証する。本番の共有状態ストア利用開始は別途承認・実環境適合試験が必要。

- 実行権は編集全体で1つ（トピック横断重複を考慮）。各取得に新しいtokenと単調増加するepochを割り当てる。tokenは認証情報ではない。
- 状態は active → prepared → applied → verified。active/preparedから、未適用を確認した場合だけblockedへ移行できる。verifiedはこの試験ではGit上の意図したコミットの到達可能性の確認のみを指し、事実審査、CI、RSSの合格を意味しない。
- 基準main SHA、意図したコミットSHA、審査証拠ダイジェストを固定する。期限切れ・旧token・基準SHA変更・工程飛ばしは拒否。実運用では既存の公開前証跡と実際のゲートを別途照合する。合成証拠を実運用に転用しない。
- 更新は状態refの親を観測済みheadとし、強制pushせず競合時に再取得する。複数refを同時変更する操作はatomic pushを使用する。main変更・競合時に状態だけ合格へ進めない。
- 応答消失・期限切れ時は実際のmainの履歴を最初に確認する。意図したコミットが到達可能なら再投稿せず検証へ、未適用なら新しいepochと最新基準SHAで審査をやり直す。適用済みと記録されているコミットが消失した場合は人による確認を求める。
- 状態データはversion、epoch、token、base_sha、expires_at、phase、intent_sha、evidence_sha256に限定。原文、草稿、個人情報、実行時の秘密・自由記述は格納しない。一時状態と既存の公開候補・実行台帳を混同しない。

合成試験の制約: 期限はテスト側の時計を利用し、サーバーによる期限強制・時計ずれ対策は未実装。Gitの非fast-forward拒否とatomic pushは実行するが、管理者による直接書込みや別経路の公開は禁止できない。GitHubの実リモート、GitHubコネクタの複数ref原子更新機能、全4環境の運用をまだ確認していない。単一refのexpected SHAだけで複数refの原子性を証明してはならない。本番化する前に全参加者の同じ操作経路、権限・時刻・競合・試験結果を確認し、必要な保証が得られなければ有効化しない。ブランチ保護を変更しない。

隔離試験: `python -m unittest discover -s tests -p test_runtime_coordination.py -v`。一時bareリポジトリを作成し、合成fixture.txtのみを変更する。テストは本番の原稿・台帳・main・定期タスクにアクセスしない。
