// Play every Gravetide mission through dist/gravetide/war.wasm and the page's own loader, with
// the computer on both sides, so a change to the state layout in either language fails here.
import { readFile } from 'node:fs/promises';
import assert from 'node:assert/strict';

const root = new URL('../', import.meta.url);
globalThis.fetch = async (url) => new Response(await readFile(new URL(`dist/gravetide/${url}`, root)));
const { loadWar, MISSIONS } = await import(new URL('dist/gravetide/js/war.js', root));

const tests = await readFile(new URL('src/war_tests.blood', root), 'utf8');
const wins = [...tests.split('WINS: ')[1].split('\n')[0].split('= ')[1].matchAll(/\((\d+), (\d+)\)/g)].map((m) => [Number(m[1]), Number(m[2])]);
const war = await loadWar('war.wasm'), { s } = war;
assert.equal(wins.length, MISSIONS);
wins.forEach(([leash, turn], mission) => {
  war.begin(mission, 0, 0);
  assert.equal(s.leash, 5);
  // The bot's boldness is not something the page sets, so reach into the state for it.
  const state = war.save();
  state[9] = leash;
  war.restore(state);
  while (!s.result && s.turn < 60) if (!war.think()) war.endTurn();
  assert.deepEqual([mission, s.result, s.turn], [mission, 1, turn]);
  assert.ok([...s.u_spot].every((spot, i) => !s.u_kind[i] || s.unit_at[spot] === i + 1), 'every unit stands where the map says');
});
console.log(`ok: ${MISSIONS} missions won in WebAssembly`);
