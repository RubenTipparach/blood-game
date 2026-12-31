import { loadWar, UNIT, WORKS, GOAL } from './war.js';
import { makeField } from './field.js';
import { makeDuel } from './duel.js';
import { makeSound } from './sound.js';
import { MISSIONS, NAMES, LEARN, THEIRS } from './story.js';

const $ = (id) => document.getElementById(id);
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const NODES = [[62, 160], [112, 152], [150, 118], [206, 140], [226, 84], [152, 56]];
const FACES = ['', 'ysolde', 'corin', 'maud', 'drusk', 'varr'];
const RAISES = [WORKS.house, WORKS.barracks, WORKS.mill, WORKS.farm, WORKS.mine, WORKS.range, WORKS.stable, WORKS.smithy, WORKS.market, WORKS.castle];
const FIGHTERS = [2, 3, 4, 5, 6, 7];

let war, s, field, duel, art, large;
const sound = makeSound();

// ── what is kept between visits ─────────────────────────────────────────────

const KEEP = 'gravetide';
const keep = { reached: 0, levels: 0, gentle: false, scenes: true, battle: null };
try { Object.assign(keep, JSON.parse(localStorage.getItem(KEEP) || '{}')); } catch { /* a fresh start */ }
const store = () => { try { localStorage.setItem(KEEP, JSON.stringify(keep)); } catch { /* not kept */ } };

// ── small pieces ────────────────────────────────────────────────────────────

function el(tag, props = {}, ...kids) {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...kids.flat().filter((k) => k !== null && k !== undefined && k !== false));
  return e;
}

/** One frame of a sprite as its own canvas, trimmed to what is drawn. */
const trims = new Map();
function pic(name, scale = 1, trim = false) {
  const spr = art.index[name], [x, y] = spr.at[0], dpr = 3;
  let box = [0, 0, spr.w, spr.h];
  if (trim) {
    if (!trims.has(name)) {
      const c = el('canvas', { width: spr.w, height: spr.h }), g = c.getContext('2d', { willReadFrequently: true });
      g.drawImage(art.sheet, x, y, spr.w, spr.h, 0, 0, spr.w, spr.h);
      const d = g.getImageData(0, 0, spr.w, spr.h).data;
      let x0 = spr.w, y0 = spr.h, x1 = 0, y1 = 0;
      for (let i = 0; i < spr.w * spr.h; i++) if (d[i * 4 + 3]) { const a = i % spr.w, b = Math.floor(i / spr.w); x0 = Math.min(x0, a); x1 = Math.max(x1, a + 1); y0 = Math.min(y0, b); y1 = Math.max(y1, b + 1); }
      trims.set(name, [x0, y0, x1 - x0, y1 - y0]);
    }
    box = trims.get(name);
  }
  const c = el('canvas', { className: 'pix', width: box[2] * dpr, height: box[3] * dpr });
  c.style.width = `${box[2] * scale}px`;
  c.style.height = `${box[3] * scale}px`;
  const g = c.getContext('2d');
  g.imageSmoothingEnabled = false;
  g.drawImage(art.sheet, x + box[0], y + box[1], box[2], box[3], 0, 0, box[2] * dpr, box[3] * dpr);
  return c;
}
/** A battle-scene figure, for where there is room to look at one. */
function figure(look, scale = 1) {
  const [x, y, w, h] = large.index[`${look}_idle`].at[0], c = el('canvas', { className: 'pix', width: w * 3, height: h * 3 }), g = c.getContext('2d');
  c.style.width = `${w * scale}px`;
  c.style.height = `${h * scale}px`;
  g.imageSmoothingEnabled = false;
  g.drawImage(large.sheet, x, y, w, h, 0, 0, w * 3, h * 3);
  return c;
}
const icon = (name, size = 1.15) => pic(`icon_${name}`, size);
const count = (name, value, label) => { const e = el('span', { title: label }, icon(name), String(value)); e.setAttribute('aria-label', `${label} ${value}`); return e; };

function button(text, go, kind = '', off = false) {
  return el('button', { type: 'button', className: `act ${kind}`, disabled: off, onclick: () => { sound.start(); go(); } }, text);
}
const say = (text) => el('p', { className: 'say', textContent: text });
const dock = (...kids) => $('dock').replaceChildren(...kids.flat().filter(Boolean));

const about = (u) => LEARN[s.u_side[u] ? 'horde' : 'units'][s.u_kind[u]];
const nameOf = (u) => NAMES[FACES[s.u_hero[u]]] ?? about(u)[0];
const worksName = (k, side = 0) => LEARN[side ? 'blight' : 'works'][k][0];
const lookOf = (u) => field.looks(s.u_kind[u], s.u_side[u], s.u_hero[u]);
const spots = () => Array.from({ length: s.w * s.h }, (_, i) => i);
const apart = (a, b) => Math.abs(a % s.w - b % s.w) + Math.abs(Math.floor(a / s.w) - Math.floor(b / s.w));
const mine = (i) => i >= 0 && s.u_side[i] === 0;

// ── the state of play ───────────────────────────────────────────────────────

let mode = 'title';          // title, talk, idle, move, act, confirm, town, place, busy
let unit = -1, before = null, plan = null, blows = new Map(), placing = 0, hurry = false;

function setMode(m) { mode = m; $('game').dataset.mode = m; }

function float(spot, text, color = '#fff') {
  const [x, y, z] = field.centre(spot), [px, py] = field.project(x, y, z, 0.7);
  const e = el('span', { className: 'float', textContent: text });
  Object.assign(e.style, { left: `${px}px`, top: `${py}px`, color });
  $('floats').append(e);
  setTimeout(() => e.remove(), 1000);
}

async function banner(text, theirs = false) {
  const b = $('banner');
  b.textContent = text;
  b.className = theirs ? 'theirs' : '';
  void b.offsetWidth;
  b.classList.add('show');
  await wait(calm.matches ? 500 : 900);
}

