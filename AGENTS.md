# AGENTS.md — このリポジトリで作業するすべてのエージェント向け

Engineering Research Hub（Jekyll / GitHub Pages）。研究解説記事を `_posts/` に投稿する。

## 編集・投稿ルールの正本

- `docs/editorial-standard.md` がすべての基準の正本。投稿・再投稿・定期投稿・既存記事の修正の前に読む。
- 権利審査（Copyright Gate）：`.claude/skills/rights-review/SKILL.md` の手順に従う（Claude 以外のエージェントも同じ手順・スクリプトを使う）。

## 記事を追加・修正したら毎回必ず行うこと

1. **用語ツールチップ辞書の更新**：`docs/editorial-standard.md` の「用語ツールチップ辞書の更新」に従い、
   `_data/glossary.yml`（研究種別・研究設計・本文の専門用語）と `scripts/glossary_ignore.txt` を更新する。
   漢字の専門用語（交絡、外挿、機会費用 など）も本文を読んで追加する。
2. **用語チェックを実行して合格を確認**：
   ```bash
   python3 scripts/check_glossary.py            # 全記事
   python3 scripts/check_glossary.py _posts/<記事>.md
   ```
   不合格のままコミット・公開しない。PR では GitHub Actions でも同じチェックが走る。
3. **メトリクス台帳の更新（台帳のあるトピックの記事のみ）**：`docs/editorial-standard.md` の「メトリクス台帳」に従い、
   記事の指標表に載せた指標を、そのトピックの台帳 `_data/metrics/<トピックslug>.yml` に登録・根拠記事を追加する。
   現在台帳があるのは Engineering Economics（`_data/metrics/engineering-economics.yml`）だけ。台帳のないトピックの記事は登録しない。
   新規記事の指標表には台帳の正式名を使う。既存記事の本文は書き換えず、表記揺れは台帳の別名で吸収する。
   ```bash
   python3 scripts/check_metrics.py             # 全記事
   python3 scripts/check_metrics.py --report    # 層・状態・根拠記事数の一覧
   ```
4. **トピック別の編集評価を検査**：単一トピックは従来の `editorial_rating`、複数は `editorial_ratings_by_topic` に全所属トピックの独立評価を記録する。公開前に `python3 scripts/check_ratings.py` と、対象を指定した `python3 scripts/check_ratings.py _posts/<記事>.md` が合格することを確認する。既存の評価・投稿日・URL・RSS IDを無断で変えない。
5. **分量と研究の帰属を検査**：本サイトは研究を実施していない。研究の行為・結果は著者や原文を主語にして書き、編集部の照合・概算・解釈・提案と書き分ける（`docs/editorial-standard.md` の「記事の分量の目安」「研究の帰属」）。公開前に次の検査が合格することを確認する。機械検査は表現の一部しか検出できないため、主語の欠落などは本文を読んで確認する。
   ```bash
   python3 scripts/check_writing.py             # 全記事
   python3 scripts/check_writing.py _posts/<記事>.md
   ```
6. **立場別の試読（必須）**：`.claude/skills/trial-reading/SKILL.md` に従い、VPoE・CTO・計測実務者・新任EM（意味の変わらない修正は VPoE・新任EM）の立場で試読し、
   区分「ブロック」をすべて解消してから公開する（`docs/editorial-standard.md` の「立場別の試読」）。試読の結果を実読者の評価として扱わない。
7. 可能なら `jekyll build` で表示を確認する。

## 日次編集の実行手順

日次調査・再試行は `.claude/skills/editorial-orchestration/SKILL.md` を入口とする。編集基準・権利審査・既存の必須検査を変更しない。候補台帳は補助情報であり、公開済み記事の正本は `_posts/` とする。成功・0件・阻害を含む各実行の終了時に計測と軽量振り返りを行う（`docs/organization-performance.md`）。品質ゲート合格記事の公開を振り返りのために待たせず、公開権限を追加しない。

## 出版組織・サイト改善

組織の責任分界とサイト改善は `docs/publishing-organization.md` を参照する。記事の編集基準は従来どおり `docs/editorial-standard.md` を正本とする。サイト変更は承認範囲内で行い、Web品質審査を実施する。

## 実行環境共通契約

Codex・Claude Code・Kiro・ChatGPTは `docs/agent-runtime-contract.md` に従う。スキル正本は `.claude/skills/` に統一し、自動検出に依存せず担当ファイルを読む。

実行状態・排他・中断復旧の隔離P0試験は共通契約の「実行状態・競合・中断復旧」および `tests/runtime-conformance.md` に従う。本番への有効化前は既存公開手順を維持し、隔離試験の合格を本番実行権と混同しない。
