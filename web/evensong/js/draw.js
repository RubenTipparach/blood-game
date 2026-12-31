// Draws a state from the sprite sheet that art/make.py paints. The rules work in 480x272 units;
// the picture has two pixels to each. Both worlds can be drawn at any time, so crossing over can
// wipe from one to the other.
import { W, H } from './game.js';

const T = 32, VW = W * T, VH = H * T;
const STATION = 0;
const SIDE = ['s', 'r'];
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
const DEEP = [[5, 9, 13], [12, 3, 6]];

const noise = (x, y, k = 0) => {
  let h = Math.imul(x + 11, 374761393) ^ Math.imul(y + 7, 668265263) ^ Math.imul(k + 3, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1103515245);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};

export async function loadArt(path) {
  const sheet = new Image();
  sheet.src = `${path}.png`;
  const [, index] = await Promise.all([
    sheet.decode(),
    fetch(`${path}.json`).then((r) => { if (!r.ok) throw new Error(`${path}.json: HTTP ${r.status}`); return r.json(); }),
  ]);
  return { sheet, index };
}

function layer(w = VW, h = VH) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d');
  g.imageSmoothingEnabled = false;
  return g;
}

// A round light in dithered steps, as pixels and not as a smooth gradient.
const glowCache = new Map();
function glow(r, color, strength = 1, steps = 7) {
  const key = `${r}/${color}/${strength}`;
  if (!glowCache.has(key)) {
    const g = layer(r * 2, r * 2), img = g.createImageData(r * 2, r * 2);
    const [cr, cg, cb] = color;
    for (let y = 0; y < r * 2; y++) {
      for (let x = 0; x < r * 2; x++) {
        const d = Math.hypot(x - r + 0.5, y - r + 0.5) / r;
        if (d >= 1) continue;
        // Dither in 2x2 blocks, so the grain matches the sprites at any screen size.
        const grain = BAYER[((y >> 1) & 3) * 4 + ((x >> 1) & 3)] / 16;
        const v = Math.min(1, Math.floor((1 - d) ** 1.25 * 1.15 * steps + grain) / steps);
        const o = (y * r * 2 + x) * 4;
        img.data[o] = cr; img.data[o + 1] = cg; img.data[o + 2] = cb; img.data[o + 3] = v * strength * 255;
      }
    }
    g.putImageData(img, 0, 0);
    glowCache.set(key, g.canvas);
  }
  return glowCache.get(key);
}

