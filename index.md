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
<div class="edition-heading"><h2>Latest research</h2><span>研究記事</span></div>
<div class="news-grid">
{% assign topic_posts = site.posts | sort: 'date' | reverse %}
{% for post in topic_posts limit: 12 %}
<article class="news-story{% if forloop.first %} news-lead{% endif %}">
<div class="story-meta"><span>RESEARCH BRIEF</span><time datetime="{{ post.date | date_to_xmlschema }}">{{ post.date | date: "%Y.%m.%d" }}</time></div>
<h3><a href="{{ post.url | relative_url }}">{{ post.title | escape }}</a></h3>
{% include editorial-rating.html article=post mode="compact" %}
<div class="story-deck">{{ post.excerpt | markdownify }}</div>
<a class="story-read" href="{{ post.url | relative_url }}" aria-label="{{ post.title | escape }}を読む">記事を読む →</a>
</article>
{% endfor %}
</div>
</section>

<section>
<div class="edition-heading"><h2>Explore topics</h2><span>研究テーマ</span></div>
<div class="hub-topics">
{% for topic in site.topics %}{% if topic.enabled %}
<a class="hub-topic" href="{{ topic.url | relative_url }}"><span class="edition-label">RESEARCH TOPIC</span><h3>{{ topic.title | escape }}</h3><p>{{ topic.description | escape }}</p><span class="story-read">テーマを見る →</span></a>
{% endif %}{% endfor %}
</div>
</section>
