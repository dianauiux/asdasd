/* Brickworld page: build cards, labels, dock, counter, theme. */
import {SITES} from './figures.js';
import {createBrickworld} from './brickworld.js';

const $ = id => document.getElementById(id), root = document.documentElement;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

/* One card per site, in SITES order. */
const CARDS = [
  {c:'red',    text:'The keep in the middle of the island. Knock it down and a dragon with open wings takes its place.'},
  {c:'blue',   text:'On the launch pad at the back. The same bricks come back as a robot with glowing eyes.'},
  {c:'green',  text:'An orchard tree with six red apples. Its trunk and leaves stretch into a spotted giraffe.'},
  {c:'purple', text:'Four sails over the west field. Take it apart and a dinosaur stomps out.'},
  {c:'yellow', text:'A yellow house with lit windows. Its walls turn into an elephant with a red saddle.'},
  {c:'orange', text:'Striped red and white on the harbour rocks. It rebuilds as a ship under full sail.'},
  {c:'sky',    text:'A bath duck floating in the bay. Give it a tap and a whale comes up to spout.'}
];
const cards = $('cards');
cards.innerHTML = SITES.map((s, i) => `
  <li class="brick" style="--c:var(--brick-${CARDS[i].c})">
    <p class="brick__meta">${s.water ? 'In the water' : 'On land'}</p>
    <h3>${s.figures.join(' and ')}</h3>
    <p>${CARDS[i].text}</p>
    <button class="btn" data-i="${i}" hidden></button>
  </li>`).join('');

const dock = $('dock'), tag = $('tag'), seen = new Set();
let world, hot = -1;
const refresh = () => {
  const names = world.names(); names.forEach(n => seen.add(n));
  names.forEach((n, i) => {
    dock.children[i].textContent = n; dock.children[i].classList.toggle('on', i === hot);
    const next = SITES[i].figures[(SITES[i].figures.indexOf(n) + 1) % SITES[i].figures.length];
    cards.children[i].querySelector('.btn').textContent = `Build the ${next}`;
  });
  $('count').textContent = `${seen.size} of ${world.total} found`;
  if (hot >= 0) tag.textContent = names[hot];
};

try {
  world = createBrickworld($('stage'), {
    onHover(i) { hot = i; tag.classList.toggle('on', i >= 0); refresh(); },
    onBuild(i, name) { refresh(); if (document.activeElement === dock.children[i]) $('live').textContent = name + ' built'; }
  });
} catch (e) { console.error(e); $('fail').hidden = false; $('stage').hidden = true; }

if (world) {
  dock.innerHTML = world.names().map((n, i) => `<button id="build-${i}" data-i="${i}"></button>`).join('');
  dock.onclick = e => { const b = e.target.closest('button'); if (b) { world.touch(); world.rebuild(+b.dataset.i); } };
  /* Card buttons take the visitor back to the island and rebuild there. */
  cards.querySelectorAll('.btn').forEach(b => b.hidden = false);
  cards.onclick = e => {
    const b = e.target.closest('.btn'); if (!b) return;
    $('world').scrollIntoView({behavior: calm ? 'auto' : 'smooth'});
    world.touch();
    if (world.rebuild(+b.dataset.i)) $('live').textContent = world.names()[+b.dataset.i] + ' built';
  };
  refresh();
  (function follow() {
    requestAnimationFrame(follow); if (hot < 0) return;
    const [x, y] = world.project(hot), w = tag.offsetWidth, W = $('world').clientWidth;
    tag.style.transform = `translate(${Math.max(12, Math.min(W - w - 12, x - w / 2))}px,${Math.max(12, y - 34)}px)`;
  })();
  window.brickworld = world;
}

/* Day / Night / System. "System" follows the host page's data-theme, then the OS. */
const dark = matchMedia('(prefers-color-scheme: dark)'), btns = [...document.querySelectorAll('[role=radiogroup] button')];
let mode = 'system'; try { mode = localStorage.getItem('brickworld-theme') || mode; } catch {}
const paint = () => {
  const look = mode !== 'system' ? mode : root.dataset.theme || (dark.matches ? 'dark' : 'light');
  root.dataset.look = look; world?.setLook(look);
  btns.forEach(b => b.setAttribute('aria-checked', b.dataset.mode === mode));
};
btns.forEach(b => b.onclick = () => { mode = b.dataset.mode; try { localStorage.setItem('brickworld-theme', mode); } catch {} paint(); });
dark.addEventListener('change', paint);
new MutationObserver(paint).observe(root, {attributes: true, attributeFilter: ['data-theme']});
paint();
