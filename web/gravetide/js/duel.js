// The battle scene: both sides seen from the side, a squad each, acting out one exchange of blows.

const W = 320, ZOOM = 3, LEFT = 92, RIGHT = 228;
const SPOTS = [[0, 0], [-34, -12], [-30, 13]], MOUNTED = [[6, 8], [-34, -10]];
const FAR = /^(archer|maud)/, ALONE = /^ram/, DEAD = /_r$|drusk|varr/;

/** `art` holds the big figures and backdrops; `small` the map's sprites, for its buildings. */
export function makeDuel(canvas, art, small, sound) {
  const g = canvas.getContext('2d');
  let scene = null, H = 180, LINE = 152;

  /** Match the scene to its frame, cutting sky and not soldiers. */
  function fit() {
    H = Math.round(Math.min(200, Math.max(140, W * canvas.clientHeight / canvas.clientWidth || 180)));
    LINE = H - 26;
    canvas.width = W * ZOOM;
    canvas.height = H * ZOOM;
  }

  function sprite(name, f, x, y, flip, alpha = 1, white = 0) {
    const s = art.index[name], [sx, sy, w, h, l, top] = s.at[Math.min(Math.max(0, Math.floor(f)), s.at.length - 1)];
    paint(art.sheet, sx, sy, w, h, l - s.ax, top - s.ay, x, y, 1, flip, alpha, white);
  }
  function building(name, f, x, y, alpha, white) {
    const s = small.index[name], [sx, sy] = s.at[Math.floor(f) % s.at.length];
    paint(small.sheet, sx, sy, s.w, s.h, -s.ax, -s.ay, x, y, 1.5, false, alpha, white);
  }
  function paint(sheet, sx, sy, w, h, left, top, x, y, scale, flip, alpha, white) {
    g.save();
    g.globalAlpha = alpha;
    g.translate(Math.round(x), Math.round(y));
    g.scale(flip ? -scale : scale, scale);
    if (white > 0) g.filter = `brightness(${1 + white * 3.5})`;
    g.drawImage(sheet, sx, sy, w, h, left, top, w, h);
    g.restore();
  }

  function squad(side, who) {
    const spots = who.building || who.hero || ALONE.test(who.look) ? [[0, 0]] : who.wide ? MOUNTED : SPOTS;
    return spots.map(([dx, dy], i) => ({ dx, dy, gone: 0, dead: i >= standing(who.hp, who.max, spots.length), beat: i * 0.11 })).map((m) => (m.dead ? { ...m, gone: 9 } : m));
  }
  const standing = (hp, max, men) => (hp <= 0 ? 0 : Math.max(1, Math.ceil(hp / max * men)));

  function draw(now) {
    if (!scene) return;
    const dt = Math.min(0.05, (now - scene.last) / 1000);
    scene.last = now;
    const { sides } = scene;
    scene.shake *= 0.86;
    g.setTransform(ZOOM, 0, 0, ZOOM, 0, 0);
    g.imageSmoothingEnabled = false;
    const bg = art.index[`back_${scene.back}`], [bx, by] = bg.at[0];
    g.translate(Math.round((Math.random() - 0.5) * scene.shake), Math.round((Math.random() - 0.5) * scene.shake));
    g.drawImage(art.sheet, bx, by, bg.w, bg.h, -4, H - bg.h, W + 8, bg.h + 4);

    const actors = [];
    sides.forEach((s, n) => s.men.forEach((m, i) => { if (m.gone < 2.4) actors.push([LINE + m.dy, s, m, n, i]); }));
    actors.sort((a, b) => a[0] - b[0]);
    for (const [y, s, m, n] of actors) {
      const way = n ? -1 : 1, x = (n ? RIGHT : LEFT) + way * (m.dx + s.step + scene.slide * -190);
      if (m.dead) m.gone += dt * 1.9;
      const back = Math.min(1, m.gone) * -14 * way, alpha = Math.min(1, 2.4 - m.gone);
      if (s.who.building) {
        building(`${s.who.building}_${n ? 'r' : 'b'}`, now / 200, x - way * 4, y + 8 + m.gone * 34, alpha, s.flash);
        continue;
      }
      g.globalAlpha = 0.5 * alpha;
      g.fillStyle = '#05070a';
      g.beginPath();
      g.ellipse(x, y, s.who.wide || ALONE.test(s.who.look) ? 40 : 19, 5, 0, 0, 7);
      g.fill();
      let f = 0, pose = s.pose;
      if (m.dead) { pose = 'fall'; f = m.gone * 7; }
      else if (s.hurt > 0) pose = 'hurt';
      else if (pose === 'idle') f = (now / 170 + m.beat * 19) % 6;
      else if (pose === 'walk') f = (now / 62 + m.beat * 21) % 8;
      else f = Math.max(0, s.time - m.beat) * s.pace;
      const sheet = `${s.who.look}_${pose}`;
      if (pose === 'idle') f %= art.index[sheet].at.length;
      sprite(sheet, f, x + back, y, !!n, alpha, s.flash);
    }
    for (const s of sides) { s.time += dt; s.flash = Math.max(0, s.flash - dt * 5); s.hurt = Math.max(0, s.hurt - dt); s.shown += (s.hp - s.shown) * Math.min(1, dt * 7); }

    scene.arrows = scene.arrows.filter((a) => {
      a.t += dt * 2.7;
      if (a.t < 0) return true;
      const u = Math.min(1, a.t), x = a.x + (a.to - a.x) * u, y = a.y - Math.sin(u * Math.PI) * 30 + (a.end - a.y) * u;
      const slope = (-Math.cos(u * Math.PI) * 30 * Math.PI) / Math.abs(a.to - a.x);
      g.save();
      g.translate(x, y);
      g.rotate(Math.atan2(slope, 1));
      if (a.to < a.x) g.scale(-1, 1);
      g.fillStyle = '#5a3a1c'; g.fillRect(-12, 0, 13, 2);
      g.fillStyle = '#f6f8f4'; g.fillRect(1, -1, 4, 4); g.fillRect(-13, -1, 3, 4);
      g.restore();
      return a.t < 1;
    });
    scene.sparks = scene.sparks.filter((p) => {
      p.x += p.vx * dt; p.y += p.vy * dt; p.vy += 260 * dt; p.life -= dt;
      g.fillStyle = p.color;
      g.fillRect(Math.round(p.x), Math.round(p.y), p.size, p.size);
      return p.life > 0;
    });
    for (const n of scene.numbers) {
      n.t += dt;
      const up = Math.min(1, n.t * 4), y = n.still ? n.y : n.y - Math.sin(up * Math.PI * 0.6) * 18;
      g.globalAlpha = Math.max(0, Math.min(1, (1.1 - n.t) * 4));
      words(n.text, n.x, y, n.big ? 30 : 22, n.color, 'center');
      g.globalAlpha = 1;
    }
    plate(sides[0], 0);
    plate(sides[1], 1);
  }

  function words(text, x, y, size, color, align) {
    g.font = `700 ${size}px "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif`;
    g.textAlign = align;
    g.lineWidth = size / 5;
    g.lineJoin = 'round';
    g.strokeStyle = '#07070a';
    g.strokeText(text, x, y);
    g.fillStyle = color;
    g.fillText(text, x, y);
  }

  function plate(s, n) {
    const x = n ? W - 140 : 4, y = 5;
    g.fillStyle = '#07070a'; g.fillRect(x, y, 136, 28);
    g.fillStyle = n ? '#3a1015' : '#142540'; g.fillRect(x + 1, y + 1, 134, 26);
    g.fillStyle = n ? '#7c2a2c' : '#37598c'; g.fillRect(x + 1, y + 1, 134, 1);
    words(s.who.name, x + 6, y + 13, 11, '#e9dfc4', 'left');
    words(Math.round(s.shown), x + 130, y + 13, 12, '#e9dfc4', 'right');
    g.fillStyle = '#07070a'; g.fillRect(x + 5, y + 18, 126, 6);
    g.fillStyle = s.shown / s.who.max < 0.35 ? '#d8722a' : n ? '#6fae5a' : '#d3b25c';
    g.fillRect(x + 6, y + 19, Math.max(0, 124 * s.shown / s.who.max), 4);
  }

  const wait = (ms) => new Promise((r) => { if (!scene || scene.skip) return r(); const t = setTimeout(r, ms); scene.hurry.push(() => { clearTimeout(t); r(); }); });

  async function slide(set, from, to, ms) {
    const t0 = performance.now();
    for (;;) {
      const u = scene.skip ? 1 : Math.min(1, (performance.now() - t0) / ms);
      set(from + (to - from) * u * u * (3 - 2 * u));
      if (u >= 1) return;
      await new Promise(requestAnimationFrame);
    }
  }

  async function strike(from, damage, edge, last) {
    const a = scene.sides[from], b = scene.sides[1 - from];
    const far = FAR.test(a.who.look);
    a.time = 0;
    if (!far) {
      a.pose = 'walk';
      await slide((v) => { a.step = v; }, 0, a.who.wide || ALONE.test(a.who.look) ? 44 : 62, a.who.wide ? 300 : 400);
    }
    a.pose = 'hit';
    a.pace = far ? 8 : 10;
    a.time = 0;
    await wait(far ? 400 : 220);
    if (far && !scene.skip) {
      sound.play('bow');
      a.men.forEach((m) => {
        if (m.dead) return;
        const way = from ? -1 : 1, x = (from ? RIGHT : LEFT) + way * (m.dx + 24);
        scene.arrows.push({ x, y: LINE + m.dy - 52, to: (from ? LEFT : RIGHT) + Math.random() * 16 - 8, end: LINE - 34, t: -m.beat });
      });
      await wait(400);
    }
    sound.play(b.who.building ? 'crash' : edge > 0 ? 'crit' : 'hit');
    b.hp -= damage;
    b.flash = 1;
    b.hurt = 0.34;
    scene.shake = edge > 0 ? 10 : 5;
    const men = standing(b.hp, b.who.max, b.men.length);
    b.men.forEach((m, i) => { if (i >= men) m.dead = true; });
    const x = from ? LEFT + 4 : RIGHT - 4;
    scene.numbers.push({ text: String(damage), x, y: LINE - 40, t: 0, big: edge > 0, color: edge > 0 ? '#ffd84a' : '#f4ead0' });
    if (edge > 0) scene.numbers.push({ text: 'Strong!', x, y: 54, t: 0, still: true, color: '#ffd84a' });
    if (edge < 0) scene.numbers.push({ text: 'Weak', x, y: 54, t: 0, still: true, color: '#d5dcea' });
    const blood = b.who.building ? ['#8a8f94', '#54585e', '#c9bf9f'] : DEAD.test(b.who.look) ? ['#a8ec78', '#4fae52', '#1f5a34'] : ['#c4382e', '#7a1a1c', '#ffd98a'];
    for (let i = 0; i < 22; i++) {
      const v = Math.random() * 6.3;
      scene.sparks.push({ x, y: LINE - 42, vx: Math.cos(v) * 90, vy: Math.sin(v) * 90 - 60, life: 0.5, size: 2 + (i % 2), color: blood[i % 3] });
    }
    await wait(420);
    if (!far) {
      a.pose = 'walk';
      await slide((v) => { a.step = v; }, a.step, 0, 230);
    }
    a.pose = 'idle';
    await wait(last ? 520 : 120);
  }

  function run(now) { if (!scene) return; draw(now); requestAnimationFrame(run); }

  return {
    /**
     * Act out an exchange. `sides` are ours then theirs: {name, look, hp, max, hero, wide, building}.
     * `first` is whose blow comes first.
     */
    async play({ sides, first, hit, back, edge, backEdge, ground }) {
      scene = {
        sides: sides.map((who, n) => ({ who, men: squad(n, who), hp: who.hp, shown: who.hp, pose: 'idle', time: 0, step: 0, flash: 0, hurt: 0, pace: 9 })),
        back: ground, slide: 1, shake: 0, arrows: [], sparks: [], numbers: [], hurry: [], skip: false, last: performance.now(),
      };
      canvas.hidden = false;
      fit();
      draw(performance.now());
      requestAnimationFrame(run);
      await slide((v) => { scene.slide = v; }, 1, 0, 260);
      await wait(160);
      await strike(first, hit, edge, !back);
      if (back) await strike(1 - first, back, backEdge, true);
      canvas.hidden = true;
      scene = null;
    },
    skip() { if (scene) { scene.skip = true; scene.hurry.splice(0).forEach((f) => f()); } },
    get busy() { return !!scene; },
  };
}