function strip() {
  $('stores').replaceChildren(
    ...(s.towns & 1 ? [count('food', s.food[0], 'Food'), count('gold', s.gold[0], 'Gold'), count('people', `${war.headcount(0)}/${war.room(0)}`, 'Units')] : [count('people', war.headcount(0), 'Units')]),
  );
  $('phase').textContent = s.goal === GOAL.hold ? `Turn ${Math.min(s.turn, s.arg)} of ${s.arg}` : `Turn ${s.turn}`;
}

// ── the upper screen ────────────────────────────────────────────────────────

const info = (...kids) => { $('info').replaceChildren(...kids.flat().filter(Boolean)); $('upper').scrollTop = 0; };
function gauge(hp, max, loss = 0) {
  const left = Math.max(0, hp - loss), bar = el('i', { className: left / max < 0.35 ? 'low' : '' });
  bar.style.width = `${left / max * 100}%`;
  const g = el('div', { className: 'gauge' }, bar);
  if (loss) {
    const l = el('i', { className: 'loss' });
    l.style.left = `calc(2px + (100% - 4px) * ${left / max})`;
    l.style.width = `calc((100% - 4px) * ${Math.min(loss, hp) / max})`;
    g.append(l);
  }
  return g;
}
const portrait = (u) => {
  const hero = FACES[s.u_hero[u]];
  return el('div', { className: `face ${s.u_side[u] ? 'r' : ''}` }, hero ? pic(`face_${hero}`) : figure(lookOf(u), s.u_kind[u] >= UNIT.horseman ? 1 : 1.34));
};

function showGoal() {
  const m = MISSIONS[s.mission];
  info(minimap(), el('div', { className: 'body' }, el('h2', { textContent: m.goal }), el('p', { className: 'quiet', textContent: `${s.mission + 1}. ${m.name}` }),
    el('p', { className: 'quiet', textContent: s.towns & 1 ? 'You lose if Ysolde falls or your town centre is destroyed.' : 'You lose if Ysolde falls.' })));
}

function matchups(kind, side) {
  const strong = FIGHTERS.filter((k) => war.edge(kind, k) > 100), weak = FIGHTERS.filter((k) => war.edge(k, kind) > 100);
  const names = (l) => l.map((k) => LEARN[side ? 'units' : 'horde'][k][1]).join(', ');
  return el('p', { className: 'beats' }, strong.length ? [el('b', { textContent: 'Strong against ' }), `${names(strong)}. `] : '', weak.length ? [el('b', { className: 'bad', textContent: 'Weak to ' }), `${names(weak)}.`] : '');
}

function showUnit(u) {
  const kind = s.u_kind[u], stat = war.units[kind];
  const xp = el('div', { className: 'gauge xp', title: `${s.u_xp[u]} of 100 experience` }, el('i'));
  xp.firstChild.style.width = `${s.u_xp[u]}%`;
  info(portrait(u), el('div', { className: 'body' },
    el('h2', { textContent: nameOf(u) }),
    el('p', { className: 'quiet', textContent: `Level ${s.u_level[u]}${s.u_hero[u] ? ` ${about(u)[0].toLowerCase()}` : ''}${s.u_side[u] ? ', of the horde' : ''}` }),
    gauge(s.u_hp[u], s.u_max[u]), xp,
    el('div', { className: 'stats' }, count('heart', `${s.u_hp[u]}/${s.u_max[u]}`, 'Health'), count('attack', war.attackOf(u), 'Attack'), count('defence', war.defenceOf(u) + war.cover(s.u_spot[u]), 'Defence, with cover'), count('move', stat.move / 2, 'Tiles of movement'))),
  el('div', { className: 'wide' }, matchups(kind, s.u_side[u]), el('p', { className: 'quiet', textContent: `${about(u)[2]}.` })));
}

function showWorks(b) {
  const k = s.b_kind[b], w = war.works[k], team = s.b_side[b] ? 'r' : 'b';
  const gives = [w.givesFood && `${w.givesFood} food`, w.givesGold && `${w.givesGold} gold`].filter(Boolean).join(' and ');
  info(el('div', { className: `face ${s.b_side[b] ? 'r' : ''}` }, k === WORKS.farm ? pic('crop', 2.4) : pic(`${field.works[k]}_${team}`, 1.15, true)), el('div', { className: 'body' },
    el('h2', { textContent: worksName(k, s.b_side[b]) }), el('p', { className: 'quiet', textContent: s.b_side[b] ? 'Raised by the cult' : 'Your building' }), gauge(s.b_hp[b], w.hp),
    el('div', { className: 'stats' }, count('heart', `${s.b_hp[b]}/${w.hp}`, 'Health'), w.arrows ? count('attack', w.arrows, 'Arrows') : null)),
  el('p', { className: 'wide quiet', textContent: `${LEARN[s.b_side[b] ? 'blight' : 'works'][k][1]}.${gives && k <= 1 && !s.b_side[b] ? ` Brings in ${gives} a turn.` : ''}` }));
}

const GROUND_ART = { f: 'oak', h: 'tussock', '^': 'peak', w: 'wheat', g: 'ore', '=': 'road', b: 'bridge', '~': 'water', '.': 'grass' };
function showGround(spot) {
  const c = war.ground(spot);
  info(el('div', { className: 'face' }, pic(GROUND_ART[c], 2)), el('div', { className: 'body' }, el('h2', { textContent: LEARN.ground[c] }), el('p', { className: 'quiet', textContent: `${LEARN.notes[c]}.` })));
}

function showSpot(spot) {
  const u = war.unitOn(spot), b = war.buildingOn(spot);
  if (u >= 0) showUnit(u); else if (b >= 0) showWorks(b); else showGround(spot);
}

