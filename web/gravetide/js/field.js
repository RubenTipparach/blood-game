// The battlefield: ground with real height, seen from above at a slant, and flat pixel sprites
// standing on it and facing the camera. One world unit is one tile.

const PITCH = 0.92, LENS = 1 / Math.tan(0.26);
const UP = [0, Math.cos(PITCH), -Math.sin(PITCH)], BACK = [0, Math.sin(PITCH), Math.cos(PITCH)];
const HEIGHT = { h: 0.46, '^': 0.3, '~': -0.24 };
const STRIDE = 16;
const WHITE = [1, 1, 1, 1];

const VERTEX = `#version 300 es
layout(location=0) in vec3 pos; layout(location=1) in vec2 off; layout(location=2) in vec2 uv;
layout(location=3) in vec4 box; layout(location=4) in vec4 tint; layout(location=5) in float fx;
uniform vec3 eye; uniform vec2 lens; uniform float nudge;
out vec2 vUv; out vec4 vTint; out vec3 vPos; flat out vec4 vBox; flat out float vFx;
const vec3 UP = vec3(${UP}), BACK = vec3(${BACK});
void main() {
  vec3 r = pos - eye;
  float d = -dot(r, BACK);
  // A sprite keeps the depth of the point it stands on, however tall it is.
  gl_Position = vec4((r.x + off.x) * lens.x, (dot(r, UP) + off.y) * lens.y, d * 1.004 - 0.4 - nudge, d);
  vUv = uv; vBox = box; vTint = tint; vPos = pos; vFx = fx;
}`;
const FRAGMENT = `#version 300 es
precision highp float;
in vec2 vUv; in vec4 vTint; in vec3 vPos; flat in vec4 vBox; flat in float vFx;
uniform sampler2D sheet; uniform sampler2D lamps; uniform vec2 size; uniform vec2 span; uniform float time; uniform float mist; uniform float soak;
out vec4 color;
void main() {
  // Hard pixels with edges one screen pixel soft, at any zoom.
  vec2 seam = floor(vUv + 0.5);
  vec2 p = seam + clamp((vUv - seam) / max(fwidth(vUv), 1e-4), -0.5, 0.5);
  vec4 c = texture(sheet, clamp(p, vBox.xy + 0.5, vBox.zw - 0.5) / size);
  if (c.a < 0.01) discard;
  c *= vTint; c.rgb *= vTint.a;
  // From 2 up, it is a mark on the picture and not a thing in the night.
  bool real = vFx < 1.5;
  float fx = real ? vFx : vFx - 2.0;
  if (fx > 0.0) c.rgb = mix(c.rgb, vec3(c.a), fx);
  if (fx < 0.0) c.rgb = mix(c.rgb, vec3(dot(c.rgb, vec3(0.3, 0.55, 0.15))), -fx);
  if (real) {
    // Standing things take less of the colour, so they stay readable against the ground.
    vec3 light = mix(vec3(0.80, 0.88, 0.98), texture(lamps, (floor(vPos.xz * 16.0) + 0.5) / 16.0 / span).rgb * 2.0, soak);
    // Flames, lit windows and the eyes of the dead need no lamp.
    float top = max(c.r, c.g), own = smoothstep(0.72, 0.92, top) * step(c.b + 0.32, top);
    c.rgb *= max(light, vec3(own * 1.15));
  }
  vec2 w = floor(vPos.xz * 16.0) / 16.0 * 0.62 + vec2(time * 0.10, time * 0.035);
  float drift = sin(w.x + sin(w.y * 1.3)) + sin(w.y * 1.7 + sin(w.x * 0.8) * 1.4);
  if (real) c.rgb = mix(c.rgb, vec3(0.30, 0.40, 0.39) * c.a, mist * floor(smoothstep(-0.2, 1.9, drift) * 5.0) / 5.0);
  color = c;
}`;

