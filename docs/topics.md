# トピック追加

用語：**トピック**は配信の単位（ページ・RSS・頻度・採点観点・タグ色・メトリクス台帳を持つ）、**テーマ**はトピックの中の分類（`themes` で定義し、記事の各トピックの評価の `themes` で選ぶ）。サイト上の文言でもこの2つを混同しない。

1. _topics/ に一意な slug の Markdown を追加。既存トピックを雛形とする。front matter の themes に研究対象の区分（name：トピック別の評価の themes に書く正式名、label：一覧の短い表示名）を定義する。一覧の絞り込みボタンと表示名はここから生成される。tag_color（fg：文字色、bg：背景色、border：枠線色）でカードのトピック・テーマのタグ色を定義する（既存トピックと見分けられる色にし、文字と背景のコントラストを確保する）。
2. _config.yml の feed.categories に slug を追加（Jekyll Feed標準のカテゴリ別Atom生成）。
3. 記事の categories に slug を設定。複数トピックに所属可能。複数の場合は front matter の `editorial_ratings_by_topic` で独立採点し、各トピックの80点以上・必須掲載条件を満たすこと。既存記事のカテゴリはURL・RSS ID保全のため無断で変更しない。`python3 scripts/check_ratings.py` で検証する。
4. 定期収集タスクに対象トピック・テーマ・頻度・選定基準を反映する。enabled はサイト一覧の表示制御であり、定期タスクの自動起動設定ではない。
5. docs/editorial-standard.md にトピックの範囲・頻度・選定上の注意を追記する。
6. （任意）メトリクス台帳を置く場合は、オーナーの判断で `_data/metrics/<slug>.yml` と `metrics/<slug>.html`（`layout: topic-metrics`、`topic: <slug>`、`permalink: /topics/<slug>/metrics/`）を追加する。層・判定基準はそのトピックの意思決定に合わせて定義する。台帳がなければ、そのトピックの記事は台帳検査の対象外になる。
7. Pagesのビルドとフィードを確認する。
全体フィード: /feed.xml
トピック別: /feed/<slug>.xml
公開情報のみ掲載し、原文リンク・限界・因果推論の妥当性を明示する。