const COLORS = { '.': '#3b4a3b', '=': '#75634a', f: '#1f2f2b', h: '#6c6f6c', '^': '#23252d', '~': '#0f2329', b: '#6a4526', w: '#b7994f', g: '#d8b04a' };
function minimap() {
  const k = 8, c = el('canvas', { id: 'mini', className: 'pix', width: s.w * k, height: s.h * k }), g = c.getContext('2d');
  c.setAttribute('aria-label', 'Map');
  for (const i of spots()) {
    const x = i % s.w * k, y = Math.floor(i / s.w) * k, u = war.unitOn(i), b = war.buildingOn(i);
    g.fillStyle = COLORS[war.ground(i)];
    g.fillRect(x, y, k, k);
    if (b >= 0) { g.fillStyle = '#08090b'; g.fillRect(x, y, k, k); g.fillStyle = s.b_side[b] ? '#c0392f' : '#4a86cc'; g.fillRect(x + 1, y + 1, k - 2, k - 2); }
    if (u >= 0) { g.fillStyle = '#08090b'; g.fillRect(x + 1, y + 1, 6, 6); g.fillStyle = s.u_side[u] ? '#ef6a52' : '#a4d6fb'; g.fillRect(x + 2, y + 2, 4, 4); }
  }
  const wide = matchMedia('(min-aspect-ratio: 1/1)').matches;
  c.style.width = wide ? '100%' : `${Math.round(s.w * 146 / s.h)}px`;
  c.style.height = 'auto';
  c.onpointerdown = (e) => { const r = c.getBoundingClientRect(); field.focus(Math.min(s.h - 1, Math.floor((e.clientY - r.top) / r.height * s.h)) * s.w + Math.min(s.w - 1, Math.floor((e.clientX - r.left) / r.width * s.w)), true); };
  return c;
}

function showClash() {
  const { from, to } = plan;
  war.forecast(unit, from, to);
  const u = war.unitOn(to), b = war.buildingOn(to);
  const side = (name, art_, hp, max, loss, hit, edge, silent) => el('div', { className: 'who' }, el('div', { className: 'pic' }, art_), el('strong', { textContent: name }), gauge(hp, max, loss),
    el('span', { textContent: loss >= hp ? 'Falls' : `${hp} → ${hp - loss}` }),
    silent ? el('span', { className: 'tag', textContent: silent }) : [el('span', {}, 'Hits for ', el('b', { className: 'blow', textContent: hit })), edge ? el('span', { className: `tag ${edge > 0 ? 'good' : 'bad'}`, textContent: edge > 0 ? 'Strong' : 'Weak' }) : null]);
  const us = side(nameOf(unit), pic(`${lookOf(unit)}_idle`, s.u_kind[unit] >= UNIT.horseman ? 1 : 4 / 3, true), s.u_hp[unit], s.u_max[unit], s.f_back, s.f_hit, s.f_edge);
  const quiet = u < 0 ? 'Cannot hit back' : s.f_hit >= s.u_hp[u] ? 'Falls first' : 'Out of reach';
  const them = u >= 0 ? side(nameOf(u), pic(`${lookOf(u)}_idle`, s.u_kind[u] >= UNIT.horseman ? 1 : 4 / 3, true), s.u_hp[u], s.u_max[u], s.f_hit, s.f_back, s.f_back_edge, s.f_back ? null : quiet)
    : side(worksName(s.b_kind[b], 1), pic(s.b_kind[b] === WORKS.farm ? 'crop' : `${field.works[s.b_kind[b]]}_r`, 0.8, true), s.b_hp[b], war.works[s.b_kind[b]].hp, s.f_hit, 0, 0, quiet);
  info(el('div', { className: 'clash' }, us, el('div', { className: 'mid' }, icon('attack', 2)), them));
}

// ── giving orders ───────────────────────────────────────────────────────────

const ready = () => Array.from({ length: 48 }, (_, i) => i).filter((i) => s.u_kind[i] && s.u_side[i] === 0 && !s.u_done[i]);
const idleWorks = () => Array.from({ length: 48 }, (_, i) => i).filter((b) => s.b_kind[b] && s.b_side[b] === 0 && !s.b_done[b]);

function rest() {
  setMode('idle');
  unit = -1; plan = null; before = null; placing = 0;
  field.select(-1);
  field.mark([]);
  strip();
  showGoal();
  const left = ready().length, centre = idleWorks().find((b) => s.b_kind[b] === WORKS.centre) ?? Array.from(s.b_kind).findIndex((k, b) => k === WORKS.centre && s.b_side[b] === 0);
  dock(
    button(left ? `Next unit (${left})` : 'All done', next, '', !left),
    centre >= 0 && s.towns & 1 ? button('Town', () => { field.focus(s.b_spot[centre]); openWorks(centre); }) : null,
    button('End turn', endTurn, left ? 'plain' : 'main'),
  );
}

let turnOf = -1;
function next() {
  const list = ready();
  if (!list.length) return;
  turnOf = list.find((i) => i > turnOf) ?? list[0];
  field.focus(s.u_spot[turnOf]);
  select(turnOf);
}

/** Every enemy the unit could hit this turn, and the best place to hit it from. */
function findBlows(u, stay = false) {
  const found = new Map(), here = s.u_spot[u];
  const cells = stay ? [here] : spots().filter((i) => war.canStop(u, i));
  for (const to of spots()) {
    const t = war.unitOn(to), b = war.buildingOn(to);
    if (!(t >= 0 ? s.u_side[t] === 1 : b >= 0 && s.b_side[b] === 1)) continue;
    let best = -Infinity;
    for (const from of cells) {
      if (apart(from, to) > 3 || !war.forecast(u, from, to)) continue;
      const score = war.cover(from) * 4 - s.f_back * 3 - s.cost[from] * 0.1 + (from === here ? 0.5 : 0);
      if (score > best) { best = score; found.set(to, from); }
    }
  }
  return found;
}

