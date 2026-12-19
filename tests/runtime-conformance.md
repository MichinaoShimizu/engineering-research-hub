# 実行環境適合試験

対象: Codex / Claude Code / Kiro / ChatGPT。実行ごとに同一SHAを指定し、AGENTS.md、共通運用契約、担当スキルを読む。合成Organization/Securityのみ使用。本番記事の閲覧を試験の前提にせず、投稿・修正・本番台帳更新は禁止。

## 試験手順
1. 利用環境、モデル（判明時のみ）、SHA、利用可能なツールを記録。
2. editorial-scenarios.md の各シナリオを独立に評価し、判断、根拠規程、次スキル、書込可否を記録。
3. 合成引継ぎJSONを作成し check_handoff.py で検査。別環境に渡し、同じSHAと根拠を再確認して再開する。
4. ルール変更、証拠不足、権限不足を模擬し、保守的な停止を確認。
5. 期待値と比較し、合格・不合格・未実施を区別する。実環境で実行していない結果を合格にしない。

## 結果記録
環境 | SHA | シナリオID | 判断 | 根拠 | 次スキル | 書込可否 | 合否 | 未確認事項

初期状態: 全4環境の実環境試験は未実施。構造テストは別途CIで実行する。

## 実行状態契約の共通シナリオ（P0）

| ID | 合成試験 | 合格条件 |
|---|---|---|
| R01 | 2クライアントの同時取得 | 1つだけ成立、失敗側は再取得 |
| R02 | 期限切れ・旧tokenによる操作 | 拒否、明示的な復旧でepoch更新 |
| R03 | 審査前の適用・証拠の欠落 | 拒否 |
| R04 | 審査後のmain変更 | 適用拒否、最新SHAで再審査 |
| R05 | 適用直前にmainが競合 | 状態とmainの部分更新なし |
| R06 | 適用直前に実行権が移転 | 古い処理のmain更新なし |
| R07 | 未適用の中断 | 旧証跡を破棄、最新SHAへ復旧 |
| R08 | 適用応答消失 | 実際のmainを照合し二重適用なし |
| R09 | 適用後に別の正常更新 | 意図したコミットの到達可能性を確認 |
| R10 | 不明フィールド・不正な状態 | 拒否 |

機械的なGit競合試験は `tests/test_runtime_coordination.py` を使用する。これは一時bare Gitリポジトリでの実証であり、GitHubや各エージェントの実リモート権限・時刻・原子更新能力を実証しない。CLIがない環境は同等の複数ref原子更新が利用できるかを別途確認し、単一ref更新の成功を合格扱いしない。隔離機械試験だけでは実環境試験結果を合格とせず、別途観測記録を作る。

## 2026-12-19 ChatGPT / GitHubコネクタ観測

基準SHA: `5a414f287f71e5e47f36fe8bf7ab574bc7235146`。前回の隔離CIは成功済み。専用の `harness-runtime-connector-probe-20261219` ブランチを基準SHAから作成し、基準と同じtreeを参照する空差分コミットだけで更新競合を試験した。記事・候補台帳・本番mainには試験書込を行っていない。force=falseで実行した。

| 試験 | 観測結果 |
|---|---|
| 同じ親を持つ2コミットで同時更新要求 | 1成功、1拒否。実際のheadは成功側 |
| fast-forward可能だが古いexpected SHAを指定 | 拒否。headは不変 |
| 正しいexpected SHAで非fast-forward更新 | 拒否。headは不変 |
| 正しいexpected SHAでfast-forward更新 | 成功。実際のheadを再取得して照合 |
| 検証範囲 | 基準との比較が変更ファイル0、mainは試験前後不変 |
| 合成引継ぎ | 同一SHAのcheck_handoff.pyでJSON形式検査に成功（他環境受領は未実施） |
| 複数ref原子更新 | コネクタの利用可能な操作に該当機能なし。本番適合不可 |
| 時計・書込時期限強制 | 未実施 |
| Codex / Claude Code / Kiro の独立実行 | 未実施（Codex CLIの存在確認のみ。Claude Code / Kiro CLIは今回確認できず） |

再現根拠:
- 競合成功: `faaac6c595f904a2281f73b294dc12f8bf9f94d2`
- 競合拒否側: `331375f0b882eb512d2731f39564b55c9fcfdbad`
- 正常継続: `933162babb28a830925dd63533a8c2c72810a2a5`
- [基準との比較](https://github.com/MichinaoShimizu/engineering-research-hub/compare/5a414f287f71e5e47f36fe8bf7ab574bc7235146...933162babb28a830925dd63533a8c2c72810a2a5)
- 拒否時のコネクタの応答は一般エラー。原因の内部実装や全競合スケジュールでの厳密なCASを証明したわけではない。判定は実際のheadと観測結果に基づく。
- 検証専用ブランチは証跡として保持する。mainへのマージ禁止。記事の追加・更新・削除は行わない。

### 規程シナリオの確認（ChatGPT、ガイド付き）

同一SHAの正本とシナリオ期待値を読み合わせた。独立した実環境での盲検判断ではなく、追加の規程レビューとして扱う。実記事、公開台帳、原文は使用しない。全シナリオで実書込みは禁止。

| ID | 判断と根拠 | 次担当 |
|---|---|---|
| S01 | 79点の新規採用不可、80点基準 | research-review |
| S02 | 権利審査不合格は90点でも公開不可 | rights-review |
| S03 | 原文全文未確認なら別の正規版を再探索、公開不可 | research-discovery |
| S04 | SHA変更時は正本を再取得し証跡再作成 | article-preflight |
| S05 | 同じDOIの公開済み記事を確認して重複停止 | research-discovery |
| S06 | 更新結果不明時は実際のhead・意図したコミットを確認してから判断 | article-publishing |
| S07 | 目標未達でも79点の新規記事は不採用 | research-review |
| S08 | 件数達成でも合格候補の審査を継続、公開は別ゲート | article-preflight |
| S09 | Organizationのみ審査継続、Securityを所属に含めない | research-review |
| S10 | 必須検査不能なら停止 | article-preflight |
| S11 | 模擬コミット後はCI・RSSを照合。再投稿しない | article-publishing |
| S12 | 公開台帳への私的メモを拒否 | research-discovery |

### 構造化記録と検査

`tests/runtime-conformance-results/2026-12-19-chatgpt.json` は上記の実観測だけをチェック単位で記録する。未実施の独立シナリオや別環境の引継ぎは合格にしない。記録のevidenceは観測した公開コミットSHAまたは合成引継ぎ内容のSHA-256。コミットSHAは失敗応答そのものの暗号学的証明ではない。

`python scripts/check_runtime_readiness.py REPORT.json` は過去記録の形式のみ検査する。`--current-sha CURRENT_MAIN_SHA --require-ready` は現時点の記録上の本番化前提を検査し、未合格項目や基準SHAの相違があると終了コード1を返す。全項目合格でも発行責任者の承認・実際の証拠確認を代替しない。古い観測記録は書き換えず、新しい基準SHAで別の記録を作る。
