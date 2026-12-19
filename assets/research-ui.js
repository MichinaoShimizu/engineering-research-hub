(function () {
  'use strict';
  var key = 'engineering-research-hub:read:v1';
  var state = Object.create(null);
  function restore() {
    try {
      var raw = JSON.parse(localStorage.getItem(key) || '{}');
      state = Object.create(null);
      if (raw && typeof raw === 'object') Object.keys(raw).forEach(function (url) { if (raw[url] === true) state[url] = true; });
    } catch (_) { /* Storage can be unavailable in private contexts. */ }
  }
  function isRead(url) { return state[url] === true; }
  function render() {
    document.querySelectorAll('[data-read-toggle]').forEach(function (button) {
      var read = isRead(button.dataset.readUrl);
      button.hidden = false;
      button.setAttribute('aria-pressed', String(read));
      button.title = read ? '未読に戻す（このブラウザ内で保存）' : '既読にする（このブラウザ内で保存）';
      button.textContent = read ? '✓ 既読' : '未読';
      button.setAttribute('aria-label', read ? '既読：未読に戻す' : '未読：既読にする');
      var card = button.closest('.catalog-card');
      if (card) card.classList.toggle('is-read', read);
    });
  }
  restore();
  window.ResearchRead = { isRead: isRead };
  document.addEventListener('click', function (e) {
    var button = e.target.closest('[data-read-toggle]');
    if (!button) return;
    var url = button.dataset.readUrl;
    if (isRead(url)) delete state[url]; else state[url] = true;
    try { localStorage.setItem(key, JSON.stringify(state)); } catch (_) { /* Keep reading state for this page only. */ }
    render();
    document.dispatchEvent(new Event('research-read-change'));
  });
  window.addEventListener('storage', function (e) { if (e.key === key || e.key === null) { restore(); render(); document.dispatchEvent(new Event('research-read-change')); } });
  render();

  document.querySelectorAll('[data-research-article]').forEach(function (article) {
    var body = article.querySelector('.research-body');
    var wrapper = article.querySelector('[data-research-contents]');
    var list = article.querySelector('[data-toc-list]');
    var quick = article.querySelector('[data-quick-links]');
    if (!body || !list || !wrapper) return;
    var headings = Array.from(body.querySelectorAll('h2, h3'));
    if (!headings.length) return;
    var used = new Set(Array.from(document.querySelectorAll('[id]')).map(function (el) { return el.id; }));
    function anchor(heading, i) {
      if (!heading.id) {
        var id = 'section-' + (i + 1), suffix = 1;
        while (used.has(id)) id = 'section-' + (i + 1) + '-' + suffix++;
        used.add(id); heading.id = id;
      }
      return '#' + encodeURIComponent(heading.id);
    }
    headings.forEach(function (h, i) {
      var li = document.createElement('li'), a = document.createElement('a');
      if (h.tagName === 'H3') li.className = 'toc-subsection';
      a.href = anchor(h, i);
      a.textContent = h.textContent.trim();
      li.appendChild(a); list.appendChild(li);
    });
    var destinations = [
      { label: '研究解説・分析', pattern: /研究解説|研究の詳細解説/ },
      { label: 'セキュリティ解説・分析', pattern: /セキュリティ解説・分析/ },
      { label: '対応チェックリスト', pattern: /対応チェックリスト/ },
      { label: '実務への応用', pattern: /Engineering Economicsへの応用|実務への応用/ },
      { label: '出典・参考文献', pattern: /出典|参考文献/ }
    ];
    destinations.forEach(function (entry) {
      var heading = headings.find(function (h) { return entry.pattern.test(h.textContent); });
      if (!heading) return;
      var a = document.createElement('a');
      a.href = '#' + encodeURIComponent(heading.id);
      a.textContent = entry.label;
      quick.appendChild(a);
    });
    quick.hidden = !quick.children.length;
    wrapper.hidden = false;
    if (window.matchMedia('(max-width: 960px)').matches) wrapper.querySelector('details').open = false;
  });
})();

(function () {
  'use strict';
  // 用語ツールチップ：ビューポート内に収まるよう fixed 配置し、タップ／Esc で開閉する。
  var open = null;
  function place(help) {
    var btn = help.querySelector('.term-help-btn'), tip = help.querySelector('.term-help-tip');
    if (!btn || !tip) return;
    tip.classList.add('is-placed');
    var b = btn.getBoundingClientRect(), t = tip.getBoundingClientRect(), gap = 8, pad = 12;
    var left = Math.min(Math.max(b.left + b.width / 2 - t.width / 2, pad), window.innerWidth - t.width - pad);
    var top = b.top - t.height - gap;
    if (top < pad) top = b.bottom + gap;
    tip.style.left = Math.max(left, pad) + 'px';
    tip.style.top = top + 'px';
  }
  function show(help) { place(help); }
  function setOpen(help) {
    if (open && open !== help) { open.classList.remove('is-open'); open.querySelector('.term-help-btn').setAttribute('aria-expanded', 'false'); }
    open = help;
    if (help) { help.classList.add('is-open'); help.querySelector('.term-help-btn').setAttribute('aria-expanded', 'true'); place(help); }
  }
  document.addEventListener('mouseover', function (e) { var h = e.target.closest && e.target.closest('[data-term-help]'); if (h) show(h); });
  document.addEventListener('focusin', function (e) { var h = e.target.closest && e.target.closest('[data-term-help]'); if (h) show(h); });
  document.addEventListener('click', function (e) {
    var btn = e.target.closest('.term-help-btn');
    if (btn) {
      e.preventDefault(); e.stopPropagation();
      var h = btn.closest('[data-term-help]');
      setOpen(open === h ? null : h);
      if (open === null) { h.classList.remove('is-open'); btn.setAttribute('aria-expanded', 'false'); }
      return;
    }
    if (open && !e.target.closest('[data-term-help]')) setOpen(null);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && open) { var b = open.querySelector('.term-help-btn'); setOpen(null); b.blur(); }
  });
  function reflow() { if (open) place(open); }
  window.addEventListener('scroll', reflow, { passive: true });
  window.addEventListener('resize', reflow);
})();

