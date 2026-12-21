(() => {
  const q = document.getElementById('q');
  const cards = [...document.querySelectorAll('.card')];
  const groups = [...document.querySelectorAll('.grp')];
  const secs = [...document.querySelectorAll('.sec')];
  const top = document.getElementById('most-starred');
  const chipBox = document.getElementById('chips');
  const count = document.getElementById('count');
  const empty = document.getElementById('empty');
  let active = 'All';

  const names = ['All', ...secs.map(s => s.dataset.s)];
  chipBox.innerHTML = names.map(s => `<button type="button" class="chip${s === active ? ' on' : ''}" data-s="${s}">${s}</button>`).join('');
  const setChip = s => { active = s; chipBox.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', c.dataset.s === s)); };

  const apply = () => {
    const words = q.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    let n = 0;
    cards.forEach(c => {
      const ok = (active === 'All' || c.dataset.s === active) && words.every(w => c.dataset.t.includes(w));
      c.hidden = !ok;
      if (ok) n++;
    });
    groups.forEach(g => { g.hidden = !g.querySelector('.card:not([hidden])'); });
    secs.forEach(s => { s.hidden = !s.querySelector('.card:not([hidden])'); });
    if (top) top.hidden = words.length > 0 || !(active === 'All' || active === 'Community projects');
    count.textContent = `${n} of ${cards.length} entries`;
    empty.hidden = n > 0;
  };

  chipBox.addEventListener('click', e => {
    const b = e.target.closest('.chip');
    if (!b) return;
    setChip(b.dataset.s);
    apply();
  });
  q.addEventListener('input', apply);
  addEventListener('keydown', e => {
    if (e.key === '/' && document.activeElement !== q) { e.preventDefault(); q.focus(); }
    if (e.key === 'Escape') { q.value = ''; apply(); q.blur(); }
  });
  document.querySelectorAll('.tiles a').forEach(a => a.addEventListener('click', () => {
    q.value = '';
    setChip('All');
    apply();
  }));
  apply();

  document.querySelectorAll('.stat b').forEach(b => {
    const n = +b.dataset.n, t0 = performance.now();
    const f = t => {
      const p = Math.min((t - t0) / 900, 1);
      b.textContent = Math.round(n * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(f);
    };
    requestAnimationFrame(f);
  });

  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const cv = document.getElementById('field'), cx = cv.getContext('2d');
  const S = 14;
  let W, H, cols, rows, snake, dir, food, tick = 0, shake = 0;
  const fit = () => { W = cv.width = innerWidth; H = cv.height = innerHeight; cols = Math.floor(W / S); rows = Math.floor(H / S); };
  const place = () => { food = { x: 2 + Math.floor(Math.random() * (cols - 4)), y: 2 + Math.floor(Math.random() * (rows - 4)) }; };
  const reset = () => {
    fit();
    const y = Math.floor(rows * 0.8);
    snake = Array.from({ length: 14 }, (_, i) => ({ x: 6 - i, y }));
    dir = { x: 1, y: 0 };
    place();
  };
  addEventListener('resize', fit);
  reset();
  const step = () => {
    const h = snake[0];
    const opts = [dir, { x: dir.y, y: -dir.x }, { x: -dir.y, y: dir.x }];
    const ok = d => {
      const nx = (h.x + d.x + cols) % cols, ny = (h.y + d.y + rows) % rows;
      return !snake.slice(0, -1).some(p => p.x === nx && p.y === ny);
    };
    const dist = d => Math.abs(h.x + d.x - food.x) + Math.abs(h.y + d.y - food.y) + (Math.random() < 0.08 ? 3 : 0);
    const c = opts.filter(ok).sort((a, b) => dist(a) - dist(b));
    if (!c.length) { reset(); return; }
    dir = c[0];
    const n = { x: (h.x + dir.x + cols) % cols, y: (h.y + dir.y + rows) % rows };
    snake.unshift(n);
    if (n.x === food.x && n.y === food.y) { place(); shake = 10; if (snake.length > 40) snake.length = 40; }
    else snake.pop();
  };
  const draw = () => {
    cx.clearRect(0, 0, W, H);
    const fx = food.x * S, fy = food.y * S;
    cx.fillStyle = '#f5b93e';
    [[0, 2], [1, 3], [2, 2], [3, 1], [4, 0]].forEach(([a, b]) => cx.fillRect(fx + a * 3 - 1, fy + b * 3, 3, 3));
    snake.forEach((p, i) => {
      const tail = i >= snake.length - 3;
      const ox = tail && shake > 0 ? (shake % 2 ? 2 : -2) : 0;
      cx.fillStyle = tail ? (i % 2 ? '#f5b93e' : '#c98a2e') : (i === 0 ? '#54fc99' : ['#267c66', '#3df59a', '#32e285'][i % 3]);
      cx.fillRect(p.x * S + 1 + ox, p.y * S + 1, S - 2, S - 2);
    });
    const h = snake[0];
    cx.fillStyle = '#0d1015';
    cx.fillRect(h.x * S + S / 2 + dir.x * 3 - 1, h.y * S + S / 2 + dir.y * 3 - 1 - (dir.x ? 3 : 0), 3, 3);
    if (tick % 40 < 6) {
      cx.fillStyle = '#ff4d6a';
      cx.fillRect(h.x * S + S / 2 + dir.x * (S - 1) - 1, h.y * S + S / 2 + dir.y * (S - 1) - 1, 3, 3);
    }
  };
  let last = 0;
  const loop = t => {
    if (t - last > 95) { last = t; tick++; if (shake > 0) shake--; step(); draw(); }
    requestAnimationFrame(loop);
  };
  requestAnimationFrame(loop);
})();
