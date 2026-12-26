(function () {
  'use strict';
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
    var count = root.querySelector('[data-result-count]');
    var dayGroups = root.querySelector('[data-day-groups]');
    var groups = Array.from(root.querySelectorAll('[data-day]'));
    var topRated = root.querySelector('[data-top-rated]');
    // スマホでは6本目以降を閉じて出す（assets/editorial.css の top-rated-open）
    var topRatedMore = root.querySelector('[data-top-rated-more]');
    if (topRatedMore) {
      var moreLabel = topRatedMore.textContent;
      topRatedMore.addEventListener('click', function () {
        var open = topRated.classList.toggle('top-rated-open');
        topRatedMore.setAttribute('aria-expanded', String(open));
        topRatedMore.textContent = open ? '5本に戻す' : moreLabel;
      });
    }
    var ranked = root.querySelector('[data-ranked]');
    var rankedGrid = root.querySelector('[data-ranked-grid]');
    var empty = root.querySelector('[data-empty]');
    var reset = root.querySelector('[data-reset-filters]');
    var more = root.querySelector('[data-catalog-more]');
    var restCount = root.querySelector('[data-rest-count]');
    var initialDays = Number(root.dataset.initialDays) || 0;
    var showAll = initialDays === 0;
    // 全文検索：索引（/search.json）は最初の入力時だけ読み込む
    var indexUrl = root.dataset.searchIndex;
    var fullText = null, indexState = 'idle', retried = false;
    var indexError = root.querySelector('[data-index-error]');
    var indexErrorText = root.querySelector('[data-index-error-text]');
    var indexRetry = root.querySelector('[data-index-retry]');
    function loadIndex(retry) {
      if (indexState !== (retry ? 'failed' : 'idle') || !indexUrl || !window.fetch) return;
      indexState = 'loading';
      if (retry) retried = true;
      // 再試行では、ブラウザに残った失敗時の応答を使わず取り直す
      fetch(indexUrl, retry ? { cache: 'reload' } : undefined).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (rows) {
        fullText = {};
        rows.forEach(function (row) { fullText[row.u] = { raw: row.b, norm: normal(row.b) }; });
        indexState = 'ready'; apply();
      }).catch(function () { indexState = 'failed'; apply(); });
    }
    // 読み込み失敗の案内と再試行。再試行中もボタンを残し（disabled にしない）、キーボードのフォーカスを失わせない。
    function showIndexError(searching) {
      if (!indexError) return;
      var loading = indexState === 'loading';
      var show = searching && (indexState === 'failed' || (loading && retried));
      // 復旧してボタンが消えるときは、件数の表示へフォーカスを移す
      if (!show && indexError.contains(document.activeElement)) { count.tabIndex = -1; count.focus({ preventScroll: true }); }
      indexError.hidden = !show;
      indexRetry.setAttribute('aria-disabled', String(loading));
      indexErrorText.textContent = loading ? '記事の本文を読み込み直しています。' :
        (retried ? '読み込み直しましたが、記事の本文を取得できませんでした。通信状態を確かめて、もう一度お試しください。' : '記事の本文を読み込めませんでした。') + '今の検索結果は、題名・要約・テーマなどに一致した記事だけです。';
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
    // テーマはカードに出さないが、絞り込みのボタンの名前（短い呼び名）でも検索できるようにする
    var themeLabels = {};
    buttons.forEach(function (button) { themeLabels[button.dataset.themeFilter] = button.textContent; });
    var items = Array.from(root.querySelectorAll('[data-article-day]')).map(function (el) {
      // data-scores：「トピックslug:点数」を | 区切り。合致度順の並び替えに使う。
      var scores = (el.dataset.scores || '').split('|').map(function (token) {
        var at = token.lastIndexOf(':'), value = Number(token.slice(at + 1));
        return at > 0 && token.slice(at + 1) !== '' && Number.isFinite(value) ? { topic: token.slice(0, at), value: value } : null;
      }).filter(Boolean);
      var themes = (el.dataset.themes || '').split('|');
      return { el: el, home: el.parentElement, scores: scores, themes: themes, topics: (el.dataset.topics || '').split('|').filter(Boolean),
        kind: el.dataset.kind || '', url: el.dataset.articleUrl, searchable: normal(cardText(el) + ' ' + themes.filter(Boolean).map(function (t) { return t + ' ' + (themeLabels[t] || ''); }).join(' ') + ' ' + el.dataset.topics),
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
    // テーマごとの記事数。押す前に量が分かるようにする（ほかの絞り込みには連動しない総数）
    buttons.forEach(function (button) {
      var value = button.dataset.themeFilter;
      var total = value ? items.filter(function (item) { return item.themes.includes(value); }).length : items.length;
      var badge = document.createElement('span');
      badge.className = 'theme-count'; badge.textContent = ' ' + total;
      var unit = document.createElement('span');
      unit.className = 'visually-hidden'; unit.textContent = '件';
      badge.appendChild(unit); button.appendChild(badge);
      if (!total) button.disabled = true;
    });
    var theme = '';
    // 絞り込み・並び替えの状態は URL（?q=&theme=&topic=&kind=&sort=）と同期し、共有・再訪できるようにする。未知の値は無視する。
    var options = root.querySelector('[data-catalog-options]');
    var params = new URLSearchParams(window.location.search);
    function pick(control, value) {
      if (control && value && Array.from(control.options).some(function (o) { return o.value === value; })) { control.value = value; return true; }
      return false;
    }
    // テーマの絞り込みが開閉欄の外にあるページ（トピック）では、テーマだけのときに欄を開かず「適用中」も出さない
    var themeInOptions = !options || options.contains(themeFilters);
    var fromUrl = false;
    if (params.get('q')) { query.value = params.get('q'); }
    if (pick(topic, params.get('topic'))) fromUrl = true;
    if (pick(kind, params.get('kind'))) fromUrl = true;
    if (params.get('sort') === 'score' && pick(select, 'score')) fromUrl = true;
    if (params.get('theme') && buttons.some(function (b) { return b.dataset.themeFilter === params.get('theme'); })) { theme = params.get('theme'); if (themeInOptions) fromUrl = true; }
    if (fromUrl && options) options.open = true;
    function syncUrl() {
      if (!window.history || !window.history.replaceState) return;
      var next = new URLSearchParams(window.location.search);
      [['q', query.value.trim()], ['theme', theme], ['topic', topic ? topic.value : ''], ['kind', kind.value], ['sort', select && select.value === 'score' ? 'score' : '']].forEach(function (pair) {
        if (pair[1]) next.set(pair[0], pair[1]); else next.delete(pair[0]);
      });
      var search = next.toString();
      var url = window.location.pathname + (search ? '?' + search : '') + window.location.hash;
      if (url === window.location.pathname + window.location.search + window.location.hash) return;
      try { window.history.replaceState(window.history.state, '', url); } catch (_) { /* URL を書き換えられない環境（about:blank 等）では一覧の絞り込みだけを行う */ }
    }
    function scoreFor(item, slug) {
      return item.scores.reduce(function (max, score) { return !slug || score.topic === slug ? Math.max(max, score.value) : max; }, -1);
    }
    // 通常の表示は出力時の並び、絞り込み中は新しい順。並びが変わるときだけ動かす（カード内のフォーカスを失わないため）。
    var newest = items.slice().sort(function (a, b) { return b.timestamp - a.timestamp; });
    var placed = 'lead';
    function apply() {
      var topicValue = topic ? topic.value : '';
      items.forEach(function (item) {
        item.el.querySelectorAll('[data-rating-topic]').forEach(function (score) { score.hidden = !!topicValue && score.dataset.ratingTopic !== topicValue; });
      });
      var availableThemes = items.some(function (item) { return item.themes.some(Boolean) && (!topicValue || item.topics.includes(topicValue)); });
      themeFilters.hidden = !availableThemes;
      if (!availableThemes) theme = '';
      themeGroups.forEach(function (group) {
        group.hidden = !!topicValue && group.dataset.themeTopic !== topicValue;
        if (group.hidden && Array.from(group.querySelectorAll('[data-theme-filter]')).some(function (b) { return b.dataset.themeFilter === theme; })) theme = '';
      });
      buttons.forEach(function (button) { button.setAttribute('aria-pressed', String(button.dataset.themeFilter === theme)); });
      var tokens = normal(query.value).trim().split(/\s+/).filter(Boolean);
      if (tokens.length) loadIndex();
      var byScore = !!(select && select.value === 'score' && rankedGrid);
      var activeFilter = !!(topicValue || kind.value || theme || tokens.length || byScore);
      if (optionsActive) optionsActive.hidden = !(topicValue || kind.value || (theme && themeInOptions) || byScore);
      var visibleDays = new Set(groups.slice(0, initialDays).map(function (group) { return group.dataset.day; }));
      root.classList.toggle('catalog-by-score', byScore);
      root.classList.toggle('catalog-flat', activeFilter);
      if (byScore) {
        placed = 'score';
        items.slice().sort(function (a, b) { return scoreFor(b, topicValue) - scoreFor(a, topicValue) || b.timestamp - a.timestamp; })
          .forEach(function (item) { rankedGrid.appendChild(item.el); });
      } else {
        var order = activeFilter ? 'newest' : 'lead';
        if (placed !== order) (activeFilter ? newest : items).forEach(function (item) { item.home.appendChild(item.el); });
        placed = order;
      }
      var visible = 0, matched = 0;
      items.forEach(function (item) {
        var hit = tokens.length ? bodyHit(item, tokens) : null;
        var textMatch = !tokens.length || !!hit || tokens.every(function (token) { return item.searchable.includes(token); });
        var matches = (!theme || item.themes.includes(theme)) &&
          (!topicValue || item.topics.includes(topicValue)) &&
          (!kind.value || item.kind === kind.value) &&
          textMatch;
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
      // 「合致度の高い記事」は、ふだんの新しい順の一覧にだけ添える
      if (topRated) topRated.hidden = activeFilter;
      if (ranked) ranked.hidden = !byScore || visible === 0;
      empty.hidden = visible !== 0;
      if (reset) reset.hidden = !(topicValue || kind.value || theme || tokens.length);
      more.hidden = visible >= matched || activeFilter || showAll;
      if (restCount) restCount.textContent = '（残り' + (matched - visible) + '件）';
      var limited = !showAll && !activeFilter && visible < matched;
      var note = tokens.length ? (indexState === 'ready' ? '・本文を含む' : indexState === 'failed' ? '・本文は未検索' : '・本文を読み込み中') : '';
      count.textContent = limited ? '直近' + initialDays + '日の' + visible + '件を表示（全' + items.length + '件）' :
        activeFilter ? '該当 ' + visible + '件（全' + items.length + '件' + note + '）' : '全' + items.length + '件' + (note ? '（' + note.slice(1) + '）' : '');
      // data-quiet-count のある一覧（トップ）では、検索・絞り込み中だけ件数を見せる。それ以外は読み上げにだけ残す
      count.classList.toggle('visually-hidden', root.hasAttribute('data-quiet-count') && !activeFilter);
      showIndexError(tokens.length > 0);
      syncUrl();
    }
    buttons.forEach(function (button) { button.addEventListener('click', function () { theme = button.dataset.themeFilter; apply(); }); });
    [select, topic, kind].filter(Boolean).forEach(function (control) { control.addEventListener('change', apply); });
    query.addEventListener('input', apply);
    if (indexRetry) indexRetry.addEventListener('click', function () {
      if (indexState !== 'failed') return;
      loadIndex(true);
      apply();
    });
    more.querySelector('[data-show-all]').addEventListener('click', function () { showAll = true; apply(); });
    // 0件のときの解除：記事を隠す条件だけを外し、並び順は残す。押したボタンは消えるので、件数の表示へフォーカスを移す。
    if (reset) reset.addEventListener('click', function () {
      query.value = ''; kind.value = ''; theme = '';
      if (topic) topic.value = '';
      apply();
      count.tabIndex = -1;
      count.focus({ preventScroll: true });
      toolbar.scrollIntoView({ block: 'start' });
    });
    toolbar.hidden = false;
    apply();
  }
  document.querySelectorAll('[data-research-catalog]').forEach(setup);
})();
