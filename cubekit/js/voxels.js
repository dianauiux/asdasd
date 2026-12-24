/* =====================================================================
   Cubekit renderer. One WebGL canvas does two jobs:
   1. snapshot(name)  draws a model once and returns it as a PNG data URL
   2. hero(items)     the live floating scene
   createStudio(canvas) returns {snapshot, hero, count}
   ===================================================================== */
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {PAL, Vox, MODELS} from './models.js';

const cube = new RoundedBoxGeometry(.98, .98, .98, 1, .09);
const plastic = new THREE.MeshStandardMaterial({roughness: .42});
const col = new THREE.Color(), m4 = new THREE.Matrix4(), P = new THREE.Vector3();
const cache = {};

/* Cells of a model, centred, without the cubes nobody can see. */
function cellsOf(name) {
  return cache[name] ??= (() => {
    const v = new Vox(); MODELS[name](v);
    const all = [...v.m].map(([k, c]) => [...k.split(',').map(Number), c]);
    const box = new THREE.Box3(); all.forEach(([x, y, z]) => box.expandByPoint(P.set(x, y, z)));
    const mid = box.getCenter(new THREE.Vector3());
    const seen = all.filter(([x, y, z]) => !(v.has(x + 1, y, z) && v.has(x - 1, y, z) && v.has(x, y + 1, z) && v.has(x, y - 1, z) && v.has(x, y, z + 1) && v.has(x, y, z - 1)));
    return {seen, mid, count: all.length, radius: box.getSize(new THREE.Vector3()).length() / 2 + .5};
  })();
}
function buildModel(name) {
  const {seen, mid, radius} = cellsOf(name);
  const mesh = new THREE.InstancedMesh(cube, plastic, seen.length);
  seen.forEach(([x, y, z, c], i) => { mesh.setMatrixAt(i, m4.makeTranslation(x - mid.x, y - mid.y, z - mid.z)); mesh.setColorAt(i, col.set(PAL[c])); });
  mesh.castShadow = mesh.receiveShadow = true;
  return {mesh, radius};
}

