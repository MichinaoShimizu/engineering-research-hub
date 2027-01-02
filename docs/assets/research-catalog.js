(function () {
  'use strict';
  function normal(value) { return String(value || '').normalize('NFKC').toLowerCase(); }
  // 英字で始まる検索語は、英単語の途中に当てない（「ROI」で「Android」を出さない）。語の後ろは続いてよい（「PR」で「PRs」も出す）
  function findToken(text, token) {
    var at = text.indexOf(token);
    if (!/^[a-z]/.test(token)) return at;
    while (at > 0 && /[a-z]/.test(text[at - 1])) at = text.indexOf(token, at + 1);
    return at;
  }
  function hasToken(text, token) { return findToken(text, token) !== -1; }
  // 横に送った枠のページは履歴に覚え、記事から戻ったときに同じページを開く
  function savedPages() { return (window.history && window.history.state && window.history.state.listPages) || {}; }
  function savePage(id, page) {
    var pages = savedPages();
    if (!id || (pages[id] || 0) === page) return;
    try { window.history.replaceState(Object.assign({}, window.history.state, { listPages: Object.assign({}, pages, { [id]: page }) }), ''); } catch (_) { /* 履歴を書き換えられない環境では覚えない */ }
  }
  function setup(root) {
    if (root.dataset.ready) return;
    root.dataset.ready = 'true';
    var toolbar = root.querySelector('[data-catalog-toolbar]');
    var buttons = Array.from(root.querySelectorAll('[data-theme-filter]'));
    var themeFilters = root.querySelector('[data-theme-filters]');
    var optionsActive = root.querySelector('[data-options-active]');
    var select = root.querySelector('[data-sort-order]');
    var query = root.querySelector('[data-catalog-search]');
    var kind = root.querySelector('[data-kind-filter]');
    var design = root.querySelector('[data-design-filter]');
    var count = root.querySelector('[data-result-count]');
    var grid = root.querySelector('[data-catalog-grid]');
    // 横に送る枠。ふだんは枠だけを見せ、検索・絞り込み・並び替えのときは枠を隠して、縦の一覧（grid）に結果を出す
    var sections = Array.from(root.querySelectorAll('[data-list-section]'));
    // 10本ずつ横に送る。指・トラックパッド・フォーカスの移動はブラウザのスクロールに任せ、ボタンと現在のページ番号だけを足す
    var pageUpdates = [];
    // 送った先のページの行数に、欄の高さを合わせる（いちばん長いページの高さのまま空きを残さない）
    function fitPages(pages, index) {
      var page = pages.children[index];
      if (page && page.offsetHeight) pages.style.height = page.offsetHeight + 'px';
    }
    root.querySelectorAll('[data-top-rated-pages]').forEach(function (topPages) {
      var section = topPages.closest('section');
      var topNavs = Array.from(section.querySelectorAll('[data-top-rated-nav]'));
      if (!topNavs.length) return;
      var topNows = topNavs.map(function (nav) { return nav.querySelector('[data-top-rated-now]'); });
      var topSteps = Array.from(section.querySelectorAll('[data-top-rated-step]'));
      var topPage = 0;
      var markTopPage = function () {
        if (!topPages.clientWidth) return;
        topPage = Math.min(topPages.children.length - 1, Math.max(0, Math.round(topPages.scrollLeft / topPages.clientWidth)));
        topNows.forEach(function (now) { if (now.textContent !== String(topPage + 1)) now.textContent = String(topPage + 1); });
        topSteps.forEach(function (button) {
          button.setAttribute('aria-disabled', String(!topPages.children[topPage + Number(button.dataset.topRatedStep)]));
        });
        savePage(topPages.id, topPage);
      };
      var showTopPage = function () { markTopPage(); if (topPages.clientWidth) fitPages(topPages, topPage); };
      // 送っている間は、高さもページ番号も変えない。iPhone の Safari は、送りの途中で画面を組み直すと、止まる位置がずれることがある。
      // 止まってからまとめて合わせ、指で送ったあとページの途中で止まっていたら、いちばん近いページの左端にそろえる
      var settle, touching = false, touched = false;
      var settleSoon = function () { clearTimeout(settle); settle = setTimeout(settleTopPage, 120); };
      var settleTopPage = function () {
        if (touching || !topPages.clientWidth) return;
        showTopPage();
        var left = topPages.children[topPage].offsetLeft;
        if (touched && Math.abs(topPages.scrollLeft - left) > 1) topPages.scrollTo({ left: left, behavior: 'instant' });
        touched = false;
      };
      topPages.addEventListener('touchstart', function () { touching = touched = true; }, { passive: true });
      ['touchend', 'touchcancel'].forEach(function (name) {
        topPages.addEventListener(name, function (event) {
          touching = event.touches.length > 0;
          if (name === 'touchcancel') touched = false; // 指が離れたとは限らないので、位置は動かさない
          settleSoon();
        }, { passive: true });
      });
      topSteps.forEach(function (button) {
        button.addEventListener('click', function () {
          markTopPage();
          var target = topPages.children[topPage + Number(button.dataset.topRatedStep)];
          if (!target) return;
          var still = window.matchMedia('(prefers-reduced-motion:reduce)').matches;
          // 一覧の下のボタンで送ったときは、次のページの1本目から読めるよう、一覧の先頭へ戻す
          if (button.closest('.top-rated-nav-end')) {
            topPages.scrollTo({ left: target.offsetLeft, behavior: 'instant' });
            showTopPage();
            topPages.scrollIntoView({ block: 'start', behavior: 'instant' });
            return;
          }
          topPages.scrollTo({ left: target.offsetLeft, behavior: still ? 'instant' : 'smooth' });
        });
      });
      topPages.addEventListener('scroll', settleSoon, { passive: true });
      window.addEventListener('resize', showTopPage);
      topNavs.forEach(function (nav) { nav.hidden = false; });
      var lastPage = topPages.children[savedPages()[topPages.id]];
      if (lastPage) topPages.scrollTo({ left: lastPage.offsetLeft, behavior: 'instant' });
      showTopPage();
      pageUpdates.push(showTopPage);
    });
    var rankedNote = root.querySelector('[data-ranked-note]');
    var empty = root.querySelector('[data-empty]');
    var reset = root.querySelector('[data-reset-filters]');
    var clear = root.querySelector('[data-clear-filters]');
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
      if (!tokens.every(function (t) { return hasToken(item.searchable, t) || hasToken(doc.norm, t); })) return null;
      var token = tokens.find(function (t) { return hasToken(doc.norm, t); });
      if (!token) return { snippet: null };
      var text = doc.raw.length === doc.norm.length ? doc.raw : doc.norm;
      var at = findToken(doc.norm, token), start = Math.max(0, at - 40), end = Math.min(text.length, at + token.length + 60);
      return { snippet: { before: (start > 0 ? '…' : '') + text.slice(start, at), hit: text.slice(at, at + token.length), after: text.slice(at + token.length, end) + (end < text.length ? '…' : '') } };
    }
    function setSnippet(item, snippet) {
      var el = item.el.querySelector('[data-card-snippet]');
      if (!snippet) { if (el) el.remove(); return; }
      if (!el) {
        el = document.createElement('p'); el.className = 'catalog-card-snippet'; el.setAttribute('data-card-snippet', '');
        (item.el.querySelector('.top-rated-dates') || item.el.querySelector('h3')).insertAdjacentElement('afterend', el);
      }
      el.textContent = '';
      var label = document.createElement('span'); label.className = 'catalog-card-snippet-label'; label.textContent = '本文';
      var mark = document.createElement('mark'); mark.textContent = snippet.hit;
      el.append(label, document.createTextNode(snippet.before), mark, document.createTextNode(snippet.after));
    }
    function cardText(el) {
      var copy = el.cloneNode(true);
      copy.querySelectorAll('.term-help-tip, .top-rated-score, .row-author, .top-rated-dates').forEach(function (h) { h.remove(); });
      return copy.textContent + ' ' + (el.dataset.search || '');
    }
    // トピックとテーマの表示名。URL の値の確認と、絞り込み中の表示に使う。テーマはカードに出さないが、短い呼び名でも検索できるようにする
    var labelData = root.querySelector('[data-catalog-labels]');
    var labels = labelData ? JSON.parse(labelData.textContent) : { topics: {}, themes: {} };
    function known(names, value) { return value && Object.prototype.hasOwnProperty.call(names, value) ? value : ''; }
    var items = Array.from(root.querySelectorAll('[data-article-date]')).map(function (el) {
      // data-scores：「トピックslug:点数」を | 区切り。スコア順の並び替えに使う。
      var scores = (el.dataset.scores || '').split('|').map(function (token) {
        var at = token.lastIndexOf(':'), value = Number(token.slice(at + 1));
        return at > 0 && token.slice(at + 1) !== '' && Number.isFinite(value) ? { topic: token.slice(0, at), value: value } : null;
      }).filter(Boolean);
      var themes = (el.dataset.themes || '').split('|');
      return { el: el, scores: scores, themes: themes, topics: (el.dataset.topics || '').split('|').filter(Boolean),
        kind: el.dataset.kind || '', design: el.dataset.design || '', url: el.dataset.articleUrl, searchable: normal(cardText(el) + ' ' + themes.filter(Boolean).map(function (t) { return t + ' ' + (labels.themes[t] || ''); }).join(' ') + ' ' + el.dataset.topics + ' ' + (el.dataset.design || '')),
        paperDate: el.dataset.paperDate || '', band: el.querySelector('.score-band'), bandLabel: el.querySelector('[data-score-label]'), trust: Number(el.dataset.trust || -1), fit: Number(el.dataset.fit || -1), timestamp: Date.parse(el.dataset.articleDate) };
    });
    function addOption(select, value, label) {
      if (!select || !value || Array.from(select.options).some(function (o) { return o.value === value; })) return;
      var option = document.createElement('option');
      option.value = value; option.textContent = label; select.add(option);
    }
    items.forEach(function (item) { addOption(kind, item.kind, item.kind); });
    // この一覧に1本もない研究の種類と査読状況は外す
    [[design, 'design'], [kind, 'kind']].forEach(function (pair) {
      if (pair[0]) Array.from(pair[0].options).forEach(function (option) {
        if (option.value && !items.some(function (item) { return item[pair[1]] === option.value; })) option.remove();
      });
    });
    // 選択肢の説明は、プルダウンを開いたときだけ見せる。閉じた欄は狭いので、選んだものの名前だけにし、開く直前に説明を戻す
    var controls = [select, design, kind].filter(Boolean);
    function optionText(option) { return option.dataset.full || option.textContent; }
    function showNotes(control, open) {
      Array.from(control.options).forEach(function (option) {
        var full = optionText(option), text = !open && option.selected ? full.split('：')[0] : full;
        option.dataset.full = full;
        if (option.textContent !== text) option.textContent = text;
      });
    }
    controls.forEach(function (control) {
      ['pointerdown', 'keydown'].forEach(function (type) { control.addEventListener(type, function () { showNotes(control, true); }); });
      control.addEventListener('blur', function () { showNotes(control, false); });
    });
    // 記事のないテーマは押せないようにする
    buttons.forEach(function (button) {
      var value = button.dataset.themeFilter;
      if (value && !items.some(function (item) { return item.themes.includes(value); })) button.disabled = true;
    });
    // 絞り込み・並び替えの状態は URL（?q=&theme=&topic=&design=&kind=&sort=）と同期し、共有・再訪できるようにする。未知の値は無視する。
    var params = new URLSearchParams(window.location.search);
    function pick(control, value) {
      if (control && value && Array.from(control.options).some(function (o) { return o.value === value; })) { control.value = value; return true; }
      return false;
    }
    // トピックの絞り込みは URL（トップの ?topic=）だけで付く。欄に選ぶ場所がないので、件数の横に名前を出し、「条件を解除」で外す
    var topic = known(labels.topics, params.get('topic'));
    var theme = known(labels.themes, params.get('theme'));
    if (topic && theme && !items.some(function (item) { return item.topics.includes(topic) && item.themes.includes(theme); })) theme = '';
    if (params.get('q')) { query.value = params.get('q'); }
    pick(design, params.get('design'));
    pick(kind, params.get('kind'));
    if (['date', 'score', 'trust', 'fit', 'paper'].includes(params.get('sort'))) pick(select, params.get('sort'));
    function syncUrl() {
      if (!window.history || !window.history.replaceState) return;
      var next = new URLSearchParams(window.location.search);
      [['q', query.value.trim()], ['theme', theme], ['topic', topic], ['design', designValue()], ['kind', kind.value], ['sort', select ? select.value : '']].forEach(function (pair) {
        if (pair[1]) next.set(pair[0], pair[1]); else next.delete(pair[0]);
      });
      var search = next.toString();
      var url = window.location.pathname + (search ? '?' + search : '') + window.location.hash;
      if (url === window.location.pathname + window.location.search + window.location.hash) return;
      try { window.history.replaceState(window.history.state, '', url); } catch (_) { /* URL を書き換えられない環境（about:blank 等）では一覧の絞り込みだけを行う */ }
    }
    function designValue() { return design ? design.value : ''; }
    function scoreFor(item, slug) {
      return item.scores.reduce(function (max, score) { return !slug || score.topic === slug ? Math.max(max, score.value) : max; }, -1);
    }
    // 新しい順は出力時の並び。並びが変わるときだけ動かす（カード内のフォーカスを失わないため）。
    var placed = 'date';
    var compare = {
      score: function (a, b) { return scoreFor(b, topic) - scoreFor(a, topic) || b.timestamp - a.timestamp; },
      // 点のない記事は末尾
      trust: function (a, b) { return b.trust - a.trust || b.timestamp - a.timestamp; },
      fit: function (a, b) { return b.fit - a.fit || b.timestamp - a.timestamp; },
      // 年や月までしか分からない論文は、その年・その月の最後に置く（'2026' < '2026-01'）。日付のないものは末尾
      paper: function (a, b) { return a.paperDate === b.paperDate ? b.timestamp - a.timestamp : a.paperDate < b.paperDate ? 1 : -1; }
    };
    function apply() {
      controls.forEach(function (control) { showNotes(control, false); });
      var order = select ? select.value : ''; // 空は「指定なし」。検索・絞り込みの結果は新しい順に並べる
      var listed = order || 'date';
      items.forEach(function (item) {
        // 信頼度順・適合度順では、左の数字をその点に替え、色も変える
        if (!item.band || !item.bandLabel) return;
        var part = order === 'trust' || order === 'fit' ? order : '';
        item.band.dataset.part = part;
        item.band.textContent = part ? item[part] : scoreFor(item, topic);
        item.bandLabel.textContent = part === 'trust' ? '信頼度' : part ? '適合度' : 'スコア';
      });
      if (themeFilters) themeFilters.hidden = !items.some(function (item) { return item.themes.some(Boolean); });
      buttons.forEach(function (button) { button.setAttribute('aria-pressed', String(button.dataset.themeFilter === theme)); });
      var tokens = normal(query.value).trim().split(/\s+/).filter(Boolean);
      if (tokens.length) loadIndex();
      var sorted = !!order;
      var activeFilter = !!(topic || designValue() || kind.value || theme || tokens.length || sorted);
      if (optionsActive) optionsActive.hidden = !(designValue() || kind.value || sorted);
      root.classList.toggle('catalog-flat', activeFilter);
      // スコア順は絞り込み中のトピックの点数で変わるので毎回並べ直す。ほかは並び順が変わったときだけ動かす
      if (listed === 'score' || placed !== listed) {
        placed = listed;
        items.slice().sort(compare[listed] || function () { return 0; }).forEach(function (item) { grid.appendChild(item.el); });
      }
      var visible = 0;
      items.forEach(function (item) {
        var hit = tokens.length ? bodyHit(item, tokens) : null;
        var textMatch = !tokens.length || !!hit || tokens.every(function (token) { return hasToken(item.searchable, token); });
        var matches = (!theme || item.themes.includes(theme)) &&
          (!topic || item.topics.includes(topic)) &&
          (!designValue() || item.design === designValue()) &&
          (!kind.value || item.kind === kind.value) &&
          textMatch;
        setSnippet(item, matches && hit ? hit.snippet : null);
        item.el.hidden = !matches;
        if (matches) visible++;
      });
      sections.forEach(function (section) { section.hidden = activeFilter; });
      grid.hidden = sections.length > 0 && !activeFilter;
      // 隠した枠は、また出したときに1ページ目へ戻るブラウザがあるので、番号を合わせ直す
      pageUpdates.forEach(function (update) { update(); });
      if (rankedNote) {
        rankedNote.hidden = !sorted || visible === 0;
        var chosen = select && select.options[select.selectedIndex];
        // 一覧の上には、選択肢の短い説明ではなく、詳しい説明（data-note）を出す
        rankedNote.textContent = sorted ? optionText(chosen).split('：')[0] + (chosen.dataset.note ? '：' + chosen.dataset.note : '') : '';
      }
      empty.hidden = visible !== 0;
      if (reset) reset.hidden = !(topic || designValue() || kind.value || theme || tokens.length);
      // 0件のときは、一覧の位置に出る解除ボタンだけにする
      if (clear) clear.hidden = !activeFilter || (visible === 0 && !!reset && !reset.hidden);
      var note = tokens.length ? (indexState === 'ready' ? '' : indexState === 'failed' ? '・本文は未検索' : '・本文を読み込み中') : '';
      // 選ぶ場所が画面にない条件（トップの URL のトピック・テーマ、記事がなくボタンを出していないテーマ）は、名前を件数の前に出す（折り返しは名前と件数の間）
      var scope = (topic ? 'トピック「' + labels.topics[topic] + '」・' : '') + (theme && !buttons.some(function (button) { return button.dataset.themeFilter === theme; }) ? 'テーマ「' + labels.themes[theme] + '」・' : '');
      count.textContent = activeFilter ? scope + (scope ? '該当\u00a0' : '該当 ') + visible + '件（全' + items.length + '件' + note + '）' : '全' + items.length + '件' + (note ? '（' + note.slice(1) + '）' : '');
      // data-quiet-count のある一覧（トップ）では、検索・絞り込み中だけ件数を見せる。それ以外は読み上げにだけ残す
      count.classList.toggle('visually-hidden', root.hasAttribute('data-quiet-count') && !activeFilter);
      showIndexError(tokens.length > 0);
      syncUrl();
    }
    buttons.forEach(function (button) { button.addEventListener('click', function () { theme = button.dataset.themeFilter; apply(); }); });
    // 1行に並べたテーマのうち、選ばれているものが右に隠れていたら見える所まで送る
    var chosen = buttons.filter(function (button) { return theme && button.dataset.themeFilter === theme; })[0];
    if (chosen && themeFilters) themeFilters.scrollLeft = chosen.offsetLeft - 16;
    controls.forEach(function (control) { control.addEventListener('change', apply); });
    query.addEventListener('input', apply);
    if (indexRetry) indexRetry.addEventListener('click', function () {
      if (indexState !== 'failed') return;
      loadIndex(true);
      apply();
    });
    // 押したボタンは消えるので、件数の表示へフォーカスを移す
    function release() {
      query.value = ''; if (design) design.value = ''; kind.value = ''; theme = ''; topic = '';
      apply();
      count.tabIndex = -1;
      count.focus({ preventScroll: true });
    }
    // 0件のときの解除：記事を隠す条件だけを外し、並び順は残す
    if (reset) reset.addEventListener('click', function () { release(); toolbar.scrollIntoView({ block: 'start' }); });
    // 条件を解除：並び順も含めて、すべて初めの状態に戻す
    if (clear) clear.addEventListener('click', function () { if (select) select.value = ''; release(); });
    toolbar.hidden = false;
    apply();
  }
  document.querySelectorAll('[data-research-catalog]').forEach(setup);
})();
