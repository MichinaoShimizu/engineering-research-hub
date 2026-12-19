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
    // 固定ヘッダーの下端より上には出さない（ヘッダーが固定でない場合は 0 以下になる）
    var head = document.querySelector('.masthead');
    var minTop = Math.max(pad, head ? head.getBoundingClientRect().bottom + gap : pad);
    if (top < minTop) top = b.bottom + gap;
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
  // 本文の強調（太字）の表示規則。記事の原稿は書き換えず、表示時に強調のリズムを整える。
  //  - 段落（本文直下の p）ごとに強調は1つまで。2つ目以降は通常の文字に戻す。
  //  - 前の段落で強調を残したら、続く段落の強調は戻す（強調を連続させない）。見出し・表・リストで区切る。
  //  - 段落先頭の太字（小見出し的な導入句・結論文）は構造なので常に残し、連続の判定にも数えない。
  //  - リスト・表の中の太字（項目名）は対象外。
  function unwrap(el) {
    var parent = el.parentNode;
    while (el.firstChild) parent.insertBefore(el.firstChild, el);
    parent.removeChild(el);
  }
  function leads(p, el) {
    var range = document.createRange();
    range.setStart(p, 0); range.setEndBefore(el);
    return !range.toString().trim();
  }
  document.querySelectorAll('.research-body').forEach(function (body) {
    var prev = false;
    Array.prototype.forEach.call(body.children, function (el) {
      if (el.tagName !== 'P') { prev = false; return; }
      var bolds = Array.prototype.filter.call(el.querySelectorAll('strong, b'), function (b) { return b.closest('p') === el; });
      if (!bolds.length) { prev = false; return; }
      var lead = leads(el, bolds[0]);
      var keep = (lead || !prev) ? bolds[0] : null;
      bolds.forEach(function (b) { if (b !== keep) unwrap(b); });
      prev = !!keep && !lead;
    });
    body.normalize();
  });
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
  // 選定規則（読みの流れを優先する）
  //  1. 語の境界：英字語は英数字に、カタカナ語は英字・カタカナに、2文字以下の漢字語は漢字に接していれば
  //     複合語の一部とみなして付けない（例：GitHubトークン、経済便益、未査読）。次の出現に回す。
  //  2. 付けない場所：見出し・リンク・コード・表・太字/斜体の中。直後の括弧で説明済みの語には付けない。
  //  3. 密度：1段落（項目）に最大2つ、同じ段落の前の印から24字以上離す。カード概要は1つまで。
  //     上限で見送った語は印を消費せず、次の出現で付ける。
  var ascii = /^[A-Za-z0-9-]+$/;
  var kata = /^[ァ-ヴー・]+$/;
  var kanji = /^[一-龯々〆ヶ]+$/;
  var wordChar = /[A-Za-z0-9_]/;
  var kataChar = /[ァ-ヴー]/;
  var kanjiChar = /[一-龯々〆ヶ]/;
  var skip = new Set(['A', 'CODE', 'PRE', 'H1', 'H2', 'H3', 'H4', 'SCRIPT', 'STYLE', 'BUTTON', 'SVG', 'SUMMARY',
    'TABLE', 'STRONG', 'B', 'EM', 'MARK', 'FIGCAPTION']);
  var BLOCK = 'p, li, dd, blockquote';
  var seq = 0;

  function inCompound(term, text, start, end) {
    var before = start > 0 ? text[start - 1] : '', after = end < text.length ? text[end] : '';
    if (ascii.test(term)) return wordChar.test(before) || wordChar.test(after);
    if (kata.test(term)) return kataChar.test(before) || wordChar.test(before) || kataChar.test(after);
    if (kanji.test(term) && term.length <= 2) return kanjiChar.test(before) || kanjiChar.test(after);
    return false;
  }
  // 直後の括弧が略語以外の説明（6字以上）なら、本文で説明済みとみなす。例：「差の差（介入群と対照群の…）」
  function explainedInline(text, end) {
    var m = /^[（(]([^）)]{6,})[）)]/.exec(text.slice(end));
    return !!m && !/^[A-Za-z0-9 .\-]+$/.test(m[1]);
  }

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
  function annotate(root, seen, limit) {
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
    // 段落ごとの印の数・最後の印の位置。位置は段落内のテキスト累積長（太字などで飛ばした部分は数えない近似）
    var blocks = new Map();
    nodes.forEach(function (node) {
      var block = node.parentElement.closest(BLOCK);
      if (!block || !root.contains(block)) block = root;
      var state = blocks.get(block);
      if (!state) { state = { count: 0, lastEnd: -Infinity, offset: 0 }; blocks.set(block, state); }
      var text = node.nodeValue, last = 0, frag = null, m;
      pattern.lastIndex = 0;
      while ((m = pattern.exec(text))) {
        var term = m[0], start = m.index, end = start + term.length;
        if (seen[term] || inCompound(term, text, start, end)) continue;
        if (explainedInline(text, end)) { seen[term] = true; continue; }
        if (state.count >= limit || state.offset + start - state.lastEnd < 24) continue;
        seen[term] = true;
        state.count++; state.lastEnd = state.offset + end;
        frag = frag || document.createDocumentFragment();
        frag.appendChild(document.createTextNode(text.slice(last, start)));
        frag.appendChild(makeHelp(term, term));
        last = end;
      }
      state.offset += text.length;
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
      if (root) annotate(root, seen, 2);
    });
  });
  // 一覧カードの概要・関連記事の概要：要素ごとに最初の出現へ付ける。
  document.querySelectorAll('.catalog-card-summary, .research-related li > p').forEach(function (root) {
    annotate(root, Object.create(null), 1);
  });
})();
(function () {
  'use strict';
  // 固定ヘッダーの実際の高さを --header-h に反映する（折り返しはフォントや文字サイズで変わるため、CSS の固定値は JS なしの既定値として使う）。
  var head = document.querySelector('.masthead');
  if (!head) return;
  var root = document.documentElement;
  function sync() {
    var pinned = getComputedStyle(head).position === 'sticky';
    root.style.setProperty('--header-h', (pinned ? Math.ceil(head.getBoundingClientRect().height) : 0) + 'px');
  }
  if (window.ResizeObserver) new ResizeObserver(sync).observe(head);
  window.addEventListener('resize', sync);
  sync();
})();
