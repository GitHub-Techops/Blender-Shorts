// Everything a new Short needs besides its own shots: acting, camera moves, word timing, cast, sets, the light-blue cutaway stage, x-ray people
// and the frame function render.py calls. A topic file only lists its shots: see topics/_starter.js (python tools/make.py scene <topic>).
import * as THREE from 'three';
import { Engine } from './engine.js'; import { Person, Q } from './people.js'; import { smoothHead } from './smooth.js'; import { addFace } from './face.js'; import { addHair } from './hair.js';
import { V, kf, ss, mix, clamp, rng, dress, grains, gltf } from './world.js'; import * as outdoor from './outdoor.js';
export { THREE, V, Q, kf, ss, mix, clamp, rng, grains, gltf, outdoor };
export const C = (r, g, b) => new THREE.Color(r, g, b), FPS = 24, MAGENTA = C(.80, .008, .20), RED = C(.75, .03, .015), BLUE = C(.03, .25, .95), YELLOW = C(1, .72, .02), STAGE = C(.36, .62, .86);
export const HEIGHT = { mike: 1.80, nathan: 1.82, manuel: 1.80, claudia: 1.68, carla: 1.70, sophia: 1.68 };          // rosalynx has no skeleton
const PRINT = { mike: [-.021, 1.33, .100, .0157] };                                                                    // where @WhyInsideFilms sits on the chest

// ---------------------------------------------------------------- acting
/** a: at (Vector3 on the ground), yaw deg, hipY, hipX/Z, lean, twist, sway, feet {l,r:[x,y,z,pitch,yaw]} (person space ankle), hands {l,r: Vector3 world,
    function(person) or null}, pole {l,r}, curl {l,r}, head [pitch,yaw,roll], jaw 0-15, rot (Quaternion: lying, rolling, upside down), face {brow,sad,smile} (negative sad = angry), lid, knee, armZ */
export function pose(p, a) {
  p.reset(); const g = p.group; g.position.copy(a.at); g.rotation.set(0, (a.yaw ?? 0) * Math.PI / 180, 0); if (a.rot) g.quaternion.multiply(a.rot); g.updateMatrixWorld(true);
  const h0 = p.at0('hip'), hip = V((a.hipX ?? 0), a.hipY ?? h0.y - .015, h0.z + (a.hipZ ?? 0)); p.hip(hip, Q((a.lean ?? 0) * .35, a.twist ?? 0, a.sway ?? 0));
  const L = a.lean ?? 0; p.turn('spine_01', Q(L * .55, (a.twist ?? 0) * 1.1, (a.sway ?? 0) * .5)); p.turn('spine_02', Q(L * .8, (a.twist ?? 0) * 1.3, 0)); p.turn('spine_03', Q(L, (a.twist ?? 0) * 1.4, 0));
  const hd = a.head ?? [0, 0, 0]; p.turn('neck', Q(L * .5 + hd[0] * .5, hd[1] * .5, hd[2] * .5)); p.turn('head', Q(hd[0], hd[1], hd[2]));
  const w = v => g.localToWorld(v);
  for (const s of ['l', 'r']) { const k = s === 'l' ? 1 : -1, f0 = p.at0('foot_' + s), f = a.feet?.[s] ?? [f0.x, .09, f0.z, 0, 0];
    p.leg(s, w(V(f[0], f[1] + f0.y - .09, f[2])), V(k * (a.knee ?? .12), .1, 1).applyQuaternion(g.quaternion)); p.turn('foot_' + s, Q(f[3] ?? 0, f[4] ?? k * 6, 0));
    let hh = a.hands?.[s]; if (typeof hh === 'function') hh = hh(p); hh = hh ?? w(V(k * .27, (a.hipY ?? h0.y) - .07, .10 + (a.armZ?.[s] ?? 0))); p.arm(s, hh, (a.pole?.[s] ?? V(k * .55, -.5, -.8)).clone().applyQuaternion(g.quaternion)); p.curl(s, a.curl?.[s] ?? 26); }
  p.face?.({ jaw: (a.jaw ?? 0) / 15, ...a.face }); p.local('jaw', V(1, 0, 0), a.jaw ?? 0); for (const s of ['l', 'r']) { p.local('eyelid_' + s, V(1, 0, 0), a.lid ?? 0); }
}
/** a natural walk: person, t seconds -> the pose fields to spread into pose(); .z = distance walked */
export function walk(who, t, { T = .56, step = .60, lift = .13, swing = .26, hipY = who.at0('hip').y * .948, lean = 3, arms = .90, x = 0 } = {}) {
  const foot = off => { const c = t / (2 * T) + off, i = Math.floor(c), f = c - i, sw = ss(.5, 1, f), z = (i - off) * step * 2 + sw * step * 2; return [0, .09 + (f > .5 ? Math.sin((f - .5) * 2 * Math.PI) * lift : 0), z, f > .5 ? kf(f, [[.5, 34], [.72, 24], [.93, -20], [1, -14]]) : kf(f, [[0, -14], [.09, 0], [.36, 0], [.5, 34]])]; };
  const l = foot(0), r = foot(.5), z = t / T * step - step * .5 + .14, ph = t / T * Math.PI; return { z, hipY: hipY + .018 * Math.cos(ph * 2 + .6), hipZ: z, lean, twist: 5 * Math.sin(ph), sway: 1.6 * Math.sin(ph), feet: { l: [.10, l[1], l[2], l[3], 5], r: [-.10, r[1], r[2], r[3], -5] },
    hands: { l: p => p.group.localToWorld(V(.30, arms, z + .05 - swing * Math.sin(ph))), r: p => p.group.localToWorld(V(-.30, arms, z + .05 + swing * Math.sin(ph))) } }; }
