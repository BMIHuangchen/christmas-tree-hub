/* 圣诞树合集 · 静态前端（无依赖）。数据来自 data.js（由 scripts/sync_catalog.py 生成）。 */
(function () {
  'use strict';

  var data = window.TREE_DATA;
  var grid = document.getElementById('grid');
  var empty = document.getElementById('empty');
  var statsEl = document.getElementById('stats');
  var syncedEl = document.getElementById('synced');
  var qInput = document.getElementById('q');
  var sortEl = document.getElementById('sort');
  var chipsEl = document.getElementById('chips');

  if (!data || !Array.isArray(data.trees)) {
    grid.innerHTML = '';
    empty.hidden = false;
    empty.querySelector('.empty-title').textContent = '还没有数据';
    empty.querySelector('.empty-sub').textContent = '请先运行 python3 scripts/sync_catalog.py 生成目录。';
    return;
  }

  var trees = data.trees.slice();
  var state = { q: '', sort: 'default', filter: 'all' };
  var LICENSE_SHORT = { 'MIT': 'MIT', 'Apache-2.0': 'Apache-2.0', 'NONE': '未声明许可', 'NOASSERTION': '自定义许可' };

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text != null) node.textContent = text;
    return node;
  }

  function norm(s) {
    return String(s == null ? '' : s).normalize('NFKC').toLowerCase();
  }

  function fmtTime(iso) {
    if (!iso) return '-';
    var d = new Date(iso);
    if (isNaN(d.getTime())) return String(iso).slice(0, 16);
    function p(n) { return n < 10 ? '0' + n : '' + n; }
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes());
  }

  function renderStats() {
    var s = data.summary || {};
    var items = [
      { label: '收录作品', value: s.total, unit: '棵', accent: true },
      { label: '手势互动', value: s.gestures, unit: '棵' },
      { label: '照片装饰', value: s.photos, unit: '棵' },
      { label: '可调样式', value: s.styling, unit: '棵' },
      { label: '最近同步', value: fmtTime(data.syncedAt), small: true }
    ];
    statsEl.innerHTML = '';
    items.forEach(function (it) {
      var wrap = el('div', 'stat' + (it.accent ? ' accent' : ''));
      var dt = el('dt', null, it.label);
      var dd = el('dd', null, it.small ? it.value : String(it.value == null ? '-' : it.value));
      if (it.unit) dd.appendChild(el('small', null, it.unit));
      wrap.appendChild(dt);
      wrap.appendChild(dd);
      statsEl.appendChild(wrap);
    });
  }

  function matches(tree) {
    if (state.filter !== 'all' && !(tree.features && tree.features[state.filter])) return false;
    if (!state.q) return true;
    var hay = [
      tree.name, tree.author, tree.repo, tree.license,
      tree.features && tree.features.gestures ? '手势 gesture' : '',
      tree.features && tree.features.photos ? '照片 photo' : '',
      tree.features && tree.features.styling ? '样式 style' : '',
      tree.source === 'local' ? '自己家 本地' : ''
    ].join(' ').toLowerCase();
    return norm(hay).indexOf(norm(state.q)) >= 0;
  }

  function visibleTrees() {
    var list = trees.filter(matches);
    if (state.sort === 'hot') {
      list.sort(function (a, b) { return (b.clicks || 0) - (a.clicks || 0) || (a.sourceId || 999) - (b.sourceId || 999); });
    } else if (state.sort === 'new') {
      list.sort(function (a, b) {
        var al = a.source === 'local' ? 1 : 0, bl = b.source === 'local' ? 1 : 0;
        if (al !== bl) return bl - al;
        return (b.sourceId || 0) - (a.sourceId || 0);
      });
    }
    return list;
  }

  function icon(paths, cls) {
    var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('fill', 'none');
    svg.setAttribute('stroke', 'currentColor');
    svg.setAttribute('stroke-width', '2');
    svg.setAttribute('stroke-linecap', 'round');
    svg.setAttribute('stroke-linejoin', 'round');
    if (cls) svg.setAttribute('class', cls);
    svg.setAttribute('aria-hidden', 'true');
    paths.forEach(function (d) {
      var p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      p.setAttribute('d', d);
      svg.appendChild(p);
    });
    return svg;
  }

  function renderCard(tree, index) {
    var card = el('article', 'card');
    var demo = tree.demoUrl || null;
    var repo = tree.repoUrl || null;

    var coverLink = el('a', 'cover');
    coverLink.href = demo || repo || '#';
    coverLink.target = '_blank';
    coverLink.rel = 'noopener';
    coverLink.setAttribute('aria-label', '打开 ' + tree.name);

    if (tree.cover) {
      var img = document.createElement('img');
      img.src = tree.cover;
      img.alt = tree.name + ' 封面';
      img.loading = index > 3 ? 'lazy' : 'eager';
      img.decoding = 'async';
      img.addEventListener('error', function () { img.style.display = 'none'; });
      coverLink.appendChild(img);
    }

    var coverTop = el('div', 'cover-top');
    var idBadge = el('span', 'cover-id' + (tree.source === 'local' ? ' local' : ''), tree.source === 'local' ? '自己家 · 收录' : 'NO.' + String(tree.sourceId || '').padStart(2, '0'));
    var heat = el('span', 'cover-heat', '点击 ' + (tree.clicks || 0));
    coverTop.appendChild(idBadge);
    coverTop.appendChild(heat);
    coverLink.appendChild(coverTop);
    card.appendChild(coverLink);

    var body = el('div', 'card-body');
    var head = el('div', 'card-head');
    head.appendChild(el('h3', null, tree.name));
    var lic = tree.license || 'NONE';
    var licBadge = el('span', 'card-license' + (lic === 'MIT' || lic === 'Apache-2.0' ? ' open' : ''), LICENSE_SHORT[lic] || lic);
    head.appendChild(licBadge);
    body.appendChild(head);

    var byline = el('p', 'byline');
    byline.appendChild(el('span', null, 'by'));
    if (tree.authorUrl) {
      var a = el('a', null, '@' + tree.author);
      a.href = tree.authorUrl;
      a.target = '_blank';
      a.rel = 'noopener';
      byline.appendChild(a);
    } else {
      byline.appendChild(el('span', null, tree.author || '佚名'));
    }
    if (typeof tree.stars === 'number' && tree.stars > 0) {
      byline.appendChild(el('span', 'dot', '·'));
      byline.appendChild(el('span', 'stars', '\u2605 ' + tree.stars));
    }
    body.appendChild(byline);

    var tags = el('div', 'tags');
    var f = tree.features || {};
    if (f.gestures) tags.appendChild(makeTag('gestures', '手势', ['M6.5 13V6a1.6 1.6 0 0 1 3.2 0v5-7.5a1.6 1.6 0 0 1 3.2 0V11 4.7a1.6 1.6 0 0 1 3.2 0v6.8-4a1.6 1.6 0 0 1 3.2 0v7a7.3 7.3 0 0 1-7.3 7.4c-3.2 0-5-1.6-6.6-4l-3-4.6a1.7 1.7 0 0 1 2.6-2.1L8 14']));
    if (f.photos) tags.appendChild(makeTag('photos', '照片', ['M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z', 'M3 17l5-5 4 4 4-5 5 5']));
    if (f.styling) tags.appendChild(makeTag('styling', '样式', ['M12 2a10 10 0 0 0 0 20c2.2 0 2.8-1.9 1.7-3.4-1.4-2 .1-3.6 2.1-3.6h1.7C20.4 15 22 13.2 22 11c0-5-4.8-9-10-9Z']));
    if (!tags.childNodes.length) tags.appendChild(el('span', 'tag none', '基础款'));
    body.appendChild(tags);

    var actions = el('div', 'card-actions');
    if (demo) {
      var go = el('a', 'btn primary');
      go.href = demo;
      go.target = '_blank';
      go.rel = 'noopener';
      go.appendChild(document.createTextNode('打开体验'));
      go.appendChild(icon(['M12 5v14m-6-6 6 6 6-6']));
      actions.appendChild(go);
    } else {
      actions.appendChild(el('span', 'soon', '暂无在线演示'));
    }
    if (repo) {
      var src = el('a', 'btn ghost');
      src.href = repo;
      src.target = '_blank';
      src.rel = 'noopener';
      src.appendChild(document.createTextNode('源码'));
      actions.appendChild(src);
    } else {
      actions.appendChild(el('span', 'soon', '源码未收录'));
    }
    body.appendChild(actions);

    card.appendChild(body);
    return card;
  }

  function makeTag(cls, text, paths) {
    var tag = el('span', 'tag ' + cls);
    tag.appendChild(icon(paths));
    tag.appendChild(document.createTextNode(text));
    return tag;
  }

  function render() {
    var list = visibleTrees();
    grid.innerHTML = '';
    var frag = document.createDocumentFragment();
    list.forEach(function (tree, i) { frag.appendChild(renderCard(tree, i)); });
    grid.appendChild(frag);
    empty.hidden = list.length > 0;
  }

  // 搜索（防抖）
  var timer = null;
  qInput.addEventListener('input', function () {
    clearTimeout(timer);
    timer = setTimeout(function () {
      state.q = qInput.value.trim();
      render();
    }, 110);
  });

  // 排序
  sortEl.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-sort]');
    if (!btn) return;
    state.sort = btn.getAttribute('data-sort');
    Array.prototype.forEach.call(sortEl.querySelectorAll('button'), function (b) {
      b.classList.toggle('on', b === btn);
    });
    render();
  });

  // 特性筛选
  chipsEl.addEventListener('click', function (e) {
    var btn = e.target.closest('button[data-filter]');
    if (!btn) return;
    state.filter = btn.getAttribute('data-filter');
    Array.prototype.forEach.call(chipsEl.querySelectorAll('button'), function (b) {
      b.classList.toggle('on', b === btn);
    });
    render();
  });

  renderStats();
  render();
  if (syncedEl) {
    syncedEl.textContent = '最近同步：' + fmtTime(data.syncedAt) + '（北京时间） · 收录 ' + trees.length + ' 棵';
  }

  // 飘雪（轻量 Canvas，尊重“减少动效”系统设置）
  (function snow() {
    var canvas = document.getElementById('snow');
    if (!canvas || !canvas.getContext) return;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var ctx = canvas.getContext('2d');
    var flakes = [];
    var w = 0, h = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
    var running = true;

    function resize() {
      w = window.innerWidth;
      h = window.innerHeight;
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var count = Math.min(90, Math.max(28, Math.round(w / 22)));
      flakes = [];
      for (var i = 0; i < count; i++) {
        flakes.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: Math.random() * 1.8 + 0.6,
          vy: Math.random() * 0.5 + 0.25,
          vx: (Math.random() - 0.5) * 0.3,
          a: Math.random() * 0.45 + 0.18,
          phase: Math.random() * Math.PI * 2
        });
      }
    }

    function tick() {
      if (!running) return;
      ctx.clearRect(0, 0, w, h);
      for (var i = 0; i < flakes.length; i++) {
        var f = flakes[i];
        f.phase += 0.012;
        f.y += f.vy;
        f.x += f.vx + Math.sin(f.phase) * 0.25;
        if (f.y > h + 4) { f.y = -4; f.x = Math.random() * w; }
        if (f.x < -4) f.x = w + 4;
        if (f.x > w + 4) f.x = -4;
        ctx.beginPath();
        ctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(226, 238, 255, ' + f.a + ')';
        ctx.fill();
      }
      requestAnimationFrame(tick);
    }

    resize();
    window.addEventListener('resize', resize);
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) {
        running = false;
      } else if (!running) {
        running = true;
        requestAnimationFrame(tick);
      }
    });
    requestAnimationFrame(tick);
  })();
})();
