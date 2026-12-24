/* Cubekit page: theme, category cards, hero scene. */
import {MODELS} from './models.js';
import {createStudio} from './voxels.js';

const $ = id => document.getElementById(id), root = document.documentElement;

/* ---------- Theme: Light / Dark / System ---------- */
const dark = matchMedia('(prefers-color-scheme: dark)'), btns = [...document.querySelectorAll('.theme button')];
let mode = 'system'; try { mode = localStorage.getItem('cubekit-theme') || mode; } catch {}
const paint = () => {
  root.dataset.theme = mode !== 'system' ? mode : dark.matches ? 'dark' : 'light';
  btns.forEach(b => b.setAttribute('aria-checked', b.dataset.mode === mode));
};
btns.forEach(b => b.onclick = () => { mode = b.dataset.mode; try { localStorage.setItem('cubekit-theme', mode); } catch {} paint(); });
dark.addEventListener('change', paint); paint();

/* ---------- Content ---------- */
const CATS = [
  {name: 'Interface', model: 'star',    tint: '#ffd21f', rot: [.12, -.4, 0]},
  {name: 'Feelings',  model: 'heart',   tint: '#ff7a8a', rot: [.12, -.4, 0]},
  {name: 'Nature',    model: 'tree',    tint: '#6fd08a', rot: [.28, -.6, 0]},
  {name: 'Weather',   model: 'cloud',   tint: '#7cc8f5', rot: [.3, -.5, 0]},
  {name: 'Homes',     model: 'house',   tint: '#f0b98a', rot: [.3, -.65, 0]},
  {name: 'Play',      model: 'gamepad', tint: '#a9b4e8', rot: [.15, -.4, .08]}
];
const HERO = [   // first item is the centrepiece that the cards swap
  {model: 'rainbow', at: [3, 9, 0],     rot: [.2, -.55, -.3],  scale: 1.12},
  {model: 'smiley',  at: [17, -12, 6],   rot: [.1, -.4, .2],    scale: 1},
  {model: 'tv',      at: [-13, -19, 4], rot: [.3, .55, -.3],   scale: .95},
  {model: 'gear',    at: [-24, 19, -4], rot: [.25, .5, .1],    scale: .95},
  {model: 'cursor',  at: [9, -25, 8],   rot: [0, -.35, 0],     scale: .8},
  {model: 'eyes',    at: [27, 14, 0],   rot: [0, -.45, .35],   scale: .8},
  {model: 'plus',    at: [-19, 2, 6],   rot: [.3, .4, .2],     scale: 1.2, speed: 1.6},
  {model: 'plus',    at: [4, -13, 10],  rot: [.2, -.5, .3],    scale: 1.2, speed: 1.4}
];
const title = s => s[0].toUpperCase() + s.slice(1);

let studio;
try { studio = createStudio($('stage')); }
catch (e) { console.error(e); $('fail').hidden = false; $('stage').hidden = true; }

const cats = $('cats');
if (studio) {
  $('stat-models').textContent = Object.keys(MODELS).length;
  $('stat-cubes').textContent = Object.keys(MODELS).reduce((n, m) => n + studio.count(m), 0).toLocaleString('en');

  /* Stills first: the same canvas draws each card picture once. */
  cats.innerHTML = CATS.map((c, i) => `
    <li><article class="cat" style="--tint:${c.tint}">
      <img src="${studio.snapshot(c.model, {w: 480, h: 400, rot: c.rot, fill: 1.3})}" alt="" width="480" height="400">
      <div class="cat__row">
        <div><h3>${c.name}</h3><p>${title(c.model)}, ${studio.count(c.model)} cubes</p></div>
        <button data-i="${i}" aria-pressed="false" aria-label="Put the ${c.model} on stage"><svg aria-hidden="true"><use href="#i-arrow"/></svg></button>
      </div>
    </article></li>`).join('');
  $('art-land').src = studio.snapshot('landscape', {w: 1200, h: 680, rot: [.42, -.62, 0], fill: 1.3});
  $('art-steps').src = studio.snapshot('steps', {w: 480, h: 400, rot: [.2, -.5, 0], fill: 1.1});

  const hero = studio.hero(HERO);
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) { $('spin').hidden = false; $('spin').onclick = () => hero.spinAll(); }
  cats.onclick = e => {
    const b = e.target.closest('button'); if (!b) return;
    const c = CATS[+b.dataset.i];
    hero.swap(0, c.model);
    cats.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
    $('live').textContent = `${title(c.model)} is on stage`;
    $('top').scrollIntoView();
  };
  window.cubekit = hero;
} else {
  /* No WebGL: keep the cards readable without pictures. */
  cats.innerHTML = CATS.map(c => `<li><article class="cat" style="--tint:${c.tint}"><div class="cat__row"><div><h3>${c.name}</h3><p>${title(c.model)}</p></div></div></article></li>`).join('');
  document.querySelector('.banner__art').hidden = true; $('art-steps').hidden = true;
}
