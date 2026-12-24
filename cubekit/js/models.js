/* =====================================================================
   Cubekit models. Every item is a grid of unit cubes drawn in code.
   x is right, y is up, z is towards the viewer. Colours are letters in PAL.
   ===================================================================== */
export const PAL = {
  r:'#f0352b', h:'#ff6a1f', o:'#ff8f1f', c:'#ffb81f', y:'#ffd61f', l:'#8fd94a', g:'#2fb24f', d:'#1c7a3a',
  s:'#7cc8f5', b:'#1f7be0', n:'#1b4fb0', v:'#7b4fc4', p:'#ff8fb8',
  w:'#ffffff', e:'#e3e7ee', a:'#b4bcc7', k:'#2a2d33', q:'#4a5162', m:'#8a5230', t:'#ecd09a'
};

export class Vox {
  m = new Map();
  set(x, y, z, c) { const k = Math.round(x) + ',' + Math.round(y) + ',' + Math.round(z); c ? this.m.set(k, c) : this.m.delete(k); return this; }
  has(x, y, z) { return this.m.has(x + ',' + y + ',' + z); }
  /* box from its lowest corner */
  box(x, y, z, w, h, d, c) { for (let i = 0; i < w; i++) for (let j = 0; j < h; j++) for (let k = 0; k < d; k++) this.set(x + i, y + j, z + k, c); return this; }
  ball(x, y, z, a, b, e, c) {
    for (let i = -Math.ceil(a); i <= a; i++) for (let j = -Math.ceil(b); j <= b; j++) for (let k = -Math.ceil(e); k <= e; k++)
      if ((i / a) ** 2 + (j / b) ** 2 + (k / e) ** 2 <= 1.02) this.set(x + i, y + j, z + k, c);
    return this;
  }
  /* picture rows, top row first. '.' is empty, any other letter is a PAL colour. */
  map(rows, z = 0, depth = 1) {
    rows.forEach((row, j) => [...row].forEach((ch, i) => { if (ch !== '.') for (let k = 0; k < depth; k++) this.set(i, rows.length - 1 - j, z + k, ch); }));
    return this;
  }
}

const hash = (x, z) => Math.abs(Math.sin(x * 12.9 + z * 78.2) * 43758) % 1;

