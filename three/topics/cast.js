import * as THREE from 'three'; import { Engine } from '../lib/engine.js'; import { Person, V, Q } from '../lib/people.js';
export async function init() {
  const e = new Engine(1400, 900), sc = new THREE.Scene(); const h = await e.hdri('/assets/hdri/kloofendal_48d_partly_cloudy_puresky/kloofendal_48d_partly_cloudy_puresky_2k.hdr');
  sc.environment = h.env; sc.background = new THREE.Color(.45, .62, .75);
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), new THREE.MeshStandardMaterial({ color: 0x8a8a88, roughness: .8 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; sc.add(fl);
  const P = []; const ks = [['claudia', 1.68], ['mike', 1.8], ['nathan', 1.82], ['manuel', 1.8], ['sophia', 1.68]];
  for (let i = 0; i < ks.length; i++) { const p = await Person.load(...ks[i]); p.group.position.x = (i - 2) * 1.5; sc.add(p.group); p.group.updateMatrixWorld(true); P.push(p); }
  const look = { sunDir: V(.5, .8, .6), sunColor: new THREE.Color(1, .95, .86), sunI: 3, skyColor: new THREE.Color(.75, .87, 1), skyI: 1.6, exposure: 1, shadowR: 5, shadowCenter: V(0, 1, 0) };
  window.frame = async (name, posed, cx = 0, cy = .95, d = 9, fov = 24) => {
    const up = () => ({ pos: V(cx + .6, cy + .3, d), look: V(cx, cy, 0), fov });
    for (const p of P) { p.reset(); if (posed) { p.turn('spine_02', Q(8, 0, 0)); p.add('head', Q(10, 25, 0)); const c = p.group.position; p.arm('l', V(c.x + .35, 1.35, .45)); p.arm('r', V(c.x - .3, .95, .3)); p.curl('l', 60); p.curl('r', 20); p.leg('l', V(c.x + .1, .45, .35)); p.leg('r', V(c.x - .1, .1, 0)); p.local('jaw', V(1, 0, 0), 14); } }
    const t0 = performance.now(); e.render(sc, up, 0, 0, look, 48); await e.save(name); return performance.now() - t0; };
}
