// Replay the recorded solutions through dist/evensong/game.wasm and the page's own loader, so a change to
// the state layout in either language fails here and not in a player's browser.
import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';

const root = new URL('../', import.meta.url);
globalThis.fetch = async (url) => new Response(await readFile(new URL(`dist/evensong/${url}`, root)));
const { loadGame, KEY } = await import(new URL('dist/evensong/js/game.js', root));

const tests = await readFile(new URL('src/sim_tests.blood', root), 'utf8');
const solutions = [...tests.split('SOLUTIONS: ')[1].split('\n]')[0].matchAll(/"([a-l]+)"/g)].map((m) => m[1]);
const R = KEY.right, L = KEY.left, J = KEY.jump, S = KEY.shift;
const moves = [R, L, 0, R | J, L | J, J, R | S, L | S, S, R | J | S, L | J | S, J | S];

const game = await loadGame('game.wasm');
assert.equal(solutions.length, game.rooms.length);
let candles = 0;
solutions.forEach((solution, room) => {
  game.enter(room);
  for (const c of solution) {
    const keys = moves[c.charCodeAt(0) - 97];
    for (let i = 0; i < 7; i++) game.step(i ? keys & 7 : keys);
  }
  const s = game.state;
  assert.equal(s.won, 1, `${game.rooms[room].name} was not finished`);
  assert.equal(s.snuffed, 2 ** s.candles - 1);
  candles += s.candles;
});
// The story counts them.
assert.equal(candles, 11);
console.log(`ok: ${solutions.length} rooms finished in WebAssembly, ${candles} candles out`);
