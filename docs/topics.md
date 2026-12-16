# テーマ追加
1. _topics/ に一意な slug の Markdown を追加。既存テーマを雛形とする。
2. _config.yml の feed.categories に slug を追加（Jekyll Feed標準のカテゴリ別Atom生成）。
3. 記事の categories に slug を設定。複数テーマに所属可能。
4. 定期収集タスクに対象テーマ・頻度・選定基準を反映する。enabled はサイト一覧の表示制御であり、定期タスクの自動起動設定ではない。
5. Pagesのビルドとフィードを確認する。
全体フィード: /feed.xml
テーマ別: /feed/<slug>.xml
公開情報のみ掲載し、原文リンク・限界・因果推論の妥当性を明示する。
