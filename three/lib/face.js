// Face shapes made in code for people whose download has none (Mike): jaw open, brows up, sad brows, smirk, frown.
// Offsets are measured from the nose tip in person space (metres, for a 1.8 m person) and stored as normal morph targets.
import * as THREE from 'three';
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), g = (d, s) => Math.exp(-d * d / (2 * s * s)), ss = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export const SHAPES = ['jaw', 'brow', 'sad', 'smile'];
export function addFace(p, F = {}) {
  p.reset(); const H = p.at0('head'); let nose = V(0, 0, -9); const v = V();
  const pts = p.meshes.map(m => { m.skeleton.update(); const n = m.geometry.attributes.position.count, a = []; for (let i = 0; i < n; i++) { m.getVertexPosition(i, v); v.applyMatrix4(m.matrixWorld); p.group.worldToLocal(v); a.push(v.clone()); } return a; });
  pts.forEach((a, k) => { if (/hair/i.test(p.meshes[k].name)) return; for (const q of a) if (q.y > H.y && Math.abs(q.x - H.x) < .02 && q.z > nose.z) nose.copy(q); });
  const f = { mouth: -.0245, brow: .046, half: .027, ...F }, k = p.height / 1.8, my = nose.y + f.mouth * k, piv = V(nose.x, nose.y + .0 * k, nose.z - .095 * k), ang = 15 * Math.PI / 180; p.nose = nose.clone();
  for (const m of p.meshes) { m.geometry.setAttribute('color', new THREE.Float32BufferAttribute(new Float32Array(m.geometry.attributes.position.count * 3).fill(1), 3)); for (const x of [m.material].flat()) { x.vertexColors = true; x.needsUpdate = true; } }
  p.meshes.forEach((m, mi) => { const n = pts[mi].length; if (!pts[mi].some(q => q.distanceTo(nose) < .03)) return; const N = m.geometry.attributes.normal, hb = m.skeleton.bones.indexOf(p.bone('head')), M4 = p.group.matrixWorld.clone().invert().multiply(m.matrixWorld).multiply(m.bindMatrixInverse).multiply(m.skeleton.bones[hb].matrixWorld).multiply(m.skeleton.boneInverses[hb]).multiply(m.bindMatrix), inv = new THREE.Matrix3().setFromMatrix4(M4).invert(), nm = inv.clone().invert();
    // loose parts inside the head (teeth, gums, tongue) move as solid pieces with the upper or the lower jaw
    const par = Array.from({ length: n }, (_, i) => i), find = i => { while (par[i] !== i) i = par[i] = par[par[i]]; return i; }, key = new Map(), ix = m.geometry.index.array; pts[mi].forEach((q, i) => { const c = q.toArray().map(t => Math.round(t * 2e4)).join(); if (key.has(c)) par[find(i)] = find(key.get(c)); else key.set(c, i); });
    for (let i = 0; i < ix.length; i += 3) { par[find(ix[i])] = find(ix[i + 1]); par[find(ix[i + 1])] = find(ix[i + 2]); } const comp = new Map(); pts[mi].forEach((q, i) => { const r = find(i), c = comp.get(r) ?? comp.set(r, { n: 0, y: 0, z: 0, x: 0 }).get(r); c.n++; c.y += q.y; c.z += q.z; c.x += Math.abs(q.x - nose.x); });
    const solid = c => c.n < n * .3 && Math.abs(c.y / c.n - my) < .03 * k && c.x / c.n < .035 * k;
    // no sun reaches the inside of a mouth: teeth, gums, tongue and everything behind the lips are darkened (else lit side teeth look like fangs)
    let lip = -9; for (const q of pts[mi]) if (Math.abs(q.x - nose.x) < .010 * k && Math.abs(q.y - my) < .012 * k) lip = Math.max(lip, q.z);
    const shade = m.geometry.attributes.color.array; for (let i = 0; i < n; i++) { const q = pts[mi][i], ax = Math.abs(q.x - nose.x) / k, dy = Math.abs(q.y - my) / k; if (ax < .034 && dy < .032) { const skinOnly = p.key === 'sophia' ? ss(.017, .009, dy) : 1;   // her chin lies far enough back to be taken for the inside of the mouth
      const d = (lip - q.z) / k - 6 * ax * ax, w = solid(comp.get(find(i))) ? 1 : ss(.012, .024, d) * ss(.034, .026, ax) * skinOnly; const c = 1 - .84 * w; shade[i * 3] = c; shade[i * 3 + 1] = shade[i * 3 + 2] = 1 - .90 * w; } }
    const out = SHAPES.map(() => new Float32Array(n * 3)); for (let i = 0; i < n; i++) { const q = pts[mi][i], x = (q.x - nose.x) / k, y = (q.y - nose.y) / k, z = (q.z - nose.z) / k, ax = Math.abs(x); if (q.distanceTo(nose) > .17 * k) continue; const front = ss(-.115, -.06, z); const ny = v.fromBufferAttribute(N, i).applyMatrix3(nm).normalize().y;
      const D = [V(), V(), V(), V()]; const line = f.mouth + .004 * (ax / f.half) ** 2 * -1, dy = y - line; let low = dy < -.0035 ? 1 : dy > .0035 ? 0 : (ny > 0 ? 1 : 0); if (ax > f.half * .85) low = THREE.MathUtils.lerp(low, ss(.012, -.018, dy), ss(f.half * .85, f.half * 1.5, ax));
      const cp = comp.get(find(i)), so = solid(cp); if (so) low = cp.y / cp.n - my < -.006 * k ? 1 : 0;
      const w = so ? low * .9 : low * ss(-.115, -.045, z) * ss(-.125, -.085, y) * (1 - ss(.045, .075, ax)); if (w > 0) { const r = q.clone().sub(piv), c = Math.cos(ang * w), s = Math.sin(ang * w); D[0].set(-x * .10 * w * k, r.y * c - r.z * s - r.y, r.z * c + r.y * s - r.z); }
      D[1].y = .0085 * k * g(y - f.brow, .013) * ss(.075, .045, ax) * front; D[2].y = .0085 * k * g(y - f.brow, .012) * (g(ax - .012, .014) - .55 * g(ax - .05, .014)) * front; D[2].y -= .0045 * k * g(ax - f.half, .010) * g(y - f.mouth, .010) * front;
      D[3].set(Math.sign(x) * .004 * k, .0065 * k, -.002 * k).multiplyScalar(g(ax - f.half - .002, .010) * g(y - f.mouth, .011) * front);
      D.forEach((d, j) => { d.applyMatrix3(inv); out[j].set([d.x, d.y, d.z], i * 3); }); }
    m.geometry.morphAttributes.position = out.map(a => new THREE.Float32BufferAttribute(a, 3)); m.geometry.morphTargetsRelative = true; m.updateMorphTargets(); (p.faceMeshes ??= []).push(m); });
  const jawBone = p.bone('jaw');                       // scans with a jaw bone open the mouth with it
  p.face = o => { for (const m of p.faceMeshes ?? []) SHAPES.forEach((s, j) => { m.morphTargetInfluences[j] = s === 'jaw' && jawBone ? 0 : o[s] ?? 0; }); };
  console.log('face', p.key, 'nose', nose.toArray().map(x => x.toFixed(3)).join(), 'meshes', (p.faceMeshes ?? []).length);
}