export function makeView(canvas, art) {
  const out = canvas.getContext('2d');
  const scenes = [layer(), layer()], statics = [layer(), layer()], lights = layer(), frame = layer();
  let cells = [], props = [], gates = [], porthole = null, particles = [], wipe = null, shake = 0, builtFor = null;
  // What the picture remembers between frames. The rules know nothing of it.
  const pose = { travel: 0, x: 0, air: 0, land: 99, push: 0, dead: 0 };
  const doorOpen = [0, 0];
  let hatch = 0;

  const cell = (x, y) => (x < 0 || y < 0 || x >= W || y >= H ? '#' : cells[y * W + x]);
  const isHull = (c) => c === '#' || c === '<' || c === '>';

  /** Draw frame `f` of a sprite with its anchor at (x, y). */
  function sprite(g, name, f, x, y, fx = 1, fy = 1) {
    const s = art.index[name], [sx, sy] = s.at[((Math.floor(f) % s.at.length) + s.at.length) % s.at.length];
    x = Math.round(x);
    y = Math.round(y);
    if (fx === 1 && fy === 1) { g.drawImage(art.sheet, sx, sy, s.w, s.h, x - s.ax, y - s.ay, s.w, s.h); return; }
    g.save();
    g.translate(x, y);
    g.scale(fx, fy);
    g.drawImage(art.sheet, sx, sy, s.w, s.h, -s.ax, -s.ay, s.w, s.h);
    g.restore();
  }

  /** Part of a seamless texture, chosen by where it lands in the room. */
  function texture(g, name, x, y, w, h, ox = x, oy = y) {
    const s = art.index[name], [sx, sy] = s.at[0];
    g.drawImage(art.sheet, sx + (ox % s.w), sy + (oy % s.h), w, h, x, y, w, h);
  }

  // ── building a room ──────────────────────────────────────────────────────

  function build(room) {
    if (builtFor !== room) {
      cells = room.cells;
      builtFor = room;
      findPorthole();
      furnish();
      findGates();
      const shade = depthShade();
      for (const w of [0, 1]) buildWorld(statics[w], w, shade);
    }
    settle();
    Object.assign(pose, { travel: 0, air: 0, land: 99, push: 0, dead: 0, x: -1 });
    doorOpen.fill(0);
    hatch = 0;
  }

  function buildWorld(g, w, shade) {
    const k = SIDE[w];
    for (let y = 0; y < VH; y += 128) for (let x = 0; x < VW; x += 256) texture(g, `wall_${k}`, x, y, Math.min(256, VW - x), Math.min(128, VH - y));
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (isHull(cell(x, y))) texture(g, `hull_${k}`, x * T, y * T, T, T);
    // Contact shadow where the wall meets the hull above and beside it.
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        if (isHull(cell(x, y))) continue;
        g.fillStyle = `rgba(${DEEP[w]},.32)`;
        if (isHull(cell(x, y - 1))) { g.fillRect(x * T, y * T, T, 10); g.fillRect(x * T, y * T, T, 5); }
        if (isHull(cell(x - 1, y))) g.fillRect(x * T, y * T, 6, T);
        if (isHull(cell(x + 1, y))) g.fillRect(x * T + T - 6, y * T, 6, T);
      }
    }
    tint(g, shade, DEEP[w]);
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        if (!isHull(cell(x, y))) continue;
        const px = x * T, py = y * T, side = art.index[`side_${k}`], top = art.index[`top_${k}`].h;
        if (!isHull(cell(x - 1, y))) texture(g, `side_${k}`, px, py, side.w, T, 0, py);
        if (!isHull(cell(x + 1, y))) { g.save(); g.translate(px + T, 0); g.scale(-1, 1); texture(g, `side_${k}`, 0, py, side.w, T, 0, py); g.restore(); }
        if (!isHull(cell(x, y + 1))) texture(g, `low_${k}`, px, py + T - 8, T, 8, px, 0);
        if (!isHull(cell(x, y - 1))) texture(g, `top_${k}`, px, py, T, top, px, 0);
      }
    }
    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const c = cell(x, y);
        if (c !== '=' && c !== '%') continue;
        const mask = (cell(x, y - 1) === c) + 2 * (cell(x + 1, y) === c) + 4 * (cell(x, y + 1) === c) + 8 * (cell(x - 1, y) === c);
        const solid = (c === '=') === (w === STATION);
        sprite(g, `${c === '=' ? 'steel' : 'flesh'}${solid ? '' : '_ghost'}`, mask, x * T, y * T);
      }
    }
  }

  // The hull goes dark away from any open space.
  function depthShade() {
    const depth = cells.map((c) => (isHull(c) ? 9 : 0));
    for (let pass = 0; pass < 6; pass++) {
      for (let y = 0; y < H; y++) {
        for (let x = 0; x < W; x++) {
          if (!depth[y * W + x]) continue;
          let near = 9;
          for (const [dx, dy, d] of [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, 1.4], [-1, 1, 1.4], [1, -1, 1.4], [-1, -1, 1.4]]) {
            const q = x + dx, r = y + dy;
            if (q >= 0 && r >= 0 && q < W && r < H) near = Math.min(near, depth[r * W + q] + d);
          }
          depth[y * W + x] = near;
        }
      }
    }
    const at = (x, y) => depth[Math.min(H - 1, Math.max(0, y)) * W + Math.min(W - 1, Math.max(0, x))];
    const shade = new Uint8Array(VW * VH);
    for (let y = 0; y < VH; y++) {
      for (let x = 0; x < VW; x++) {
        if (!depth[(y >> 5) * W + (x >> 5)]) continue;
        const u = x / T - 0.5, v = y / T - 0.5, i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j;
        const d = (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b;
        const grain = BAYER[((y >> 1) & 3) * 4 + ((x >> 1) & 3)] / 16;
        shade[y * VW + x] = Math.min(0.94, Math.floor(Math.max(0, (d - 0.55) * 0.42) * 8 + grain) / 8) * 255;
      }
    }
    return shade;
  }

  function tint(g, shade, [r, gr, b]) {
    const img = g.getImageData(0, 0, VW, VH), d = img.data;
    for (let i = 0; i < shade.length; i++) {
      const k = shade[i] / 255;
      if (!k) continue;
      d[i * 4] += (r - d[i * 4]) * k;
      d[i * 4 + 1] += (gr - d[i * 4 + 1]) * k;
      d[i * 4 + 2] += (b - d[i * 4 + 2]) * k;
    }
    g.putImageData(img, 0, 0);
  }

  function findPorthole() {
    porthole = null;
    let best = -Infinity;
    for (let y = 1; y < H - 6; y++) {
      for (let x = 1; x < W - 9; x++) {
        let clear = true;
        for (let j = 0; clear && j < 5; j++) for (let i = 0; i < 8; i++) if (cell(x + i, y + j) !== '.') { clear = false; break; }
        const score = -Math.abs(x + 4 - W / 2) - y * 0.5;
        if (clear && score > best) { best = score; porthole = { cx: x, cy: y, x: x * T + 4, y: y * T + 4 }; }
      }
    }
  }

  // Set dressing. Each piece stands in the same place in both worlds.
  function furnish() {
    props = [];
    const taken = [];
    const inWindow = (x, y) => porthole && x >= porthole.cx - 1 && x <= porthole.cx + 8 && y >= porthole.cy - 1 && y <= porthole.cy + 5;
    const special = (x, y) => { for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) if (!'.#c'.includes(cell(x + i, y + j))) return true; return false; };
    const free = (x, gap) => taken.every(([q, r]) => Math.abs(q - x) >= gap || r !== 'floor');
    const spots = [];
    for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) if (cell(x, y) === '.') spots.push([x, y]);
    const order = spots.map(([x, y]) => [noise(x, y, 77), x, y]).sort((a, b) => a[0] - b[0]);
    const chained = cells.flatMap((c, i) => (c === '*' && !isHull(cell(i % W, Math.floor(i / W) + 1)) ? [i % W - 1, i % W, i % W + 1] : []));
    const candleX = cells.indexOf('*') % W;
    const count = { crew: 0, desk: 0, lamp: 0, hang: 0 };
    for (const [n, x, y] of order) {
      const floor = cell(x, y + 1) === '#' && cell(x - 1, y + 1) === '#' && cell(x + 1, y + 1) === '#';
      if (!floor || special(x, y) || cell(x, y - 1) !== '.' || !free(x, 3)) continue;
      const kind = count.crew < 3 && (count.desk >= 1 || n < 0.5) ? 'crew' : count.desk < 2 ? 'desk' : null;
      if (!kind) break;
      count[kind]++;
      taken.push([x, 'floor']);
      props.push({ kind, x: x * T + 16, y: (y + 1) * T, face: kind === 'crew' && candleX < x ? -1 : 1, beat: Math.floor(n * 97) });
    }
    for (const [n, x, y] of order) {
      if (cell(x, y - 1) !== '#' || special(x, y) || cell(x, y + 1) !== '.' || cell(x, y + 2) !== '.' || cell(x - 1, y) !== '.' || cell(x + 1, y) !== '.' || chained.includes(x) || inWindow(x, y) || inWindow(x, y + 2)) continue;
      if (props.some((p) => p.up && Math.abs(p.x - x * T - 16) < T * 3)) continue;
      const kind = count.lamp <= count.hang ? 'lamp' : 'hang';
      if (count[kind] >= 3) break;
      count[kind]++;
      props.push({ kind, up: true, x: x * T + 16, y: y * T, face: 1, beat: Math.floor(n * 97) });
    }
  }

  function findGates() {
    gates = [];
    for (let x = 0; x < W; x++) {
      for (let y = 0; y < H; y++) {
        const c = cell(x, y);
        if ((c !== 'A' && c !== 'B') || cell(x, y - 1) === c) continue;
        let n = 1;
        while (cell(x, y + n) === c) n++;
        gates.push({ x: x * T, y: y * T, h: n * T, channel: c === 'A' ? 0 : 1 });
      }
    }
  }

  // ── drawing a moment ─────────────────────────────────────────────────────

  const spot = (k) => [(k % W) * T, Math.floor(k / W) * T];
  // Things fixed to the ceiling hang upside down from it.
  const hangs = (x, y) => isHull(cell(x / T, y / T - 1)) && !isHull(cell(x / T, y / T + 1));

  function scene(g, s, w, time) {
    const k = SIDE[w];
    g.globalAlpha = 1;
    g.globalCompositeOperation = 'source-over';
    g.drawImage(statics[w].canvas, 0, 0);
    if (porthole) outside(g, s, w, time);

    for (const p of props) {
      const speed = { crew: 11, desk: 9, lamp: w === STATION ? 7 : 8, hang: 8 }[p.kind];
      // A failing lamp is steady for a while, then stutters.
      const f = p.kind === 'lamp' && w === STATION ? (Math.sin((time + p.beat * 40) * 0.013) > 0.7 ? time / 4 : 0) : time / speed + p.beat;
      sprite(g, `${p.kind}_${k}`, f, p.x, p.y, p.face);
    }
    for (let i = 0; i < cells.length; i++) {
      const c = cells[i];
      if (c !== '^' && c !== '!' && c !== '~' && c !== 'E') continue;
      const [x, y] = spot(i);
      if (c === 'E') {
        const up = hangs(x, y);
        sprite(g, `hatch_${k}`, w === STATION ? (allOut(s) ? 1 + hatch : 0) : time / 9, x + 16, up ? y : y + T, 1, up ? -1 : 1);
      } else if (c !== '~' || w !== STATION) {
        const name = c === '!' ? 'cable' : 'breach', up = !isHull(cell(x / T, y / T + 1));
        const f = c === '!' ? time / 3 : w === STATION ? Math.max(0, ((time / 4) % 40) - 32) : time / 7 + (x / T) * 3;
        sprite(g, `${name}_${c === '~' ? 'r' : k}`, f, x, up ? y + T : y, 1, up ? -1 : 1);
      }
    }
    for (let i = 0; i < s.glyphs; i++) {
      const [x, y] = spot(s.glyph[i]);
      sprite(g, `glyph_${k}`, time / 5, x + 16, y + 16);
      sprite(g, `arrow_${k}`, 0, x + 16, y + 16 + (w === STATION ? 0 : Math.round(Math.sin(time * 0.1) * 2)), 1, s.down);
    }
    for (let i = 0; i < s.plates; i++) {
      const [x, y] = spot(s.plate[i]), up = hangs(x, y);
      sprite(g, `plate_${k}`, pressed(s, x, y) ? 1 : 0, x + 16, up ? y : y + T, 1, up ? -1 : 1);
    }
    for (const d of gates) {
      const lift = Math.round(doorOpen[d.channel] * (d.h - 6));
      g.save();
      g.beginPath();
      g.rect(d.x, d.y, T, d.h);
      g.clip();
      for (let y = 0; y < d.h; y += T) sprite(g, `gate_${k}`, 0, d.x, d.y + y - lift);
      g.restore();
    }
    for (let i = 0; i < s.candles; i++) candle(g, s, i, w, time);
    for (let i = 0; i < s.crates; i++) sprite(g, `crate_${k}`, time / 24 + i * 3, s.crate_x[i] * 2, s.crate_y[i] * 2 + Math.trunc(s.crate_r[i] / 128));
    for (let i = 0; i < s.eyes; i++) watcher(g, s, i, w, time);
    salvager(g, s, w, time);
    motes(g, w, time);
    light(g, s, w, time);
  }

  const allOut = (s) => s.snuffed === (1 << s.candles) - 1;

  function pressed(s, x, y) {
    const on = (bx, by, bw, bh) => bx < x + 24 && x + 8 < bx + bw && by < y + T && y < by + bh;
    if (on(s.x * 2, s.y * 2, 20, 28)) return true;
    for (let i = 0; i < s.crates; i++) if (on(s.crate_x[i] * 2, s.crate_y[i] * 2, 28, 32)) return true;
    return false;
  }

  function outside(g, s, w, time) {
    const { x, y } = porthole, near = s.x / 480 - 0.5;
    g.save();
    g.beginPath();
    g.rect(x + 12, y + 12, 224, 128);
    g.clip();
    if (w === STATION) {
      sprite(g, 'stars', 0, x - 4 - Math.round(near * 6), y);
      sprite(g, 'planet', 0, x + 88 - Math.round(near * 26) - Math.round(time * 0.004) % 30, y + 34);
    } else {
      const t = time % 520;
      const lid = t < 4 || t > 24 ? 0 : t < 8 || t > 20 ? 1 : t < 11 || t > 17 ? 2 : 3;
      sprite(g, 'visitor', lid, x + 12, y + 12);
      if (lid < 2) {
        const dx = s.x * 2 - (x + 124), dy = s.y * 2 - (y + 76), d = Math.hypot(dx, dy) || 1;
        g.beginPath();
        g.rect(x + 12, y + 12 + (lid ? 40 : 24), 224, lid ? 48 : 84);
        g.clip();
        sprite(g, 'pupil', 0, x + 124 + (dx / d) * 16, y + 76 + (dy / d) * 7);
      }
    }
    g.restore();
    sprite(g, `frame_${SIDE[w]}`, 0, x, y);
  }

  function candle(g, s, i, w, time) {
    const [x, y] = spot(s.candle[i]), up = hangs(x, y), k = SIDE[w];
    if (!up && !isHull(cell(x / T, y / T + 1))) {
      let top = y / T;
      while (!isHull(cell(x / T, top - 1))) top--;
      for (const dx of [5, 27]) for (let cy = top * T; cy < y + T; cy += 16) sprite(g, `chain_${k}`, 0, x + dx, cy);
      sprite(g, `tray_${k}`, 0, x + 16, y + T - 1);
    }
    const name = w === STATION ? 'candle_s' : (s.snuffed >> i) & 1 ? 'candle_out' : 'candle_lit';
    sprite(g, name, time / 6 + i * 3, x + 16, up ? y : y + T, 1, up ? -1 : 1);
  }

  function watcher(g, s, i, w, time) {
    const [x, y] = spot(s.eye[i]), right = cells[s.eye[i]] === '>', dir = right ? 1 : -1;
    if (w !== STATION) {
      const from = right ? x + T : x, end = s.eye_end[i] * 2, lo = Math.min(from, end), len = Math.abs(end - from);
      g.fillStyle = '#ffd76a';
      g.globalAlpha = 0.13;
      g.fillRect(lo, y + 6, len, 20);
      g.globalAlpha = 0.2 + Math.sin(time * 0.17) * 0.05;
      g.fillRect(lo, y + 11, len, 10);
      g.globalAlpha = 0.95;
      g.fillStyle = '#fff3c4';
      g.fillRect(lo, y + 15, len, 2);
      // Dust, carried along the gaze
      for (let k = 0; k < len / 14; k++) {
        const q = (noise(k, i, 8) * len + time * (0.6 + noise(k, i, 9))) % len;
        g.globalAlpha = 0.3 + noise(k, i, 4) * 0.6;
        g.fillRect(Math.round(from + dir * q), y + 7 + Math.floor(noise(k, i, 5) * 18), 2, 1);
      }
      g.globalAlpha = 1;
    }
    // Eight frames, mostly the open ones.
    const t = Math.floor(time / 7 + i * 13) % 44;
    sprite(g, `eye_${SIDE[w]}`, t >= 41 ? t - 36 : Math.floor(t / 9), x + 16 + dir * 4, y + 16, dir);
  }

  function salvager(g, s, w, time) {
    const k = SIDE[w], x = s.x * 2 + 10 + Math.trunc(s.rx / 128);
    const feet = s.down > 0 ? s.y * 2 + 28 + Math.trunc(s.ry / 128) : s.y * 2 + Math.trunc(s.ry / 128);
    let name = 'idle', f = time / 11;
    if (s.dead) { name = 'die'; f = Math.floor(pose.dead / 4); if (f > 9) return; }
    else if (!s.grounded) { const rise = -s.vy * s.down; name = rise > 60 ? 'jump' : 'fall'; f = name === 'jump' ? (rise > 700 ? 0 : 1) : time / 6; }
    else if (pose.push > 0) { name = 'push'; f = pose.travel / 5; }
    else if (Math.abs(s.vx) > 80) { name = 'run'; f = pose.travel / 4.2; }
    else if (pose.land < 9) { name = 'land'; f = Math.floor(pose.land / 3); }
    sprite(g, `${name}_${k}`, f, x, feet, s.facing, s.down);
  }

  function motes(g, w, time) {
    for (let i = 0; i < 54; i++) {
      const drift = (time * (0.08 + noise(i, 3) * 0.3)) % VH, big = noise(i, 6) > 0.7 ? 2 : 1;
      const y = w === STATION ? (noise(i, 1) * VH + drift * 0.6) % VH : (noise(i, 1) * VH - drift * 1.6 + VH * 2) % VH;
      g.fillStyle = w === STATION ? '#a9c8c2' : i % 3 ? '#e8742c' : '#ffd07a';
      g.globalAlpha = (0.12 + noise(i, 4) * 0.4) * (w === STATION ? 0.7 : 0.6 + 0.4 * Math.sin(time * 0.09 + i));
      g.fillRect(Math.floor(noise(i, 2) * VW + Math.sin(time * 0.01 + i) * 14), Math.floor(y), big, big);
    }
    g.globalAlpha = 1;
  }

  function light(g, s, w, time) {
    const l = lights, flick = Math.floor(time / 5) % 3;
    l.globalCompositeOperation = 'source-over';
    l.clearRect(0, 0, VW, VH);
    l.fillStyle = w === STATION ? 'rgba(4,9,16,.3)' : 'rgba(16,2,6,.28)';
    l.fillRect(0, 0, VW, VH);
    l.globalCompositeOperation = 'destination-out';
    const open = (x, y, r, a = 1) => l.drawImage(glow(r, [0, 0, 0], a), Math.round(x - r), Math.round(y - r));
    const add = [];
    const warm = (x, y, r, color, a) => add.push([glow(r, color, a), Math.round(x - r), Math.round(y - r)]);

    if (!s.dead) {
      open(s.x * 2 + 10 + s.facing * 26, s.y * 2 + 10, 170);
      warm(s.x * 2 + 10 + s.facing * 34, s.y * 2 + 10, 90, w === STATION ? [120, 200, 210] : [255, 150, 60], 0.12);
    }
    cells.forEach((c, i) => {
      const [x, y] = spot(i);
      if (c === 'E') {
        open(x + 16, y + 16, 100);
        if (w === STATION) warm(x + 16, y + 8, 80 + hatch * 8, allOut(s) ? [190, 255, 215] : [255, 70, 40], allOut(s) ? 0.2 + hatch * 0.05 : 0.14);
      }
      if (c === '!' && w === STATION && (time >> 2) % 3) { open(x + 16, y + 16, 60, 0.6); warm(x + 16, y + 16, 60, [90, 210, 255], 0.13); }
      if (c === '^') open(x + 16, y + 16, 48, 0.35);
    });
    for (let i = 0; i < s.glyphs; i++) {
      const [x, y] = spot(s.glyph[i]);
      open(x + 16, y + 16, 80, w === STATION ? 0.5 : 1);
      if (w !== STATION) warm(x + 16, y + 16, 90, [255, 120, 30], 0.34);
    }
    for (let i = 0; i < s.crates; i++) open(s.crate_x[i] * 2 + 14, s.crate_y[i] * 2 + 16, 54, 0.7);
    for (let i = 0; i < s.plates; i++) { const [x, y] = spot(s.plate[i]); open(x + 16, y + 16, 50, 0.8); warm(x + 16, y + 16, 40, [255, 180, 70], 0.14); }
    for (let i = 0; i < s.candles; i++) {
      const [x, y] = spot(s.candle[i]);
      if (w === STATION || (s.snuffed >> i) & 1) { open(x + 16, y + 16, 50, 0.7); continue; }
      open(x + 16, y + 8, 150);
      warm(x + 16, y + 6, 124 + flick * 4, [255, 140, 50], 0.42);
      warm(x + 16, y + 2, 40, [255, 220, 140], 0.4);
    }
    for (const p of props) {
      if (p.kind === 'desk') { open(p.x, p.y - 34, 56, 0.8); warm(p.x, p.y - 36, 54, w === STATION ? [50, 190, 200] : [230, 80, 30], 0.2); }
      if (p.kind === 'lamp') { open(p.x, p.y + 40, 96, 0.9); warm(p.x, p.y + (w === STATION ? 26 : 38), 84, w === STATION ? [170, 235, 225] : [255, 150, 50], 0.2); }
      if (p.kind === 'crew') open(p.x, p.y - 24, 50, 0.6);
    }
    if (w !== STATION) for (let i = 0; i < s.eyes; i++) { const [x, y] = spot(s.eye[i]); open(x + 16, y + 16, 90); warm(x + 16, y + 16, 80, [255, 190, 80], 0.25); }
    if (porthole) { open(porthole.x + 124, porthole.y + 76, 180, 0.75); warm(porthole.x + 124, porthole.y + 76, 170, w === STATION ? [80, 170, 170] : [220, 70, 20], 0.14); }
    g.drawImage(l.canvas, 0, 0);
    g.globalCompositeOperation = 'lighter';
    for (const [c, x, y] of add) g.drawImage(c, x, y);
    g.globalCompositeOperation = 'source-over';
  }

  // ── effects ──────────────────────────────────────────────────────────────

  function burst(x, y, colors, n, speed, lift = 0) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.3, v = Math.random() * speed * 2;
      particles.push({ x: x * 2, y: y * 2, vx: Math.cos(a) * v, vy: Math.sin(a) * v - lift * 2, life: 20 + Math.random() * 25, color: colors[i % colors.length] });
    }
  }

  function tick(s) {
    if (wipe && (wipe.r += 10 + wipe.r * 0.085) > 1240) wipe = null;
    shake *= 0.85;
    particles = particles.filter((q) => {
      q.x += q.vx;
      q.y += q.vy;
      q.vy += 0.06;
      return --q.life > 0;
    });
    const x = s.x * 2 + s.rx / 128;
    if (pose.x >= 0 && Math.abs(x - pose.x) < 20) pose.travel += Math.abs(x - pose.x);
    pose.x = x;
    if (!s.grounded) { pose.air++; pose.land = 99; } else { if (pose.air > 6) pose.land = 0; pose.air = 0; pose.land++; }
    // Pushing moves less than a pixel a step, so its flag flickers.
    pose.push = s.pushing ? 8 : Math.max(0, pose.push - 1);
    pose.dead = s.dead ? pose.dead + 1 : 0;
    for (const c of [0, 1]) doorOpen[c] += Math.sign(((s.open >> c) & 1) - doorOpen[c]) * Math.min(0.09, Math.abs(((s.open >> c) & 1) - doorOpen[c]));
    hatch = allOut(s) && !s.world ? Math.min(5, hatch + 0.25) : 0;
  }

  function draw(s, time) {
    if (!builtFor) return;
    scene(scenes[s.world], s, s.world, time);
    frame.drawImage(scenes[s.world].canvas, 0, 0);
    if (wipe) {
      const other = 1 - s.world;
      scene(scenes[other], s, other, time);
      frame.drawImage(scenes[other].canvas, 0, 0);
      const edge = (a) => wipe.r + Math.sin(a * 9 + wipe.r * 0.025) * 11 + Math.sin(a * 5 - time * 0.2) * 9;
      frame.save();
      frame.beginPath();
      for (let i = 0; i <= 90; i++) {
        const a = (i / 90) * Math.PI * 2;
        frame.lineTo(wipe.x + Math.cos(a) * edge(a), wipe.y + Math.sin(a) * edge(a));
      }
      frame.clip();
      frame.drawImage(scenes[s.world].canvas, 0, 0);
      frame.restore();
      // The seam between the worlds burns.
      const hot = s.world === STATION ? ['#ffffff', '#9ff0ea', '#3f9aa6'] : ['#fff6cf', '#ffb03c', '#c8401c'];
      const n = Math.ceil(wipe.r * 2.4);
      for (let i = 0; i < n; i++) {
        const a = (i / n) * Math.PI * 2, j = noise(i, time, 3), r = edge(a) + (j - 0.7) * 16, size = j > 0.75 ? 4 : j > 0.4 ? 3 : 2;
        frame.fillStyle = hot[j > 0.6 ? 0 : j > 0.3 ? 1 : 2];
        frame.fillRect(Math.round(wipe.x + Math.cos(a) * r), Math.round(wipe.y + Math.sin(a) * r), size, size);
      }
    }
    for (const q of particles) { const n = q.life > 25 ? 3 : 2; frame.fillStyle = q.color; frame.fillRect(Math.round(q.x), Math.round(q.y), n, n); }
    // Doubled without smoothing, then scaled to the window by the browser: every pixel stays the
    // same size, whatever the window's.
    const ox = Math.round((Math.random() - 0.5) * shake) * 4, oy = Math.round((Math.random() - 0.5) * shake) * 4;
    out.imageSmoothingEnabled = false;
    out.drawImage(frame.canvas, ox, oy, VW * 2, VH * 2);
  }

  function settle() { wipe = null; particles = []; }

  return {
    build,
    tick,
    draw,
    settle,
    cross: (s) => { wipe = { x: s.x * 2 + 10, y: s.y * 2 + 14, r: 8 }; },
    shake: (n) => { shake = n; },
    burst,
  };
}