export const MODELS = {
  rainbow(v) {
    const bands = 'rrooyyggbb';
    for (let x = -13; x <= 13; x++) for (let y = -6; y <= 13; y++) {
      const d = y >= 0 ? Math.hypot(x, y) : Math.abs(x), i = Math.round(13 - d);
      if (d <= 13.4 && i >= 0 && i < bands.length) v.box(x, y, 0, 1, 1, 4, bands[i]);
    }
  },
  smiley(v) {
    const top = (x, y) => { const d = Math.hypot(x, y); return d > 8.2 ? 2 : d > 6.6 ? 3 : 4; };
    for (let x = -9; x <= 9; x++) for (let y = -9; y <= 9; y++) {
      if (Math.hypot(x, y) > 9.3) continue;
      const g = y * .8 - x * .35, c = g < -5.5 ? 'h' : g < -2.5 ? 'o' : g < 1 ? 'c' : 'y', t = top(x, y);
      for (let z = 4 - t; z <= t; z++) v.set(x, y, z, c);
    }
    const face = (x, y, c) => v.set(x, y, top(x, y), c);
    [[-5, 2], [-4, 3], [-3, 3], [-2, 2], [2, 2], [3, 3], [4, 3], [5, 2]].forEach(([x, y]) => { face(x, y, 'm'); v.set(x, y, top(x, y) + 1, 'm'); });
    for (let x = -5; x <= 5; x++) { face(x, -1, 'w'); face(x, -2, 'w'); }
    for (let x = -4; x <= 4; x++) face(x, -3, 'r');
    for (let x = -3; x <= 3; x++) face(x, -4, Math.abs(x) < 3 ? 'h' : 'r');
    for (let x = -2; x <= 2; x++) face(x, -5, 'h');
  },
  tv(v) {
    v.box(-7, 0, 0, 15, 11, 6, 'q').box(-6, -1, 1, 2, 1, 4, 'q').box(5, -1, 1, 2, 1, 4, 'q');
    const stripes = 'royglsbv';
    for (let x = -6; x <= 3; x++) for (let y = 1; y <= 9; y++) v.set(x, y, 5, stripes[Math.floor((x - y + 16) / 2) % stripes.length]);
    v.set(5, 2, 6, 'g').set(5, 8, 6, 'a').set(5, 6, 6, 'a');
    for (let i = 1; i <= 5; i++) v.box(-i, 10 + i, 2, 1, 1, 2, i === 5 ? 'a' : 'q');
    for (let i = 1; i <= 4; i++) v.box(i + 1, 10 + i, 2, 1, 1, 2, i === 4 ? 'a' : 'q');
  },
  gear(v) {
    for (let x = -9; x <= 9; x++) for (let y = -9; y <= 9; y++) {
      const d = Math.hypot(x, y), tooth = Math.cos(Math.atan2(y, x) * 8) > .25;
      if (d < 3.2 || d > (tooth ? 9 : 6.7)) continue;
      v.box(x, y, 0, 1, 1, 3, d < 4.4 ? 'n' : d <= 6.7 ? 'b' : 's');
    }
  },
  cursor(v) {
    v.map(['n.........', 'bn........', 'bbn.......', 'bbbn......', 'bbbbn.....', 'bbbbbn....', 'bbbbbbn...', 'bbbbbbbn..', 'bbbbbbbbn.',
      'bbbbbbnnnn', 'bbnbbbn...', 'bn.nbbbn..', 'n..nbbbn..', '....nbbbn.', '....nbbbn.', '.....nnn..'], 0, 2);
  },
  plus(v) { v.box(-1, 0, 0, 3, 1, 1, 'c').box(0, -1, 0, 1, 3, 1, 'c'); },
  eyes(v) {
    for (const x of [-4, 4]) { v.ball(x, 0, 0, 3, 4, 2.5, 'w'); v.box(x, -1, 2, 2, 3, 1, 'k'); }
  },
  star(v) {
    v.map(['......y......', '......y......', '.....yyy.....', '.....yyy.....', 'yyyyyyyyyyyyy', '.yyyyyyyyyyy.', '..yyyyyyyyy..', '...yyyyyyy...',
      '...yyyyyyy...', '..yyyy.yyyy..', '..yyy...yyy..', '.yy.......yy.'], 0, 3);
    v.set(5, 5, 3, 'k').set(7, 5, 3, 'k');
  },
  heart(v) {
    v.map(['..rr...rr..', '.rrrr.rrrr.', 'rrrrrrrrrrr', 'rrrrrrrrrrr', 'rrrrrrrrrrr', '.rrrrrrrrr.', '..rrrrrrr..', '...rrrrr...', '....rrr....', '.....r.....'], 0, 4);
    v.map(['', '..pp.......', '.pp........', '.p.........', '', '', '', '', '', ''], 3, 1);
  },
  tree(v) {
    v.box(-4, 0, -4, 9, 1, 9, 'g').box(-1, 1, -1, 2, 6, 2, 'm');
    v.ball(0, 10, 0, 4.6, 4, 4.6, 'g').ball(-1, 13, 0, 3, 2.4, 3, 'l').ball(3, 9, 2, 2, 1.8, 2, 'l');
    [[4, 11, 2], [-4, 10, 2], [0, 8, 4], [2, 13, 2]].forEach(a => v.set(...a, 'r'));
  },
  cloud(v) {
    v.box(-7, 0, -2, 15, 2, 5, 'e').box(-6, 1, -3, 13, 1, 7, 'w');
    v.ball(-2, 3, 0, 3.4, 3, 3, 'w').ball(3, 2, 0, 3, 2.4, 2.6, 'w').ball(-5, 2, 0, 2.2, 1.6, 2, 'w');
  },
  house(v) {
    v.box(-7, -1, -6, 15, 1, 13, 'g').box(-5, 0, -4, 11, 6, 9, 't');
    for (let i = 0; i < 6; i++) { v.box(-6 + i, 6 + i, -5, 13 - i * 2, 1, 11, 'r'); if (i) v.box(-6 + i, 5 + i, -4, 13 - i * 2, 1, 9, 't'); }
    v.box(0, 0, 4, 2, 3, 1, 'm').box(-4, 2, 4, 2, 2, 1, 's').box(3, 2, 4, 2, 2, 1, 's').box(-1, 7, 4, 2, 2, 1, 's');
    v.box(2, 9, -3, 2, 4, 2, 'a').set(-5, 0, 5, 'd').set(-5, 1, 5, 'p').set(5, 0, 5, 'd').set(5, 1, 5, 'y');
  },
  gamepad(v) {
    v.box(-8, 1, 0, 17, 6, 3, 'a').box(-7, 7, 0, 15, 1, 3, 'a').box(-10, -1, 0, 5, 7, 3, 'a').box(6, -1, 0, 5, 7, 3, 'a')
      .box(-9, -3, 0, 3, 2, 3, 'a').box(7, -3, 0, 3, 2, 3, 'a');
    v.box(-7, 4, 3, 3, 1, 1, 'k').box(-6, 3, 3, 1, 3, 1, 'k');
    v.set(6, 6, 3, 'y').set(5, 4, 3, 'b').set(7, 4, 3, 'r').set(6, 2, 3, 'g');
    v.box(-1, 5, 3, 1, 1, 1, 'k').box(1, 5, 3, 1, 1, 1, 'k');
  },
  landscape(v) {
    for (let x = 0; x < 34; x++) for (let z = 0; z < 18; z++) {
      const river = Math.abs(z - (11 + Math.sin(x * .35) * 2.2)) < 2.2, n = hash(x, z);
      v.box(x, 0, z, 1, 2, 1, river ? 'n' : 'd');
      v.set(x, 2, z, river ? (n > .6 ? 's' : 'b') : n > .75 ? 'l' : 'g');
    }
    const peak = (cx, cz, r, lo, hi) => { for (let i = 0; i < r; i++) v.box(cx - r + i, 3 + i, cz - Math.min(r - i, 4), (r - i) * 2 + 1, 1, Math.min(r - i, 4) * 2, i > r - 3 ? 'w' : i > r - 6 ? hi : lo); };
    peak(12, 5, 10, 'b', 's'); peak(22, 4, 7, 'n', 'b');
    const tree = (x, z, h) => { v.box(x, 3, z, 1, h, 1, 'm').ball(x, 3 + h + 1, z, 2.2, 2, 2.2, 'g').set(x, 3 + h + 3, z, 'l'); };
    tree(28, 14, 3); tree(4, 15, 2); tree(30, 5, 2); tree(2, 4, 3);
    const cloud = (x, y, z) => v.box(x, y, z, 7, 1, 3, 'w').box(x + 1, y + 1, z, 4, 1, 3, 'w').box(x + 2, y + 2, z + 1, 2, 1, 1, 'w');
    cloud(1, 14, 6); cloud(24, 16, 8);
  },
  steps(v) {
    const cols = 'vbsglyohr';
    for (let x = 0; x < 9; x++) for (let y = 0; y <= x; y++) v.box(x, y, 0, 1, 1, 3, cols[(x + y) % cols.length]);
  }
};