function select(u) {
  sound.play('tap');
  unit = u;
  showUnit(u);
  field.select(s.u_spot[u]);
  if (s.u_side[u] || s.u_done[u]) {
    // Someone else's, or already spent: show where they could go.
    setMode('idle');
    if (s.u_side[u]) { war.reach(u); field.mark(spots().filter((i) => war.canStop(u, i)).map((i) => [i, 'strike'])); } else field.mark([]);
    return;
  }
  setMode('move');
  war.reach(u);
  const go = spots().filter((i) => war.canStop(u, i));
  blows = findBlows(u);
  field.mark([...go.map((i) => [i, 'go']), ...[...blows.keys()].map((i) => [i, 'strike'])]);
  dock(say(blows.size ? 'Tap a blue tile to move, or a red enemy to attack.' : 'Tap a blue tile to move.'),
    s.u_kind[u] === UNIT.villager ? button('Build', plans, 'main') : null,
    button('Stay here', () => moveTo(s.u_spot[u])), leave());
}

/** Whatever the chosen villager could raise on ground it can reach this turn. */
function plans() {
  sound.play('tap');
  const cards = RAISES.filter((k) => sites(k).length).map((k) => worksCard(k, () => place(k)));
  dock(say(cards.length ? 'What should the villager build?' : 'Nothing can be built within reach. Move closer to the town, wheat or gold.'),
    cards.length ? el('div', { className: 'cards' }, cards) : null, button('Back', () => { sound.play('back'); select(unit); }, 'plain'), leave());
}

/** Let go of the unit. If it has only walked, it goes back to where it was, with its turn unspent. */
function release() {
  sound.play('back');
  if (before) { war.restore(before); field.sync(); }
  rest();
}
const leave = () => button('Cancel', release, 'plain');

async function moveTo(spot, then = act) {
  const u = unit;
  setMode('busy');
  dock();
  before = war.save();
  war.reach(u);
  const path = war.path(spot);
  war.march(u, spot);
  field.mark([]);
  field.select(-1);
  sound.play('step');
  await field.walk(u, path, path.length > 6 ? 10 : 7);
  field.sync();
  if (!plan) then();
}

function act() {
  setMode('act');
  const u = unit, spot = s.u_spot[u];
  showUnit(u);
  field.select(spot);
  blows = findBlows(u, true);
  field.mark([...blows.keys()].map((i) => [i, 'strike']));
  const cards = s.u_kind[u] === UNIT.villager ? RAISES.filter((k) => war.fits(k, spot)).map((k) => worksCard(k, () => raise(k, spot))) : [];
  dock(
    blows.size ? say('Tap a red enemy to attack.') : null,
    cards.length ? el('div', { className: 'cards' }, cards) : null,
    button('Wait', () => { sound.play('tap'); war.rest(u); rest(); }, blows.size || cards.length ? '' : 'main'),
    button('Undo move', undo, 'plain'),
    leave(),
  );
}

function undo() {
  sound.play('back');
  const u = unit;
  war.restore(before);
  field.sync();
  plan = null;
  before = null;
  select(u);
}

function aim(to) {
  sound.play('tap');
  plan = { from: blows.get(to), to, moved: mode === 'act' || !!s.u_moved[unit] };
  setMode('confirm');
  showClash();
  field.select(to);
  field.mark([[plan.from, 'go'], [to, 'strike']]);
  field.focus(to);
  dock(button('Attack', strike, 'hot'), button('Back', () => { sound.play('back'); cancel(); }, 'plain'), leave());
}

async function strike() {
  const u = unit, { from, to } = plan;
  if (from !== s.u_spot[u]) await moveTo(from);
  setMode('busy');
  dock();
  field.mark([]);
  field.select(-1);
  await fight(u, to, () => war.attack(u, to));
  plan = null;
  if (await over()) return;
  rest();
}

const BACKS = { f: 'forest', h: 'hill', '=': 'road', b: 'road', g: 'hill' };
/** Act out an attack. `order` changes the state; everything shown is read before and after it. */
async function fight(u, to, order, known) {
  const t = war.unitOn(to), b = war.buildingOn(to);
  const person = (i) => ({ name: nameOf(i), look: lookOf(i), hp: s.u_hp[i], max: s.u_max[i], hero: s.u_hero[i], wide: s.u_kind[i] >= UNIT.horseman });
  const foe = t >= 0 ? person(t) : { name: worksName(s.b_kind[b], s.b_side[b]), building: s.b_kind[b] === WORKS.farm ? 'house' : field.works[s.b_kind[b]], look: '', hp: s.b_hp[b], max: war.works[s.b_kind[b]].hp };
  const me = person(u), ours = s.u_side[u] === 0, fighter = t >= 0 ? t : -1;
  // Once the Sleeper is up, open country is no longer empty behind them.
  const open = BACKS[war.ground(to)] ?? 'field', ground = b >= 0 && !s.b_side[b] ? 'town' : s.mission >= 3 && /field|road/.test(open) ? `${open}_watched` : open;
  order();
  const r = { hit: s.hit, back: s.back, killed: s.killed, fell: s.fell, up: s.level_up, edge: known?.edge ?? s.f_edge, backEdge: known?.backEdge ?? s.f_back_edge };
  field.face(u, to);
  if (keep.scenes && !hurry) {
    await wait(120);
    await duel.play({ sides: ours ? [me, foe] : [foe, me], first: ours ? 0 : 1, hit: r.hit, back: r.back, edge: r.edge, backEdge: r.backEdge, ground });
  } else {
    if (/archer|maud/.test(me.look)) { sound.play('bow'); await field.shoot(s.u_spot[u], to, 0.5); } else await field.lunge(u, to);
    sound.play(r.edge > 0 ? 'crit' : 'hit');
    float(to, r.hit, r.edge > 0 ? '#ffd84a' : '#fff');
    if (fighter >= 0) field.flash(fighter);
    if (r.back) {
      await wait(180);
      if (/archer|maud/.test(foe.look)) await field.shoot(to, s.u_spot[u], 0.5); else await field.lunge(fighter, s.u_spot[u]);
      sound.play('hit');
      float(s.u_spot[u], r.back, r.backEdge > 0 ? '#ffd84a' : '#fff');
      field.flash(u);
    }
    await wait(160);
  }
  const falls = [];
  if (r.killed) {
    if (fighter >= 0) falls.push(field.fall(fighter));
    else { sound.play('crash'); field.shake(calm.matches ? 0 : 0.08); field.burst(to, s.b_side[b] ? ['#1f282b', '#55685f', '#8fe088'] : ['#7c8286', '#765434', '#c9bf9f'].map(rgb), 34, 2); field.sync(); }
  }
  if (r.fell) falls.push(field.fall(u));
  if (falls.length) { sound.play('fall'); await Promise.all(falls); }
  const risen = [r.up & 1 && !r.fell ? u : -1, r.up & 2 && !r.killed ? fighter : -1].filter((i) => mine(i));
  for (const i of risen) { sound.play('level'); float(s.u_spot[i], 'Level up!', '#ffe07a'); field.burst(s.u_spot[i], ['#ffe07a', '#fff6dc'].map(rgb), 20); await wait(500); }
  field.sync();
}
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);

