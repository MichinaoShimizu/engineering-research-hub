// 「研究のつながりマップ」（map.md）の図。行＝問い、列＝根拠の種類、丸＝研究1本の「根拠マップ」。
// 根拠の種類は研究ごとに1つなので、複数の問いに入る研究は同じ列に並び、縦の線1本で結べる（位置に意味があり、線は交差しない）。問いの分野と順番は _data/map_areas.yml。
// 問いごとの一覧（HTML）から作るため、図だけのデータは持たない。JS が動かないときは一覧だけを読む。
(function () {
  'use strict';
  var root = document.getElementById('research-map');
  var board = root && root.querySelector('[data-map-board]');
  if (!board) return;
  var panel = root.querySelector('[data-map-panel]');
  var studies = JSON.parse(document.getElementById('map-studies').textContent);
  var columns = JSON.parse(document.getElementById('map-columns').textContent);
  var rows = {}, edges = [], byStudy = {}, info = {};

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
  function shortTitle(url) { return studies[url].title.split(' ― ')[0]; }
  function read(box, key, row) {
    rows[key] = row;
    row.key = key;
    row.edges = [];
    box.querySelectorAll('[data-study]').forEach(function (item) {
      var s = item.dataset.study, kind = item.querySelector('.decision-kind');
      var edge = { q: key, s: s, item: item };
      edges.push(edge);
      row.edges.push(edge);
      (byStudy[s] = byStudy[s] || []).push(edge);
      info[s] = info[s] || {
        column: Math.max(0, columns.findIndex(function (c) { return c.id === item.dataset.strength; })),
        reviewed: /^査読(誌|会議)/.test(kind.dataset.kind), kind: kind.textContent.trim().replace(/\s+/g, '、')
      };
    });
  }
  document.querySelectorAll('.map-question').forEach(function (box) {
    read(box, box.dataset.question, { label: box.dataset.label, summary: box.dataset.summary, title: box.querySelector('summary h4').textContent, box: box, waiting: 'waiting' in box.dataset });
  });
  document.querySelectorAll('.map-theme').forEach(function (box) {
    read(box, 'theme:' + box.dataset.theme, { label: box.dataset.theme, title: 'テーマ「' + box.dataset.theme + '」の、比べる相手の記事がまだない研究', box: box, theme: true });
  });
  var keys = Object.keys(rows), asked = keys.filter(function (k) { return !rows[k].theme; });
  var bridges = Object.keys(byStudy).filter(function (s) { return byStudy[s].length > 1; });

  // 問いは分野（.map-area）ごとの枠に、一覧と同じ順で並べる。縦の線は枠をまたいで続くため、行の番号は全部の問いで通す。
  var groups = [], spans = [], lanes, least;
  function addGroup(group) { group.start = groups.length ? groups[groups.length - 1].end + 1 : 0; group.end = group.start + group.keys.length - 1; groups.push(group); }
  asked.forEach(function (key) {
    var area = rows[key].box.closest('.map-area'), name = area ? area.dataset.area : '', last = groups[groups.length - 1];
    if (last && last.caption === name) { last.keys.push(key); last.end++; } else addGroup({ keys: [key], caption: name });
  });
  var themed = keys.filter(function (k) { return rows[k].theme; });
  if (themed.length) addGroup({ keys: themed, caption: '比べる相手の記事がまだない研究（テーマ別）', theme: true,
    note: '同じことを調べた記事が2本そろうと、問いとして上に並びます。同じテーマでも、調べたことは1本ずつ違います。研究の質が低いという意味ではありません。' });

  // 見出しの行：種類の名前と、その種類の研究の本数（同じ研究は1本と数える）。
  var head = make('div', 'map-head'), heads = columns.map(function (column, i) {
    var cell = make('p', 'map-col'), glyph = root.ownerDocument.querySelector('.dq-legend [data-strength="' + column.id + '"] .dq-g');
    if (glyph) cell.appendChild(glyph.cloneNode(true));
    // 狭い列では「実験」「観測」などの前で折り返す（幅のない空白を入れる）
    cell.appendChild(make('span', '', column.label.replace(/(..)$/, '\u200b$1')));
    cell.appendChild(make('span', 'map-col-count', Object.keys(info).filter(function (s) { return info[s].column === i; }).length + '本'));
    head.appendChild(cell);
    return cell;
  });
  board.appendChild(head);

  groups.forEach(function (group) {
    if (group.theme) board.appendChild(make('h3', 'map-caption', group.caption));
    if (group.note) board.appendChild(make('p', 'map-caption-note', group.note));
    group.box = make('div', 'map-group' + (group.theme ? ' map-group-theme' : ''));
    group.svg = svgNode('svg', 'map-lines');
    group.svg.setAttribute('aria-hidden', 'true');
    group.rules = columns.map(function () { var line = svgNode('line', 'map-rule'); group.svg.appendChild(line); return line; });
    group.box.appendChild(group.svg);
    // 分野の名前は枠の中に置き、分野をまたぐ線が途切れないようにする
    if (!group.theme && group.caption) group.box.appendChild(make('h3', 'map-area-name', group.caption));
    group.rows = group.keys.map(function (key) {
      var row = rows[key], el = make('div', 'map-row'), button = make('button', 'map-label');
      button.type = 'button';
      button.dataset.q = key;
      button.title = row.title;
      button.appendChild(make('span', 'map-label-name', row.label));
      button.appendChild(make('span', row.waiting ? 'map-count map-waiting' : 'map-count', (row.waiting ? 'まだ' : '') + row.edges.length + '本'));
      if (row.summary) button.appendChild(make('span', 'map-summary', row.summary));
      button.setAttribute('aria-pressed', 'false');
      el.appendChild(button);
      el.dataset.row = key;
      var view = { key: key, el: el, dots: [] };
      row.edges.slice().sort(function (a, b) { return info[a.s].column - info[b.s].column; }).forEach(function (e) {
        var dot = make('button', 'map-study' + (info[e.s].reviewed ? ' map-reviewed' : ''));
        dot.type = 'button';
        dot.dataset.s = e.s;
        dot.appendChild(make('span', 'map-dot'));
        var count = byStudy[e.s].length;
        dot.setAttribute('aria-label', studies[e.s].title + '（' + info[e.s].kind + (count > 1 ? '、' + count + 'つの問いに入る研究' : '') + '）');
        dot.setAttribute('aria-pressed', 'false');
        el.appendChild(dot);
        view.dots.push({ s: e.s, el: dot });
      });
      group.box.appendChild(el);
      return view;
    });
    board.appendChild(group.box);
  });

  // 縦の線が通る桁（レーン）を、線どうしが重ならないように列ごとに割り当てる。
  function through(column, at) { return spans.filter(function (b) { return info[b.s].column === column && at >= b.from && at <= b.to; }); }
  // 1つの欄の丸の置き場所。線が通る桁には、ほかの研究を置かない。
  function cell(group, i, column, slots) {
    var taken = {}, spots = {}, line = 0, slot = 0;
    through(column, group.start + i).forEach(function (b) {
      taken[b.lane] = true;
      spots[b.s] = { slot: b.lane, line: 0 };
    });
    group.rows[i].dots.forEach(function (dot) {
      if (info[dot.s].column !== column || spots[dot.s]) return;
      while (taken[slot] || slot >= slots) { if (slot >= slots) { slot = 0; line++; } else slot++; }
      spots[dot.s] = { slot: slot++, line: line };
    });
    return { spots: spots, lines: line + 1 };
  }
  // 線の引き方を決める。cross が偽なら、分野をまたぐ線を省く（狭い画面では長い線が文字に重なり、丸を置く桁も足りなくなるため）。
  function plan(cross) {
    spans = [];
    bridges.forEach(function (s) {
      var places = byStudy[s].map(function (e) { return asked.indexOf(e.q); });
      (cross ? [{ start: 0, end: asked.length }] : groups).forEach(function (g) {
        var own = places.filter(function (at) { return at >= g.start && at <= g.end; });
        if (own.length > 1) spans.push({ s: s, from: Math.min.apply(null, own), to: Math.max.apply(null, own) });
      });
    });
    // 短い線から左に置き、長く通り抜ける線は右の桁へ寄せる
    lanes = columns.map(function (_, column) {
      var used = [];
      spans.filter(function (b) { return info[b.s].column === column; }).sort(function (a, b) { return (a.to - a.from) - (b.to - b.from) || a.from - b.from; }).forEach(function (b) {
        var lane = 0;
        while ((used[lane] = used[lane] || []).some(function (o) { return o.from <= b.to && b.from <= o.to; })) lane++;
        used[lane].push(b);
        b.lane = lane;
      });
      return used.length;
    });
    least = columns.map(function (_, c) {
      // 線だけで埋まる欄に、ほかの丸を置く桁を残す
      var full = groups.some(function (g) {
        return g.rows.some(function (r, i) {
          var passing = through(c, g.start + i);
          return passing.length === lanes[c] && r.dots.some(function (d) { return info[d.s].column === c && !passing.some(function (b) { return b.s === d.s; }); });
        });
      });
      return Math.max(2, lanes[c] + (full ? 1 : 0));
    });
  }
  function sum(list) { return list.reduce(function (a, b) { return a + b; }, 0); }
  function rowLines(slots) {
    return groups.map(function (g) {
      return g.rows.map(function (_, i) { return Math.max.apply(null, slots.map(function (n, c) { return cell(g, i, c, n).lines; })); });
    });
  }

  var AREA_H = 44, tieKey = root.querySelector('[data-map-key-tie]');
  function layout(W) {
    // 一言（24字まで）を名前の下に1行で置けないときは、分野をまたぐ線を省き、それでも足りなければ名前と一言を欄の上に置く
    var narrow, labelW, padding, labelH, room, pitch;
    [[true, false], [false, false], [false, true]].some(function (way) {
      plan(way[0]);
      if (tieKey) tieKey.textContent = way[0] ? '同じ研究' : '同じ研究（分野間の線は省略）';
      narrow = way[1]; labelW = narrow ? 0 : 316; padding = narrow ? 3 : 8; labelH = narrow ? 52 : 0;
      room = W - labelW - columns.length * padding * 2;
      pitch = Math.min(28, Math.floor(room / sum(least)));
      return pitch >= 24;
    });
    // 丸を押せる大きさ（24px）で置けないほど狭いときは、図を出さず一覧に任せる。
    root.hidden = pitch < 24;
    if (root.hidden) return;
    var slots = least.slice(), spare = Math.floor(room / pitch) - sum(slots);
    while (spare-- > 0) {
      var pick = 0, low = Infinity;
      slots.forEach(function (n, c) {
        var trial = slots.slice();
        trial[c]++;
        var height = sum(rowLines(trial).map(sum)) + n / 100;
        if (height < low) { low = height; pick = c; }
      });
      slots[pick]++;
    }
    var extra = (room - sum(slots) * pitch) / columns.length, x = labelW, left = [];
    slots.forEach(function (n, c) {
      left.push(x + padding);
      var width = n * pitch + padding * 2 + extra;
      heads[c].style.left = x + 'px';
      heads[c].style.width = width + 'px';
      heads[c].style.paddingLeft = padding + 'px';
      x += width;
    });
    board.classList.toggle('is-narrow', narrow);
    head.style.height = Math.max.apply(null, heads.map(function (h) { return h.offsetHeight; })) + 'px';
    var lines = rowLines(slots), gap = narrow ? 6 : 7;
    groups.forEach(function (group, g) {
      var y = !group.theme && group.caption ? AREA_H : 0, centers = {};
      group.rows.forEach(function (row, i) {
        // まとめの一言がある行は、名前と一言の2行が入る高さにする。狭い画面では名前を欄の上に置く
        var above = rows[row.key].summary ? labelH : labelH && 32, height = above + Math.max(lines[g][i] * pitch, narrow ? 0 : 32) + gap * 2;
        var inset = above + (height - above - lines[g][i] * pitch) / 2;
        row.el.style.top = y + 'px';
        row.el.style.height = height + 'px';
        slots.forEach(function (n, c) {
          var spots = cell(group, i, c, n).spots;
          row.dots.forEach(function (dot) {
            var spot = spots[dot.s];
            if (!spot || info[dot.s].column !== c) return;
            var cx = left[c] + (spot.slot + 0.5) * pitch, cy = inset + (spot.line + 0.5) * pitch;
            dot.el.style.width = dot.el.style.height = pitch + 'px';
            dot.el.style.left = cx - pitch / 2 + 'px';
            dot.el.style.top = cy - pitch / 2 + 'px';
            (centers[dot.s] = centers[dot.s] || []).push({ x: cx, y: y + cy });
          });
        });
        y += height;
      });
      group.box.style.height = y + 'px';
      group.rules.forEach(function (rule, c) { place(rule, left[c] - padding, group.theme || !group.caption ? 0 : AREA_H, y); rule.style.display = narrow && !c ? 'none' : ''; });
      group.svg.querySelectorAll('.map-tie').forEach(function (line) { line.remove(); });
      spans.filter(function (b) { return b.from <= group.end && b.to >= group.start; }).forEach(function (b) {
        var p = centers[b.s] || [], line = svgNode('line', 'map-tie');
        line.dataset.s = b.s;
        group.svg.appendChild(line);
        place(line, left[info[b.s].column] + (b.lane + 0.5) * pitch, b.from >= group.start ? p[0].y : 0, b.to <= group.end ? p[p.length - 1].y : y);
      });
    });
  }
  function place(line, x, y1, y2) {
    line.setAttribute('x1', x); line.setAttribute('x2', x); line.setAttribute('y1', y1); line.setAttribute('y2', y2);
  }

  // ---- 選んだ内容 ----
  var current = null, SHARED_SHOWN = 5;
  function list(title, nodes) {
    if (!nodes.length) return;
    panel.appendChild(make('h4', '', title));
    var ul = make('ul', 'map-refs');
    nodes.forEach(function (n) { var li = make('li'); li.appendChild(n); ul.appendChild(li); });
    panel.appendChild(ul);
  }
  function articleLink(url) { var a = make('a', '', studies[url].title); a.href = studies[url].href; return a; }
  function jump(kind, key, text, note) {
    var wrap = make('span'), button = make('button', 'map-jump', text);
    button.type = 'button';
    button.addEventListener('click', function () { select(kind, key, true); });
    wrap.appendChild(button);
    if (note) wrap.appendChild(make('span', 'map-why', note));
    return wrap;
  }
  function overview() {
    panel.appendChild(make('h3', '', '図の要点'));
    var lacking = asked.filter(function (k) { return !rows[k].edges.some(function (e) { return info[e.s].column === 0; }); });
    list('本サイトに' + columns[0].label + 'がまだない問い（' + asked.length + 'のうち' + lacking.length + '）', lacking.map(function (k) { return jump('q', k, rows[k].label); }));
    if (lacking.length) panel.lastChild.classList.add('map-chips');
    panel.appendChild(make('p', 'map-why', '本サイトで紹介した研究だけの集計です。世の中に研究がないという意味ではありません。別の種類の研究のほうが合う問いもあります。'));
    // 低い画面でも要点が枠に収まるよう、長い一覧は先頭だけを出して残りを折りたたむ。
    var shared = bridges.slice().sort(function (a, b) { return byStudy[b].length - byStudy[a].length; }).map(function (s) {
      return jump('s', s, shortTitle(s), byStudy[s].map(function (e) { return rows[e.q].label; }).join('・'));
    });
    var head = shared.length > SHARED_SHOWN + 1 ? SHARED_SHOWN : shared.length;
    list('複数の問いに入る研究（' + shared.length + '本）', shared.slice(0, head));
    if (head < shared.length) {
      var more = make('details', 'map-more'), rest = make('ul', 'map-refs');
      more.appendChild(make('summary', '', '残り' + (shared.length - head) + '本を表示'));
      shared.slice(head).forEach(function (n) { var li = make('li'); li.appendChild(n); rest.appendChild(li); });
      more.appendChild(rest);
      panel.appendChild(more);
    }
  }
  function detail(kind, key) {
    if (kind === 'q') {
      panel.appendChild(make('h3', '', rows[key].title));
      if (rows[key].theme) list('研究', rows[key].edges.map(function (e) { return jump('s', e.s, studies[e.s].title, info[e.s].kind); }));
      else panel.appendChild(rows[key].box.querySelector('.map-body').cloneNode(true));
      return;
    }
    var mine = byStudy[key], heading = make('h3');
    heading.appendChild(articleLink(key));
    panel.appendChild(heading);
    panel.appendChild(mine[0].item.querySelector('.decision-kind').cloneNode(true));
    panel.appendChild(make('p', '', studies[key].summary));
    if (rows[mine[0].q].theme) panel.appendChild(make('p', 'map-why', 'テーマ：' + rows[mine[0].q].label + '（比べる相手の記事がまだない研究）'));
    else list('この研究が入る問い', mine.map(function (e) { return jump('q', e.q, rows[e.q].title, e.item.querySelector('.map-why').textContent); }));
    var out = studies[key].links.filter(function (u) { return studies[u]; });
    var into = Object.keys(studies).filter(function (u) { return out.indexOf(u) < 0 && studies[u].links.indexOf(key) >= 0; });
    list('この記事が本文で参照', out.map(articleLink));
    list('この記事を本文で参照', into.map(articleLink));
  }
  function mark(kind, key, name) {
    root.querySelectorAll('.' + name).forEach(function (n) { n.classList.remove(name); });
    if (!kind) return;
    var mine = edges.filter(function (e) { return e[kind] === key; });
    root.querySelectorAll('[data-s]').forEach(function (n) {
      if (kind === 's' ? n.dataset.s === key : n.closest('[data-row="' + key + '"]')) n.classList.add(name);
    });
    root.querySelectorAll('[data-row]').forEach(function (n) {
      if (mine.some(function (e) { return e.q === n.dataset.row; })) n.classList.add(name);
    });
  }
  // 広い画面では図の横、狭い画面では選んだ行のまとまりのすぐ下に出す。
  function dock() {
    var side = window.matchMedia('(min-width:1160px)').matches, after = board;
    if (!side && current && current.box) after = current.box;
    if (panel.previousElementSibling !== after) after.after(panel);
  }
  function select(kind, key, moveFocus, from) {
    var opener = current && current.opener, before = from && from.getBoundingClientRect().top;
    current = kind ? { kind: kind, key: key, opener: from || opener } : null;
    mark(kind, key, 'is-on');
    board.querySelectorAll('[aria-pressed]').forEach(function (n) {
      n.setAttribute('aria-pressed', String(!!kind && (kind === 'q' ? n.dataset.q === key : n.dataset.s === key)));
    });
    if (kind) {
      var row = from ? from.closest('[data-row]').dataset.row : kind === 'q' ? key : byStudy[key][0].q;
      current.box = groups.filter(function (g) { return g.keys.indexOf(row) >= 0; })[0].box;
    }
    panel.textContent = '';
    if (kind) {
      var back = make('button', 'map-back', '図の要点に戻る');
      back.type = 'button';
      back.addEventListener('click', function () {
        var to = current && current.opener;
        select();
        if (to) to.focus(); else focusPanel();
      });
      panel.appendChild(back);
      detail(kind, key);
      // 「たどる」（assets/research-trace.js）が動いているときだけ、そこへ移るボタンを出す
      if (root.classList.contains('has-trace') && !(kind === 'q' && rows[key].theme)) {
        var follow = make('button', 'trace-go', '点と線でたどる');
        follow.type = 'button';
        follow.addEventListener('click', function () { root.dispatchEvent(new CustomEvent('map-trace', { detail: kind === 'q' ? 'q:' + key : key })); });
        back.after(follow);
      }
    } else overview();
    dock();
    // 上にあった内容が動いても、押した場所を画面の同じ位置に保つ
    if (from) window.scrollBy(0, from.getBoundingClientRect().top - before);
    panel.scrollTop = 0;
    if (moveFocus) focusPanel();
  }
  function focusPanel() { var h = panel.querySelector('h3'); h.tabIndex = -1; h.focus(); }
  board.addEventListener('click', function (event) {
    var button = event.target.closest('.map-label, .map-study');
    if (!button) return;
    var kind = button.dataset.q ? 'q' : 's', key = button.dataset.q || button.dataset.s;
    hide();
    if (button.getAttribute('aria-pressed') === 'true') select();
    // detail が 0 のクリックはキーボードや読み上げソフトによる操作。内容の見出しへ移す。
    else select(kind, key, event.detail === 0, button);
  });

  // ---- 指し示したときの名前 ----
  var tip = make('div', 'map-tip');
  tip.setAttribute('aria-hidden', 'true');
  tip.hidden = true;
  board.appendChild(tip);
  function hide() { tip.hidden = true; mark(null, null, 'is-hover'); }
  function show(event) {
    var button = event.target.closest('.map-label, .map-study');
    if (!button || event.pointerType === 'touch') return hide();
    var key = button.dataset.q || button.dataset.s;
    mark(button.dataset.q ? 'q' : 's', key, 'is-hover');
    if (button.dataset.q) { tip.hidden = true; return; }
    tip.textContent = '';
    tip.append(make('strong', '', shortTitle(key)), make('span', '', info[key].kind));
    if (byStudy[key].length > 1) tip.append(make('span', '', byStudy[key].map(function (e) { return rows[e.q].label; }).join('・') + ' に入る研究'));
    tip.hidden = false;
    var box = board.getBoundingClientRect(), at = button.getBoundingClientRect();
    tip.style.left = Math.max(0, Math.min(box.width - tip.offsetWidth, at.left - box.left + at.width / 2 - tip.offsetWidth / 2)) + 'px';
    var above = at.top - tip.offsetHeight - 6;
    tip.style.top = (above > 60 ? above : at.bottom + 6) - box.top + 'px';
  }
  board.addEventListener('pointerover', show);
  board.addEventListener('pointerleave', hide);
  board.addEventListener('focusin', function (event) { if (event.target.matches(':focus-visible')) show(event); });
  board.addEventListener('focusout', hide);
  document.addEventListener('keydown', function (event) { if (event.key === 'Escape') hide(); });

  root.querySelector('[data-map-count]').textContent = asked.length + 'の問いと' + Object.keys(info).length + '本の研究を並べました' +
    (themed.length ? '（うち' + themed.reduce(function (n, k) { return n + rows[k].edges.length; }, 0) + '本は、同じことを調べた記事が本サイトにまだありません）。' : '。');
  root.hidden = false;
  var width = 0;
  function redraw() {
    // 狭すぎて図を隠しているときは、幅を測るために一度出す
    var hidden = root.hidden;
    root.hidden = false;
    var now = board.clientWidth;
    root.hidden = hidden;
    if (!now || now === width) return;
    width = now;
    root.hidden = false;
    hide();
    layout(now);
    if (current) mark(current.kind, current.key, 'is-on');
    dock();
  }
  select();
  redraw();
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { width = 0; redraw(); });
  if ('ResizeObserver' in window) new ResizeObserver(function () { window.requestAnimationFrame(redraw); }).observe(root.parentNode);
})();
