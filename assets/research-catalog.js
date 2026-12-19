(function () {
  'use strict';
  function tokyoDay(ms) { return new Date(ms + 9 * 3600000).toISOString().slice(0, 10); }
  function normal(value) { return String(value || '').normalize('NFKC').toLowerCase(); }
  function setup(root) {
    if (root.dataset.ready) return;
    root.dataset.ready = 'true';
    var toolbar = root.querySelector('[data-catalog-toolbar]');
    var buttons = Array.from(root.querySelectorAll('[data-theme-filter]'));
    var themeFilters = root.querySelector('[data-theme-filters]');
    var themeGroups = Array.from(root.querySelectorAll('[data-theme-topic]'));
    var optionsActive = root.querySelector('[data-options-active]');
    var select = root.querySelector('[data-sort-order]');
    var query = root.querySelector('[data-catalog-search]');
    var topic = root.querySelector('[data-topic-filter]');
    var kind = root.querySelector('[data-kind-filter]');
    var unread = root.querySelector('[data-unread-only]');
    var count = root.querySelector('[data-result-count]');
    var dayGroups = root.querySelector('[data-day-groups]');
    var groups = Array.from(root.querySelectorAll('[data-day]'));
    var ranked = root.querySelector('[data-ranked]');
    var rankedGrid = root.querySelector('[data-ranked-grid]');
    var empty = root.querySelector('[data-empty]');
    var more = root.querySelector('[data-catalog-more]');
    var initialDays = Number(root.dataset.initialDays) || 0;
    var showAll = initialDays === 0;
    // 全文検索：索引（/search.json）は最初の入力時だけ読み込む
    var indexUrl = root.dataset.searchIndex;
    var fullText = null, indexState = 'idle';
    function loadIndex() {
      if (indexState !== 'idle' || !indexUrl || !window.fetch) return;
      indexState = 'loading';
      fetch(indexUrl).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (rows) {
        fullText = {};
        rows.forEach(function (row) { fullText[row.u] = { raw: row.b, norm: normal(row.b) }; });
        indexState = 'ready'; apply();
      }).catch(function () { indexState = 'failed'; apply(); });
    }
    function bodyHit(item, tokens) {
      var doc = fullText && fullText[item.url];
      if (!doc) return null;
      if (!tokens.every(function (t) { return item.searchable.includes(t) || doc.norm.includes(t); })) return null;
      var token = tokens.find(function (t) { return doc.norm.includes(t); });
      if (!token) return { snippet: null };
      var text = doc.raw.length === doc.norm.length ? doc.raw : doc.norm;
      var at = doc.norm.indexOf(token), start = Math.max(0, at - 40), end = Math.min(text.length, at + token.length + 60);
      return { snippet: { before: (start > 0 ? '…' : '') + text.slice(start, at), hit: text.slice(at, at + token.length), after: text.slice(at + token.length, end) + (end < text.length ? '…' : '') } };
    }
    function setSnippet(item, snippet) {
      var el = item.el.querySelector('[data-card-snippet]');
      if (!snippet) { if (el) el.remove(); return; }
      if (!el) {
        el = document.createElement('p'); el.className = 'catalog-card-snippet'; el.setAttribute('data-card-snippet', '');
        var summary = item.el.querySelector('.catalog-card-summary');
        (summary || item.el.querySelector('h4')).insertAdjacentElement('afterend', el);
      }
      el.textContent = '';
      var label = document.createElement('span'); label.className = 'catalog-card-snippet-label'; label.textContent = '本文';
      var mark = document.createElement('mark'); mark.textContent = snippet.hit;
      el.append(label, document.createTextNode(snippet.before), mark, document.createTextNode(snippet.after));
    }
    function cardText(el) {
      var copy = el.cloneNode(true);
      copy.querySelectorAll('.term-help').forEach(function (h) { h.remove(); });
      return copy.textContent;
    }
    var items = Array.from(root.querySelectorAll('[data-article-day]')).map(function (el) {
      var scores = Array.from(el.querySelectorAll('[data-rating-value]')).map(function (score) {
        var val = score.getAttribute('data-rating-value');
        return { el: score, topic: score.dataset.ratingTopic, value: val !== '' && Number.isFinite(Number(val)) ? Number(val) : -1 };
      });
      return { el: el, home: el.parentElement, themes: (el.dataset.themes || '').split('|'), topics: (el.dataset.topics || '').split('|').filter(Boolean),
        kind: el.dataset.kind || '', url: el.dataset.articleUrl, searchable: normal(cardText(el) + ' ' + el.dataset.themes + ' ' + el.dataset.topics),
        scores: scores,
        timestamp: Date.parse(el.dataset.articleDate), day: el.dataset.articleDay };
    });
    function addOption(select, value, label) {
      if (!select || !value || Array.from(select.options).some(function (o) { return o.value === value; })) return;
      var option = document.createElement('option');
      option.value = value; option.textContent = label; select.add(option);
    }
    items.forEach(function (item) {
      addOption(kind, item.kind, item.kind);
      item.topics.forEach(function (slug) {
        var badge = Array.from(item.el.querySelectorAll('[data-topic]')).find(function (el) { return el.dataset.topic === slug; });
        addOption(topic, slug, badge ? badge.textContent : slug.replace(/-/g, ' '));
      });
    });
    var theme = '';
    function scoreFor(item, slug) {
      return item.scores.reduce(function (max, score) {
        return !slug || score.topic === slug ? Math.max(max, score.value) : max;
      }, -1);
    }
    function apply() {
      var topicValue = topic ? topic.value : '';
      items.forEach(function (item) {
        item.scores.forEach(function (score) { score.el.hidden = !!topicValue && score.topic !== topicValue; });
        item.el.querySelectorAll('[data-card-theme-topic]').forEach(function (tag) {
          tag.hidden = !!topicValue && tag.dataset.cardThemeTopic !== topicValue;
        });
      });
      var availableThemes = items.some(function (item) { return item.themes.some(Boolean) && (!topicValue || item.topics.includes(topicValue)); });
      themeFilters.hidden = !availableThemes;
      if (!availableThemes) theme = '';
      themeGroups.forEach(function (group) {
        group.hidden = !!topicValue && group.dataset.themeTopic !== topicValue;
        if (group.hidden && Array.from(group.querySelectorAll('[data-theme-filter]')).some(function (b) { return b.dataset.themeFilter === theme; })) theme = '';
      });
      buttons.forEach(function (button) { button.setAttribute('aria-pressed', String(button.dataset.themeFilter === theme)); });
      var byScore = select.value === 'score';
      var tokens = normal(query.value).trim().split(/\s+/).filter(Boolean);
      if (tokens.length) loadIndex();
      var activeFilter = !!(topicValue || kind.value || theme || tokens.length || unread.checked || byScore);
      if (optionsActive) optionsActive.hidden = !(topicValue || kind.value || theme || unread.checked || byScore);
      var visibleDays = new Set(groups.slice(0, initialDays).map(function (group) { return group.dataset.day; }));
      root.classList.toggle('catalog-by-score', byScore);
      if (byScore) {
        items.slice().sort(function (a, b) { return scoreFor(b, topicValue) - scoreFor(a, topicValue) || b.timestamp - a.timestamp; }).forEach(function (item) { rankedGrid.appendChild(item.el); });
      } else {
        items.forEach(function (item) { item.home.appendChild(item.el); });
      }
      var visible = 0, matched = 0;
      items.forEach(function (item) {
        var hit = tokens.length ? bodyHit(item, tokens) : null;
        var textMatch = !tokens.length || !!hit || tokens.every(function (token) { return item.searchable.includes(token); });
        var matches = (!theme || item.themes.includes(theme)) &&
          (!topicValue || item.topics.includes(topicValue)) &&
          (!kind.value || item.kind === kind.value) &&
          textMatch &&
          (!unread.checked || !window.ResearchRead || !window.ResearchRead.isRead(item.url));
        setSnippet(item, matches && hit ? hit.snippet : null);
        var show = matches && (showAll || activeFilter || visibleDays.has(item.day));
        item.el.hidden = !show;
        if (matches) matched++;
        if (show) visible++;
      });
      groups.forEach(function (group) {
        var members = items.filter(function (item) { return item.day === group.dataset.day; });
        var shown = members.filter(function (item) { return !item.el.hidden; }).length;
        group.hidden = shown === 0;
        group.querySelector('[data-day-count]').textContent = shown + '件';
      });
      dayGroups.hidden = byScore || visible === 0;
      ranked.hidden = !byScore || visible === 0;
      empty.hidden = visible !== 0;
      more.hidden = visible >= matched || activeFilter || showAll;
      count.textContent = visible + ' / ' + items.length + '件' +
        (tokens.length ? (indexState === 'ready' ? '（本文を含む）' : indexState === 'failed' ? '（本文検索は利用できません）' : '（本文を読み込み中）') : '');
    }
    function today() {
      var now = Date.now(), date = tokyoDay(now);
      groups.forEach(function (group) {
        group.querySelector('[data-day-today]').hidden = group.dataset.day !== date ||
          !items.some(function (item) { return item.day === date && item.timestamp <= now; });
      });
      items.forEach(function (item) {
        item.el.querySelector('[data-card-today]').hidden = item.day !== date || !(item.timestamp <= now);
      });
    }
    buttons.forEach(function (button) { button.addEventListener('click', function () { theme = button.dataset.themeFilter; apply(); }); });
    [select, topic, kind, unread].filter(Boolean).forEach(function (control) { control.addEventListener('change', apply); });
    query.addEventListener('input', apply);
    more.querySelector('[data-show-all]').addEventListener('click', function () { showAll = true; apply(); });
    document.addEventListener('research-read-change', apply);
    if (!window.ResearchRead) unread.closest('label').hidden = true;
    toolbar.hidden = false;
    apply();
    today();
    window.setInterval(today, 60000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) today(); });
  }
  document.querySelectorAll('[data-research-catalog]').forEach(setup);
})();
