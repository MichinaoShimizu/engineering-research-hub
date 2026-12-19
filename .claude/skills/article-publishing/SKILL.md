---
name: article-publishing
description: 公開前検査と原子的投稿
---

# 公開前検査と原子的投稿

rights-review の機械検査と7項目審査を実施済みであることを確認する。最新正本に従い glossary、ratings、該当時 metrics の対象・全件検査を実行し、失敗時は公開しない。mainを再取得し、変更時は関連ルール・台帳・重複・日時を再確認して必要な再審査を行う。実際のJST日時を確定し、記事と関連データを原子的にコミットする。非fast-forwardや競合時は再取得・再検査し、強制上書きしない。公開後はコミット・CI・RSSを確認し未確認を報告する。候補台帳は補助であり実記事を正本とする。

共通の編集・品質基準は docs/editorial-standard.md と AGENTS.md を参照し、本スキルで上書きしない。

公開前に `article-preflight` を必須実行する。既存記事の変更は `article-change-review` も必須。audit/dry-run では公開しない。詳細は `docs/article-preflight.md`。

公開前に docs/article-preflight.md の証跡を隔離環境で作成し、`check_preflight_receipt.py` で最新mainと公開予定treeを照合する。失敗時は停止し、コミットのparent/treeも照合する。証跡を公開リポジトリに保存しない。

Git CLI利用時は `prepare_publication.py create` と `verify` を使用する。非CLI環境は同等の検証を行う。コマンドは公開権限を付与せず、pushしない。

発行権限内の通常記事は別工程のAI審査で運用し、都度の人間承認を追加しない。既存の必須品質ゲート・公開不可の指示・権限を維持する。計測可能な場合は実際にGitの意図したコミット到達を確認してから editorial-observability に反映確認を伝える。CI、Pages、RSSは別工程の確認結果とし、未確認を成功としない。観測未実施は報告するが、計測だけを理由に合格記事を待たせない。