export const thigh = (p, k) => p.pos('upperleg_l').lerp(p.pos('lowerleg_l'), .72).add(V(k * .10 + .01, .02, .0));
export const headW = p => p.pos('head').add(V(0, .09, 0)), breathe = s => Math.sin(s * 1.9) * .006;
export const heave = (s, f = 9) => Math.pow(Math.max(0, Math.sin(s * f)), 2);       // one pull after the other

// ---------------------------------------------------------------- camera and light
export const Lk = (sun, sunI = 3.1, skyI = 2.5, x = {}) => ({ sunDir: sun, sunColor: C(1, .93, .82), sunI, skyColor: C(.72, .86, 1), skyI, sunSize: .02, exposure: .92, ...x });
/** camera keys [time, px,py,pz, lookx,looky,lookz, fov]; x = {aperture, focus, shadowR, shadowCenter, mirror, roll} */
export const cam = (s, ks, x = {}) => { const [px, py, pz, lx, ly, lz, fov] = kf(s, ks.map(k => [k[0], k.slice(1)])); return { pos: V(px, py, pz), look: V(lx, ly, lz), fov, aperture: .006, ...x }; };
export const wob = (v, s, a = .006) => { v.pos.add(V(Math.sin(s * 1.7) * a, Math.sin(s * 2.3 + 1) * a * .7, 0)); return v; };   // a held camera is never dead still
/** time of a spoken word inside its shot */
export const wordIn = (tl, sh, w, k = 0) => { const S = tl.shots[sh - 1], n = x => x.toLowerCase().replace(/[^\w']/g, ''), hit = tl.words.filter(x => x.start >= S.start - .001 && x.start < S.end - .001 && n(x.word) === n(w))[k]; if (!hit) throw Error(`shot ${sh}: no word '${w}'`); return hit.start - S.start; };

// ---------------------------------------------------------------- the genre's cutaway look
/** x-ray: k 0 = solid, 1 = clear glass body with bright edges */
export function xray(p, k, color = C(.55, .80, 1)) { for (const m of p.meshes) { let u = m.userData.xr; if (!u) { if (k <= 0) continue; const a = m.material, b = a.clone(); u = m.userData.xr = { solid: a, glass: b, k: { value: 0 }, c: { value: new THREE.Color() } }; b.transparent = true; b.depthWrite = false; const old = a.onBeforeCompile;
      b.onBeforeCompile = (s, r) => { old?.call(a, s, r); s.uniforms.xk = u.k; s.uniforms.xc = u.c; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float xk;uniform vec3 xc;').replace('#include <opaque_fragment>', '{float f=pow(1.-abs(dot(normalize(vViewPosition),normal)),2.2);outgoingLight=mix(outgoingLight,xc*(.25+1.5*f),xk);diffuseColor.a*=mix(1.,.10+.75*f,xk);}\n#include <opaque_fragment>'); }; b.customProgramCacheKey = () => 'xr' + a.customProgramCacheKey(); }
    u.k.value = k; u.c.value.copy(color); m.material = k > 0 ? u.glass : u.solid; } if (p.hair) p.hair.visible = k <= .3; }
/** the part that matters: glowing material (magenta, RED, BLUE); pulse it with .emissiveIntensity */
export const glow = (color = MAGENTA, k = .8) => new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: k, roughness: .35 });
export function arrow() { const s = new THREE.Shape(); [[-.022, -.09], [.022, -.09], [.022, .02], [.06, .02], [0, .10], [-.06, .02], [-.022, .02]].forEach((p, i) => i ? s.lineTo(...p) : s.moveTo(...p)); const m = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .02, bevelSize: .005, bevelThickness: .005, bevelSegments: 4 }), new THREE.MeshStandardMaterial({ color: YELLOW, emissive: C(.5, .3, 0), roughness: .35 })); m.castShadow = true; return m; }

