---
layout: default
title: Engineering Research Hub
---
<section class="hub-hero">
<div class="edition-label">RESEARCH INTO PRACTICE</div>
<h1>研究知見を、<br>開発組織の意思決定へ。</h1>
<p>ソフトウェア開発、技術、組織、経営に関する国内外の研究知見や実践事例、開発組織のセキュリティ上の重要変化を収集・分析するメディアです。科学的根拠に基づく意思決定と実務への応用を支援します。</p>
<a class="subscribe-link feed-link" href="{{ '/feed.xml' | relative_url }}">すべての記事をRSSで購読する</a>
</section>
<section class="hub-topic-section" aria-labelledby="hub-topics-heading">
<div class="edition-heading"><h2 id="hub-topics-heading">トピック</h2><span>配信の単位。各トピックの中をテーマで分類しています</span></div>
<div class="hub-topics">
{% for topic in site.topics %}{% if topic.enabled %}{% assign t_posts = site.categories[topic.slug] %}{% assign t_latest = t_posts | first %}
<article class="hub-topic">
  <h3><a href="{{ topic.url | relative_url }}">{{ topic.title | escape }}</a></h3>
  <p class="hub-topic-desc">{{ topic.description | escape }}</p>
  <p class="hub-topic-meta"><span>{% if topic.publish_policy == 'important_changes_only' %}毎日監視・重要変化時のみ更新{% else %}{% case topic.frequency %}{% when 'daily' %}毎日更新{% when 'weekly' %}毎週更新{% when 'condition_watch' %}毎日監視・重要変化時のみ更新{% else %}随時更新{% endcase %}{% endif %}</span><span>{{ t_posts.size | default: 0 }}本</span></p>
  {% if topic.themes %}<ul class="hub-topic-themes" aria-label="{{ topic.title | escape }}のテーマ">{% for th in topic.themes %}<li title="{{ th.name | escape }}">{{ th.label | escape }}</li>{% endfor %}</ul>{% endif %}
  {% if t_latest %}<p class="hub-topic-latest"><span>最新</span><a href="{{ t_latest.url | relative_url }}">{{ t_latest.title | escape }}</a></p>{% endif %}
  <p class="hub-topic-links"><a href="{{ topic.url | relative_url }}">トピックを見る →</a><a class="feed-link" href="{{ '/feed/' | append: topic.slug | append: '.xml' | relative_url }}">RSS</a>{% if site.data.metrics[topic.slug] %}<a href="{{ '/topics/' | append: topic.slug | append: '/metrics/' | relative_url }}">メトリクス台帳</a>{% endif %}</p>
</article>
{% endif %}{% endfor %}
</div>
</section>
<section aria-label="最新の記事">
<div class="edition-heading"><h2>最新の記事</h2></div>
{% include research-catalog.html posts=site.posts day_limit=3 show_topic=true %}

</section>
