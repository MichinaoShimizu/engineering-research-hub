# 記事公開前審査
audit は読取のみ、dry-run は隔離作業のみ、publish は明示された公開権限内のみ。指定なしは audit。既存の日次投稿権限を拡張しない。
最新main SHAの規程を読み、候補差分に対して事実・編集品質・権利・用語・採点・該当メトリクス・表示・RSSを確認する。必須検査不能は停止。既存記事では変更目的、意味の変化、出典、公開日時、カテゴリ、URLを比較する。識別子変更・削除・改名は通常更新では禁止し、別途承認された移行手順を要する。既存の79点記事を自動削除しない。
機械検査は意味・権利・承認を証明しない。公開前に差分と審査対象SHAを照合し、変更時は再審査。公開後CIは事前審査の代替ではない。
PR検査は補助。未審査原稿や原文を公開ブランチに送らない。ブランチ保護の変更は別途承認。テストは合成Organization/Securityのみ。本番記事の投稿・変更をテストで行わない。

## PR機械検査
Article preflight は main 向けPRで実行し、変更記事の識別子、削除・改名、新規記事の採点形式と最低点、隔離回帰試験、組織文書の整合性を検査する。既存 glossary-check / metrics-check と併用する。原文・未審査原稿を公開PRに送らない。PRの成功は事実・権利・承認の証明ではない。必須ステータス設定を行うまで直接pushの防止は保証されない。既存の公開済み79点記事には新規採用閾値を遡及適用しない。

## 審査証跡と公開対象の固定
隔離環境で公開予定の全変更をステージし、git write-tree の tree SHA と最新main SHAを固定する。実際の公開日時も確定してから審査する。証跡JSONは作業環境外（公開リポジトリ外）に置く。version=1, base_sha, tree_sha, mode, change_kind, gates のみを許容する。各ゲートは status と evidence_sha256 を持つ。証拠の実体は隔離環境で確認し、原文や私的メモを公開しない。check_preflight_receipt.py で公開予定treeと最新mainを照合し、全ゲート合格（新規のchange_reviewのみnot_applicable可）を確認する。treeまたはbase変更時は証跡を無効化し再審査する。publish時のみ通過可能。実際に作成するコミットのtreeとparentを照合し、expected SHA付き更新を行う。証跡は自己申告であり、独立審査や権限の暗号学的証明ではない。公開ログには許可された集計のみを残す。ブランチ保護は変更しない。

## ローカルGit公開準備コマンド
`python scripts/prepare_publication.py create --base BASE --evidence PRIVATE_DIR --receipt PRIVATE_JSON` はステージ済みtree、変更種別、各ゲートの証拠ファイルを読み、証跡を生成する。各証拠は {gate}.json とし、status, base_sha, tree_sha を必須とする。証拠は審査担当が実際の審査後に作成する。create は合格を自動判定しない。
`python scripts/prepare_publication.py verify --base BASE --evidence PRIVATE_DIR --receipt PRIVATE_JSON` は証拠の実体とハッシュ、ステージ済みtree、変更種別、HEADを再照合する。BASEは直前に取得した最新mainを渡す。verify成功後もコミットparent/treeとリモートexpected SHAを照合する。コマンド自体はコミット・pushしない。Git CLIが使えない実行環境では同等のGit tree/parent/証拠照合を行い、不可能なら公開停止。証拠と証跡はリポジトリ外のみ。

## 機械検査証拠の生成
`python scripts/run_preflight_checks.py --base BASE --evidence PRIVATE_DIR` はステージ済みtreeを一時ディレクトリに展開し、base側の検査スクリプトで用語・採点・メトリクスを検査する。全件検査に加え、変更記事の用語・メトリクス、新規記事の厳格採点を実行する。検査の終了コードと出力ハッシュを証拠に記録し、不合格なら停止する。既存記事の採点閾値は遡及適用しない。専門審査、表示、RSS、変更差分の証拠は別途必要。機械検査証拠は上書きせず、新しい隔離ディレクトリで再試行する。公開は行わない。

## サイト・配信の隔離ビルド検査
`python scripts/check_rendered_site.py SITE_DIR --article-url URL --topic SLUG` は生成済みサイトの対象HTML、Atomフィードと対象記事の掲載を検査する。URLは設定済み公開URL（baseurl込み）を渡す。フィード掲載対象外の古い更新記事は `--historical` を明示し、掲載を強制しない。これは構造検査であり、視覚品質や公開後RSS配信の証明ではない。GitHub Pages互換のJekyll環境を別途用意し、隔離された審査済みtreeからビルドする。依存環境が未確定の場合は合格扱いにしない。公開やデプロイは行わない。

## 隔離ビルド環境の検証
Site build fixture ワークフローは合成Security記事のみを含む一時サイトを GitHub Pages gem 232 / Ruby 3.1 でビルドし、HTMLとAtomの構造検査を実行する。依存のトップレベル固定であり、推移依存のlockおよび本番Pagesとの完全一致は未保証。実記事をビルド・公開しない。実際の公開前は審査対象treeを別途隔離ビルドし、視覚審査も行う。
