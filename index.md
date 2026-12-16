---
layout: page
title: Engineering Research Hub
---
**研究知見を、開発組織の意思決定へ。**

ソフトウェア開発、技術、組織、経営に関する国内外の研究知見や実践事例を収集・分析する研究メディアです。

研究成果を詳細な解説、必要に応じた図表、原文へのリンクとともに届けます。事実と仮説を区別し、科学的根拠に基づく意思決定と実務への応用を支援します。

[RSSで購読する]({{ '/feed.xml' | relative_url }})

## 研究テーマ

{% for topic in site.topics %}
{% if topic.enabled %}
- [{{ topic.title }}]({{ topic.url | relative_url }}) — {{ topic.description }}
{% endif %}
{% endfor %}
