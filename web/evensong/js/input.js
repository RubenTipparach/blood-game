// Keyboard and touch, as one set of held keys. A tap shorter than a frame still counts.

const KEYS = {
  ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right',
  Space: 'jump', ArrowUp: 'jump', KeyW: 'jump', KeyC: 'jump',
  KeyX: 'shift', KeyE: 'shift', KeyZ: 'rewind', Backspace: 'rewind',
};

export function readInput(pad, onKey) {
  const held = new Set(), tapped = new Set();
  const press = (k) => { held.add(k); tapped.add(k); };
  const clear = () => { held.clear(); tapped.clear(); pad.querySelectorAll('.on').forEach((b) => b.classList.remove('on')); };

  addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    // Space and Enter still work the buttons in the menus.
    if (e.target instanceof HTMLButtonElement && (e.code === 'Space' || e.code === 'Enter')) return;
    if (!e.repeat) onKey(e.code);
    const k = KEYS[e.code];
    if (!k) return;
    e.preventDefault();
    if (!e.repeat) press(k);
  });
  addEventListener('keyup', (e) => held.delete(KEYS[e.code]));
  addEventListener('blur', clear);

  for (const b of pad.querySelectorAll('button')) {
    const k = b.dataset.key;
    b.addEventListener('pointerdown', (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); b.classList.add('on'); press(k); });
    for (const end of ['pointerup', 'pointercancel']) {
      b.addEventListener(end, () => { b.classList.remove('on'); held.delete(k); });
    }
    b.addEventListener('contextmenu', (e) => e.preventDefault());
  }

  return {
    down: (k) => held.has(k) || tapped.has(k),
    /** Forget taps once a step has seen them. */
    consume: () => tapped.clear(),
    clear,
  };
}
