---
layout: home
title: Engineering Research Hub
---
開発生産性、DORA、AI開発、DevEx、品質、組織設計に関する研究を紹介します。

[RSSで購読する]({{ '/feed.xml' | relative_url }})

研究記事は原文と根拠を確認してから掲載します。

## 研究テーマ

{% for topic in site.topics %}
{% if topic.enabled %}
- [{{ topic.title }}]({{ topic.url | relative_url }}) — {{ topic.description }}
{% endif %}
{% endfor %}
