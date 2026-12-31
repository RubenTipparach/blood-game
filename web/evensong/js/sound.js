// Everything is synthesised: two drones, one per world, and short effects.

export function makeSound() {
  let ctx, master, drones, noise;
  let muted = false;

  function start() {
    if (ctx) { ctx.resume(); return; }
    ctx = new AudioContext();
    master = ctx.createGain();
    master.gain.value = muted ? 0 : 0.5;
    master.connect(ctx.destination);
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = noise.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    // The Station hums on one low fifth. The Rite sings a cluster that never settles.
    drones = [drone([41.2, 61.8, 82.6], 'triangle', 260, 0.16), drone([110, 116.8, 164.8, 174.9, 220.7], 'sawtooth', 520, 0.05)];
    world(0);
  }

  function drone(freqs, type, cutoff, level) {
    const out = ctx.createGain(), lp = ctx.createBiquadFilter();
    out.gain.value = 0;
    lp.type = 'lowpass';
    lp.frequency.value = cutoff;
    lp.connect(out).connect(master);
    freqs.forEach((f, i) => {
      const o = ctx.createOscillator(), wob = ctx.createOscillator(), depth = ctx.createGain();
      o.type = type;
      o.frequency.value = f;
      wob.frequency.value = 0.07 + i * 0.043;
      depth.gain.value = f * 0.008;
      wob.connect(depth).connect(o.frequency);
      o.connect(lp);
      o.start();
      wob.start();
    });
    return { out, level };
  }

  function world(w) {
    drones?.forEach((d, i) => d.out.gain.setTargetAtTime(i === w ? d.level : 0, ctx.currentTime, 0.12));
  }

  function tone(from, to, time, level, type = 'sine') {
    const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime;
    o.type = type;
    o.frequency.setValueAtTime(from, t);
    o.frequency.exponentialRampToValueAtTime(to, t + time);
    g.gain.setValueAtTime(level, t);
    g.gain.exponentialRampToValueAtTime(0.0005, t + time);
    o.connect(g).connect(master);
    o.start(t);
    o.stop(t + time);
  }

  function hiss(from, to, time, level) {
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(), t = ctx.currentTime;
    s.buffer = noise;
    s.loop = true;
    f.type = 'bandpass';
    f.Q.value = 1.5;
    f.frequency.setValueAtTime(from, t);
    f.frequency.exponentialRampToValueAtTime(to, t + time);
    g.gain.setValueAtTime(level, t);
    g.gain.exponentialRampToValueAtTime(0.0005, t + time);
    s.connect(f).connect(g).connect(master);
    s.start(t);
    s.stop(t + time);
  }

  const effects = {
    jump: () => tone(170, 320, 0.12, 0.12, 'triangle'),
    land: () => hiss(300, 120, 0.09, 0.25),
    shift: () => { hiss(200, 2400, 0.35, 0.3); tone(90, 45, 0.5, 0.3); },
    blocked: () => { tone(95, 80, 0.16, 0.25, 'square'); },
    snuff: () => { hiss(3000, 500, 0.5, 0.3); tone(660, 220, 0.9, 0.12); },
    door: () => { hiss(500, 200, 0.3, 0.3); tone(60, 50, 0.3, 0.3, 'triangle'); },
    flip: () => { tone(60, 240, 0.7, 0.25); tone(63, 252, 0.7, 0.2); },
    die: () => { tone(400, 40, 0.7, 0.2, 'sawtooth'); hiss(1500, 100, 0.6, 0.4); },
    win: () => [220, 277, 330].forEach((f) => tone(f, f * 0.995, 1.6, 0.1)),
    thud: () => { tone(80, 35, 0.2, 0.5); hiss(200, 80, 0.12, 0.4); },
  };

  return {
    start,
    world,
    play: (name) => { if (ctx) effects[name](); },
    toggle() { muted = !muted; if (ctx) master.gain.setTargetAtTime(muted ? 0 : 0.5, ctx.currentTime, 0.02); return muted; },
  };
}
