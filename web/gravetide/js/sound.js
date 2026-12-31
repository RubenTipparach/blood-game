// Effects and two short tunes, all synthesised.

const NOTE = (n) => 440 * 2 ** ((n - 69) / 12);
// Each tune is a list of bars' voices, one character per eighth note: a letter is a scale step.
const TUNES = {
  field: { tempo: 72, root: 50, scale: [0, 2, 3, 5, 7, 8, 10], voice: 'triangle', lead: 'e.......d.c.....b...c...a.......e.......g.f.....e...d...e.......h.......g.e.....f...e...c.......d...c...b.......a...............', bass: 'a...e...a...e...f...c...f...c...a...e...a...e...d...a...e...b...f...c...f...c...d...a...f...c...e...b...e...b...a...e...a.......' },
  enemy: { tempo: 104, root: 45, scale: [0, 1, 3, 6, 7, 8, 11], voice: 'sawtooth', lead: 'h.......i.......h.......g.......h.......i...k...i.......h.......', bass: 'a..a..a.a..a..b.a..a..a.d..d..b.a..a..a.a..a..b.d..d..c.b..b..b.' },
};

export function makeSound() {
  let ctx, master, music, hissBuffer, tune = null, beat = 0, next = 0;
  let muted = false;
  try { muted = localStorage.getItem('gravetide.muted') === '1'; } catch { /* sound on */ }

  function start() {
    if (ctx) { ctx.resume(); return; }
    ctx = new AudioContext();
    master = ctx.createGain();
    master.gain.value = muted ? 0 : 0.5;
    master.connect(ctx.destination);
    music = ctx.createGain();
    music.gain.value = 0.3;
    music.connect(master);
    hissBuffer = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = hissBuffer.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    setInterval(schedule, 60);
  }

  function tone(from, to, time, level, type = 'square', at = ctx.currentTime, out = master) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(from, at);
    o.frequency.exponentialRampToValueAtTime(to, at + time);
    g.gain.setValueAtTime(level, at);
    g.gain.exponentialRampToValueAtTime(0.0004, at + time);
    o.connect(g).connect(out);
    o.start(at);
    o.stop(at + time);
  }

  function hiss(from, to, time, level, at = ctx.currentTime) {
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = hissBuffer;
    f.type = 'bandpass';
    f.frequency.setValueAtTime(from, at);
    f.frequency.exponentialRampToValueAtTime(to, at + time);
    g.gain.setValueAtTime(level, at);
    g.gain.exponentialRampToValueAtTime(0.0004, at + time);
    s.connect(f).connect(g).connect(master);
    s.start(at, Math.random() * 0.5);
    s.stop(at + time);
  }

  function schedule() {
    if (!tune || ctx.state !== 'running' || document.hidden) return;
    const t = TUNES[tune], step = 30 / t.tempo;
    if (next < ctx.currentTime) next = ctx.currentTime + 0.05;
    const pitch = (c, octave) => { const k = c.charCodeAt(0) - 97; return NOTE(t.root + octave * 12 + t.scale[k % 7] + 12 * Math.floor(k / 7)); };
    while (next < ctx.currentTime + 0.25) {
      const l = t.lead[beat % t.lead.length], b = t.bass[beat % t.bass.length];
      if (l && l !== '.') tone(pitch(l, 1), pitch(l, 1), step * (t.voice === 'triangle' ? 6 : 4.5), t.voice === 'triangle' ? 0.34 : 0.07, t.voice, next, music);
      if (b && b !== '.') tone(pitch(b, -1), pitch(b, -1), step * 3.2, 0.5, 'triangle', next, music);
      beat++;
      next += step;
    }
  }

  const later = (s) => ctx.currentTime + s;
  const effects = {
    tap: () => tone(660, 880, 0.06, 0.1),
    back: () => tone(520, 330, 0.08, 0.1),
    no: () => { tone(160, 130, 0.12, 0.15); },
    step: () => hiss(900, 400, 0.05, 0.25),
    hit: () => { hiss(1800, 300, 0.16, 0.7); tone(220, 70, 0.14, 0.25); },
    crit: () => { hiss(2600, 200, 0.3, 0.9); tone(330, 50, 0.3, 0.35); tone(990, 1320, 0.12, 0.1); },
    crash: () => { hiss(500, 90, 0.4, 0.9); tone(110, 40, 0.3, 0.4, 'triangle'); },
    bow: () => { hiss(3200, 1200, 0.12, 0.35); tone(500, 200, 0.08, 0.12, 'triangle'); },
    fall: () => tone(300, 60, 0.4, 0.2, 'sawtooth'),
    build: () => [0, 0.13, 0.26].forEach((d) => { hiss(1500, 700, 0.06, 0.6, later(d)); tone(420, 300, 0.06, 0.15, 'triangle', later(d)); }),
    train: () => [57, 64, 69].forEach((n, i) => tone(NOTE(n), NOTE(n), 0.16, 0.14, 'square', later(i * 0.08))),
    coin: () => [76, 83].forEach((n, i) => tone(NOTE(n), NOTE(n), 0.18, 0.09, 'square', later(i * 0.07))),
    level: () => [60, 64, 67, 72, 76].forEach((n, i) => tone(NOTE(n), NOTE(n), 0.2, 0.12, 'square', later(i * 0.07))),
    ours: () => [62, 69].forEach((n, i) => tone(NOTE(n), NOTE(n), 0.25, 0.14, 'square', later(i * 0.1))),
    theirs: () => [50, 49].forEach((n, i) => tone(NOTE(n), NOTE(n), 0.3, 0.2, 'sawtooth', later(i * 0.14))),
    win: () => [60, 64, 67, 72, 67, 72, 76].forEach((n, i) => tone(NOTE(n), NOTE(n), 0.3, 0.14, 'square', later(i * 0.12))),
    lose: () => [57, 56, 53, 50].forEach((n, i) => tone(NOTE(n), NOTE(n), 0.5, 0.16, 'triangle', later(i * 0.25))),
  };

  return {
    start,
    play(name) { if (ctx) effects[name](); },
    tune(name) { if (tune !== name) { tune = name; beat = 0; next = 0; } },
    get muted() { return muted; },
    toggle() {
      muted = !muted;
      try { localStorage.setItem('gravetide.muted', muted ? '1' : '0'); } catch { /* not kept */ }
      if (ctx) master.gain.setTargetAtTime(muted ? 0 : 0.5, ctx.currentTime, 0.02);
      return muted;
    },
  };
}
