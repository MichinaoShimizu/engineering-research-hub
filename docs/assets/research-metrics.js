// 「研究のつながりマップ」（map.md）の「指標から」。行＝研究が測った指標、列＝結果の向き、印＝研究1本の1つの結果。
// 指標ごとの一覧（HTML、_includes/map-metrics.html）から作るため、図だけのデータは持たない。JS が動かないときは一覧だけを読む。
// 表示の切り替えは assets/research-trace.js が受け持つ。
(function () {
  'use strict';
  var root = document.getElementById('research-map'), box = root && root.querySelector('[data-map-metrics]');
  if (!box) return;
  var board = box.querySelector('[data-metric-board]'), panel = box.querySelector('[data-metric-panel]');
  var order = JSON.parse(document.getElementById('map-columns').textContent).map(function (c) { return c.id; });
  var marks = [], picked = null, guide = Array.prototype.slice.call(panel.childNodes);

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }
  function action(className, text, run) {
    var button = make('button', className, text);
    button.type = 'button';
    button.addEventListener('click', run);
    return button;
  }

  document.querySelectorAll('.metric-group').forEach(function (group) {
    board.appendChild(make('h3', 'metric-caption', group.dataset.group));
    group.querySelectorAll('.map-metric').forEach(function (metric) {
      var row = make('div', 'metric-row');
      row.dataset.metric = metric.dataset.metric;
      var name = row.appendChild(make('h4', 'metric-name', metric.dataset.name));
      if (metric.dataset.note) name.appendChild(make('span', 'metric-note', metric.dataset.note));
      metric.querySelectorAll('[data-direction]').forEach(function (side) {
        var cell = make('div', 'metric-cell metric-' + side.dataset.direction), list = make('div', 'metric-marks');
        cell.appendChild(make('p', 'metric-side', side.dataset.label));
        // 原因を説明しやすい種類から並べる
        Array.prototype.slice.call(side.querySelectorAll('[data-study]')).sort(function (a, b) { return order.indexOf(a.dataset.strength) - order.indexOf(b.dataset.strength); }).forEach(function (item) {
          var kind = item.querySelector('.decision-kind'), mark = { item: item, study: item.dataset.study, name: metric.dataset.name, side: side.dataset.label };
          mark.text = item.querySelector('.map-answer').textContent;
          mark.button = action('metric-mark', '', function (event) { if (picked === mark) close(); else pick(mark, event.detail === 0); });
          mark.button.dataset.s = mark.study;
          mark.button.title = mark.text;
          mark.button.setAttribute('aria-pressed', 'false');
          mark.button.append(make('span', 'map-dot' + (/^査読(誌|会議)/.test(kind.dataset.kind) ? ' map-dot-filled' : '')), kind.querySelector('.dq-g').cloneNode(true),
            make('span', 'visually-hidden', mark.text + '（' + kind.textContent.trim().replace(/\s+/g, '、') + '）'));
          marks.push(mark);
          list.appendChild(mark.button);
        });
        if (list.firstChild) cell.appendChild(list);
        row.appendChild(cell);
      });
      board.appendChild(row);
    });
  });

  function paint() {
    marks.forEach(function (m) {
      m.button.setAttribute('aria-pressed', String(m === picked));
      m.button.classList.toggle('is-same', !!picked && m !== picked && m.study === picked.study);
    });
  }
  function pick(mark, moveFocus) {
    picked = mark;
    paint();
    var heading = make('h3', '', mark.text), others = marks.filter(function (m) { return m.study === mark.study && m !== mark; });
    panel.textContent = '';
    panel.classList.add('is-open');
    panel.append(action('trace-close', '閉じる', close), make('p', 'map-why', mark.name + '：' + mark.side), heading);
    // 注意は結果の文のすぐ後に置き、狭い画面でも一緒に目に入るようにする
    mark.item.querySelectorAll('p:not(.map-answer)').forEach(function (p) {
      if (p.classList.contains('decision-kind')) panel.appendChild(make('p', 'metric-care', 'この研究の対象での値です。ほかの研究の数字と比べたり、自社の見込みや目標に使ったりしないでください。'));
      panel.appendChild(p.cloneNode(true));
    });
    if (others.length) {
      var list = make('ul', 'map-refs');
      panel.appendChild(make('h4', '', '同じ研究の、ほかの結果'));
      others.forEach(function (m) {
        var li = make('li');
        li.append(action('map-jump', m.text, function (event) { pick(m, event.detail === 0); }), make('span', 'map-why', m.name + '：' + m.side));
        list.appendChild(li);
      });
      panel.appendChild(list);
    }
    if (root.classList.contains('has-trace')) panel.appendChild(action('trace-go', '点と線でたどる', function () { root.dispatchEvent(new CustomEvent('map-trace', { detail: mark.study })); }));
    panel.scrollTop = 0;
    reveal(mark.button);
    if (moveFocus) { heading.tabIndex = -1; heading.focus({ preventScroll: true }); }
  }
  // 選んだ印を画面に入れる。狭い画面では、下に出る内容に隠れない位置まで送る
  function reveal(button) {
    var at = button.getBoundingClientRect(), bottom = getComputedStyle(panel).position === 'fixed' ? panel.getBoundingClientRect().top : window.innerHeight;
    if (at.top < 80) window.scrollBy(0, at.top - 80);
    else if (at.bottom + 12 > bottom) window.scrollBy(0, at.bottom + 12 - bottom);
  }
  function close() {
    var opener = picked && picked.button;
    picked = null;
    paint();
    panel.classList.remove('is-open');
    panel.textContent = '';
    guide.forEach(function (node) { panel.appendChild(node); });
    if (opener) opener.focus({ preventScroll: true });
  }
  box.addEventListener('keydown', function (event) { if (event.key === 'Escape' && picked) close(); });
  var studies = {};
  marks.forEach(function (m) { studies[m.study] = true; });
  box.querySelector('[data-metric-count]').textContent = Object.keys(studies).length + '本の研究の、' + marks.length + '件の結果を並べました。';
  root.classList.add('has-metrics');
})();
