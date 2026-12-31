// The rules, as a WebAssembly module, and a view of the battle it keeps in memory.

const SPOTS = 576, SLOTS = 48;

// `war.State` in src/war.blood, field for field: every field is 32 bits wide.
const FIELDS = [
  'mission', 'turn', 'side', 'result', 'w', 'h', 'goal', 'arg', 'gentle', 'leash', 'seed', ['food', 2], ['gold', 2], 'towns',
  'hit', 'back', 'killed', 'fell', 'level_up', 'f_hit', 'f_back', 'f_edge', 'f_back_edge',
  'ai_did', 'ai_unit', 'ai_from', 'ai_to', 'ai_target', 'shots', ['shot_from', 16], ['shot_to', 16], ['shot_hit', 16],
  ...['kind', 'side', 'spot', 'hp', 'max', 'level', 'xp', 'hero', 'moved', 'done', 'guard'].map((f) => [`u_${f}`, SLOTS]),
  ...['kind', 'side', 'spot', 'hp', 'done'].map((f) => [`b_${f}`, SLOTS]),
  ['unit_at', SPOTS], ['building_at', SPOTS], ['cost', SPOTS], ['prev', SPOTS],
];

export const NO_WAY = 9999;
export const GOAL = { rout: 1, raze: 2, hold: 3, slay: 4 };
export const UNIT = { villager: 1, spearman: 2, swordsman: 3, archer: 4, horseman: 5, knight: 6, ram: 7 };
export const WORKS = { centre: 1, house: 2, barracks: 3, range: 4, stable: 5, smithy: 6, mill: 7, farm: 8, mine: 9, castle: 10, market: 11 };
export const MISSIONS = 6;

export async function loadWar(url) {
  const bytes = await fetch(url).then((r) => {
    if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
    return r.arrayBuffer();
  });
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const e = instance.exports;
  e.__wasm_call_ctors?.();
  const words = FIELDS.reduce((n, f) => n + (Array.isArray(f) ? f[1] : 1), 0);
  const at = e.blood_alloc(words * 4, 16) >>> 0;
  if (!at) throw new Error('out of memory');
  // Memory can grow, which detaches old views.
  const view = () => new Int32Array(e.memory.buffer, at, words);
  view().fill(0);

  const s = {};
  let offset = 0;
  for (const f of FIELDS) {
    const [name, n] = Array.isArray(f) ? f : [f, 0];
    const o = offset;
    Object.defineProperty(s, name, { get: n ? () => view().subarray(o, o + n) : () => view()[o] });
    offset += n || 1;
  }

  const table = (get, count, names) => Array.from({ length: count }, (_, k) => Object.fromEntries(names.map((n, i) => [n, get(k, i)])));
  return {
    s,
    words,
    units: table(e.war_unit, 8, ['hp', 'atk', 'def', 'move', 'reach', 'food', 'gold']),
    works: table(e.war_works, 12, ['hp', 'food', 'gold', 'givesFood', 'givesGold', 'room', 'arrows']),
    save: () => view().slice(),
    restore: (saved) => view().set(saved),
    begin: (mission, levels, seed) => e.war_begin(at, mission, levels, seed),
    reach: (unit) => e.war_reach(at, unit),
    march: (unit, spot) => !!e.war_order(at, 1, unit, spot),
    attack: (unit, spot) => !!e.war_order(at, 2, unit, spot),
    rest: (unit) => !!e.war_order(at, 3, unit, 0),
    build: (kind, spot) => !!e.war_order(at, 4, kind, spot),
    train: (building, kind) => !!e.war_order(at, 5, building, kind),
    /** The unit kind on offer at a market this turn, or 0, and what it would cost. */
    offer: (building) => e.war_ask(at, 5, building),
    hirePrice: (cost) => e.war_ask(at, 8, cost),
    hire: (building) => !!e.war_order(at, 6, building, 0),
    trade: (foodForGold) => !!e.war_order(at, 7, foodForGold ? 1 : 0, 0),
    terms: { sell: e.war_ask(at, 6, 0), buy: e.war_ask(at, 7, 0) },
    forecast: (unit, from, to) => !!e.war_forecast(at, unit, from, to),
    fits: (kind, spot) => !!e.war_fits(at, kind, spot),
    trains: (works, kind) => !!e.war_trains(works, kind),
    edge: (kind, against) => e.war_edge(kind, against),
    endTurn: () => e.war_end_turn(at),
    think: () => !!e.war_ai(at),
    levels: (before) => e.war_levels(at, before) >>> 0,
    headcount: (side) => e.war_ask(at, 0, side),
    room: (side) => e.war_ask(at, 1, side),
    attackOf: (unit) => e.war_ask(at, 2, unit),
    defenceOf: (unit) => e.war_ask(at, 3, unit),
    cover: (spot) => e.war_ask(at, 4, spot),
    ground: (spot) => String.fromCharCode(e.war_ground(at, spot)),
    unitOn: (spot) => s.unit_at[spot] - 1,
    buildingOn: (spot) => s.building_at[spot] - 1,
    /** After `reach`: may the unit stop there? */
    canStop: (unit, spot) => s.cost[spot] < NO_WAY && (s.unit_at[spot] === 0 || s.unit_at[spot] === unit + 1),
    /** After `reach`: every spot from where the unit stands to `spot`. */
    path(spot) {
      const p = [spot];
      while (s.prev[p[0]] >= 0) p.unshift(s.prev[p[0]]);
      return p;
    },
  };
}