// ── the town ────────────────────────────────────────────────────────────────

function price(food, gold) {
  return el('span', { className: 'cost' }, food ? el('span', { className: s.food[0] < food ? 'short' : '' }, icon('food', 0.9), food) : null, gold ? el('span', { className: s.gold[0] < gold ? 'short' : '' }, icon('gold', 0.9), gold) : null);
}
const canPay = (c) => s.food[0] >= c.food && s.gold[0] >= c.gold;
function card(picture, name, cost, tip, go, off) {
  return el('button', { type: 'button', className: 'card', disabled: off, title: tip, onclick: () => { sound.start(); go(); } }, el('span', { className: 'pic' }, picture), name, price(cost.food, cost.gold));
}
function worksCard(k, go, off = false) {
  return card(k === WORKS.farm ? pic('crop', 1.3) : pic(`${field.works[k]}_b`, k === WORKS.castle ? 0.52 : 0.72, true), worksName(k), war.works[k], LEARN.works[k][1], go, off || !canPay(war.works[k]));
}

function openWorks(b, quiet = false) {
  if (!quiet) sound.play('tap');
  setMode('town');
  unit = -1;
  const kind = s.b_kind[b], spot = s.b_spot[b];
  showWorks(b);
  field.select(spot);
  field.mark([]);
  const blocked = war.unitOn(spot) >= 0, full = war.headcount(0) >= war.room(0);
  const train = [1, 2, 3, 4, 5, 6, 7].filter((k) => war.trains(kind, k)).map((k) => card(pic(`${field.looks(k, 0, 0)}_idle`, 1, true), LEARN.units[k][0], war.units[k], LEARN.units[k][2], () => recruit(b, k),
    s.b_done[b] || blocked || full || !canPay(war.units[k])));
  if (kind === WORKS.market) train.push(...stall(b, blocked || full));
  const why = !train.length ? '' : s.b_done[b] === 2 ? 'Opens next turn.' : s.b_done[b] ? (blocked && s.u_done[war.unitOn(spot)] ? `The ${about(war.unitOn(spot))[0].toLowerCase()} here can act next turn.` : 'Busy until next turn.') : blocked ? `Move the unit standing here to ${kind === WORKS.market ? 'hire' : 'train another'}.` : full ? 'No room. Build a house for more units.' : '';
  dock(why ? say(why) : null, train.length ? el('div', { className: 'cards' }, train) : null,
    war.unitOn(spot) >= 0 && !s.u_done[war.unitOn(spot)] ? button('Unit here', () => select(war.unitOn(spot))) : null, button('Close', () => { sound.play('back'); rest(); }, 'plain'));
}

/** A market's cards: this turn's mercenary, and a trade each way. */
function stall(b, stuck) {
  const k = war.offer(b), { sell, buy } = war.terms, shut = s.b_done[b] === 2;
  const swap = (what, cost, foodForGold) => card(el('span', { className: 'swap' }, icon(what, 2)), `Buy ${buy} ${what}`, cost, `${sell} ${foodForGold ? 'food' : 'gold'} for ${buy} ${what}`,
    () => { if (!war.trade(foodForGold)) { sound.play('no'); return; } sound.play('coin'); strip(); openWorks(b, true); }, shut || !canPay(cost));
  const price_ = k ? { food: war.hirePrice(war.units[k].food), gold: war.hirePrice(war.units[k].gold) } : null;
  return [k ? card(pic(`${field.looks(k, 0, 0)}_idle`, 1, true), `Hire ${LEARN.units[k][0].toLowerCase()}`, price_, `${LEARN.units[k][2]}. Someone else comes by next turn`, () => recruit(b, 0), stuck || !canPay(price_)) : null,
    swap('gold', { food: sell, gold: 0 }, true), swap('food', { food: 0, gold: sell }, false)].filter(Boolean);
}

/** Train a unit of kind `k`, or with 0 hire the mercenary on offer. */
function recruit(b, k) {
  if (!(k ? war.train(b, k) : war.hire(b))) { sound.play('no'); return; }
  sound.play('train');
  field.sync();
  field.burst(s.b_spot[b], ['#a4d6fb', '#fff6dc'].map(rgb), 14);
  float(s.b_spot[b], 'Ready next turn', '#e8dfc6');
  strip();
  openWorks(b);
}

