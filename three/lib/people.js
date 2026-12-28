// The project's rigged people (Renderpeople and Mixamo skeletons) for Three.js: absolute bone turns in the person's own
// space (x = their left, y = up, z = forward) and two-bone reach for arms and legs. Everything is set fresh each call.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const MIX = { hip: 'Hips', spine_01: 'Spine', spine_02: 'Spine1', spine_03: 'Spine2', neck: 'Neck', head: 'Head' };
for (const [s, S] of [['l', 'Left'], ['r', 'Right']]) {
  Object.assign(MIX, { [`shoulder_${s}`]: S + 'Shoulder', [`upperarm_${s}`]: S + 'Arm', [`lowerarm_${s}`]: S + 'ForeArm', [`hand_${s}`]: S + 'Hand',
    [`upperleg_${s}`]: S + 'UpLeg', [`lowerleg_${s}`]: S + 'Leg', [`foot_${s}`]: S + 'Foot', [`ball_${s}`]: S + 'ToeBase' });
  for (const f of ['index', 'middle', 'ring', 'pinky', 'thumb']) for (const k of [1, 2, 3]) MIX[`${f}_0${k}_${s}`] = `${S}Hand${f[0].toUpperCase() + f.slice(1)}${k}`;
}
// what each mesh of a many-part character is (the loader renames the meshes, the materials keep their names)
const PART = Object.fromEntries(['body', 'bracelet', 'sweatshirt', 'pants', 'hair', 'shirt', 'shoes'].map((k, i) => ['MikeAlger_Material' + (i ? '.' + i : ''), k]));
const D = Math.PI / 180, Y = new THREE.Vector3(0, 1, 0);
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const Q = (x = 0, y = 0, z = 0) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x * D, y * D, z * D, 'YXZ'));

/** some downloads carry broken normals on a few triangles (Mike's inner jeans seam glowed): where a vertex normal is empty or
    points against its own faces, use the faces' normal */
