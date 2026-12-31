import { loadGame, KEY, EV } from './game.js';
import { loadArt, makeView } from './draw.js';
import { makeSound } from './sound.js';
import { readInput } from './input.js';

const $ = (id) => document.getElementById(id);
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const STEP = 1000 / 60;
const HISTORY = 60 * 120;
const SAVE = 'evensong.reached';

const sound = makeSound();
const input = readInput($('pad'), onKey);

let game, view, room = 0, mode = 'menu', time = 0, history = [], since = 0, noticeFor = 0, shown = '';

// Private windows can refuse storage; the game only loses its bookmark.
const reached = () => { try { return Number(localStorage.getItem(SAVE)) || 0; } catch { return 0; } };
const remember = (n) => { try { if (n > reached()) localStorage.setItem(SAVE, n); } catch { /* no bookmark */ } };

function notice(text, frames = 120) {
  $('notice').textContent = text;
  noticeFor = frames;
}

function enter(n) {
  room = n;
  remember(n);
  game.enter(n);
  history = [];
  since = 0;
  input.clear();
  view.build(game.rooms[n]);
  sound.world(0);
  $('log').textContent = game.rooms[n].log;
  $('hint').textContent = game.rooms[n].hint;
  notice('');
}

function play(n) {
  sound.start();
  enter(n);
  setMode('play');
}

function setMode(m) {
  mode = m;
  $('menu').hidden = m !== 'menu';
  $('ending').hidden = m !== 'ending';
  for (const id of ['hud', 'words']) $(id).hidden = m !== 'play';
  $('pad').hidden = m !== 'play' || !matchMedia('(pointer: coarse)').matches;
  if (m === 'menu') showMenu();
  if (m === 'ending') $('again').focus();
  if (m === 'play') document.activeElement?.blur();
}

function showMenu() {
  const last = Math.min(reached(), game.rooms.length - 1);
  $('start').textContent = last ? `Continue in ${game.rooms[last].name}` : 'Board the station';
  $('start').onclick = () => play(last);
  $('rooms').replaceChildren(...game.rooms.map((r, i) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = i + 1;
    b.disabled = i > last;
    b.title = i > last ? 'Not reached yet' : r.name;
    b.setAttribute('aria-label', `Room ${i + 1}, ${b.title}`);
    b.onclick = () => play(i);
    return b;
  }));
}

function onKey(code) {
  if (code === 'KeyM') notice(sound.toggle() ? 'Sound off' : 'Sound on');
  if (mode !== 'play') return;
  if (code === 'KeyR') enter(room);
  if (code === 'Escape') setMode('menu');
}

function hud() {
  const s = game.state;
  const now = `${room}/${s.candles}/${s.snuffed}/${s.world}`;
  if (now === shown) return;
  shown = now;
  $('stage').dataset.world = s.world ? 'rite' : 'station';
  $('room').textContent = `${room + 1}. ${game.rooms[room].name}`;
  const lit = Array.from({ length: s.candles }, (_, i) => !((s.snuffed >> i) & 1));
  $('wicks').replaceChildren(...lit.map((on) => {
    const i = document.createElement('i');
    i.className = on ? 'lit' : '';
    return i;
  }));
  $('wicks').setAttribute('aria-label', `${lit.filter(Boolean).length} candles still lit`);
}

function react(ev) {
  const s = game.state, x = s.x + 5, y = s.y + 7;
  for (const name in EV) if (ev & EV[name]) sound.play(name);
  if (ev & EV.shift) { sound.world(s.world); if (!calm.matches) view.cross(s); }
  if (ev & EV.blocked) notice('Something solid is there on the other side.');
  if (ev & EV.snuff) view.burst(x, y, ['#cfc4aa', '#8c7f6a', '#ffbe5c'], 26, 1.1, 0.7);
  if (ev & EV.land) view.burst(x, y + 6 * s.down, ['#6d8b8c'], 4, 0.5);
  if (!calm.matches) {
    if (ev & EV.thud) view.shake(4);
    if (ev & EV.flip) view.shake(6);
    if (ev & EV.die) view.shake(9);
  }
  if (ev & EV.die) {
    view.burst(x, y, ['#d9d2bd', '#c8513b', '#ffbe5c'], 24, 2.4, 0.4);
    const pad = matchMedia('(pointer: coarse)').matches;
    notice(pad ? 'Hold Rewind to go back.' : 'Hold Z to rewind, or press R to restart.', Infinity);
  }
}

function step() {
  time++;
  if (noticeFor > 0 && --noticeFor === 0) $('notice').textContent = '';
  view.tick(game.state);
  if (mode !== 'play') return;
  const s = game.state;

  if (input.down('rewind') && !s.won) {
    const saved = history.pop();
    if (saved) {
      const was = s.world;
      // Two steps a frame, so going back is quicker than getting here.
      game.restore(history.pop() ?? saved);
      if (s.world !== was) sound.world(s.world);
      view.settle();
      notice('');
    }
    input.consume();
    return;
  }

  if (s.won) {
    if (++since > 50) {
      if (room + 1 < game.rooms.length) enter(room + 1);
      else setMode('ending');
    }
    return;
  }
  if (s.dead) { input.consume(); return; }

  history.push(game.save());
  if (history.length > HISTORY) history.shift();
  let keys = 0;
  for (const k in KEY) if (input.down(k)) keys |= KEY[k];
  input.consume();
  game.step(keys);
  react(s.events);
}

let last = 0, owed = 0;
function frame(now) {
  requestAnimationFrame(frame);
  // A background tab must not come back to a burst of catch-up steps.
  owed = Math.min(owed + now - last, STEP * 5);
  last = now;
  while (owed >= STEP) { step(); owed -= STEP; }
  view.draw(game.state, time);
  hud();
}

$('to-menu').onclick = () => setMode('menu');
$('again').onclick = () => { enter(0); setMode('menu'); };

try {
  const [g, art] = await Promise.all([loadGame('game.wasm'), loadArt('art/sprites')]);
  game = g;
  view = makeView($('view'), art);
  enter(0);
  $('start').disabled = false;
  setMode('menu');
  $('start').focus();
  requestAnimationFrame((t) => { last = t; frame(t); });
} catch (err) {
  console.error(err);
  $('start').textContent = 'The station could not be loaded. Reload to try again.';
}