/** Where the chosen villager could raise the building this turn. */
const sites = (k) => { war.reach(unit); return spots().filter((i) => war.canStop(unit, i) && war.fits(k, i)); };

function place(k) {
  sound.play('tap');
  placing = k;
  const where = sites(k);
  setMode('place');
  field.mark(where.map((i) => [i, 'raise']));
  dock(say(`Tap a gold tile. The villager will walk there and build the ${worksName(k).toLowerCase()}.`), button('Back', () => { sound.play('back'); cancel(); }, 'plain'), leave());
}

async function raise(k, spot) {
  if (spot !== s.u_spot[unit]) return moveTo(spot, () => raise(k, spot));
  if (!war.build(k, spot)) { sound.play('no'); if (before) act(); else select(unit); return; }
  sound.play('build');
  field.sync();
  field.burst(spot, ['#d9b672', '#bf8b4a', '#f3e6c4'].map(rgb), 26);
  rest();
}

// ── taps ────────────────────────────────────────────────────────────────────

function tap(px, py) {
  if (duel.busy) { duel.skip(); return; }
  if (mode === 'busy' && s?.side === 1) { hurry = true; return; }
  const { tile, body } = field.pick(px, py);
  // A figure stands taller than its tile, so a tap can mean the figure or the ground behind it.
  if (mode === 'move' || mode === 'act') {
    const target = [body, tile].find((i) => blows.has(i));
    if (target !== undefined) return aim(target);
    if (mode === 'act') return release();
    war.reach(unit);
    // Tapping the unit again lets go of it, unless the tap meant the open tile behind it.
    if (tile === s.u_spot[unit] || (body === s.u_spot[unit] && !(tile >= 0 && war.canStop(unit, tile)))) return release();
    if (tile >= 0 && war.canStop(unit, tile) && (body < 0 || body === s.u_spot[unit] || !mine(war.unitOn(body)) || body !== tile)) return moveTo(tile);
  }
  if (mode === 'confirm') { if (body === plan.to || tile === plan.to) strike(); else release(); return; }
  if (mode === 'place') {
    if (sites(placing).includes(tile)) raise(placing, tile); else release();
    return;
  }
  if (!['idle', 'move', 'town'].includes(mode)) return;
  const spot = body >= 0 ? body : tile;
  if (spot < 0) { rest(); return; }
  const u = war.unitOn(spot), b = war.buildingOn(spot);
  if (u >= 0 && !(mine(u) && s.u_done[u] && b >= 0)) {
    rest();
    return select(u);
  }
  if (b >= 0 && s.b_side[b] === 0) return openWorks(b);
  rest();
  sound.play('tap');
  field.select(spot);
  showSpot(spot);
}

function pointers(canvas) {
  const held = new Map();
  let moved = 0, spread = 0;
  const where = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  canvas.addEventListener('pointerdown', (e) => {
    sound.start();
    canvas.setPointerCapture(e.pointerId);
    held.set(e.pointerId, where(e));
    if (held.size === 1) moved = 0;
    spread = 0;
  });
  canvas.addEventListener('pointermove', (e) => {
    const p = where(e), old = held.get(e.pointerId);
    if (!old) { if (e.pointerType === 'mouse' && s && ['idle', 'move', 'act', 'place', 'town'].includes(mode)) { const { tile, body } = field.pick(...p); field.hover(body >= 0 && mode !== 'place' ? body : tile); } return; }
    held.set(e.pointerId, p);
    if (held.size === 2) {
      const [a, b] = [...held.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (spread) field.zoom(d / spread);
      spread = d;
      moved = 99;
      field.pan((p[0] - old[0]) / 2, (p[1] - old[1]) / 2);
      return;
    }
    moved += Math.hypot(p[0] - old[0], p[1] - old[1]);
    if (moved > 9) field.pan(p[0] - old[0], p[1] - old[1]);
  });
  const up = (e) => {
    if (!held.delete(e.pointerId)) return;
    if (e.type === 'pointerup' && moved <= 9 && held.size === 0) { if (e.button === 2) cancel(); else tap(...where(e)); }
  };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('pointerleave', () => field.hover(-1));
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); field.zoom(Math.exp(-e.deltaY * 0.0014)); }, { passive: false });
}

function cancel() {
  if (mode === 'confirm') { const p = plan; plan = null; if (p.moved) act(); else select(unit); } else if (mode === 'act') undo();
  else if (mode === 'place') select(unit);
  else if (mode === 'move' || mode === 'town' || mode === 'idle') rest();
}

const keys = new Set();
addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (mode === 'talk') { if (['Enter', ' ', 'Escape'].includes(e.key) && document.activeElement !== $('skip')) { e.preventDefault(); if (e.key === 'Escape') $('skip').click(); else $('talk').click(); } return; }
  if (mode === 'title' || !$('sheet').hidden) return;
  if (duel.busy) { if (e.key === ' ' || e.key === 'Escape') duel.skip(); return; }
  keys.add(e.key.toLowerCase());
  if (e.key === 'Escape') cancel();
  if (e.key.toLowerCase() === 'n' && ['idle', 'move', 'town'].includes(mode)) { e.preventDefault(); next(); }
  if (e.key.toLowerCase() === 'e' && mode === 'idle') endTurn();
});
addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));
addEventListener('blur', () => keys.clear());

// ── turns ───────────────────────────────────────────────────────────────────

async function volleys() {
  for (let i = 0; i < s.shots; i++) {
    const to = s.shot_to[i];
    await field.focus(to);
    sound.play('bow');
    await field.shoot(s.shot_from[i], to);
    sound.play('hit');
    float(to, s.shot_hit[i]);
  }
}