// ---------------------------------------------------------------- the topic
/** start({topic, sets: {main: 'park'}, extras: ['nathan'], load(t), shots: {1(s, t) {...}}, sceneOf: {3: 'stage'}, looks: {3: {...}}})
    t: e, tl, script, T(n) shot length, word(n, 'w', k), scenes[name], people[key], male, female, show(sceneName, ...people or objects), objects registered with own(name, object, set) */
export async function start(def) {
  const get = async u => { const r = await fetch(u); return r.ok ? r.json() : null; }, t = { o: {}, people: {}, scenes: {}, sets: {} }, id = def.topic; t.e = new Engine(innerWidth, innerHeight); t.tl = def.tl ?? await get(`/videos/${id}/timeline.json`); t.script = def.script ?? await get(`/videos/${id}/script.json`); if (!t.tl) throw Error(`videos/${id}/timeline.json missing: voice the script first`);
  const ff = new FontFace('Montserrat', 'url(/assets/fonts/Montserrat-ExtraBold.ttf)', { weight: '800' }); document.fonts.add(await ff.load());
  t.word = (n, w, k) => wordIn(t.tl, n, w, k); t.T = n => (t.tl.shots[n - 1]?.frames ?? 24) / FPS;
  for (const [k, v] of Object.entries(def.sets ?? { main: 'park' })) { const s = typeof v === 'function' ? await v(t) : await outdoor.build(...(Array.isArray(v) ? [v[0], t.e, v[1]] : [v, t.e])); t.sets[k] = s; t.scenes[k] = s.scene; }
  { const s = t.scenes.stage = new THREE.Scene(), f = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), new THREE.MeshStandardMaterial({ color: STAGE.clone().multiplyScalar(.9), roughness: .9 })); s.background = STAGE; s.environment = Object.values(t.scenes)[0].environment; s.fog = new THREE.Fog(STAGE, 5, 14); f.rotation.x = -Math.PI / 2; f.receiveShadow = true; s.add(f); t.stageFloor = f; t.sets.stage = { look: Lk(V(-.45, .75, .75), 2.6, 2.6, { exposure: .95 }) }; }
  const ro = t.script?.roster ?? {}, keys = [...new Set([ro.male, ro.female, ...(def.extras ?? [])].filter(Boolean))];
  await Promise.all(keys.map(async k => { if (!HEIGHT[k]) throw Error(`${k} cannot act here (no skeleton)`); const p = t.people[k] = await Person.load(k, HEIGHT[k]); smoothHead(p); addFace(p); if (k === 'mike') addHair(p); dress(p, k === ro.male ? PRINT[k] : null); })); t.male = t.people[ro.male]; t.female = t.people[ro.female];
  t.own = (name, obj) => { t.o[name] = obj; return obj; };
  t.show = (set, ...xs) => { const sc = t.scenes[set]; for (const x of [...Object.values(t.people), ...Object.values(t.o)]) (x.group ?? x).visible = false; for (const x of xs) { const g = x.group ?? x; g.visible = true; if (g.parent !== sc) sc.add(g); } };
  await def.load?.(t); const main = Object.keys(t.scenes)[0], setOf = n => def.sceneOf?.[n] ?? main; window.count = n => t.tl.shots[n - 1]?.frames ?? 24;
  window.frame = async (n, f, out, N = 48) => { const s = (f - 1) / FPS, T = t.T(n), set = setOf(n), look = { ...t.sets[set].look, ...def.looks?.[n] }; if (!def.shots[n]) throw Error(`no shot ${n}`); def.before?.(t, n); const up = x => def.shots[n](clamp(x, 0, T), t); t.e.render(t.scenes[set], up, s, .5 / FPS, look, N); { const gl = t.e.r?.getContext?.() ?? t.e.renderer?.getContext?.(); if (!gl) throw Error('no gl context to check'); if (gl.isContextLost()) throw Error(`graphics context lost at shot ${n} frame ${f} (video memory?): frame not saved`); } await t.e.save(out); return 1; };
  return t; }
