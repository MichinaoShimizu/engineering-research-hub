(function () {
  'use strict';
  function tokyoDay(ms) { return new Date(ms + 9 * 3600000).toISOString().slice(0, 10); }
  function setup(root) {
    if (root.dataset.ready) return;
    root.dataset.ready = 'true';
    var toolbar = root.querySelector('[data-catalog-toolbar]');
    var buttons = Array.from(root.querySelectorAll('[data-theme-filter]'));
    var select = root.querySelector('[data-sort-order]');
    var count = root.querySelector('[data-result-count]');
    var dayGroups = root.querySelector('[data-day-groups]');
    var groups = Array.from(root.querySelectorAll('[data-day]'));
    var ranked = root.querySelector('[data-ranked]');
    var rankedGrid = root.querySelector('[data-ranked-grid]');
    var empty = root.querySelector('[data-empty]');
    var items = Array.from(root.querySelectorAll('[data-article-day]')).map(function (el) {
      var score = el.querySelector('[data-rating-value]');
      var val = score ? score.getAttribute('data-rating-value') : '';
      return { el: el, home: el.parentElement, themes: (el.dataset.themes || '').split('|'),
        score: val !== '' && Number.isFinite(Number(val)) ? Number(val) : -1,
        timestamp: Date.parse(el.dataset.articleDate), day: el.dataset.articleDay };
    });
    var theme = '';
    function apply() {
      var byScore = select.value === 'score';
      root.classList.toggle('catalog-by-score', byScore);
      if (byScore) {
        var sorted = items.slice().sort(function (a, b) { return b.score - a.score || b.timestamp - a.timestamp; });
        sorted.forEach(function (item) { rankedGrid.appendChild(item.el); });
      } else {
        items.forEach(function (item) { item.home.appendChild(item.el); });
      }
      var visible = 0;
      items.forEach(function (item) {
        var match = !theme || item.themes.indexOf(theme) !== -1;
        item.el.hidden = !match;
        if (match) visible++;
      });
      groups.forEach(function (group) {
        var members = items.filter(function (item) { return item.day === group.dataset.day; });
        var shown = members.filter(function (item) { return !item.el.hidden; }).length;
        group.hidden = shown === 0;
        group.querySelector('[data-day-count]').textContent = theme ? shown + '/' + members.length + '件' : members.length + '件';
      });
      dayGroups.hidden = byScore || visible === 0;
      ranked.hidden = !byScore || visible === 0;
      empty.hidden = visible !== 0;
      count.textContent = visible + '件表示';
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
    buttons.forEach(function (button) {
      button.addEventListener('click', function () {
        theme = button.dataset.themeFilter;
        buttons.forEach(function (b) { b.setAttribute('aria-pressed', String(b === button)); });
        apply();
      });
    });
    select.addEventListener('change', apply);
    toolbar.hidden = false;
    apply();
    today();
    window.setInterval(today, 60000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) today(); });
  }
  document.querySelectorAll('[data-research-catalog]').forEach(setup);
})();