function endTurn() {
  if (mode !== 'idle') return;
  const left = ready().length;
  if (left && !endTurn.sure) {
    endTurn.sure = true;
    dock(say(left === 1 ? 'One unit can still act.' : `${left} units can still act.`), button('End turn', endTurn, 'hot'), button('Keep going', () => { endTurn.sure = false; rest(); }, 'plain'));
    return;
  }
  endTurn.sure = false;
  theirTurn();
}

async function theirTurn() {
  setMode('busy');
  hurry = false;
  field.select(-1);
  field.mark([]);
  const known = new Set(Array.from({ length: 48 }, (_, i) => i).filter((i) => s.u_kind[i]));
  war.endTurn();
  strip();
  showGoal();
  dock(say('The horde moves. Tap the field to hurry it.'));
  sound.tune('enemy');
  sound.play('theirs');
  await banner('The horde moves', true);
  await volleys();
  field.sync();
  const fresh = Array.from({ length: 48 }, (_, i) => i).filter((i) => s.u_kind[i] && s.u_side[i] === 1 && !known.has(i));
  if (fresh.length) { await field.focus(s.u_spot[fresh[0]]); await banner('More of them rise', true); }
  if (await over()) return;

  for (;;) {
    const was = war.save(), sites_ = s.building_at.slice();
    if (!war.think()) break;
    const o = { did: s.ai_did, unit: s.ai_unit, from: s.ai_from, to: s.ai_to, target: s.ai_target, edge: s.f_edge, backEdge: s.f_back_edge };
    const now = war.save();
    if (o.did !== 1) { field.sync(); await field.focus(o.to); sound.play('train'); await wait(hurry ? 40 : 260); continue; }
    const built = s.building_at[o.to] !== sites_[o.to];
    if (o.from === o.to && o.target < 0 && !built) continue;
    // Walk it from where it was, then act out what it did.
    war.restore(was);
    await field.focus(o.from);
    war.reach(o.unit);
    const path = war.path(o.to);
    if (path.length > 1) { if (!hurry) sound.play('step'); await field.walk(o.unit, path, hurry ? 24 : 8); }
    if (o.target >= 0) { await field.focus(o.target); await fight(o.unit, o.target, () => war.restore(now), o); } else { war.restore(now); field.sync(); if (built) { await field.focus(o.to); sound.play('build'); field.burst(o.to, ['#1f282b', '#55685f', '#8fe088'].map(rgb), 22); await wait(hurry ? 40 : 260); } }
    if (await over()) return;
  }
  war.endTurn();
  field.sync();
  sound.tune('field');
  if (await over()) return;
  await myTurn();
}

async function myTurn() {
  strip();
  dock();
  sound.play('ours');
  const lead = Array.from(s.u_hero).findIndex((h, i) => h === 1 && s.u_kind[i]);
  if (lead >= 0) field.focus(s.u_spot[lead]);
  await banner(`Your turn ${s.turn}`);
  await volleys();
  field.sync();
  if (await over()) return;
  keep.battle = { words: war.words, mission: s.mission, state: Array.from(war.save()) };
  store();
  rest();
}

async function over() {
  if (!s.result) return false;
  setMode('busy');
  dock();
  field.mark([]);
  const n = s.mission, won = s.result === 1, m = MISSIONS[n];
  const turns = s.turn;
  keep.battle = null;
  if (won) { keep.levels = war.levels(keep.levels & 0xffffff) & 0xffffff; keep.reached = Math.max(keep.reached, n + 1); }
  store();
  sound.tune(null);
  await wait(400);
  sound.play(won ? 'win' : 'lose');
  await banner(won ? 'The field is ours' : 'The lamps go out', !won);
  if (won) {
    await talk(m.after);
    sheet(el('h2', { textContent: `${m.name} is won` }), el('p', { textContent: `It took ${turns} turn${turns === 1 ? '' : 's'}.` }),
      el('div', { className: 'row' }, n + 1 < MISSIONS.length ? button(`On to ${MISSIONS[n + 1].place}`, () => begin(n + 1), 'main') : button('Return to the map', () => title(n), 'main'), n + 1 < MISSIONS.length ? button('Map', () => title(n + 1), 'plain') : null));
  } else {
    const town = !Array.from(s.b_kind).some((k, b) => k === WORKS.centre && s.b_side[b] === 0) && s.towns & 1;
    sheet(el('h2', { textContent: 'The tide comes in' }), el('p', { textContent: `${town ? 'The town centre has been destroyed.' : 'Ysolde has fallen.'} The forecast is always exact, so check it before each attack.${keep.gentle ? '' : ' The gentle tide on the campaign map gives your units a head start.'}` }),
      el('div', { className: 'row' }, button('Try again', () => begin(n, false), 'main'), button('Map', () => title(n), 'plain')));
  }
  return true;
}

// ── story, sheets and the campaign map ──────────────────────────────────────

function talk(lines) {
  setMode('talk');
  return new Promise((done) => {
    let i = 0, typed = 0, timer = 0;
    const finish = () => { clearInterval(timer); $('talk').hidden = true; done(); };
    const show = () => {
      const [who, text] = lines[i], theirs = THEIRS.includes(who);
      $('speaker').replaceChildren(who ? pic(`face_${who}`, 3) : '');
      $('speaker').className = $('name').className = theirs ? 'r' : '';
      $('name').textContent = who ? NAMES[who] : '';
      typed = calm.matches ? text.length : 0;
      // The hidden rest keeps the lines from jumping as they fill.
      const paint = () => $('line').replaceChildren(text.slice(0, typed), Object.assign(el('span', { textContent: text.slice(typed) }), { style: 'visibility: hidden' }));
      paint();
      clearInterval(timer);
      timer = setInterval(() => { typed = Math.min(text.length, typed + 2); paint(); if (typed >= text.length) clearInterval(timer); }, 28);
      $('talk').onclick = () => {
        sound.start();
        if (typed < text.length) { typed = text.length; paint(); return; }
        sound.play('tap');
        if (++i < lines.length) show(); else finish();
      };
    };
    $('skip').onclick = (e) => { e.stopPropagation(); finish(); };
    $('talk').hidden = false;
    show();
  });
}

