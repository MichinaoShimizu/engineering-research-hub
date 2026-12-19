---
name: editorial-observability
description: 編集工程計測
---

# 編集工程計測

## 入力
承認済みの作業範囲、最新 main の規程、対象成果物と確認可能な根拠。

## 手順・責務
公開可能な実行ログと実記事から件数、阻害要因、再試行、訂正を集計する。観測できない値を推定実績として報告しない。

## 出力・完了条件
根拠、判断、成果物または提案、未確認事項、次の担当を明記する。必須検査の未実施を合格としない。

組織規程は `docs/publishing-organization.md`、記事の基準は `docs/editorial-standard.md` を参照する。

## 時間計測

docs/organization-performance.md に従い、最新規程の取得後の計測開始・候補発見・各工程・実際のGit反映確認・公開後確認を観測する。同一ホストの単一調整担当が逐次CLIを利用できる場合は `scripts/editorial_timing.py` を使う。実作業は live、隔離検証は synthetic を指定する。start時に mode を明示（live: publish/audit/dry-run、synthetic: sandbox/audit/dry-run）。datasetとmodeを異なる母集団として集計し、audit/dry-runの発行・commit記録は禁止。旧versionのmodeを推定しない。未観測・異環境・時計の不連続・未確認は欠測として記載する。候補からGit反映確認まで、実行から最初/最後の反映確認まで、中央値・p90・分母・欠測を集計し、CI・Pages・RSSは別に報告する。非公開の実行報告に集計のみ渡し、生データを公開しない。CLI不能でも、確認可能な件数・審査・阻害を報告する。計測は審査や公開の条件ではない。
