---
layout: default
title: Engineering Research Hub
---
<section class="hub-hero">
<div class="edition-label">RESEARCH INTO PRACTICE</div>
<h1>研究知見を、<br>開発組織の意思決定へ。</h1>
<p>ソフトウェア開発、技術、組織、経営に関する国内外の研究知見や実践事例を収集・分析する研究メディアです。科学的根拠に基づく意思決定と実務への応用を支援します。</p>
<a class="subscribe-link" href="{{ '/feed.xml' | relative_url }}">RSSで購読する ↗</a>
</section>
<section aria-label="最新の研究記事">
<div class="edition-heading"><h2>最新の研究記事</h2></div>
{% include research-catalog.html posts=site.posts day_limit=3 show_topic=true %}
<p class="catalog-home-more"><a href="{{ '/topics/engineering-economics/' | relative_url }}">Engineering Economics の全記事を見る →</a></p>
</section>

<section>
<div class="edition-heading"><h2>Explore topics</h2><span>研究テーマ</span></div>
<div class="hub-topics">
{% for topic in site.topics %}{% if topic.enabled %}
<a class="hub-topic" href="{{ topic.url | relative_url }}"><span class="edition-label">RESEARCH TOPIC</span><h3>{{ topic.title | escape }}</h3><p>{{ topic.description | escape }}</p><span class="story-read">テーマを見る →</span></a>
{% endif %}{% endfor %}
</div>
</section>
