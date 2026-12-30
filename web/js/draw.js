// Draws a state. Both worlds are always drawable, so crossing can wipe from one to the other.
import { W, H } from './game.js';

const T = 16, VW = W * T, VH = H * T;
const STATION = 0;

const PALETTE = [
  { deep: '#080d10', back: '#111b20', seam: '#0c1418', rib: '#1a282e', hull: '#2f444b', hullIn: '#1d2b31', lip: '#8fb0ae', shade: '#0a1013', dark: 'rgba(3,7,10,' },
  { deep: '#120405', back: '#260b0d', seam: '#1b0709', rib: '#35110f', hull: '#4d1c18', hullIn: '#310f0f', lip: '#c2664a', shade: '#120405', dark: 'rgba(14,2,4,' },
];

const noise = (x, y, k = 0) => {
  let h = Math.imul(x + 11, 374761393) ^ Math.imul(y + 7, 668265263) ^ Math.imul(k + 3, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1103515245);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};

function layer() {
  const c = document.createElement('canvas');
  c.width = VW;
  c.height = VH;
  const g = c.getContext('2d');
  g.imageSmoothingEnabled = false;
  return g;
}

export function makeView(canvas) {
  const out = canvas.getContext('2d');
  out.imageSmoothingEnabled = false;
  const scenes = [layer(), layer()], lights = layer();
  const statics = [layer(), layer()];
  let cells = [], particles = [], wipe = null, shake = 0, builtFor = null;

  const cell = (x, y) => (x < 0 || y < 0 || x >= W || y >= H ? '#' : cells[y * W + x]);
  const isHull = (c) => c === '#' || c === '<' || c === '>';

  // ── the parts of a room that never move ──────────────────────────────────

  function build(room) {
    cells = room.cells;
    builtFor = room;
    particles = [];
    wipe = null;
    for (const w of [0, 1]) buildWorld(statics[w], w);
  }

  function buildWorld(g, w) {
    const p = PALETTE[w];
    g.fillStyle = p.back;
    g.fillRect(0, 0, VW, VH);
    for (let y = 0; y < VH; y += 32) {
      for (let x = 0; x < VW; x += 48) {
        const n = noise(x, y, w);
        g.fillStyle = p.seam;
        g.fillRect(x, y, 48, 1);
        g.fillRect(x + (y % 64 ? 24 : 0), y, 1, 32);
        if (n > 0.72) { g.fillStyle = p.rib; g.fillRect(x + 6, y + 8, 30, 2); g.fillRect(x + 6, y + 12, 22, 2); }
        if (n < 0.12) { g.fillStyle = p.seam; g.fillRect(x + 10, y + 6, 16, 18); }
      }
    }
    window_(g, w);
    if (w === STATION) pipes(g, p); else ribs(g, p);

    for (let y = 0; y < H; y++) {
      for (let x = 0; x < W; x++) {
        const c = cell(x, y);
        if (isHull(c)) hull(g, x, y, w);
        else if (c === '=') w === STATION ? bulkhead(g, x, y) : ghost(g, x, y, '=', '#8b4a3a');
        else if (c === '%') w === STATION ? ghost(g, x, y, '%', '#5d7a7c') : growth(g, x, y);
      }
    }
  }

  // A long porthole. Outside the Station, a planet; during the Rite, something looks back.
  function window_(g, w) {
    let best = null;
    for (let y = 1; y < H - 6; y++) {
      for (let x = 1; x < W - 9; x++) {
        let clear = true;
        for (let j = 0; clear && j < 5; j++) for (let i = 0; i < 8; i++) if (cell(x + i, y + j) !== '.') { clear = false; break; }
        const score = clear ? -Math.abs(x + 4 - W / 2) - y * 0.5 : -Infinity;
        if (clear && (!best || score > best.score)) best = { x, y, score };
      }
    }
    if (!best) return;
    const x = best.x * T + 8, y = best.y * T + 8, ww = 7 * T, hh = 4 * T;
    g.fillStyle = PALETTE[w].rib;
    g.fillRect(x - 4, y - 4, ww + 8, hh + 8);
    g.save();
    g.beginPath();
    g.rect(x, y, ww, hh);
    g.clip();
    g.fillStyle = w === STATION ? '#03060a' : '#0a0102';
    g.fillRect(x, y, ww, hh);
    for (let i = 0; i < 46; i++) {
      g.fillStyle = w === STATION ? (i % 5 ? '#4d6570' : '#c4d6d4') : '#5c1f1a';
      g.fillRect(x + Math.floor(noise(i, 1) * ww), y + Math.floor(noise(i, 2) * hh), 1, 1);
    }
    const cx = x + ww * 0.62, cy = y + hh * (w === STATION ? 0.95 : 0.5);
    if (w === STATION) {
      disc(g, cx, cy, 40, '#17303a');
      disc(g, cx - 3, cy - 4, 36, '#22464d');
      disc(g, cx + 9, cy + 6, 38, '#0c1b22');
    } else {
      for (let r = 34; r > 0; r -= 2) {
        g.fillStyle = r > 24 ? '#3d100e' : r > 12 ? '#8c3a1c' : r > 10 ? '#d8842f' : '#050000';
        g.beginPath();
        g.ellipse(cx, cy, r * 1.25, r * 0.72, 0, 0, 7);
        g.fill();
      }
      g.fillStyle = '#050000';
      g.fillRect(cx - 2, cy - 14, 4, 28);
    }
    g.restore();
    g.fillStyle = PALETTE[w].rib;
    g.fillRect(x + ww / 2 - 2, y, 3, hh);
  }

  function disc(g, x, y, r, color) {
    g.fillStyle = color;
    g.beginPath();
    g.arc(x, y, r, 0, 7);
    g.fill();
  }

  function pipes(g, p) {
    for (let i = 0; i < 3; i++) {
      const y = 22 + Math.floor(noise(i, 40) * 150);
      g.fillStyle = p.rib;
      g.fillRect(0, y, VW, 3);
      g.fillStyle = p.seam;
      g.fillRect(0, y + 3, VW, 1);
      for (let x = 20; x < VW; x += 74) { g.fillStyle = p.hull; g.fillRect(x, y - 1, 4, 6); }
    }
  }

  function ribs(g, p) {
    g.strokeStyle = p.rib;
    g.lineWidth = 3;
    for (let x = 30; x < VW; x += 60) {
      g.beginPath();
      g.moveTo(x, 0);
      g.quadraticCurveTo(x + 26, VH / 2, x - 4, VH);
      g.stroke();
    }
  }

  function hull(g, x, y, w) {
    const p = PALETTE[w], px = x * T, py = y * T;
    const open = (dx, dy) => !isHull(cell(x + dx, y + dy));
    const edge = open(0, -1) || open(0, 1) || open(-1, 0) || open(1, 0);
    g.fillStyle = edge ? p.hull : p.hullIn;
    g.fillRect(px, py, T, T);
    if (noise(x, y, 5) > 0.6) { g.fillStyle = p.shade; g.fillRect(px + 3, py + 5, 9, 1); g.fillRect(px + 3, py + 10, 6, 1); }
    if (edge && w === STATION) { g.fillStyle = p.shade; g.fillRect(px + 2, py + 13, 1, 1); g.fillRect(px + 13, py + 13, 1, 1); }
    if (w !== STATION && noise(x, y, 9) > 0.55) {
      g.fillStyle = '#57201b';
      g.fillRect(px + Math.floor(noise(x, y, 1) * 10), py + 3, 2, 11);
    }
    g.fillStyle = p.lip;
    if (open(0, -1)) g.fillRect(px, py, T, 2);
    g.globalAlpha = 0.45;
    if (open(0, 1)) g.fillRect(px, py + T - 1, T, 1);
    if (open(-1, 0)) g.fillRect(px, py, 1, T);
    if (open(1, 0)) g.fillRect(px + T - 1, py, 1, T);
    g.globalAlpha = 1;
  }

  function bulkhead(g, x, y) {
    const px = x * T, py = y * T;
    g.fillStyle = '#3d5557';
    g.fillRect(px, py, T, T);
    g.fillStyle = '#5b7a7a';
    g.fillRect(px + 1, py + 1, T - 2, T - 2);
    g.fillStyle = '#486365';
    g.fillRect(px + 3, py + 3, T - 6, T - 6);
    g.fillStyle = '#d29a3f';
    for (let i = 0; i < 3; i++) g.fillRect(px + 4 + i * 3, py + 6 + (2 - i), 2, 2);
    g.fillStyle = '#9dbab5';
    if (cell(x, y - 1) !== '=') g.fillRect(px, py, T, 2);
  }

  function growth(g, x, y) {
    const px = x * T, py = y * T;
    g.fillStyle = '#7a3128';
    g.fillRect(px, py, T, T);
    for (let i = 0; i < 5; i++) {
      g.fillStyle = i % 2 ? '#a8513c' : '#5a1f1c';
      g.fillRect(px + Math.floor(noise(x, y, i) * 12), py + Math.floor(noise(y, x, i) * 12), 4, 3);
    }
    g.fillStyle = '#e0cfa6';
    g.fillRect(px + 2, py + 3 + Math.floor(noise(x, y, 8) * 8), 11, 2);
    if (cell(x, y - 1) !== '%') g.fillRect(px, py, T, 2);
  }

  // Where the other world has something solid, this one shows its outline.
  function ghost(g, x, y, kind, color) {
    const px = x * T, py = y * T;
    g.fillStyle = color;
    g.globalAlpha = 0.7;
    for (let i = 0; i < T; i += 4) {
      if (cell(x, y - 1) !== kind) g.fillRect(px + i, py, 2, 1);
      if (cell(x, y + 1) !== kind) g.fillRect(px + i, py + T - 1, 2, 1);
      if (cell(x - 1, y) !== kind) g.fillRect(px, py + i, 1, 2);
      if (cell(x + 1, y) !== kind) g.fillRect(px + T - 1, py + i, 1, 2);
    }
    g.globalAlpha = 0.12;
    g.fillRect(px, py, T, T);
    g.globalAlpha = 1;
  }

  // ── things that move ─────────────────────────────────────────────────────

  function scene(g, s, w, time) {
    const p = PALETTE[w];
    g.globalAlpha = 1;
    g.globalCompositeOperation = 'source-over';
    g.drawImage(statics[w].canvas, 0, 0);

    for (let k = 0; k < cells.length; k++) {
      const c = cells[k], x = (k % W) * T, y = Math.floor(k / W) * T;
      if (c === '^') breach(g, x, y, w, time);
      else if (c === '!') cable(g, x, y, w, time);
      else if (c === '~') tendril(g, x, y, w, time);
      else if (c === 'E') exit(g, x, y, w, s, time);
    }
    for (let i = 0; i < s.plates; i++) plate(g, s.plate[i], w, s.open !== 0);
    for (let i = 0; i < s.doors; i++) door(g, s.door[i], w, s.open);
    for (let i = 0; i < s.glyphs; i++) glyph(g, s.glyph[i], w, s, time);
    for (let i = 0; i < s.candles; i++) candle(g, s.candle[i], w, (s.snuffed >> i) & 1, s.down, time + i * 9);
    for (let i = 0; i < s.crates; i++) crate(g, s.crate_x[i], s.crate_y[i], w);
    for (let i = 0; i < s.eyes; i++) watcher(g, s, i, w, time);
    if (!s.dead) player(g, s, w, time);

    // Dust settles in the Station. In the Rite, ash rises.
    g.fillStyle = w === STATION ? '#8fa9a8' : '#e08a4a';
    for (let i = 0; i < 34; i++) {
      const drift = (time * (0.05 + noise(i, 3) * 0.12)) % VH;
      const y = w === STATION ? (noise(i, 1) * VH + drift) % VH : (noise(i, 1) * VH - drift + VH) % VH;
      g.globalAlpha = 0.15 + noise(i, 4) * 0.3;
      g.fillRect(Math.floor(noise(i, 2) * VW + Math.sin(time * 0.01 + i) * 6), Math.floor(y), 1, 1);
    }
    g.globalAlpha = 1;
    light(g, s, w, time, p);
  }

  function light(g, s, w, time, p) {
    const l = lights;
    l.globalCompositeOperation = 'source-over';
    l.clearRect(0, 0, VW, VH);
    l.fillStyle = `${p.dark}${w === STATION ? 0.4 : 0.42})`;
    l.fillRect(0, 0, VW, VH);
    l.globalCompositeOperation = 'destination-out';
    const glow = (x, y, r, a = 1) => {
      const grad = l.createRadialGradient(x, y, 0, x, y, r);
      grad.addColorStop(0, `rgba(0,0,0,${a})`);
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      l.fillStyle = grad;
      l.fillRect(x - r, y - r, r * 2, r * 2);
    };
    const flick = Math.sin(time * 0.21) * 2 + Math.sin(time * 0.13) * 2;
    glow(s.x + 5 + s.facing * 18, s.y + 6, 92);
    cells.forEach((c, k) => { if (c === 'E') glow((k % W) * T + 8, Math.floor(k / W) * T + 8, 44, 0.9); });
    for (let i = 0; i < s.glyphs; i++) glow((s.glyph[i] % W) * T + 8, Math.floor(s.glyph[i] / W) * T + 8, 36, 0.8);
    for (let i = 0; i < s.crates; i++) glow(s.crate_x[i] + 7, s.crate_y[i] + 8, 26, 0.6);
    for (let i = 0; i < s.candles; i++) {
      if (!((s.snuffed >> i) & 1)) glow((s.candle[i] % W) * T + 8, Math.floor(s.candle[i] / W) * T + 8, w ? 74 + flick : 26, w ? 1 : 0.6);
    }
    g.drawImage(l.canvas, 0, 0);
    if (w === STATION) return;
    g.globalCompositeOperation = 'lighter';
    for (let i = 0; i < s.candles; i++) {
      if ((s.snuffed >> i) & 1) continue;
      const x = (s.candle[i] % W) * T + 8, y = Math.floor(s.candle[i] / W) * T + 6, r = 46 + flick;
      const grad = g.createRadialGradient(x, y, 0, x, y, r);
      grad.addColorStop(0, 'rgba(255,170,70,.34)');
      grad.addColorStop(1, 'rgba(255,120,30,0)');
      g.fillStyle = grad;
      g.fillRect(x - r, y - r, r * 2, r * 2);
    }
    g.globalCompositeOperation = 'source-over';
  }

  function breach(g, x, y, w, time) {
    // The points lean away from whichever surface they grow on.
    const up = isHull(cell(x / T, y / T + 1)) || cell(x / T, y / T + 1) === '^';
    for (let i = 0; i < 4; i++) {
      const h = 7 + Math.floor(noise(x, y, i) * 7) + (Math.sin(time * 0.08 + x + i * 2) > 0.4 ? 1 : 0);
      g.fillStyle = w === STATION ? '#9fc4c2' : '#e0cfa6';
      const px = x + i * 4;
      for (let k = 0; k < h; k += 2) {
        const wide = Math.max(1, Math.round(4 * (1 - k / h)));
        g.fillRect(px + Math.floor((4 - wide) / 2), up ? y + T - k - 2 : y + k, wide, 2);
      }
    }
  }

  function cable(g, x, y, w, time) {
    const onFloor = isHull(cell(x / T, y / T + 1));
    const base = onFloor ? y + 13 : y;
    g.fillStyle = w === STATION ? '#2d3d42' : '#4a1c19';
    g.fillRect(x, base, T, 3);
    if (w !== STATION) return;
    const beat = Math.floor(time / 3);
    let px = x, py = y + 8;
    for (let i = 0; i < 8; i++) {
      const ny = y + 3 + Math.floor(noise(x + i, beat, 2) * 10);
      g.fillStyle = noise(i, beat) > 0.5 ? '#f3f0c9' : '#7fd4dc';
      g.fillRect(px, Math.min(py, ny), 1, Math.abs(ny - py) + 1);
      g.fillRect(px, ny, 2, 1);
      px += 2;
      py = ny;
    }
  }

  function tendril(g, x, y, w, time) {
    if (w === STATION) return;
    g.fillStyle = '#c0563a';
    for (let i = 0; i < 3; i++) {
      for (let k = 0; k < 13; k++) g.fillRect(x + 3 + i * 5 + Math.round(Math.sin(time * 0.06 + k * 0.4 + i) * k * 0.2), y + T - k, 2, 1);
    }
  }

  function exit(g, x, y, w, s, time) {
    const ready = s.snuffed === (1 << s.candles) - 1;
    // On an inverted floor the hatch still sits against the hull.
    const hang = isHull(cell(x / T, y / T - 1)) && !isHull(cell(x / T, y / T + 1));
    const top = hang ? y : y - 8;
    g.fillStyle = w === STATION ? '#2b3e44' : '#43181a';
    g.fillRect(x - 4, top, 24, 24);
    g.fillStyle = w === STATION ? '#0b1114' : '#0d0203';
    g.fillRect(x - 1, top + 3, 18, 21);
    if (w !== STATION) {
      g.fillStyle = '#7a3128';
      for (let i = 0; i < 4; i++) g.fillRect(x + i * 4, top + 3, 2, 21);
      return;
    }
    if (ready) {
      g.fillStyle = '#e9dfc4';
      g.globalAlpha = 0.75 + Math.sin(time * 0.08) * 0.2;
      g.fillRect(x + 1, top + 5, 14, 19);
      g.globalAlpha = 1;
    } else {
      g.fillStyle = '#3d5557';
      g.fillRect(x + 7, top + 3, 2, 21);
    }
    g.fillStyle = ready ? '#8fd6a0' : '#c8513b';
    g.fillRect(x + 6, top + 1, 4, 1);
  }

  const onCeiling = (x, y) => isHull(cell(x / T, y / T - 1));

  function plate(g, spot, w, open) {
    const x = (spot % W) * T, y = Math.floor(spot / W) * T, up = onCeiling(x, y);
    g.fillStyle = w === STATION ? '#d29a3f' : '#e0a35a';
    const h = open ? 1 : 3;
    g.fillRect(x + 2, up ? y : y + T - h, 12, h);
  }

  function door(g, spot, w, open) {
    const x = (spot % W) * T, y = Math.floor(spot / W) * T;
    const mine = open & (cells[spot] === 'A' ? 1 : 2);
    g.fillStyle = w === STATION ? '#d29a3f' : '#e0a35a';
    if (mine) { g.globalAlpha = 0.35; g.fillRect(x + 3, y, 1, T); g.fillRect(x + 12, y, 1, T); g.globalAlpha = 1; return; }
    g.fillRect(x + 3, y, 10, T);
    g.fillStyle = w === STATION ? '#4d3a1d' : '#5a2417';
    g.fillRect(x + 5, y, 6, T);
    g.fillStyle = w === STATION ? '#8a6830' : '#96502f';
    g.fillRect(x + 7, y + 2, 2, 12);
  }

  function glyph(g, spot, w, s, time) {
    const x = (spot % W) * T + 8, y = Math.floor(spot / W) * T + 8;
    g.save();
    g.translate(x, y);
    g.globalAlpha = w === STATION ? 0.45 : 1;
    g.strokeStyle = w === STATION ? '#5d7a7c' : '#ffbe5c';
    g.lineWidth = 1;
    g.beginPath();
    g.arc(0, 0, 7, 0, 7);
    g.stroke();
    if (w !== STATION) g.rotate(time * 0.02);
    g.beginPath();
    for (let i = 0; i <= 5; i++) g[i ? 'lineTo' : 'moveTo'](Math.cos(i * 2.513) * 7, Math.sin(i * 2.513) * 7);
    g.stroke();
    g.restore();
    // An arrow for the way things will fall.
    g.fillStyle = w === STATION ? '#5d7a7c' : '#fff1cf';
    for (let k = 0; k < 3; k++) g.fillRect(x - k, y + (s.down > 0 ? k - 2 : 2 - k), k * 2 + 1, 1);
  }

  function candle(g, spot, w, out_, down, time) {
    const x = (spot % W) * T, y = Math.floor(spot / W) * T;
    const flip = onCeiling(x, y) && !isHull(cell(x / T, y / T + 1));
    const bar = (dx, dy, bw, bh) => g.fillRect(x + dx, flip ? y + T - dy - bh : y + dy, bw, bh);
    g.fillStyle = w === STATION ? '#566a6a' : '#e6d9b4';
    bar(5, 9, 6, 7);
    g.fillStyle = w === STATION ? '#43555a' : '#b99f72';
    bar(9, 10, 2, 6);
    bar(4, 14, 8, 2);
    g.fillStyle = '#1a0a08';
    bar(7, 7, 1, 2);
    if (w === STATION || out_) return;
    const sway = Math.round(Math.sin(time * 0.15));
    g.fillStyle = '#ff9a3c';
    bar(6, 3, 4, 4);
    bar(7 + sway, 1, 2, 3);
    g.fillStyle = '#fff1cf';
    bar(7, 4, 2, 3);
  }

  function crate(g, x, y, w) {
    g.fillStyle = w === STATION ? '#8a7350' : '#6e3a28';
    g.fillRect(x, y, 14, 16);
    g.fillStyle = w === STATION ? '#6a563a' : '#4d231b';
    g.fillRect(x + 2, y + 2, 10, 12);
    g.fillStyle = w === STATION ? '#a98f66' : '#96553a';
    g.fillRect(x, y, 14, 1);
    if (w === STATION) {
      g.fillRect(x + 4, y + 7, 6, 2);
    } else {
      g.fillStyle = '#e0cfa6';
      g.fillRect(x + 6, y + 4, 2, 8);
      g.fillRect(x + 4, y + 6, 6, 1);
    }
  }

  function watcher(g, s, i, w, time) {
    const spot = s.eye[i], x = (spot % W) * T, y = Math.floor(spot / W) * T;
    const right = cells[spot] === '>', dir = right ? 1 : -1;
    if (w === STATION) {
      g.fillStyle = '#0a1013';
      g.fillRect(x + 3, y + 3, 10, 10);
      g.fillStyle = '#43595d';
      g.fillRect(x + 5, y + 5, 6, 6);
      g.fillStyle = '#0a1013';
      g.fillRect(x + 7 + dir, y + 7, 2, 2);
      return;
    }
    const from = right ? x + T : x, end = s.eye_end[i], lo = Math.min(from, end), len = Math.abs(end - from);
    g.fillStyle = '#ffe9b0';
    g.globalAlpha = 0.2 + Math.sin(time * 0.17) * 0.05;
    g.fillRect(lo, y + 4, len, 8);
    g.globalAlpha = 0.85;
    g.fillRect(lo, y + 7, len, 2);
    g.globalAlpha = 1;
    disc(g, x + 8, y + 8, 8, '#e6d9b4');
    disc(g, x + 8 + dir * 2, y + 8, 5, '#b2451f');
    g.fillStyle = '#050000';
    g.fillRect(x + 7 + dir * 3, y + 4, 2, 8);
  }

  function player(g, s, w, time) {
    g.save();
    g.translate(s.x + 5, s.y + 7);
    g.scale(s.facing, s.down);
    const run = s.grounded && s.vx !== 0, stride = run ? Math.floor(s.x / 5) & 3 : 0;
    const bob = run ? stride & 1 : Math.sin(time * 0.05) > 0.6 ? 1 : 0;
    const suit = w === STATION ? '#d9d2bd' : '#e6bf92', shade = w === STATION ? '#8d8a7c' : '#8f5a42';
    g.fillStyle = shade;
    g.fillRect(-6, -2 + bob, 3, 6);
    const legs = !s.grounded ? [[-3, 2], [1, 3]] : [[-3, 3], [1, 3]];
    if (run) { legs[0][0] += [0, 1, 2, 1][stride]; legs[1][0] -= [0, 1, 2, 1][stride] - 1; }
    g.fillRect(legs[0][0], 4, 3, legs[0][1]);
    g.fillStyle = suit;
    g.fillRect(legs[1][0], 4, 3, legs[1][1]);
    g.fillRect(-4, -1 + bob, 8, 5);
    g.fillRect(-4, -7 + bob, 8, 7);
    g.fillStyle = '#0a1013';
    g.fillRect(-1, -5 + bob, 5, 4);
    g.fillStyle = w === STATION ? '#7fd4dc' : '#ffbe5c';
    g.fillRect(1, -4 + bob, 3, 2);
    g.fillStyle = shade;
    g.fillRect(s.pushing ? 2 : 0, 0 + bob, s.pushing ? 5 : 3, 2);
    g.restore();
  }

  // ── effects ──────────────────────────────────────────────────────────────

  function burst(x, y, colors, n, speed, lift = 0) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.3, v = Math.random() * speed;
      particles.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - lift, life: 20 + Math.random() * 25, color: colors[i % colors.length] });
    }
  }

  function tick() {
    if (wipe && (wipe.r += 5 + wipe.r * 0.09) > 620) wipe = null;
    shake *= 0.85;
    particles = particles.filter((q) => {
      q.x += q.vx;
      q.y += q.vy;
      q.vy += 0.03;
      return --q.life > 0;
    });
  }

  function draw(s, time) {
    if (!builtFor) return;
    scene(scenes[s.world], s, s.world, time);
    if (wipe) scene(scenes[1 - s.world], s, 1 - s.world, time);
    const ox = Math.round((Math.random() - 0.5) * shake), oy = Math.round((Math.random() - 0.5) * shake);
    out.setTransform(1, 0, 0, 1, ox, oy);
    if (wipe) {
      out.drawImage(scenes[1 - s.world].canvas, 0, 0);
      out.save();
      out.beginPath();
      for (let i = 0; i <= 48; i++) {
        const a = (i / 48) * Math.PI * 2, r = wipe.r + Math.sin(a * 9 + wipe.r * 0.05) * 5 + Math.sin(a * 5 - time * 0.2) * 4;
        out.lineTo(wipe.x + Math.cos(a) * r, wipe.y + Math.sin(a) * r);
      }
      out.clip();
      out.drawImage(scenes[s.world].canvas, 0, 0);
      out.restore();
      out.strokeStyle = s.world === STATION ? '#bfe3df' : '#ffbe5c';
      out.lineWidth = 2;
      out.globalAlpha = Math.max(0, 1 - wipe.r / 420);
      out.stroke();
      out.globalAlpha = 1;
    } else {
      out.drawImage(scenes[s.world].canvas, 0, 0);
    }
    for (const q of particles) { out.fillStyle = q.color; out.fillRect(Math.round(q.x), Math.round(q.y), 1 + (q.life > 25), 1 + (q.life > 25)); }
    out.setTransform(1, 0, 0, 1, 0, 0);
  }

  return {
    build,
    tick,
    draw,
    cross: (s) => { wipe = { x: s.x + 5, y: s.y + 7, r: 4 }; },
    settle: () => { wipe = null; particles = []; },
    shake: (n) => { shake = n; },
    burst,
  };
}
