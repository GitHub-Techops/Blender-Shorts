// A real tree that breaks and falls: a light Poly Haven conifer cut at `yb` into a stump and a top that tips about a hinge on the +z side.
// Used by falling_tree. tree.set({at, yaw, tilt, slide}) places it; everything is a pure function of its arguments.
import * as THREE from 'three'; import { V, rng } from './world.js'; import { plants } from './outdoor.js';
const R = Math.PI / 180;
/** the triangles of g whose centre passes keep(x, y, z) */
function part(g, keep) { const s = g.index ? g : g.clone(), P = g.attributes.position, I = s.index ? s.index.array : Uint32Array.from({ length: P.count }, (_, i) => i), out = []; for (let i = 0; i < I.length; i += 3) { const [a, b, c] = [I[i], I[i + 1], I[i + 2]]; if (keep((P.getX(a) + P.getX(b) + P.getX(c)) / 3, (P.getY(a) + P.getY(b) + P.getY(c)) / 3, (P.getZ(a) + P.getZ(b) + P.getZ(c)) / 3)) out.push(a, b, c); } const q = new THREE.BufferGeometry(); for (const k in g.attributes) q.setAttribute(k, g.attributes[k]); q.setIndex(out); q.computeBoundingSphere(); return q; }
export class Tree {
  /** variant 0-2, scale, yb = break height in metres (after scaling), only = keep nothing above this height (cutaway trunk) */
  static async load(id = 'fir_tree_01', { variant = 0, scale = 1.3, yb = .95, seed = 4, only = 0, mat } = {}) {
    const o = new Tree(), ps = (await plants(id))[variant], r = rng(seed), y0 = yb / scale; const bark = ps.reduce((a, p) => { const b = new THREE.Box3().setFromBufferAttribute(p.geometry.attributes.position); return b.min.y < .2 && (!a || p.geometry.attributes.position.count > a.geometry.attributes.position.count) ? p : a; }, null);
    let cx = 0, cz = 0, n = 0; const P = bark.geometry.attributes.position; for (let i = 0; i < P.count; i++) if (Math.abs(P.getY(i) - y0) < .06) { cx += P.getX(i); cz += P.getZ(i); n++; } cx /= n; cz /= n; let rad = 0; for (let i = 0; i < P.count; i++) if (Math.abs(P.getY(i) - y0) < .06) rad += Math.hypot(P.getX(i) - cx, P.getZ(i) - cz) / n;
    o.r = rad * scale; o.yb = yb; o.h = Math.max(...ps.map(p => p.h)) * scale; o.group = new THREE.Group(); o.top = new THREE.Group(); o.stump = new THREE.Group(); o.group.add(o.stump, o.top);
    const jag = (x, z) => { const a = Math.atan2(x - cx, z - cz); return y0 + .10 * Math.sin(a * 2 + 1) + .07 * Math.sin(a * 5 + 2) + .05 * Math.sin(a * 11); };
    const add = (g, m, to, dy) => { g.translate?.(0, 0, 0); const k = new THREE.Mesh(g, mat ?? m); k.scale.setScalar(scale); k.position.set(-cx * scale, dy, -cz * scale); k.castShadow = k.receiveShadow = true; k.frustumCulled = false; to.add(k); return k; };
    o.meshes = []; for (const p of ps) { if (only && p !== bark) continue; if (p === bark) o.meshes.push(add(part(p.geometry, (x, y, z) => y < jag(x, z) && Math.hypot(x - cx, z - cz) < rad * 2.5), p.material, o.stump, 0), add(part(p.geometry, (x, y, z) => y >= jag(x, z) && (!only || y < only / scale)), p.material, o.top, -yb)); else add(p.geometry, p.material, o.top, -yb); }
    o.pivot = V(0, yb, o.r * .85); for (const c of o.top.children) c.position.z -= o.pivot.z;
    if (!mat) for (const [to, up] of [[o.stump, 1], [o.top, -1]]) { const g = new THREE.ConeGeometry(1, 1, 5, 1); g.translate(0, .5, 0); const N = 620, im = new THREE.InstancedMesh(g, new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .85 }), N), M = new THREE.Matrix4(), q = new THREE.Quaternion(), c = new THREE.Color();
      for (let i = 0; i < N; i++) { const a = r() * 6.283, d = Math.sqrt(r()) * o.r * .93, x = Math.sin(a) * d, z = Math.cos(a) * d, L = .10 + .34 * r() * r() + .10 * (d / o.r), w = .010 + .020 * r(); q.setFromEuler(new THREE.Euler((up > 0 ? 0 : Math.PI) + (r() - .5) * .22, r() * 6, (r() - .5) * .22)); im.setMatrixAt(i, M.compose(V(x, (up > 0 ? yb : 0) - up * .10, z - (up > 0 ? 0 : o.pivot.z)), q, V(w, L, w))); im.setColorAt(i, c.setRGB(.62 + .22 * r(), .40 + .16 * r(), .19 + .10 * r())); }
      im.castShadow = im.receiveShadow = true; im.frustumCulled = false; const d = new THREE.Mesh(new THREE.CylinderGeometry(o.r * .95, o.r * .95, .06, 28), new THREE.MeshStandardMaterial({ color: new THREE.Color(.50, .31, .14), roughness: .9 })); d.position.set(0, (up > 0 ? yb - .08 : .08), up > 0 ? 0 : -o.pivot.z); d.receiveShadow = true; to.add(im, d); }
    return o; }
  clone() { const o = new Tree(); Object.assign(o, { sink: this.sink, r: this.r, yb: this.yb, h: this.h, pivot: this.pivot }); o.group = new THREE.Group(); o.stump = this.stump.clone(true); o.top = this.top.clone(true); o.group.add(o.stump, o.top); return o; }
  /** tilt 0 = standing, 90 = down along +z (turned by yaw); slide = [x, y, z] metres the broken end has left the stump */
  set({ at = V(), yaw = 0, tilt = 0, slide = [0, 0, 0], roll = 0 } = {}) { this.group.position.copy(at); this.group.position.y -= this.sink ?? 0; this.group.rotation.set(0, yaw * R, 0); this.top.position.copy(this.pivot).add(V(...slide)); this.top.rotation.set(tilt * R, 0, roll * R, 'XYZ'); this.group.updateMatrixWorld(true); return this; }
  /** world place of a point `len` metres up the falling part, `up` metres to its upper side, `x` sideways */
  w(len, up = 0, x = 0) { return this.top.localToWorld(V(x, len, -this.pivot.z - up)); }
}
/** a straight fall that starts slowly and speeds up like a real toppling pole: k 0..1 -> degrees */
export const topple = (k, a = 4, b = 90) => a + (b - a) * Math.pow(Math.min(1, Math.max(0, k)), 2.6);
