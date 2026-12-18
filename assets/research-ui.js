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
