// 「研究のつながりマップ」（map.md）の「たどる」。問いか研究を1つ中心に置き、直接つながる点だけを線で結ぶ。
// 全体を一度に出すと線が絡まり、スマホで点を押し分けられないため、選んだ点の周りだけを出す（全体を見渡すのは assets/research-map.js と assets/research-metrics.js の図）。
// 線は2種類：問いとそれを調べた研究（実線）、記事の本文での参照（破線）。図だけのデータは持たず、問いごとの一覧（HTML）と #map-studies から作る。
(function () {
  'use strict';
  var root = document.getElementById('research-map');
  var views = root && root.querySelector('[data-map-views]'), trace = root && root.querySelector('[data-map-trace]');
  var metrics = root && root.classList.contains('has-metrics') && root.querySelector('[data-map-metrics]');
  if (!views || !trace) return;
  var canvas = trace.querySelector('[data-trace-canvas]'), panel = trace.querySelector('[data-trace-panel]');
  var trail = trace.querySelector('[data-trace-trail]'), start = trace.querySelector('select'), summary = trace.querySelector('[data-trace-summary]');
  var studies = JSON.parse(document.getElementById('map-studies').textContent);
  var order = JSON.parse(document.getElementById('map-columns').textContent).map(function (c) { return c.id; });
  var nodes = {}, links = {}, center, path = [], picked = null, seen = {};

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  }
  function svgNode(tag, className) {
    var node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    node.setAttribute('class', className);
    return node;
  }
  function action(className, text, run) {
    var button = make('button', className, text);
    button.type = 'button';
    button.addEventListener('click', run);
    return button;
  }
  function option(group, key, text) { var o = make('option', '', text); o.value = key; group.appendChild(o); }
  function group(label) { var g = make('optgroup'); g.label = label; start.appendChild(g); return g; }

  // ---- 点と線 ----
  function addStudy(item) {
    var url = item.dataset.study, kind = item.querySelector('.decision-kind');
    if (!nodes[url]) {
      nodes[url] = { name: studies[url].title.split(' ― ')[0], reviewed: /^査読(誌|会議)/.test(kind.dataset.kind), rank: order.indexOf(item.dataset.strength), kind: kind, glyph: kind.querySelector('.dq-g') };
      links[url] = [];
    }
    return url;
  }
  function connect(a, b, item) {
    links[a].push({ to: b, item: item });
    links[b].push({ to: a, item: item });
  }
  document.querySelectorAll('.map-question').forEach(function (box) {
    var key = 'q:' + box.dataset.question, area = box.closest('.map-area'), name = area ? area.dataset.area : '問い', last = start.lastElementChild;
    nodes[key] = { name: box.dataset.label, question: true, summary: box.dataset.summary, title: box.querySelector('summary h4').textContent, body: box.querySelector('.map-body') };
    links[key] = [];
    box.querySelectorAll('[data-study]').forEach(function (item) { connect(key, addStudy(item), item); });
    option(last && last.label === name ? last : group(name), key, box.dataset.label + '（' + links[key].length + '本）');
  });
  var free = document.querySelectorAll('.map-theme [data-study]');
  if (free.length) {
    var rest = group('比べる相手の記事がまだない研究');
    free.forEach(function (item) { var url = addStudy(item); option(rest, url, nodes[url].name); });
  }
  // 途中で中心が研究に替わっても選択欄と食い違わないよう、問いに入る研究も選べるようにする
  var listed = group('問いに入る研究');
  Object.keys(nodes).forEach(function (key) {
    if (nodes[key].question) return;
    if (!start.querySelector('option[value="' + key + '"]')) option(listed, key, nodes[key].name);
    studies[key].links.forEach(function (to) {
      var pair = [key, to].sort().join('|');
      if (!nodes[to] || seen[pair]) return;
      seen[pair] = true;
      connect(key, to);
    });
  });
  // 問い、同じ問いの研究（根拠の種類の順）、参照の順に並べる
  Object.keys(links).forEach(function (key) {
    function weight(link) { return (link.item ? 0 : 100) + (nodes[link.to].question ? 0 : nodes[link.to].rank); }
    links[key].sort(function (a, b) { return weight(a) - weight(b); });
  });

  // ---- 図 ----
  function collide(spots, made, W, H, hub) {
    var boxes = spots.map(function (spot, i) {
      var w = made[i].offsetWidth / 2, h = made[i].offsetHeight, top = spot.up ? spot.y + 22 - h : spot.y - 22;
      return [spot.x - w, top, spot.x + w, top + h];
    });
    if (boxes.some(function (b) { return b[1] < 0 || b[3] > H; })) return true;
    boxes.push([(W - hub.offsetWidth) / 2, (H - hub.offsetHeight) / 2, (W + hub.offsetWidth) / 2, (H + hub.offsetHeight) / 2]);
    return boxes.some(function (a, i) {
      return boxes.slice(i + 1).some(function (b) { return a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3]; });
    });
  }
  function draw() {
    var W = canvas.clientWidth, near = links[center], narrow = W < 600 || near.length > (W < 760 ? 8 : 12);
    if (!W) return;
    var nameW = W < 600 ? Math.min(112, Math.floor(W * 0.31)) : W < 800 ? 130 : 150, H, spots = [];
    canvas.textContent = '';
    var svg = svgNode('svg', 'trace-lines');
    svg.setAttribute('aria-hidden', 'true');
    canvas.appendChild(svg);
    var made = near.map(function (link) {
      var node = nodes[link.to], more = links[link.to].length - 1, answer = link.item && !node.question && link.item.querySelector('.map-answer');
      var button = action('trace-node', '', function (event) {
        if (picked === link) return go(link.to, event.detail === 0);
        picked = link;
        marks();
        show(link.to, link, event.detail === 0);
        reveal(button);
      });
      button.style.width = nameW + 'px';
      button.dataset.key = link.to;
      var mark = make('span', 'trace-mark');
      mark.appendChild(make('span', node.question ? 'trace-q' : 'map-dot' + (node.reviewed ? ' map-dot-filled' : '')));
      if (more) mark.appendChild(make('span', 'trace-more', 'ほか' + more)).setAttribute('aria-hidden', 'true');
      var name = make('span', 'trace-name', answer ? answer.textContent : node.question ? node.name : '「' + node.name + '」');
      if (node.glyph) name.appendChild(node.glyph.cloneNode(true));
      name.appendChild(make('span', 'visually-hidden', '（' + (answer ? node.name + '、' : '') + (node.question ? '問い' : (link.item ? '研究' : '本文で参照する研究') + '、' + node.kind.textContent.trim().replace(/\s+/g, '、')) + (more ? '、ほかに' + more + '本のつながり' : '') + '）'));
      button.append(mark, name);
      canvas.appendChild(button);
      return button;
    });
    var hub = make('div', 'trace-center' + (nodes[center].question ? ' trace-center-q' : ''));
    hub.append(make('small', '', nodes[center].question ? '問い' : nodes[center].kind.dataset.kind || '研究'), make('strong', '', nodes[center].question ? nodes[center].name : '「' + nodes[center].name + '」'));
    if (nodes[center].glyph) hub.appendChild(nodes[center].glyph.cloneNode(true));
    hub.tabIndex = -1;
    hub.style.width = (W < 600 ? nameW : 190) + 'px';
    canvas.appendChild(hub);

    // 点の名前は中心と反対の側に置き、線が名前を通らないようにする
    if (!narrow) {
      var rx = W / 2 - nameW / 2 - 12, ry = near.length > 8 ? 250 : near.length > 4 ? 200 : 150;
      H = ry * 2 + 190;
      made.forEach(function (_, i) {
        var angle = -Math.PI / 2 + (i + (near.length % 2 ? 0 : 0.5)) * 2 * Math.PI / near.length, y = H / 2 + ry * Math.sin(angle);
        spots[i] = { x: W / 2 + rx * Math.cos(angle), y: y, up: y < H / 2 - 10 };
      });
      // 名前が長くて重なるときは、下の2列に替える
      narrow = collide(spots, made, W, H, hub);
    }
    if (narrow) {
      // 左右2列。名前の行数に合わせて詰める
      var columns = [0, 1].map(function (side) { return made.filter(function (_, i) { return i % 2 === side; }); });
      var tall = columns.map(function (c) { return c.reduce(function (sum, b) { return sum + b.offsetHeight + 16; }, -16); });
      H = Math.max(hub.offsetHeight + 40, 200, tall[0] + 32, tall[1] + 32);
      columns.forEach(function (column, side) {
        var y = (H - tall[side]) / 2;
        column.forEach(function (button) {
          var h = button.offsetHeight, up = y + h / 2 < H / 2 - 10;
          spots[made.indexOf(button)] = { x: side ? W - nameW / 2 - 4 : nameW / 2 + 4, y: up ? y + h - 22 : y + 22, up: up };
          y += h + 16;
        });
      });
    }
    canvas.style.height = H + 'px';
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    hub.style.left = W / 2 + 'px';
    hub.style.top = H / 2 + 'px';
    spots.forEach(function (spot, i) {
      made[i].style.left = spot.x + 'px';
      made[i].style.top = spot.y + 'px';
      made[i].classList.toggle('is-up', spot.up);
      var line = svgNode('path', 'trace-line' + (near[i].item ? '' : ' trace-line-ref')), from = 'M' + W / 2 + ' ' + H / 2;
      line.setAttribute('d', narrow ? from + 'C' + [W / 2, spot.y, W / 2, spot.y, spot.x, spot.y].join(' ') : from + 'L' + spot.x + ' ' + spot.y);
      svg.appendChild(line);
    });
    if (!near.length) canvas.appendChild(make('p', 'trace-none', 'この研究とつながる問いや記事は、本サイトにまだありません。'));
    marks();
  }
  function marks() {
    canvas.querySelectorAll('.trace-node').forEach(function (button) { button.setAttribute('aria-pressed', String(!!picked && button.dataset.key === picked.to)); });
  }
  // 画面の下に出る内容に、選んだ点が隠れないようにする
  function reveal(button) {
    if (getComputedStyle(panel).position !== 'fixed') return;
    var hidden = button.getBoundingClientRect().bottom + 12 - panel.getBoundingClientRect().top;
    if (hidden > 0) window.scrollBy(0, hidden);
  }

  // ---- 選んだ内容 ----
  function show(key, link, moveFocus) {
    var node = nodes[key], heading = make('h3', '', node.question ? node.title : ''), acts = make('p', 'trace-acts');
    panel.textContent = '';
    panel.classList.toggle('is-open', !!link);
    if (link) panel.appendChild(action('trace-close', '閉じる', close));
    if (!node.question) {
      var a = make('a', '', studies[key].title);
      a.href = studies[key].href;
      heading.appendChild(a);
    }
    panel.appendChild(heading);
    if (link && link.item) {
      if (node.question) panel.appendChild(make('p', 'map-why', '「' + nodes[center].name + '」の、この問いについての結果'));
      link.item.querySelectorAll('p:not(.compare-link):not(.map-why)').forEach(function (p) { panel.appendChild(p.cloneNode(true)); });
      if (node.question) panel.appendChild(make('p', 'map-why', '研究' + links[key].length + '本のまとめ（本サイトの解釈）'));
    } else if (!node.question) {
      if (link) panel.appendChild(make('p', 'map-why', 'どちらかの記事が、本文でもう一方を参照しています。結果が一致するという意味ではありません。'));
      panel.append(node.kind.cloneNode(true), make('p', '', studies[key].summary));
    }
    if (node.question) node.body.querySelectorAll(link ? ':scope > p:first-child' : ':scope > p').forEach(function (p) { panel.appendChild(p.cloneNode(true)); });
    if (link) {
      acts.appendChild(action('trace-go', 'ここからたどる', function (event) { go(key, event.detail === 0); }));
      panel.appendChild(acts);
    }
    panel.scrollTop = 0;
    if (moveFocus) { heading.tabIndex = -1; heading.focus(); }
  }
  function close() {
    var opener = picked && canvas.querySelector('[aria-pressed="true"]');
    picked = null;
    marks();
    show(center);
    if (opener) opener.focus({ preventScroll: true });
  }
  function go(key, moveFocus, fresh) {
    var at = path.indexOf(key);
    path = fresh ? [key] : at >= 0 ? path.slice(0, at + 1) : path.concat(key);
    center = key;
    picked = null;
    trail.textContent = '';
    trail.hidden = path.length < 2;
    path.forEach(function (step, i) {
      var li = make('li');
      if (i === path.length - 1) { li.textContent = nodes[step].name; li.setAttribute('aria-current', 'step'); }
      else li.appendChild(action('map-jump', nodes[step].name, function (event) { go(step, event.detail === 0); }));
      trail.appendChild(li);
    });
    trail.scrollLeft = trail.scrollWidth;
    start.value = key;
    // 数字だけが目に入らないよう、問いのまとめを図のすぐ上に出す（広い画面では図の横に出るため省く）
    summary.hidden = !nodes[key].summary;
    summary.textContent = nodes[key].summary ? '結果のまとめ（本サイトの解釈）：' + nodes[key].summary : '';
    show(key);
    draw();
    if (fresh) return;
    if (moveFocus) canvas.querySelector('.trace-center').focus({ preventScroll: true });
    // 中心が替わったことが分かるよう、図の先頭が画面の外にあれば戻す
    if (trail.getBoundingClientRect().top < 60) trail.scrollIntoView({ block: 'start' });
  }

  // ---- 「指標から」「問いから」との切り替え ----
  function view(name) {
    root.classList.toggle('is-trace', name === 'trace');
    root.classList.toggle('is-metric', name === 'metric');
    trace.hidden = name !== 'trace';
    if (metrics) metrics.hidden = name !== 'metric';
    views.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.view === name)); });
    if (name === 'trace') draw(); else { picked = null; show(center); }
  }
  views.addEventListener('click', function (event) { var b = event.target.closest('button'); if (b) view(b.dataset.view); });
  start.addEventListener('change', function () { go(start.value, false, true); });
  trace.addEventListener('keydown', function (event) { if (event.key === 'Escape' && picked) close(); });
  // ほかの図で選んだ問い・研究から移る（assets/research-map.js と assets/research-metrics.js が知らせる）
  root.addEventListener('map-trace', function (event) {
    view('trace');
    go(event.detail, false, true);
    views.scrollIntoView({ block: 'start' });
    canvas.querySelector('.trace-center').focus({ preventScroll: true });
  });
  go(Object.keys(nodes)[0], false, true);
  views.hidden = false;
  if (metrics) view('metric');
  root.classList.add('has-trace');
  var width = 0;
  if ('ResizeObserver' in window) new ResizeObserver(function () {
    if (canvas.clientWidth && canvas.clientWidth !== width) { width = canvas.clientWidth; window.requestAnimationFrame(draw); }
  }).observe(canvas);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(draw);
})();