function fixNormals(m, all) {
  const g = m.geometry, P = g.attributes.position, N = g.attributes.normal, I = g.index.array, n = P.count, key = new Map(), id = new Int32Array(n), F = Array.from({ length: n }, () => V()), a = V(), b = V(), c = V(), f = V(); let bad = 0; g.computeBoundingSphere(); const q = 2e4 / g.boundingSphere.radius;
  for (let i = 0; i < n; i++) { const k = [P.getX(i), P.getY(i), P.getZ(i)].map(x => Math.round(x * q)).join(); if (!key.has(k)) key.set(k, i); id[i] = key.get(k); }
  for (let i = 0; i < I.length; i += 3) { a.fromBufferAttribute(P, I[i]); b.fromBufferAttribute(P, I[i + 1]); c.fromBufferAttribute(P, I[i + 2]); f.crossVectors(b.sub(a), c.sub(a)); for (let k = 0; k < 3; k++) F[id[I[i + k]]].add(f); }
  for (let i = 0; i < n; i++) { const w = F[id[i]]; if (w.lengthSq() === 0) continue; f.copy(w).normalize(); a.fromBufferAttribute(N, i); const l = a.length(); if (!all && l > .5 && a.dot(f) / l > .1) continue; bad++; N.setXYZ(i, f.x, f.y, f.z); }
  if (bad) console.log('normals repaired', m.userData.part || m.name, bad, 'of', n);
}
export class Person {
  static async load(key, height, opt = {}) {
    const g = await new GLTFLoader().loadAsync(`/assets/characters/${key}/${key}.glb`);
    const p = new Person(); p.key = key; p.group = new THREE.Group(); p.inner = new THREE.Group(); p.group.add(p.inner); p.inner.add(g.scene);
    p.meshes = []; g.scene.traverse(o => { if (o.isSkinnedMesh) { p.meshes.push(o); o.userData.part = PART[o.material.name] ?? ''; o.castShadow = o.receiveShadow = true; o.frustumCulled = false; } else if (o.isMesh) o.visible = false; });
    p.bones = []; g.scene.traverse(o => { if (o.isBone) p.bones.push(o); });
    // bind pose: each bone's world matrix from its inverse bind matrix
    g.scene.updateMatrixWorld(true);
    const bind = new Map(); for (const m of p.meshes) m.skeleton.bones.forEach((b, i) => { if (!bind.has(b)) bind.set(b, m.matrixWorld.clone().multiply(m.bindMatrixInverse).multiply(m.skeleton.boneInverses[i].clone().invert())); });
    const walk = o => { if (o.isBone && bind.has(o)) { const l = o.parent.matrixWorld.clone().invert().multiply(bind.get(o)); l.decompose(o.position, o.quaternion, o.scale); o.updateMatrix(); }
      o.matrixWorld.multiplyMatrices(o.parent ? o.parent.matrixWorld : new THREE.Matrix4(), o.matrix); o.children.forEach(walk); };
    if (!opt.keep) { g.scene.updateMatrix(); walk(g.scene); }
    p.group.updateMatrixWorld(true);
    const box = p.box(); const s = height / (box.max.y - box.min.y); p.inner.scale.setScalar(s);
    p.inner.position.set(-(box.min.x + box.max.x) / 2 * s, -box.min.y * s, 0); p.group.updateMatrixWorld(true);
    p.rest = new Map(); for (const b of p.bones) p.rest.set(b, { q: b.quaternion.clone(), p: b.position.clone(), w: b.getWorldQuaternion(new THREE.Quaternion()), at: b.getWorldPosition(V()), s: b.scale.clone() });
    p.map = {}; const hz = p.at0('hip').z; p.inner.position.z = -hz; p.group.updateMatrixWorld(true); for (const b of p.bones) p.rest.get(b).at = b.getWorldPosition(V());
    p.meshes.forEach(m => fixNormals(m, ['manuel', 'nathan', 'sophia'].includes(key)));   // stored normals 40-80 degrees off: Manuel's face, the arms of all three (dark patches)
    p.height = height; return p;
  }
  box() { const b = new THREE.Box3(), v = V(); for (const m of this.meshes) { m.skeleton.update(); const n = m.geometry.attributes.position.count; for (let i = 0; i < n; i += 7) { m.getVertexPosition(i, v); v.applyMatrix4(m.matrixWorld); b.expandByPoint(v); } } return b; }
  bone(n) { if (this.map[n]) return this.map[n]; for (const c of [n, MIX[n]]) { if (!c) continue; const re = new RegExp(`(^|_)${c}(_\\d+)?$`); const b = this.bones.find(x => re.test(x.name)); if (b) return this.map[n] = b; } return null; }
  at0(n) { return this.rest.get(this.bone(n)).at.clone(); }
  reset() { for (const [b, r] of this.rest) { b.quaternion.copy(r.q); b.position.copy(r.p); } this.group.updateMatrixWorld(true); }
  _gq() { return this.group.getWorldQuaternion(new THREE.Quaternion()); }
  /** absolute turn q (person space) applied on top of the bone's rest orientation */
  turn(n, q) { const b = this.bone(n); if (!b) return; const pw = b.parent.getWorldQuaternion(new THREE.Quaternion()); b.quaternion.copy(pw.invert().multiply(this._gq()).multiply(q).multiply(this.rest.get(b).w)); b.updateMatrixWorld(true); }
  /** turn q (person space) added to whatever the parents already did */
  add(n, q) { const b = this.bone(n); if (!b) return; const w = b.getWorldQuaternion(new THREE.Quaternion()), g = this._gq(); const nw = g.clone().multiply(q).multiply(g.invert()).multiply(w); b.quaternion.copy(b.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(nw)); b.updateMatrixWorld(true); }
  /** turn about an axis given in the bone's REST person-space frame, carried along with the parents (fingers, jaw, lids) */
  local(n, axis, deg) { const b = this.bone(n); if (!b) return; const r = this.rest.get(b); const a = axis.clone().applyQuaternion(r.w.clone().invert()).normalize(); b.quaternion.copy(r.q).multiply(new THREE.Quaternion().setFromAxisAngle(a, deg * D)); b.updateMatrixWorld(true); }
  pos(n) { return this.bone(n).getWorldPosition(V()); }
  hip(p, q) { const b = this.bone('hip'); b.position.copy(b.parent.worldToLocal(this.group.localToWorld(p.clone()))); b.updateMatrixWorld(true); this.turn('hip', q); }
  aim(n, child, dir, hint) { // point bone n's child direction along world dir; hint = [restVec, worldVec] keeps the roll
    const b = this.bone(n), g = this._gq(), r0 = this.rest.get(this.bone(child)).at.clone().sub(this.rest.get(b).at).normalize();
    const d = dir.clone().normalize().applyQuaternion(g.clone().invert());
    const basis = (z, x) => { const Z = z.clone().normalize(), X = x.clone().addScaledVector(Z, -x.dot(Z)).normalize(), YY = Z.clone().cross(X); return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(X, YY, Z)); };
    const q = hint ? basis(d, hint[1].clone().applyQuaternion(g.clone().invert())).multiply(basis(r0, hint[0]).invert()) : new THREE.Quaternion().setFromUnitVectors(r0, d);
    this.turn(n, q);
  }
  /** two-bone reach: a, b, c bone names, target and pole direction in world space, bend = rest bend direction */
  ik(a, b, c, target, pole, bend) {
    const A = this.pos(a), l1 = this.at0(b).distanceTo(this.at0(a)), l2 = this.at0(c).distanceTo(this.at0(b)); const T = target.clone().sub(A); let d = Math.min(T.length(), (l1 + l2) * .9995); d = Math.max(d, Math.abs(l1 - l2) * 1.01);
    const n = T.normalize(), P = pole.clone().addScaledVector(n, -pole.dot(n)).normalize(), ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), sa = Math.sqrt(Math.max(0, 1 - ca * ca));
    const e = n.clone().multiplyScalar(ca).addScaledVector(P, sa); this.aim(a, b, e, [bend, P]);
    const E = this.pos(b); this.aim(b, c, A.clone().addScaledVector(n, d).sub(E), [bend, P]);
  }
  arm(s, target, pole) { this.ik(`upperarm_${s}`, `lowerarm_${s}`, `hand_${s}`, target, pole ?? V(0, -1, -.4).applyQuaternion(this._gq()), V(0, 0, -1)); }
  leg(s, target, pole) { this.ik(`upperleg_${s}`, `lowerleg_${s}`, `foot_${s}`, target, pole ?? V(0, .1, 1).applyQuaternion(this._gq()), V(0, 0, 1)); }
  curl(s, deg, thumb = deg * .4) { const k = s === 'l' ? 1 : -1; for (const f of ['index', 'middle', 'ring', 'pinky']) [.9, 1.1, .7].forEach((m, i) => this.local(`${f}_0${i + 1}_${s}`, V(0, 0, 1), -k * deg * m)); for (const i of [2, 3]) this.local(`thumb_0${i}_${s}`, V(0, 1, 0), k * -thumb); }
}
