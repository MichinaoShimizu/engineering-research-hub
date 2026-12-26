(function () {
  'use strict';
  // 目次は _layouts/post.html がビルド時に出力する（JS 無効・読み込み失敗時も使える）。
  // 目次は閉じた状態で出力し、広い画面（横の目次欄）でだけ開く。狭い画面で閉じ直すと本文が動くため。
  if (!window.matchMedia('(max-width: 960px)').matches) {
    document.querySelectorAll('[data-research-contents]:not([hidden]) details').forEach(function (toc) { toc.open = true; });
  }
  // 狭い画面では目次がヘッダー直下に固定されるため、項目を選んだら閉じて本文を見せる。
  document.addEventListener('click', function (e) {
    var link = e.target.closest('[data-research-contents] a');
    if (!link || !window.matchMedia('(max-width: 960px)').matches) return;
    var toc = link.closest('details');
    if (toc) toc.open = false;
  });
  // メトリクス台帳の目次（_layouts/topic-metrics.html）は閉じた状態で出力する。「目次へ ↑」で戻ったときは開いて見せる。
  document.addEventListener('click', function (e) {
    if (!e.target.closest('a.metrics-back[href="#metrics-index"]')) return;
    var fold = document.querySelector('#metrics-index details');
    if (fold) fold.open = true;
  });
  // 台帳は詳細を畳んで出力する。ページ内リンクや URL の #id の行き先が畳まれた中にあるときは、開いてから見せる。
  function revealTarget(scroll) {
    var id = decodeURIComponent(location.hash.slice(1));
    var el = id && document.querySelector('.metrics-page') ? document.getElementById(id) : null;
    if (!el) return;
    for (var d = el.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true;
    if (scroll) el.scrollIntoView();
  }
  window.addEventListener('hashchange', function () { revealTarget(true); });
  document.addEventListener('click', function (e) {
    var a = e.target.closest('.metrics-layout a[href^="#"]');
    if (a && a.getAttribute('href') === location.hash) revealTarget(true);
  });
  revealTarget(true);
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
  //  - 段落（本文直下の p）ごとに強調は1つまで（導入句は数えない）。2つ目以降は通常の文字に戻す。
  //  - 前の段落で強調を残したら、続く段落の強調は戻す（強調を連続させない）。見出し・表・リストで区切る。
  //  - 段落先頭の導入句（「。」「：」で閉じる太字）は構造なので常に残し、連続の判定にも数えない。
  //  - リスト・表の中の太字（項目名）は対象外。
  function unwrap(el) {
    var parent = el.parentNode;
    while (el.firstChild) parent.insertBefore(el.firstChild, el);
    parent.removeChild(el);
  }
  // 段落先頭の太字のうち、句点・コロンで閉じる導入句（構造の表示）だけを導入句とみなす（scripts/check_writing.py と同じ定義）。
  function leads(p, el) {
    var range = document.createRange();
    range.setStart(p, 0); range.setEndBefore(el);
    if (range.toString().trim()) return false;
    var text = el.textContent.trim();
    if (/[。：:]$/.test(text)) return true;
    var next = el.nextSibling;
    return !!next && next.nodeType === 3 && /^[：:]/.test(next.textContent);
  }
  document.querySelectorAll('.research-body').forEach(function (body) {
    var prev = false;
    // 「実務への応用」の節は section と details で包まれる（_layouts/post.html）。その中の段落も本文の段落と同じ規則で扱う。
    var items = [];
    Array.prototype.forEach.call(body.children, function (el) {
      if (el.matches('.research-editorial-section')) Array.prototype.push.apply(items, (el.querySelector('.research-fold') || el).children);
      else items.push(el);
    });
    items.forEach(function (el) {
      if (el.tagName !== 'P') { prev = false; return; }
      var bolds = Array.prototype.filter.call(el.querySelectorAll('strong, b'), function (b) { return b.closest('p') === el; });
      if (!bolds.length) { prev = false; return; }
      // 導入句は構造の表示なので1段落1つの枠に数えず、本文の最初の太字と両方を残す。
      var lead = leads(el, bolds[0]) ? bolds[0] : null;
      var inner = bolds.filter(function (b) { return b !== lead; });
      var keep = (!prev && inner.length) ? inner[0] : null;
      inner.forEach(function (b) { if (b !== keep) unwrap(b); });
      prev = !!keep;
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
  //     出典の節の査読状況・研究設計・版（.source-facts）は、値に「?」が付いているため付けない。
  //  3. 密度：1段落（項目）に1つまで（2026-12-20、2つから変更。文の流れを途切れさせない）。
  //     見送った語は次の出現で付ける。後ろに付けられる出現がない語だけ、最初の段落で2つ目として付ける（前の印から24字以上離す）。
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
  // 付け直しで、段落にすでにある印から24字以上離れているか（印の語と「?」は数えない）。
  function apartFromMarks(block, node, start, end) {
    if (block.nodeType !== 1) return true;
    return Array.prototype.every.call(block.querySelectorAll('.term-inline'), function (mark) {
      var range = document.createRange();
      if (mark.compareDocumentPosition(node) & Node.DOCUMENT_POSITION_FOLLOWING) { range.setStartAfter(mark); range.setEnd(node, start); }
      else { range.setStart(node, end); range.setEndBefore(mark); }
      return range.toString().length >= 24;
    });
  }
  // deferred：上限・間隔で見送った語を記録する。only：指定した語だけを付ける（見送った語の付け直し用）。
  function annotate(root, seen, limit, deferred, only) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: function (node) {
        for (var el = node.parentElement; el && el !== root; el = el.parentElement) {
          if (skip.has(el.tagName.toUpperCase()) || el.classList.contains('term-help') || el.classList.contains('term-inline') || el.classList.contains('estimate-flag') || el.classList.contains('source-facts')) return NodeFilter.FILTER_REJECT;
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
      if (!state) {
        // 付け直しでは、段落にすでにある印も上限に数える
        state = { count: only && block !== root ? block.querySelectorAll('.term-inline').length : 0, lastEnd: -Infinity, offset: 0 };
        blocks.set(block, state);
      }
      var text = node.nodeValue, last = 0, frag = null, m;
      pattern.lastIndex = 0;
      while ((m = pattern.exec(text))) {
        var term = m[0], start = m.index, end = start + term.length;
        if ((only && !only[term]) || seen[term] || inCompound(term, text, start, end)) continue;
        if (explainedInline(text, end)) { seen[term] = true; continue; }
        if (state.count >= limit || state.offset + start - state.lastEnd < 24) { if (deferred) deferred[term] = true; continue; }
        if (only && !apartFromMarks(block, node, start, end)) continue;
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
  // 記事ページ：要約・「この結果をどう読むか」・本文で「最初の出現」を共有する。
  document.querySelectorAll('[data-research-article]').forEach(function (article) {
    // 問い・結果と要約は別の .research-summary に分かれる（_layouts/post.html）
    var roots = Array.from(article.querySelectorAll('.research-summary, .research-takeaway, .research-body'));
    annotateAll(roots, Object.create(null));
  });
  function annotateAll(roots, seen) {
    var deferred = Object.create(null);
    roots.forEach(function (root) { annotate(root, seen, 1, deferred); });
    // 見送ったまま後ろに付けられる出現がなかった語は、最初の出現の段落で2つ目として付ける（説明のない語を残さない）。
    var missing = Object.create(null), any = false;
    Object.keys(deferred).forEach(function (term) { if (!seen[term]) { missing[term] = true; any = true; } });
    if (any) roots.forEach(function (root) { annotate(root, seen, 2, null, missing); });
  }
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
(function () {
  'use strict';
  // 長い記事の現在位置（2026-12-20）：目次で「いま読んでいる節」を示し（aria-current="location"）、
  // 狭い画面では閉じた目次バーに節の名前を出す。読み進んだ量は固定ヘッダーの下端の細い帯で示す。
  var article = document.querySelector('[data-research-article]');
  var body = article && article.querySelector('.research-body');
  if (!body) return;
  var narrowQuery = window.matchMedia('(max-width: 960px)');
  var current = article.querySelector('[data-toc-current]');
  var bar = article.querySelector('[data-reading-progress]');
  var fill = bar && bar.querySelector('.reading-progress-bar');
  var items = [];
  article.querySelectorAll('[data-research-contents]:not([hidden]) [data-toc-list] a[href^="#"]').forEach(function (link) {
    var heading = document.getElementById(decodeURIComponent(link.getAttribute('href').slice(1)));
    if (heading) items.push({ link: link, heading: heading, label: link.textContent.trim() });
  });
  // 狭い画面の閉じた目次バーに、いま読んでいる節の名前を出す。
  function showCurrent(item) {
    if (!current) return;
    current.hidden = !item;
    current.textContent = item ? item.label : '';
  }
  function headerHeight() {
    return parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--header-h')) || 0;
  }
  // 目次の欄（広い画面）または開いた目次（狭い画面）の中だけをスクロールし、ページ自体は動かさない。
  function keepVisible(link) {
    var box = narrowQuery.matches ? link.closest('.research-toc[open]') : link.closest('[data-research-contents]');
    if (!box || box.scrollHeight <= box.clientHeight) return;
    var l = link.getBoundingClientRect(), b = box.getBoundingClientRect();
    if (l.top < b.top || l.bottom > b.bottom) box.scrollTop += l.top - b.top - box.clientHeight / 3;
  }
  var active = null, pending = false, target = null;
  function targetFromHash() {
    var id = decodeURIComponent(location.hash.slice(1));
    target = null;
    items.forEach(function (item) { if (item.heading.id === id) target = item; });
    schedule();
  }
  function update() {
    pending = false;
    var top = headerHeight();
    // 画面の上から4分の1までに入った見出しの節を「いま読んでいる節」とする（目次から移動した直後の位置も含む）。
    var landing = top + (narrowQuery.matches ? 72 : 24);
    var line = Math.max(landing + 16, top + (window.innerHeight - top) / 4);
    var next = null;
    for (var i = 0; i < items.length; i++) {
      // 閉じた折りたたみの中の見出しは画面に無いので数えない（折りたたみの見出し自体は summary にあり、数える）。
      var fold = items[i].heading.closest('details:not([open])');
      if (fold && !items[i].heading.closest('summary')) continue;
      if (items[i].heading.getBoundingClientRect().top <= line) next = items[i]; else break;
    }
    // 目次やリンクで移動した見出しは、その位置にある間は「いま読んでいる節」とする（直後の小見出しが同じ範囲に入っても選んだ節を示す）。
    if (target) {
      if (Math.abs(target.heading.getBoundingClientRect().top - landing) <= 8) next = target; else target = null;
    }
    if (next !== active) {
      if (active) active.link.removeAttribute('aria-current');
      active = next;
      if (active) { active.link.setAttribute('aria-current', 'location'); keepVisible(active.link); }
      showCurrent(active);
    }
    if (fill) {
      var r = body.getBoundingClientRect();
      var span = r.height - (window.innerHeight - top);
      var ratio = span > 0 ? (top - r.top) / span : (r.bottom <= window.innerHeight ? 1 : 0);
      ratio = Math.min(1, Math.max(0, ratio));
      fill.style.transform = 'scaleX(' + ratio.toFixed(4) + ')';
    }
  }
  function schedule() {
    if (pending) return;
    pending = true;
    window.requestAnimationFrame(update);
  }
  if (bar) bar.hidden = false;
  window.addEventListener('hashchange', targetFromHash);
  // 同じ項目をもう一度選んだとき（hashchange が起きない）も、選んだ節を示す。
  article.addEventListener('click', function (e) {
    if (e.target.closest('[data-toc-list] a')) window.setTimeout(targetFromHash, 0);
  });
  if (location.hash) targetFromHash();
  window.addEventListener('scroll', schedule, { passive: true });
  window.addEventListener('resize', schedule);
  body.addEventListener('toggle', schedule, true);
  article.querySelectorAll('.research-toc').forEach(function (toc) {
    toc.addEventListener('toggle', function () { if (toc.open && active) keepVisible(active.link); });
  });
  update();
})();
(function () {
  'use strict';
  // 合致度カード：開いた内訳の末尾に「閉じる」を出し、閉じたら見出し（summary）へフォーカスを戻す。JS が無いときはボタン自体を出さない。
  document.querySelectorAll('[data-rating-close]').forEach(function (button) {
    var details = button.closest('details');
    if (!details) return;
    button.hidden = false;
    button.addEventListener('click', function () {
      details.open = false;
      var summary = details.querySelector('summary');
      if (summary) {
        summary.focus();
        if (summary.getBoundingClientRect().top < 0) summary.scrollIntoView({ block: 'start' });
      }
    });
  });

  // 記事の3列の表（指標・計算式・注意点など、文を並べた表）は、狭い画面では1行ずつ縦に積む（見た目は editorial.css の .is-stacked）。
  // 各セルに列名を付け、表示の変更で表の意味が失われないよう role を明示する。4列以上の数値の表は列を見比べるため、横スクロールのままにする。
  function labelStackedTables() {
    document.querySelectorAll('.research-body table').forEach(function (table) {
      var heads = table.tHead && table.tHead.rows.length === 1 ? Array.from(table.tHead.rows[0].cells) : [];
      var rows = Array.from(table.tBodies).reduce(function (all, body) { return all.concat(Array.from(body.rows)); }, []);
      if (heads.length !== 3 || !rows.length || table.querySelector('[colspan],[rowspan]') || rows.some(function (row) { return row.cells.length !== 3; })) return;
      table.setAttribute('role', 'table');
      table.querySelectorAll('thead,tbody').forEach(function (group) { group.setAttribute('role', 'rowgroup'); });
      table.querySelectorAll('tr').forEach(function (row) { row.setAttribute('role', 'row'); });
      heads.forEach(function (head) { head.setAttribute('role', 'columnheader'); });
      rows.forEach(function (row) {
        Array.from(row.cells).forEach(function (cell, i) {
          cell.setAttribute('role', 'cell');
          if (i) cell.setAttribute('data-label', heads[i].textContent.replace(/[?？]/g, '').trim());
        });
      });
      table.classList.add('is-stacked');
    });
  }
  // 記事の表が横にはみ出すとき（狭い画面）、表の直前に横スクロールの案内を出す（試読：右の列の注意書きを見落とさないように）。
  function markScrollableTables() {
    document.querySelectorAll('.research-body table').forEach(function (table) {
      var hint = table.previousElementSibling;
      var has = hint && hint.classList.contains('table-scroll-hint');
      var overflow = table.scrollWidth > table.clientWidth + 1;
      if (overflow && !has) {
        hint = document.createElement('p');
        hint.className = 'table-scroll-hint';
        hint.textContent = '表は横にスクロールできます →';
        table.parentNode.insertBefore(hint, table);
      } else if (!overflow && has) {
        hint.remove();
      }
    });
  }
  // 折りたたみの中にあるリンク先（例：台帳の廃止した指標）へ移動したときは、折りたたみを開いて表示する。
  function openHashTarget() {
    var id = decodeURIComponent(location.hash.slice(1));
    var target = id && document.getElementById(id);
    if (!target) return;
    var opened = false;
    for (var d = target.closest('details:not([open])'); d; d = d.parentElement && d.parentElement.closest('details:not([open])')) { d.open = true; opened = true; }
    if (opened) target.scrollIntoView();
  }
  window.addEventListener('hashchange', openHashTarget);
  // 閉じ直した節を目次からもう一度選んだとき（URL が同じで hashchange が起きない）も開く。
  document.addEventListener('click', function (e) {
    var link = e.target.closest && e.target.closest('[data-toc-list] a');
    if (link && link.hash === location.hash) window.setTimeout(openHashTarget, 0);
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', openHashTarget); else openHashTarget();
  function prepareTables() { labelStackedTables(); markScrollableTables(); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', prepareTables); else prepareTables();
  window.addEventListener('resize', markScrollableTables);
  // 「実務への応用」と、出典の「確認した範囲と注記」の折りたたみ：開いたときに表の案内を付け直す。印刷では開いて出し、終わったら元に戻す。
  document.querySelectorAll('.research-fold').forEach(function (fold) {
    var wasClosed = false;
    fold.addEventListener('toggle', function () { if (fold.open) markScrollableTables(); });
    window.addEventListener('beforeprint', function () { if (!fold.open) { wasClosed = true; fold.open = true; } });
    window.addEventListener('afterprint', function () { if (wasClosed) { wasClosed = false; fold.open = false; } });
  });
})();
(function () {
  'use strict';
  // 題名と見出しを文節で折る（2026-12-26、サイトオーナーの判断）。word-break:auto-phrase のあるブラウザでは CSS に任せる。
  // ないブラウザでは、単語の切れ目のうち「ひらがな・句読点・閉じ括弧の後で、次がひらがなや閉じ括弧でない」所に改行できる印（wbr）を入れる。文字列は変えない。
  // どちらでも「2か月」のような「数字＋か月・か国・か所・か年」は途中で折らない（auto-phrase も「2か」と「月」の間で折る）。
  var headings = document.querySelectorAll('.catalog-card h4 a, .research-related li a, .research-header h1, .research-body h2, .research-body h3, .research-takeaway > h2, .hub-hero h1');
  function textNodes(el) {
    var walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    return nodes;
  }
  if (window.CSS && CSS.supports('word-break', 'auto-phrase')) {
    headings.forEach(function (el) {
      textNodes(el).forEach(function (node) {
        var parts = node.nodeValue.split(/([0-9０-９]+[かヶカ][月国所年])/);
        if (parts.length === 1) return;
        var frag = document.createDocumentFragment();
        parts.forEach(function (part, i) {
          if (i % 2 === 0) { if (part) frag.appendChild(document.createTextNode(part)); return; }
          var unit = document.createElement('span');
          unit.className = 'keep-unit'; unit.textContent = part; frag.appendChild(unit);
        });
        node.parentNode.replaceChild(frag, node);
      });
    });
    return;
  }
  if (!window.Intl || !Intl.Segmenter) return;
  var segmenter = new Intl.Segmenter('ja', { granularity: 'word' });
  headings.forEach(function (el) {
    textNodes(el).forEach(function (node) {
      var frag = document.createDocumentFragment(), run = '';
      Array.from(segmenter.segment(node.nodeValue)).forEach(function (part) {
        if (/[ぁ-ん、。」）]$/.test(run) && !/^[ぁ-んー、。」）？！]/.test(part.segment) && !(/[0-9０-９]か$/.test(run) && /^[月国所年]/.test(part.segment))) {
          frag.appendChild(document.createTextNode(run)); frag.appendChild(document.createElement('wbr')); run = '';
        }
        run += part.segment;
      });
      if (!frag.childNodes.length) return;
      frag.appendChild(document.createTextNode(run));
      node.parentNode.replaceChild(frag, node);
    });
    el.classList.add('phrase-split');
  });
})();