(function () {
  'use strict';
  // 本文・カード概要の専門用語：_data/glossary.yml の用語の「最初の出現」に下線と ? を付ける。
  var source = document.querySelector('script[data-glossary]');
  if (!source) return;
  var dict = Object.create(null);
  try {
    var groups = JSON.parse(source.textContent);
    ['research_type', 'research_design', 'body'].forEach(function (g) {
      var group = groups[g] || {};
      Object.keys(group).forEach(function (k) { if (k !== 'お知らせ' && !dict[k]) dict[k] = group[k]; });
    });
  } catch (_) { return; }
  var terms = Object.keys(dict).sort(function (a, b) { return b.length - a.length; });
  if (!terms.length) return;
  var escape = function (s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); };
  var pattern = new RegExp(terms.map(escape).join('|'), 'g');
  var ascii = /^[A-Za-z0-9-]+$/;
  var wordChar = /[A-Za-z0-9_]/;
  var skip = new Set(['A', 'CODE', 'PRE', 'H1', 'H2', 'H3', 'H4', 'SCRIPT', 'STYLE', 'BUTTON', 'SVG', 'SUMMARY']);
  var seq = 0;

  function makeHelp(term, text) {
    var wrap = document.createElement('span'); wrap.className = 'term-inline';
    var word = document.createElement('span'); word.className = 'term-inline-word'; word.textContent = text;
    var help = document.createElement('span'); help.className = 'term-help'; help.setAttribute('data-term-help', '');
    var id = 'term-body-' + (++seq);
    var btn = document.createElement('button');
    btn.type = 'button'; btn.className = 'term-help-btn'; btn.textContent = '?';
    btn.setAttribute('aria-label', '「' + term + '」の説明'); btn.setAttribute('aria-describedby', id); btn.setAttribute('aria-expanded', 'false');
    var tip = document.createElement('span'); tip.className = 'term-help-tip'; tip.setAttribute('role', 'tooltip'); tip.id = id;
    var item = document.createElement('span'); item.className = 'term-help-item';
    var strong = document.createElement('strong'); strong.textContent = term;
    item.appendChild(strong); item.appendChild(document.createTextNode(dict[term]));
    tip.appendChild(item); help.appendChild(btn); help.appendChild(tip);
    wrap.appendChild(word); wrap.appendChild(help);
    return wrap;
  }
  function annotate(root, seen) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        for (var el = node.parentElement; el && el !== root; el = el.parentElement) {
          if (skip.has(el.tagName.toUpperCase()) || el.classList.contains('term-help') || el.classList.contains('term-inline')) return NodeFilter.FILTER_REJECT;
        }
        return node.nodeValue.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });
    var nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach(function (node) {
      var text = node.nodeValue, last = 0, frag = null, m;
      pattern.lastIndex = 0;
      while ((m = pattern.exec(text))) {
        var term = m[0], start = m.index, end = start + term.length;
        if (seen[term]) continue;
        if (ascii.test(term) && ((start > 0 && wordChar.test(text[start - 1])) || (end < text.length && wordChar.test(text[end])))) continue;
        seen[term] = true;
        frag = frag || document.createDocumentFragment();
        frag.appendChild(document.createTextNode(text.slice(last, start)));
        frag.appendChild(makeHelp(term, term));
        last = end;
      }
      if (!frag) return;
      frag.appendChild(document.createTextNode(text.slice(last)));
      node.parentNode.replaceChild(frag, node);
    });
  }
  // 記事ページ：Executive Summary と本文で「最初の出現」を共有する。
  document.querySelectorAll('[data-research-article]').forEach(function (article) {
    var seen = Object.create(null);
    ['.research-summary', '.research-body'].forEach(function (sel) {
      var root = article.querySelector(sel);
      if (root) annotate(root, seen);
    });
  });
  // 一覧カードの概要・関連記事の概要：要素ごとに最初の出現へ付ける。
  document.querySelectorAll('.catalog-card-summary, .research-related li > p').forEach(function (root) {
    annotate(root, Object.create(null));
  });
})();
