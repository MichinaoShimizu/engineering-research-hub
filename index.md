---
layout: home
title: Engineering Research Hub
---
**研究知見を、開発組織の意思決定へ。**

AIエージェント時代における開発組織の価値創出、投資効果、資源配分、継続的改善を探求する研究メディアです。

経済学・経営科学・因果推論・ソフトウェア工学を横断し、国内外の研究知見を収集・分析。要約、図解、グラフ、原文へのリンクを通じて、研究成果を経営判断や組織改善に活用できる形で届けます。

研究で明らかになった事実と仮説を区別し、科学的根拠に基づく意思決定を支援します。

[RSSで購読する]({{ '/feed.xml' | relative_url }})


## 研究テーマ

{% for topic in site.topics %}
{% if topic.enabled %}
- [{{ topic.title }}]({{ topic.url | relative_url }}) — {{ topic.description }}
{% endif %}
{% endfor %}