export function createStudio(canvas) {
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const renderer = new THREE.WebGLRenderer({canvas, antialias: true, alpha: true});
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.NeutralToneMapping;
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(28, 1, 1, 800);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture; pm.dispose();
  scene.environmentIntensity = .55;
  const sun = new THREE.DirectionalLight('#fff6e6', 2.6); sun.position.set(-30, 60, 50); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.normalBias = .05; sun.shadow.bias = -.0004;
  Object.assign(sun.shadow.camera, {left: -48, right: 48, top: 48, bottom: -48, near: 5, far: 200});
  scene.add(sun, new THREE.HemisphereLight('#ffffff', '#b9c4d6', .55));
  const tan = Math.tan(camera.fov / 2 * Math.PI / 180);

  /* ----- 1. one still picture of one model ----- */
  function snapshot(name, {w = 480, h = 400, rot = [.22, -.55, 0], fill = 1} = {}) {
    const {mesh, radius} = buildModel(name);
    mesh.rotation.set(...rot); scene.add(mesh);
    renderer.setPixelRatio(1); renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.position.set(0, 0, radius / (tan * Math.min(1, camera.aspect)) / fill); camera.lookAt(0, 0, 0); camera.updateProjectionMatrix();
    renderer.render(scene, camera);
    const url = canvas.toDataURL('image/png');
    scene.remove(mesh); mesh.dispose();
    return url;
  }

  /* ----- 2. the live scene: items float, lean to the pointer, pop on hover, spin on click ----- */
  function hero(layout, {onHover = () => {}} = {}) {
    const group = new THREE.Group(); scene.add(group);
    const items = layout.map((it, i) => {
      const g = new THREE.Group(), {mesh, radius} = buildModel(it.model);
      g.add(mesh); g.position.set(...it.at); g.scale.setScalar(calm ? it.scale ?? 1 : 0); group.add(g);
      return {...it, g, mesh, radius, base: it.scale ?? 1, phase: i * 1.7, spin: 0, spinTo: 0, born: .15 + i * .12};
    });
    const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(9, 9);
    let W = 1, H = 1, time = 0, px = 0, py = 0, hot = -1, dirty = true, moved = false;

    function resize() {
      W = canvas.clientWidth || 1; H = canvas.clientHeight || 1;
      renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(W, H, false);
      camera.aspect = W / H; camera.position.set(0, 0, Math.max(33 / tan, 36 / (tan * camera.aspect))); camera.lookAt(0, 0, 0); camera.updateProjectionMatrix();
      dirty = true;
    }
    function pick() {
      ray.setFromCamera(ndc, camera); let best = -1, near = 1e9;
      items.forEach((it, i) => {
        it.g.getWorldPosition(P); const d = ray.ray.origin.distanceTo(P);
        if (ray.ray.distanceToPoint(P) < it.radius * it.base * .8 && d < near) { near = d; best = i; }
      });
      return best;
    }
    const setHot = i => { if (i === hot) return; hot = i; canvas.classList.toggle('hot', i >= 0); onHover(i, i >= 0 ? items[i].model : ''); dirty = true; };
    const locate = e => { const r = canvas.getBoundingClientRect(); px = (e.clientX - r.left) / r.width * 2 - 1; py = 1 - (e.clientY - r.top) / r.height * 2; ndc.set(px, py); };
    const on = {
      pointermove(e) { locate(e); moved = true; },
      pointerleave() { ndc.set(9, 9); px = py = 0; setHot(-1); },
      click(e) { locate(e); const i = pick(); if (i >= 0) spin(i); }
    };
    for (const k in on) canvas.addEventListener(k, on[k]);
    function spin(i) { const it = items[i]; it.spinTo += Math.PI * 2; if (calm) it.spin = it.spinTo; dirty = true; }

    function step(dt) {
      time += dt;
      if (moved) { moved = false; setHot(pick()); }
      if (calm) { if (!dirty) return; items.forEach((it, i) => { it.g.rotation.set(...it.rot); it.g.scale.setScalar(it.base * (i === hot ? 1.08 : 1)); }); }
      else {
        const k = Math.min(1, dt * 4);
        group.rotation.y += (px * .14 - group.rotation.y) * k; group.rotation.x += (-py * .09 - group.rotation.x) * k;
        items.forEach((it, i) => {
          const t = time * (it.speed ?? 1) + it.phase;
          it.spin += (it.spinTo - it.spin) * Math.min(1, dt * 5);
          it.g.position.y = it.at[1] + Math.sin(t * .9) * .9;
          it.g.rotation.set(it.rot[0] + Math.sin(t * .6) * .07, it.rot[1] + it.spin + Math.sin(t * .5) * .14, it.rot[2] + Math.cos(t * .7) * .05);
          const want = time < it.born ? 0 : it.base * (i === hot ? 1.1 : 1);
          it.g.scale.setScalar(it.g.scale.x + (want - it.g.scale.x) * Math.min(1, dt * 7));
        });
      }
      dirty = false; renderer.render(scene, camera);
    }

    resize();
    const ro = new ResizeObserver(resize); ro.observe(canvas);
    let visible = true, last = performance.now(), raf = 0;
    const io = new IntersectionObserver(e => { visible = e[0].isIntersecting; }); io.observe(canvas);
    const loop = now => { raf = requestAnimationFrame(loop); const dt = Math.min(.05, (now - last) / 1000); last = now; if (visible) step(dt); };
    raf = requestAnimationFrame(loop);

    return {
      names: () => items.map(it => it.model),
      spin, spinAll() { items.forEach((_, i) => spin(i)); },
      /* swap the model of item i, keeping its place and size on screen */
      swap(i, name) {
        const it = items[i], size = it.radius * it.base, next = buildModel(name);
        it.g.remove(it.mesh); it.mesh.dispose(); it.g.add(next.mesh);
        Object.assign(it, {mesh: next.mesh, radius: next.radius, model: name, base: size / next.radius});
        if (!calm) it.g.scale.setScalar(0); dirty = true;
      },
      destroy() { cancelAnimationFrame(raf); ro.disconnect(); io.disconnect(); for (const k in on) canvas.removeEventListener(k, on[k]); renderer.dispose(); }
    };
  }

  return {snapshot, hero, count: name => cellsOf(name).count};
}