const noise = (a, b, k = 0) => {
  let h = Math.imul(a + 11, 374761393) ^ Math.imul(b + 7, 668265263) ^ Math.imul(k + 3, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1103515245);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const ease = (t) => t * t * (3 - 2 * t);

export function makeField(canvas, art) {
  const gl = canvas.getContext('webgl2', { alpha: true, antialias: false, premultipliedAlpha: true });
  if (!gl) throw new Error('WebGL 2 is not available');
  const program = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, FRAGMENT]]) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
    gl.attachShader(program, sh);
  }
  gl.linkProgram(program);
  gl.useProgram(program);
  const at = Object.fromEntries(['eye', 'lens', 'nudge', 'size', 'time', 'mist', 'soak', 'span', 'lamps'].map((n) => [n, gl.getUniformLocation(program, n)]));
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, art.sheet);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.uniform2f(at.size, art.sheet.width, art.sheet.height);
  gl.uniform1i(at.lamps, 1);
  gl.activeTexture(gl.TEXTURE1);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  gl.depthFunc(gl.LEQUAL);

  function mesh() {
    const vao = gl.createVertexArray(), buffer = gl.createBuffer();
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    let o = 0;
    [3, 2, 2, 4, 4, 1].forEach((n, i) => {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, n, gl.FLOAT, false, STRIDE * 4, o * 4);
      o += n;
    });
    let data = new Float32Array(STRIDE * 6 * 256), n = 0;
    return {
      clear() { n = 0; },
      /** Four corners, anticlockwise from bottom left: [x, y, z, across, up]. */
      quad(corners, [x0, y0, x1, y1], box, tint, fx) {
        if (n + STRIDE * 6 > data.length) { const bigger = new Float32Array(data.length * 2); bigger.set(data); data = bigger; }
        const uv = [[x0, y1], [x1, y1], [x1, y0], [x0, y0]];
        for (const k of [0, 1, 2, 0, 2, 3]) {
          const c = corners[k];
          data[n] = c[0]; data[n + 1] = c[1]; data[n + 2] = c[2]; data[n + 3] = c[3] || 0; data[n + 4] = c[4] || 0;
          data[n + 5] = uv[k][0]; data[n + 6] = uv[k][1];
          data.set(box, n + 7);
          data.set(tint, n + 11);
          data[n + 15] = fx;
          n += STRIDE;
        }
      },
      send() { gl.bindBuffer(gl.ARRAY_BUFFER, buffer); gl.bufferData(gl.ARRAY_BUFFER, data.subarray(0, n), gl.DYNAMIC_DRAW); },
      draw() { gl.bindVertexArray(vao); if (n) gl.drawArrays(gl.TRIANGLES, 0, n / STRIDE); },
    };
  }

  const land = mesh(), sea = mesh(), decals = mesh(), stand = mesh();
  const cam = { x: 5, z: 5, tile: 64, toX: 5, toZ: 5 };
  let war, w = 0, h = 0, cells = [], actors = new Map(), marks = [], cursor = -1, picked = -1, time = 0, motes = [], arrows = [], needsLand = true, shake = 0, watched = false;

  const cell = (x, y) => (x < 0 || y < 0 || x >= w || y >= h ? ' ' : cells[y * w + x]);
  const rise = (c) => HEIGHT[c] ?? 0;
  const height = (spot) => rise(cells[spot]);
  const centre = (spot) => [spot % w + 0.5, height(spot), Math.floor(spot / w) + 0.5];

  function frame(name, f) {
    const s = art.index[name], [x, y] = s.at[((Math.floor(f) % s.at.length) + s.at.length) % s.at.length];
    return [s, [x, y, x + s.w, y + s.h]];
  }

  /** A sprite lying on the ground. */
  function lay(m, name, f, x, y, z, sw, sd, tint = WHITE, fx = 0) {
    const [, box] = frame(name, f);
    m.quad([[x - sw / 2, y, z + sd / 2], [x + sw / 2, y, z + sd / 2], [x + sw / 2, y, z - sd / 2], [x - sw / 2, y, z - sd / 2]], box, box, tint, fx);
  }

  const crowd = [];
  /** A sprite standing up. Collected first, because they are drawn from back to front. */
  function put(name, f, x, y, z, scale = 1, flip = false, tint = WHITE, fx = 0, lift = 0) {
    crowd.push([z, name, f, x, y, scale, flip, tint, fx, lift]);
  }

  function raiseAll() {
    crowd.sort((a, b) => a[0] - b[0]);
    for (const [z, name, f, x, y, scale, flip, tint, fx, lift] of crowd) {
      const [s, box] = frame(name, f), k = scale / 32;
      const l = -s.ax * k, r = (s.w - s.ax) * k, b = -(s.h - s.ay) * k + lift, t = s.ay * k + lift;
      const uv = flip ? [box[2], box[1], box[0], box[3]] : box;
      const [u, v] = flip ? [-r, -l] : [l, r];
      stand.quad([[x, y, z, u, b], [x, y, z, v, b], [x, y, z, v, t], [x, y, z, u, t]], uv, box, tint, fx);
    }
    crowd.length = 0;
  }

  /** A plain bar above a unit's feet, in tiles. */
  function bar(x, y, z, left, bottom, width, tall, tint) {
    const [, box] = frame('plain', 0);
    stand.quad([[x, y, z, left, bottom], [x, y, z, left + width, bottom], [x, y, z, left + width, bottom + tall], [x, y, z, left, bottom + tall]], box, box, tint, 2);
  }

  function buildLand() {
    land.clear();
    const farm = (spot) => { const b = war.buildingOn(spot); return b >= 0 && war.s.b_kind[b] === 8; };
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const c = cell(x, y), spot = y * w + x, top = rise(c), g = (x + y) % 2 ? 1 : 0.955, tint = [g, g, g, 1];
        const path = (i, j) => '=b'.includes(cell(i, j));
        const way = path(x, y - 1) + 2 * path(x + 1, y) + 4 * path(x, y + 1) + 8 * path(x - 1, y);
        if (c === 'b') lay(land, 'bridge', 0, x + 0.5, 0.02, y + 0.5, 1, 1, tint);
        else if (c === '=') lay(land, 'road', way, x + 0.5, 0, y + 0.5, 1, 1, tint);
        else if (farm(spot)) lay(land, 'farmland', 0, x + 0.5, 0, y + 0.5, 1, 1, tint);
        else if (c === 'w') lay(land, 'wheatland', 0, x + 0.5, 0, y + 0.5, 1, 1, tint);
        else if (c === 'g') lay(land, 'gravel', 0, x + 0.5, 0, y + 0.5, 1, 1, tint);
        else if (c === '^') lay(land, 'rocky', noise(x, y) * 2, x + 0.5, top, y + 0.5, 1, 1, tint);
        else if (c === 'h') lay(land, 'knoll', 0, x + 0.5, top, y + 0.5, 1, 1, tint);
        else if (c !== '~') {
          const n = noise(x, y, 2);
          lay(land, 'grass', c === 'f' ? 0 : n < 0.45 ? 0 : n < 0.75 ? 1 : n < 0.9 ? 2 : 3, x + 0.5, top, y + 0.5, 1, 1, c === 'f' ? [g * 0.8, g * 0.86, g * 0.84, 1] : tint);
        }
        // Walls wherever the next tile is lower, and a cut edge around the whole map.
        const [, box] = frame('bank', c === '^' ? 1 : 0);
        for (const [dx, dz, light] of [[0, 1, 0.92], [-1, 0, 0.66], [1, 0, 0.78]]) {
          const next = cell(x + dx, y + dz), low = next === ' ' ? -0.9 : next === 'b' ? -0.24 : rise(next);
          if (low >= top - 0.01 || c === 'b' && next !== ' ') continue;
          const a = dx ? [x + (dx > 0 ? 1 : 0), y + (dx > 0 ? 1 : 0)] : [x, y + 1];
          const b = dx ? [a[0], y + (dx > 0 ? 0 : 1)] : [x + 1, y + 1];
          const t = [light, light, light, 1], deep = Math.min(32, (top - low) * 32);
          land.quad([[a[0], low, a[1]], [b[0], low, b[1]], [b[0], top, b[1]], [a[0], top, a[1]]], [box[0], box[1], box[2], box[1] + deep], box, t, 0);
        }
      }
    }
    land.send();
    needsLand = false;
  }

  const teams = ['b', 'r'];
  const heroes = [null, 'ysolde', 'corin', 'maud', 'drusk', 'varr'];
  const kinds = [null, 'villager', 'spearman', 'swordsman', 'archer', 'horseman', 'knight', 'ram'];
  const works = [null, 'centre', 'house', 'barracks', 'range', 'stable', 'smithy', 'mill', 'farm', 'mine', 'castle', 'market'];
  const looks = (kind, side, hero) => heroes[hero] ?? `${kinds[kind]}_${teams[side]}`;

  // Whatever would hide someone standing behind it turns to glass.
  const veil = (spot) => (spot >= w && war.s.unit_at[spot - w] ? [1, 1, 1, 0.5] : WHITE);

  function scenery(t) {
    // Beyond the last tile, something has noticed.
    if (watched) put('colossus', 0, w / 2 + (cam.x - w / 2) * 0.55, 0, -0.35, 1.3, false, WHITE, 2, -1.15 + Math.sin(t * 0.35) * 0.06);
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const c = cell(x, y), spot = y * w + x, top = rise(c), built = war.buildingOn(spot) >= 0;
        if (c === '~' || c === 'b') lay(sea, 'water', t * 5, x + 0.5, -0.24, y + 0.5, 1, 1);
        if (c === 'f') {
          // Trees keep to the back of the tile, so whoever hides here can still be seen.
          for (let i = 0; i < 3; i++) {
            const tx = x + [0.2, 0.78, 0.5][i] + (noise(x, y, i) - 0.5) * 0.12, tz = y + [0.34, 0.42, 0.16][i];
            const pine = noise(x >> 1, y >> 1, 9) > 0.5;
            lay(decals, 'shadow', 0, tx, top + 0.004, tz, 0.7, 0.4);
            put(pine ? 'pine' : 'oak', noise(x, y, i + 4) * 3, tx, top, tz, 0.66 + noise(x, y, i + 7) * 0.1, false, veil(spot));
          }
        } else if (c === '^') put('peak', noise(x, y, 5) * 2, x + 0.5, top, y + 0.55, 0.72 + noise(x, y, 6) * 0.2, noise(x, y, 8) > 0.5, veil(spot));
        else if (c === 'h' && !built) put('tussock', noise(x, y, 1) * 2, x + 0.3 + noise(x, y, 2) * 0.4, top, y + 0.2, 0.7);
        else if (c === 'w' && !built) for (const [i, z] of [0.18, 0.5, 0.86].entries()) put('wheat', t * 3 + x * 0.7 + i, x + 0.5, 0, y + z, 0.98, i === 1);
        else if (c === 'g' && !built) { lay(decals, 'shadow', 0, x + 0.5, 0.004, y + 0.42, 1, 0.5); put('ore', t * 2.5 + x + y, x + 0.5, 0, y + 0.45, 0.85); }
      }
    }
  }

  function town(t) {
    const s = war.s;
    for (let b = 0; b < 48; b++) {
      if (!s.b_kind[b]) continue;
      const [x, y, z] = centre(s.b_spot[b]), kind = works[s.b_kind[b]], team = teams[s.b_side[b]];
      const [r, g, u, a] = s.b_done[b] && s.b_side[b] === s.side ? [0.82, 0.82, 0.86, 1] : WHITE;
      const tint = [r, g, u, kind === 'farm' ? a : Math.min(a, veil(s.b_spot[b])[3] + 0.15)];
      if (kind === 'farm') {
        for (const dz of [-0.32, -0.06, 0.2, 0.44]) put('crop', 0, x, y, z + dz, 1, false, tint);
        bar(x, y, z - 0.45, 0.4, 0.02, 0.05, 0.4, [0.4, 0.26, 0.14, 1]);
        put('plain', 0, x + 0.42, y, z - 0.44, 1.6, false, team === 'b' ? [0.2, 0.36, 0.66, 1] : [0.5, 0.12, 0.14, 1], 0, 0.42);
      } else {
        const big = kind === 'centre' || kind === 'castle';
        lay(decals, 'shade', 0, x, y + 0.004, z + 0.12, big ? 1.7 : 1.3, big ? 0.8 : 0.6);
        put(`${kind}_${team}`, kind === 'mill' ? 7 - ((t * 7) % 8) : t * 5 + b, x, y, z + 0.18, kind === 'castle' ? 0.64 : kind === 'centre' ? 0.68 : 0.66, false, tint);
        if (kind === 'smithy' && Math.random() < 0.04) motes.push({ x: x + 0.24, y, z, up: 0.85, vx: 0.1, vy: 0.4, life: 1.6, color: team === 'r' ? [0.3, 0.6, 0.35] : [0.45, 0.45, 0.5], size: 0.09 });
      }
      const full = war.works[s.b_kind[b]].hp;
      if (s.b_hp[b] < full) health(x, y, z + 0.47, s.b_hp[b] / full, s.b_side[b]);
    }
  }

  // ── light ────────────────────────────────────────────────────────────────

  const NIGHT = [0.74, 0.84, 0.98], WARM = [1.0, 0.62, 0.26], SICK = [0.22, 0.78, 0.36], FINE = 4;
  /** Many lamps together are brighter than one, but never white. */
  const knee = (v) => v / (1 + v * 0.75);
  let glow = new Uint8Array(0);
  /** Every lamp in the battle, added up on a grid of four samples a tile. */
  function light(t) {
    const s = war.s, gw = w * FINE, gh = h * FINE, sum = new Float32Array(gw * gh * 3);
    for (let i = 0; i < gw * gh; i++) for (let c = 0; c < 3; c++) sum[i * 3 + c] = NIGHT[c];
    const lamp = (x, z, reach, strength, color, seed) => {
      const k = strength * (1 + 0.07 * Math.sin(t * 7 + seed * 5) + 0.05 * Math.sin(t * 13 + seed * 3));
      for (let j = Math.max(0, Math.floor((z - reach) * FINE)); j < Math.min(gh, (z + reach) * FINE); j++) {
        for (let i = Math.max(0, Math.floor((x - reach) * FINE)); i < Math.min(gw, (x + reach) * FINE); i++) {
          const dx = (i + 0.5) / FINE - x, dz = (j + 0.5) / FINE - z, d = 1 - (dx * dx + dz * dz) / (reach * reach);
          if (d > 0) for (let c = 0; c < 3; c++) sum[(j * gw + i) * 3 + c] += k * d * d * color[c];
        }
      }
    };
    for (let b = 0; b < 48; b++) {
      const kind = s.b_kind[b];
      if (!kind || kind === 8) continue;
      const [x, , z] = centre(s.b_spot[b]), big = kind === 1 || kind === 10;
      lamp(x, z + 0.35, big ? 3.1 : 2, big ? 1.1 : 0.75, s.b_side[b] ? SICK : WARM, b);
    }
    for (const [i, a] of actors) lamp(a.x, a.z + 0.3, a.hero ? 2.3 : 1.2, a.hero ? 0.9 : 0.36, s.u_side[i] ? SICK : WARM, i + 50);
    if (glow.length !== gw * gh * 4) glow = new Uint8Array(gw * gh * 4);
    for (let i = 0; i < gw * gh; i++) { for (let c = 0; c < 3; c++) glow[i * 4 + c] = (NIGHT[c] + knee(sum[i * 3 + c] - NIGHT[c])) * 127.5; glow[i * 4 + 3] = 255; }
    gl.activeTexture(gl.TEXTURE1);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gw, gh, 0, gl.RGBA, gl.UNSIGNED_BYTE, glow);
  }

  const lateBars = [];
  function health(x, y, z, part, side) { lateBars.push([x, y, z, part, side]); }

  function people(t, dt) {
    const s = war.s;
    for (const [i, a] of actors) {
      if (a.walk) {
        a.walk.at += dt * a.walk.speed;
        const k = Math.min(Math.floor(a.walk.at), a.walk.path.length - 2), u = Math.min(a.walk.at - k, 1);
        const p = centre(a.walk.path[k]), q = centre(a.walk.path[k + 1]);
        a.x = p[0] + (q[0] - p[0]) * u;
        a.z = p[2] + (q[2] - p[2]) * u;
        a.y = p[1] + (q[1] - p[1]) * ease(u) + (p[1] === q[1] ? 0 : Math.sin(u * Math.PI) * 0.16);
        if (q[0] !== p[0]) a.flip = q[0] < p[0];
        if (a.walk.at >= a.walk.path.length - 1) { const done = a.walk.done; a.walk = null; done(); }
      }
      if (a.fade) { a.fade -= dt * 1.6; if (a.fade <= 0) { actors.delete(i); a.gone?.(); continue; } }
      a.flash = Math.max(0, (a.flash || 0) - dt * 4);
      if (a.lunge) { a.lunge.t += dt * 2.6; if (a.lunge.t >= 1) { const l = a.lunge; a.lunge = null; l.done(); } }
      const spent = !a.fade && s.u_done[i] && s.u_side[i] === s.side && s.result === 0;
      const tint = a.fade ? [a.fade, a.fade, a.fade, a.fade] : spent ? [0.62, 0.62, 0.68, 1] : WHITE;
      const reach = a.lunge ? Math.sin(a.lunge.t * Math.PI) * 0.35 : 0;
      const x = a.x + (a.lunge ? a.lunge.dx * reach : 0), z = a.z + 0.24 + (a.lunge ? a.lunge.dz * reach : 0);
      const pose = a.lunge ? 'hit' : a.walk ? 'walk' : 'idle';
      const f = a.lunge ? a.lunge.t * 6 : a.walk ? t * 13 : spent ? 0 : t * 5 + i * 1.7;
      lay(decals, 'shadow', 0, x, a.y + 0.006, z - 0.01, a.wide ? 1.15 : 0.72, a.wide ? 0.42 : 0.32);
      put(`${a.look}_${pose}`, f, x, a.y, z, a.scale, a.flip, tint, a.flash || (spent ? -0.7 : 0));
      if (!a.fade && s.u_kind[i] && !a.walk) {
        if (s.u_hp[i] < s.u_max[i]) health(x, a.y, z + 0.18, s.u_hp[i] / s.u_max[i], s.u_side[i]);
        if (a.hero) put('crown', 0, x - (a.wide ? 0.1 : 0) * (a.flip ? -1 : 1), a.y, z, 0.6, false, WHITE, 2, (a.wide ? 1.52 : 1.22) + (a.tall ? 0.22 : 0) + Math.sin(t * 3) * 0.03);
      }
    }
  }

  function effects(dt) {
    motes = motes.filter((m) => {
      m.life -= dt;
      m.x += (m.vx || 0) * dt;
      m.z += (m.vz || 0) * dt;
      m.up += (m.vy || 0) * dt;
      m.vy -= (m.weight || 0) * dt;
      const a = Math.min(1, m.life * 1.4);
      const [r, g, b] = m.color;
      put('plain', 0, m.x, m.y, m.z, m.size * 8, false, [r, g, b, a], 2, Math.max(0, m.up));
      return m.life > 0;
    });
    arrows = arrows.filter((a) => {
      a.t += dt * a.speed;
      const u = Math.min(a.t, 1);
      for (let k = 0; k < 4; k++) {
        const v = Math.max(0, u - k * 0.03);
        put('plain', 0, a.from[0] + (a.to[0] - a.from[0]) * v, a.from[1] + (a.to[1] - a.from[1]) * v, a.from[2] + (a.to[2] - a.from[2]) * v + 0.3, k ? 0.4 : 0.6, false,
          k ? [0.75, 0.55, 0.3, 1] : [1, 1, 1, 1], 2, a.high * (1 - v) + 0.3 + Math.sin(v * Math.PI) * 0.9);
      }
      if (a.t >= 1) a.done();
      return a.t < 1;
    });
  }

  function draw(now, dt) {
    if (!war) return;
    time = now / 1000;
    const wide = canvas.clientWidth, tall = canvas.clientHeight;
    if (!wide || !tall) return;
    const dpr = Math.min(devicePixelRatio || 1, 2.5);
    if (canvas.width !== Math.round(wide * dpr) || canvas.height !== Math.round(tall * dpr)) {
      canvas.width = Math.round(wide * dpr);
      canvas.height = Math.round(tall * dpr);
    }
    const follow = 1 - Math.exp(-dt * 9);
    cam.x += (cam.toX - cam.x) * follow;
    cam.z += (cam.toZ - cam.z) * follow;
    shake *= Math.exp(-dt * 9);

    if (needsLand) buildLand();
    for (const m of [sea, decals, stand]) m.clear();
    scenery(time);
    town(time);
    people(time, dt);
    effects(dt);
    for (const [spot, kind] of marks) { const [x, y, z] = centre(spot); lay(decals, `tile_${kind}`, time * 5, x, y + 0.012, z, 0.98, 0.98, WHITE, 2); }
    if (picked >= 0) { const [x, y, z] = centre(picked); lay(decals, 'cursor', time * 5, x, y + 0.02, z, 1.2, 1.2, WHITE, 2); }
    else if (cursor >= 0) { const [x, y, z] = centre(cursor); lay(decals, 'cursor', 0, x, y + 0.02, z, 1.12, 1.12, [0.7, 0.7, 0.7, 0.7], 2); }
    light(time);
    raiseAll();
    for (const [x, y, z, part, side] of lateBars) {
      bar(x, y, z, -0.34, -0.06, 0.68, 0.115, [0.08, 0.07, 0.12, 1]);
      bar(x, y, z, -0.31, -0.03, 0.62 * part, 0.055, part < 0.35 ? [1, 0.55, 0.2, 1] : side ? [0.95, 0.35, 0.28, 1] : [0.4, 0.8, 1, 1]);
    }
    lateBars.length = 0;

    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.clearColor(0, 0, 0, 0);
    gl.depthMask(true);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    const e = eye();
    gl.uniform3f(at.eye, e[0] + Math.sin(now) * shake, e[1], e[2] + Math.cos(now * 1.3) * shake);
    gl.uniform2f(at.lens, LENS * tall / wide, LENS);
    gl.uniform1f(at.time, time);
    gl.uniform2f(at.span, w, h);
    gl.enable(gl.DEPTH_TEST);
    gl.uniform1f(at.mist, 0.5); gl.uniform1f(at.soak, 1);
    gl.uniform1f(at.nudge, 0);
    land.draw();
    sea.send();
    sea.draw();
    gl.depthMask(false);
    gl.uniform1f(at.nudge, 0.004);
    decals.send();
    decals.draw();
    gl.uniform1f(at.nudge, 0.012);
    gl.uniform1f(at.mist, 0.2); gl.uniform1f(at.soak, 0.5);
    stand.send();
    stand.draw();
  }

  // ── the camera ───────────────────────────────────────────────────────────

  const distance = () => canvas.clientHeight * LENS / (2 * cam.tile);
  function eye() { const d = distance(); return [cam.x, d * BACK[1], cam.z + d * BACK[2]]; }

  /** Where a point in the world lands on the canvas, in CSS pixels. */
  function project(x, y, z, up = 0) {
    const e = eye(), r = [x - e[0], y - e[1], z - e[2]], d = -(r[1] * BACK[1] + r[2] * BACK[2]);
    const k = LENS / d * canvas.clientHeight / 2;
    return [canvas.clientWidth / 2 + r[0] * k, canvas.clientHeight / 2 - (r[1] * UP[1] + r[2] * UP[2] + up) * k];
  }

  /** The tile under a point, and the unit or building whose picture is there. */
  function pick(px, py) {
    const k = 2 / canvas.clientHeight / LENS, nx = (px - canvas.clientWidth / 2) * k, ny = -(py - canvas.clientHeight / 2) * k;
    const e = eye(), ray = [nx, UP[1] * ny - BACK[1], UP[2] * ny - BACK[2]];
    let tile = -1;
    for (const y of [0.46, 0.3, 0, -0.24]) {
      const t = (y - e[1]) / ray[1], x = Math.floor(e[0] + ray[0] * t), z = Math.floor(e[2] + ray[2] * t);
      if (x >= 0 && z >= 0 && x < w && z < h && rise(cell(x, z)) === y) { tile = z * w + x; break; }
    }
    let body = -1, best = 1;
    for (const [i, a] of actors) {
      if (!war.s.u_kind[i]) continue;
      const [ax, ay] = project(a.x, a.y, a.z + 0.24, 0.5);
      const d = Math.hypot((px - ax) / (cam.tile * 0.46), (py - ay) / (cam.tile * 0.62));
      if (d < best) { best = d; body = war.s.u_spot[i]; }
    }
    return { tile, body };
  }

  function bound() {
    cam.toX = clamp(cam.toX, 1, w - 1);
    cam.toZ = clamp(cam.toZ, watched ? -0.6 : 1, h - 0.5);
  }

  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const actor = (i) => {
    const s = war.s, [x, y, z] = centre(s.u_spot[i]), kind = s.u_kind[i];
    return { x, y, z, look: looks(kind, s.u_side[i], s.u_hero[i]), hero: s.u_hero[i], wide: kind >= 5, scale: 0.9, tall: s.u_hero[i] === 5, flip: s.u_side[i] === 1, key: `${kind}/${s.u_side[i]}/${s.u_hero[i]}` };
  };

  return {
    draw,
    project,
    pick,
    looks,
    works,
    centre,
    get tile() { return cam.tile; },
    /** Show a battle from its state. */
    open(battle) {
      war = battle;
      w = war.s.w;
      h = war.s.h;
      watched = war.s.mission >= 3;
      cells = Array.from({ length: w * h }, (_, i) => war.ground(i));
      actors = new Map();
      marks = []; motes = []; arrows = [];
      picked = cursor = -1;
      this.sync();
    },
    /** Make the picture agree with the state again. */
    sync() {
      needsLand = true;
      for (const [i, a] of actors) if (!war.s.u_kind[i] && !a.fade) actors.delete(i);
      for (let i = 0; i < 48; i++) {
        if (!war.s.u_kind[i]) continue;
        const now = actor(i), old = actors.get(i);
        if (old && old.key === now.key && !old.fade) Object.assign(old, { x: now.x, y: now.y, z: now.z });
        else actors.set(i, now);
      }
    },
    /** [[spot, 'go' | 'strike' | 'raise'], ...] */
    mark(list) { marks = list; },
    select(spot) { picked = spot; },
    hover(spot) { cursor = spot; },
    walk(i, path, speed = 6.5) {
      const a = actors.get(i);
      if (!a || path.length < 2) return Promise.resolve();
      return new Promise((done) => { a.walk = { path, at: 0, speed, done }; });
    },
    face(i, spot) { const a = actors.get(i), x = spot % w + 0.5; if (a && x !== a.x) a.flip = x < a.x; },
    lunge(i, spot) {
      const a = actors.get(i), [x, , z] = centre(spot);
      if (!a) return Promise.resolve();
      const d = Math.hypot(x - a.x, z - a.z) || 1;
      this.face(i, spot);
      return new Promise((done) => { a.lunge = { t: 0, dx: (x - a.x) / d, dz: (z - a.z) / d, done }; });
    },
    flash(i) { const a = actors.get(i); if (a) a.flash = 1; },
    fall(i) {
      const a = actors.get(i);
      if (!a) return Promise.resolve();
      a.flash = 1;
      return new Promise((gone) => { a.fade = 1; a.gone = gone; });
    },
    shoot(from, to, high = 0.9) {
      return new Promise((done) => arrows.push({ from: centre(from), to: centre(to), t: 0, speed: 2.6, high, done }));
    },
    burst(spot, colors, n = 16, speed = 1.6) {
      const [x, y, z] = centre(spot);
      for (let i = 0; i < n; i++) {
        const a = Math.random() * 6.3, v = Math.random() * speed;
        motes.push({ x, y, z: z + 0.2, up: 0.3, vx: Math.cos(a) * v, vz: Math.sin(a) * v * 0.5, vy: 1 + Math.random() * 1.6, weight: 5, life: 0.5 + Math.random() * 0.5, color: colors[i % colors.length], size: 0.05 + Math.random() * 0.06 });
      }
    },
    shake(n) { shake = n; },
    async focus(spot, now = false) {
      const [x, , z] = centre(spot);
      const far = Math.abs(cam.toX - x) * cam.tile > canvas.clientWidth * 0.28 || Math.abs(cam.toZ - z) * cam.tile * 0.8 > canvas.clientHeight * 0.22;
      if (now || far) { cam.toX = x; cam.toZ = z; bound(); }
      if (now) { cam.x = cam.toX; cam.z = cam.toZ; } else if (far) await wait(260);
    },
    pan(dx, dy) {
      cam.toX -= dx / cam.tile;
      cam.toZ -= dy / cam.tile / Math.sin(PITCH);
      bound();
      cam.x = cam.toX;
      cam.z = cam.toZ;
    },
    zoom(by) { cam.tile = clamp(cam.tile * by, 26, 132); },
    /** A first zoom that suits the window. */
    fit() { cam.tile = clamp(Math.max(canvas.clientWidth / Math.min(w + 0.4, 12.4), 40), 40, 84); },
  };
}
