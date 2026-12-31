// The Blood module, and a view of the state it writes.

const decoder = new TextDecoder();

// `sim.State` in src/sim.blood, field for field: every field is 32 bits wide.
const FIELDS = [
  'room', 'tick', 'events', 'held', 'world', 'down', 'dead', 'won', 'x', 'y', 'rx', 'ry', 'vx', 'vy',
  'facing', 'grounded', 'coyote', 'buffer', 'on_glyph', 'pushing', 'snuffed', 'open',
  'crates', 'candles', 'glyphs', 'plates', 'doors', 'eyes',
  ['crate_x', 4], ['crate_y', 4], ['crate_v', 4], ['crate_r', 4],
  ['candle', 8], ['glyph', 8], ['plate', 8], ['door', 32], ['eye', 8], ['eye_end', 8],
];

export const KEY = { left: 1, right: 2, jump: 4, shift: 8 };
export const EV = { jump: 1, land: 2, shift: 4, blocked: 8, snuff: 16, door: 32, flip: 64, die: 128, win: 256, thud: 512 };
export const W = 30, H = 17;

export async function loadGame(url) {
  const bytes = await fetch(url).then((r) => {
    if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
    return r.arrayBuffer();
  });
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const e = instance.exports;
  e.__wasm_call_ctors?.();

  const words = FIELDS.reduce((n, f) => n + (Array.isArray(f) ? f[1] : 1), 0);
  const alloc = (n) => {
    const p = e.blood_alloc(n, 16) >>> 0;
    if (!p) throw new Error('out of memory');
    new Uint8Array(e.memory.buffer, p, n).fill(0);
    return p;
  };
  const at = alloc(words * 4);
  const textAt = alloc(1024);
  // Memory can grow, which detaches old views.
  const view = () => new Int32Array(e.memory.buffer, at, words);

  const state = {};
  let offset = 0;
  for (const f of FIELDS) {
    const [name, n] = Array.isArray(f) ? f : [f, 0];
    const o = offset;
    Object.defineProperty(state, name, { get: n ? () => view().subarray(o, o + n) : () => view()[o] });
    offset += n || 1;
  }

  const text = (room, which) => {
    const n = e.game_text(room, which, textAt, 1024);
    return decoder.decode(new Uint8Array(e.memory.buffer, textAt, n));
  };

  const rooms = Array.from({ length: e.game_rooms() }, (_, i) => ({
    name: text(i, 0),
    hint: text(i, 1),
    log: text(i, 2),
    cells: Array.from({ length: W * H }, (_, k) => String.fromCharCode(e.game_cell(i, k % W, Math.floor(k / W)))),
  }));

  return {
    state,
    rooms,
    enter: (room) => e.game_enter(at, room),
    step: (keys) => e.game_step(at, keys),
    save: () => view().slice(),
    restore: (saved) => view().set(saved),
  };
}