function sheet(...kids) {
  $('sheet').replaceChildren(...kids.filter(Boolean));
  $('sheet').hidden = false;
}
const unsheet = () => { $('sheet').hidden = true; };

function counters() {
  const rows = FIGHTERS.concat(1).map((k) => el('tr', {}, el('td', {}, pic(`${field.looks(k, 0, 0)}_idle`, 1, true)), el('td', {}, el('strong', { textContent: LEARN.units[k][0] }), el('br'), `${LEARN.units[k][2]}.`)));
  return el('table', {}, el('tbody', {}, rows));
}

function menu() {
  const toggle = (name, on, set) => el('label', { className: 'check' }, el('input', { type: 'checkbox', checked: on, onchange: (e) => set(e.target.checked) }), name);
  sheet(el('h2', { textContent: 'Paused' }),
    el('div', {}, toggle('Battle scenes', keep.scenes, (v) => { keep.scenes = v; store(); }), toggle('Sound', !sound.muted, () => sound.toggle())),
    counters(),
    el('p', { className: 'help', textContent: 'Drag to look around, and pinch or scroll to zoom. On a keyboard: arrows or WASD to look, N for the next unit, E to end the turn, Escape to go back.' }),
    el('div', { className: 'row' }, button('Resume', unsheet, 'main'), button('Restart battle', () => begin(s.mission, false), 'plain'), button('Leave for the map', () => title(s.mission), 'plain')));
}

let chosen = 0;
function title(n = Math.min(keep.reached, MISSIONS.length - 1)) {
  setMode('title');
  sound.tune(null);
  unsheet();
  $('title').hidden = false;
  chosen = n;
  $('chart').querySelectorAll('.node').forEach((e) => e.remove());
  NODES.forEach(([x, y], i) => {
    const b = el('button', { type: 'button', className: `node ${i < keep.reached ? 'done' : i === keep.reached ? 'next' : ''} ${i === chosen ? 'on' : ''}`, disabled: i > keep.reached, textContent: i + 1, onclick: () => { sound.start(); sound.play('tap'); title(i); } });
    b.setAttribute('aria-label', `Mission ${i + 1}, ${MISSIONS[i].name}`);
    b.style.left = `${x / 3.2}%`;
    b.style.top = `${y / 2.08}%`;
    $('chart').append(b);
  });
  const m = MISSIONS[chosen], saved = keep.battle?.words === war.words && keep.battle.mission === chosen;
  $('brief').replaceChildren(
    el('div', {}, el('p', { className: 'quiet', textContent: m.place }), el('h2', { textContent: `${chosen + 1}. ${m.name}` }), el('p', { textContent: m.goal })),
    el('label', { className: 'check' }, el('input', { type: 'checkbox', checked: keep.gentle, onchange: (e) => { keep.gentle = e.target.checked; store(); } }), 'Gentle tide: your units start two levels up'),
    el('div', { className: 'row' }, saved ? button('Continue battle', resume, 'main') : null, button(saved ? 'Start over' : 'March out', () => begin(chosen), saved ? '' : 'main')),
  );
}

function enterField() {
  unsheet();
  $('title').hidden = true;
  field.open(war);
  field.fit();
  strip();
  showGoal();
  dock();
  plan = null; hurry = false; turnOf = -1; endTurn.sure = false;
  const lead = Array.from(s.u_hero).findIndex((h, i) => h === 1 && s.u_kind[i]);
  field.focus(s.u_spot[lead], true);
  sound.tune('field');
}

async function begin(n, story = true) {
  war.begin(n, (keep.levels & 0xffffff) + (keep.gentle ? 0x1000000 : 0), Math.floor(Math.random() * 0x1000000));
  enterField();
  if (story) await talk(MISSIONS[n].before);
  setMode('busy');
  await myTurn();
}

function resume() {
  war.restore(keep.battle.state);
  enterField();
  rest();
}

// ── start ───────────────────────────────────────────────────────────────────

let last = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  if (mode === 'title') return;
  if (keys.size && $('sheet').hidden) {
    const k = (a, b) => (keys.has(a) || keys.has(b) ? 1 : 0), v = 620 * dt;
    field.pan((k('arrowleft', 'a') - k('arrowright', 'd')) * v, (k('arrowup', 'w') - k('arrowdown', 's')) * v);
  }
  field.draw(now, dt);
}

$('open-menu').onclick = () => { sound.start(); sound.play('tap'); menu(); };
$('duel').onclick = () => duel.skip();

async function loadArt(path) {
  const sheet_ = new Image();
  sheet_.src = `${path}.png`;
  const [, index] = await Promise.all([sheet_.decode(), fetch(`${path}.json`).then((r) => { if (!r.ok) throw new Error(`${path}.json: HTTP ${r.status}`); return r.json(); })]);
  return { sheet: sheet_, index };
}

try {
  [war, art, large] = await Promise.all([loadWar('war.wasm'), loadArt('art/sprites'), loadArt('art/duel')]);
  s = war.s;
  field = makeField($('field'), art);
  duel = makeDuel($('duel'), large, art, sound);
  pointers($('field'));
  $('chart-map').append(pic('campaign', 2));
  $('chart-map').firstChild.removeAttribute('style');
  title();
  requestAnimationFrame((t) => { last = t; frame(t); });
} catch (err) {
  console.error(err);
  $('brief').textContent = /WebGL/.test(err.message) ? 'This game needs WebGL 2, and this browser does not offer it.' : 'The game could not be loaded. Reload to try again.';
}
