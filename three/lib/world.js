// Mud flats, water, mountains, grains and small helpers. The mud is one displaced sheet: legs push real holes with rims.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
export const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k;
export const ss = (a, b, x) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
/** keyframes [[t, value], ...]: numbers, arrays or Vector3, eased between keys, held outside */
export function kf(t, ks) { if (t <= ks[0][0]) return ks[0][1]; for (let i = 1; i < ks.length; i++) if (t < ks[i][0]) { const [a, x] = ks[i - 1], [b, y] = ks[i], k = ss(a, b, t);
  return x.isVector3 ? x.clone().lerp(y, k) : Array.isArray(x) ? x.map((v, j) => mix(v, y[j], k)) : mix(x, y, k); } return ks[ks.length - 1][1]; }
export function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
export const GLSL = `
float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*f*(f*(f*6.-15.)+10.);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;mat2 m=mat2(1.6,1.2,-1.2,1.6);for(int i=0;i<5;i++){s+=a*vn(p);p=m*p+7.3;a*=.5;}return s;}`;
export const ND = 14;
export class Mud {
  constructor(refl) {
    const A = 420, R = 420, pos = [], idx = []; pos.push(0, 0, 0);
    for (let i = 1; i <= R; i++) { const k = i / R, r = 0.012 * i + 2600 * Math.pow(k, 7.5); for (let j = 0; j < A; j++) { const a = j / A * 6.283185; pos.push(r * Math.cos(a), 0, r * Math.sin(a)); } }
    for (let j = 0; j < A; j++) idx.push(0, 1 + (j + 1) % A, 1 + j);
    for (let i = 0; i < R - 1; i++) for (let j = 0; j < A; j++) { const a = 1 + i * A + j, b = 1 + i * A + (j + 1) % A, c = a + A, d = b + A; idx.push(a, b, c, b, d, c); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((_, i) => i % 3 === 1 ? 1 : 0), 3)); g.setIndex(idx);
    const u = this.u = { dents: { value: Array.from({ length: ND }, () => new THREE.Vector4(0, 0, .1, 0)) }, off: { value: new THREE.Vector2() }, soup: { value: new THREE.Vector4(0, 0, .5, 0) }, tm: { value: 0 }, tR: refl.tex, mR: refl.mat, road: { value: 0 } };
    const m = this.mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .5 });
    const H = GLSL + `uniform vec4 dents[${ND}];uniform vec4 soup;uniform float tm;
    float wetM(vec2 p){float n=fbm(p*.55+3.1);return smoothstep(.47,.40,n);}
    float mudH(vec2 p,float px){float f=1.-smoothstep(.02,.2,px);float w=wetM(p);float h=.05*(fbm(p*.55+3.1)-.47);h=max(h,-.0035);
      float rough=1.-w;h+=f*rough*(.016*(fbm(p*4.)-.5)+.006*abs(vn(vec2(p.x*7.,p.y*19.)+2.*fbm(p*2.))-.5)+.0030*vn(p*48.));
      for(int i=0;i<${ND};i++){vec4 d=dents[i];if(d.w==0.)continue;vec2 q=p-d.xy;float r=length(q);if(r>d.z*4.)continue;r+=d.z*.34*(vn(q*14.+float(i)*9.)-.5)+d.z*.14*(vn(q*45.)-.5);float k=r/d.z;
        h+=d.w<0.?(-d.w)*exp(-k*k*1.1):-d.w*smoothstep(1.,.62,k)+min(d.w,.14)*(.10+.16*vn(q*13.+float(i)*4.))*exp(-pow((k-1.34)/.34,2.));}
      float sr=length(p-soup.xy)/soup.z;if(soup.w>0.&&sr<1.4){float sm=soup.w*smoothstep(1.2,.6,sr);h=mix(h,-.014+.030*(vn(p*15.+vec2(tm*3.1,-tm*2.3))-.5)+.020*(vn(p*33.-vec2(tm*5.,tm*4.))-.5),sm);}
      return h;}`;
    m.onBeforeCompile = s => { Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform vec2 off;varying vec3 vP;varying vec4 vR;uniform mat4 mR;' + H)
        .replace('#include <begin_vertex>', 'vec3 transformed=position;transformed.xz+=off;transformed.y+=mudH(transformed.xz,.004+length(position.xz)*.006);vP=transformed;vR=mR*vec4(transformed.x,0.,transformed.z,1.);');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;varying vec4 vR;uniform sampler2D tR;' + H + 'float gW,gHole;')
        .replace('#include <color_fragment>', `vec2 p=vP.xz;float px=max(length(fwidth(p)),.0004);gW=wetM(p);gHole=0.;for(int i=0;i<${ND};i++){vec4 d=dents[i];if(d.w>0.)gHole=max(gHole,smoothstep(1.15,.55,length(p-d.xy)/d.z)*clamp(d.w*9.,0.,1.));}
          float so=soup.w*smoothstep(1.2,.7,length(p-soup.xy)/soup.z);gW=max(gW*(1.-gHole),so*.75);
          float n=fbm(p*2.3),n2=fbm(p*19.);vec3 dry=mix(vec3(.088,.083,.075),vec3(.150,.143,.131),n)*(.70+.60*n2)*(.8+.4*vn(p*90.));vec3 wet=vec3(.046,.045,.043)*(.8+.4*n);
          diffuseColor.rgb=mix(dry,wet,max(gW,smoothstep(.55,.42,fbm(p*.55+3.1))*.75));diffuseColor.rgb*=1.-.62*gHole;{float gf=1.-smoothstep(.0006,.004,px);float sp=vn(p*330.+7.);diffuseColor.rgb*=1.+gf*(1.-gW)*(.55*(vn(p*170.)-.5)+.8*smoothstep(.78,.95,sp)-.5*smoothstep(.22,.05,sp));}`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor=mix(mix(.62,.34,smoothstep(.62,.42,fbm(p*.55+3.1))),.07,gW);roughnessFactor=mix(roughnessFactor,.22,gHole);')
        .replace('#include <normal_fragment_maps>', `{float e=max(px*.8,.0012);float h0=mudH(p,px),hx=mudH(p+vec2(e,0.),px),hz=mudH(p+vec2(0.,e),px);vec3 nw=normalize(vec3(-(hx-h0)/e,1.,-(hz-h0)/e));nw=normalize(mix(nw,vec3(0.,1.,0.),gW*.75*(1.-so)));{float gf=(1.-smoothstep(.0006,.004,px))*(1.-gW);vec2 a=p*150.,b=p*410.+vP.y*300.;vec2 g1=vec2(vn(a+vec2(.6,0.))-vn(a-vec2(.6,0.)),vn(a+vec2(0.,.6))-vn(a-vec2(0.,.6))),g2=vec2(vn(b+vec2(.6,0.))-vn(b-vec2(.6,0.)),vn(b+vec2(0.,.6))-vn(b-vec2(0.,.6)));nw=normalize(nw+vec3(g1.x+g2.x*.8,0.,g1.y+g2.y*.8)*.42*gf*(1.-.5*gHole));}gN=nw;normal=normalize((viewMatrix*vec4(nw,0.)).xyz);}`)
        .replace('float gW,gHole;', 'float gW,gHole;vec3 gN;')
        .replace('#include <opaque_fragment>', `{vec3 vd=normalize(cameraPosition-vP);float fr=.03+.97*pow(1.-max(dot(vd,gN),0.),5.);vec2 ruv=vR.xy/vR.w*.5+.5;ruv+=gN.xz*.10;vec3 rc=min(texture2D(tR,ruv).rgb,vec3(3.));
          float wk=smoothstep(.15,.9,gW)*.96+.0;outgoingLight=mix(outgoingLight,totalDiffuse*(1.-fr)+rc*fr*1.0,wk);}\n#include <opaque_fragment>`); };
    this.mesh = new THREE.Mesh(g, m); this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
  }
  set(list) { const d = this.u.dents.value; for (let i = 0; i < ND; i++) { const x = list[i]; if (x) d[i].set(x[0], x[1], x[2], x[3]); else d[i].set(0, 0, .1, 0); } }
}
export class Water {
  constructor(refl) {
    const g = new THREE.PlaneGeometry(1, 1, 1, 1); g.rotateX(-Math.PI / 2);
    const u = this.u = { tm: { value: 0 }, edge: { value: -60 }, sc: { value: 1 }, tR: refl.tex, mR: refl.mat };
    const m = this.mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .08, transparent: true });
    m.onBeforeCompile = s => { Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;varying vec4 vR;uniform mat4 mR;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP=(modelMatrix*vec4(position,1.)).xyz;vR=mR*vec4(vP.x,0.,vP.z,1.);');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;varying vec4 vR;uniform sampler2D tR;uniform float tm,edge,sc;vec3 gN;float gF,gA;' + GLSL + `
        float wh(vec2 p){return .5*vn(p*3.1+vec2(tm*.7,-tm*1.1))+.3*vn(p*7.3-vec2(tm*1.3,tm*.6))+.12*vn(p*19.+tm*2.);}`)
        .replace('#include <color_fragment>', `vec2 p=vP.xz;float ed=edge+sc*(1.6*(vn(vec2(p.x*.9/sc,tm*.25))-.5)+.5*(vn(vec2(p.x*4./sc,tm*.6))-.5));float d=(ed-p.y)/sc;if(d<0.)discard;
          float lace=vn(p*26./sc+tm*.8)*.6+vn(p*60./sc-tm)*.4;gF=smoothstep(.16,.0,d)*smoothstep(.25,.5,lace)+smoothstep(.9,.1,d)*smoothstep(.62,.72,lace)*.7;gF=clamp(gF,0.,1.);
          gA=mix(.45,.93,smoothstep(.0,2.2,d));diffuseColor=vec4(mix(vec3(.105,.12,.118),vec3(.75,.76,.75),gF),mix(gA,1.,gF));`)
        .replace('#include <normal_fragment_maps>', `{float px=length(fwidth(p));float a=.10/(1.+px*30.);float e=.01+px;gN=normalize(vec3(-(wh(p+vec2(e,0.))-wh(p))/e*a,1.,-(wh(p+vec2(0.,e))-wh(p))/e*a));normal=normalize((viewMatrix*vec4(gN,0.)).xyz);}`)
        .replace('#include <opaque_fragment>', `{vec3 vd=normalize(cameraPosition-vP);float fr=.04+.96*pow(1.-max(dot(vd,gN),0.),5.);vec2 ruv=vR.xy/vR.w*.5+.5;ruv+=gN.xz*.35;vec3 rc=min(texture2D(tR,ruv).rgb,vec3(3.));outgoingLight=mix(outgoingLight,totalDiffuse*(1.-fr)+rc*fr,.95*(1.-gF));}\n#include <opaque_fragment>`); };
    this.mesh = new THREE.Mesh(g, m); this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
  }
}
// ---------------------------------------------------------------- mountains
function noise2(seed) { const r = rng(seed), P = new Float32Array(65536).map(() => r()); const at = (x, y) => P[((x & 255) << 8) | (y & 255)];
  return (x, y) => { const i = Math.floor(x), j = Math.floor(y); let f = x - i, g = y - j; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g); return mix(mix(at(i, j), at(i + 1, j), f), mix(at(i, j + 1), at(i + 1, j + 1), f), g); }; }
export function ridge(seed) { const n = noise2(seed); return (x, y, oct = 7) => { let a = .5, s = 0, w = 1; for (let i = 0; i < oct; i++) { let v = 1 - Math.abs(2 * n(x, y) - 1); v *= v; s += a * v * w; w = clamp(v * 1.6); [x, y] = [1.62 * x + 1.18 * y + 11.7, -1.18 * x + 1.62 * y + 3.1]; a *= .5; } return s; }; }
const mountMat = () => new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95 });
function paint(g, top, snow, slopeK = 1) { g.computeVertexNormals(); const p = g.attributes.position, n = g.attributes.normal, c = new Float32Array(p.count * 3), nn = noise2(9);
  for (let i = 0; i < p.count; i++) { const y = p.getY(i) / top, s = n.getY(i), q = nn(p.getX(i) / top * 14, p.getZ(i) / top * 14); const sn = ss(snow - .10, snow + .10, y + (q - .5) * .22) * ss(.38 * slopeK, .62 * slopeK, s + (q - .5) * .2), tr = ss(snow - .04, snow - .24, y + (q - .5) * .12);
    const rock = [.17 + .06 * q, .165 + .055 * q, .17 + .05 * q], wood = [.045, .07, .045]; for (let k = 0; k < 3; k++) c[i * 3 + k] = mix(mix(rock[k], wood[k], tr), [.86, .90, .97][k], sn); }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3)); }
export function mountains() {
  const A = 2600, R = 330, f = ridge(4), pos = [], idx = [], low = noise2(77);
  for (let i = 0; i <= R; i++) for (let j = 0; j <= A; j++) { const a = j / A * 6.283185, r = 2500 + 6500 * (i / R); const x = r * Math.cos(a), z = r * Math.sin(a), k = i / R;
    const env = ss(0, .32, k) * (.55 + .75 * low(a * 2.2 + 5, 1.5)) * (1 - .35 * ss(.75, 1, k)); pos.push(x, -6 + 1500 * env * Math.pow(f(x / 2900 + 3, z / 2900, 9), 1.3) + 130 * ss(0, .06, k) * low(a * 40, 3), z); }
  for (let i = 0; i < R; i++) for (let j = 0; j < A; j++) { const a = i * (A + 1) + j, b = a + 1, c = a + A + 1, d = c + 1; idx.push(a, b, c, b, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); const mm = new THREE.MeshStandardMaterial({ roughness: .95 }); mm.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vM;varying vec3 vNW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvM=position;vNW=normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vM;varying vec3 vNW;' + GLSL + 'vec2 bh(vec3 p){return vec2(atan(p.z,p.x)*5200.,p.y);}float mh(vec2 p){return fbm(p*vec2(.010,.006))+.45*fbm(p*.040);}')
      .replace('#include <color_fragment>', `vec2 u=bh(vM);float y=vM.y/1000.,q=fbm(u*vec2(.005,.003)),q2=fbm(u*.035);vec3 nn=normalize(vNW);float sl=nn.y+(q2-.5)*.45;float sn=smoothstep(.20,.44,y+(q-.5)*.30+(q2-.5)*.10)*smoothstep(.42,.60,sl);float tr=smoothstep(.34,.16,y+(q-.5)*.25)*smoothstep(.35,.55,sl+.1);
        vec3 rock=mix(vec3(.075,.073,.078),vec3(.17,.165,.165),q2);vec3 wood=mix(vec3(.018,.030,.020),vec3(.050,.066,.034),smoothstep(.3,.7,fbm(u*vec2(.16,.07))));diffuseColor.rgb=mix(mix(rock,wood,tr),vec3(.62,.66,.73),sn);`)
      .replace('#include <normal_fragment_maps>', '{float e=8.;vec2 u2=bh(vM);float a=mh(u2);vec3 tg=normalize(vec3(-vM.z,0.,vM.x));vec3 d=(tg*(mh(u2+vec2(e,0.))-a)+vec3(0.,1.,0.)*(mh(u2+vec2(0.,e))-a))/e;normal=normalize((viewMatrix*vec4(normalize(normalize(vNW)-d*20.),0.)).xyz);}'); };
  const m = new THREE.Mesh(g, mm); m.frustumCulled = false; return m;
}
/** small mountain round a shin: hole in the middle, unit = metres */
export function miniMountain(r = .24, h = .30) { const N = 220, f = ridge(21), g = new THREE.PlaneGeometry(2 * r, 2 * r, N, N); g.rotateX(-Math.PI / 2); const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), d = Math.hypot(x, z) / r; const e = Math.pow(clamp(1 - d), .9); p.setY(i, d >= 1 ? -.03 : h * e * (.55 + .9 * f(x / r * 1.3 + 8, z / r * 1.3 + 2, 6)) - .012); } paint(g, h, .5, .9); const m = new THREE.Mesh(g, mountMat()); m.castShadow = m.receiveShadow = true; return m; }
// ---------------------------------------------------------------- grains
export function shard(seed, det = 1, sq = .35) { const r = rng(seed), g = new THREE.IcosahedronGeometry(1, det); const p = g.attributes.position, cuts = Array.from({ length: 9 }, () => [V(r() - .5, r() - .5, r() - .5).normalize(), .45 + .4 * r()]); const s = V(1, .55 + sq * r(), .5 + .5 * r()), v = V();
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); for (const [n, d] of cuts) { const k = v.dot(n); if (k > d) v.addScaledVector(n, d - k); } v.multiply(s); p.setXYZ(i, v.x, v.y, v.z); } g.computeVertexNormals(); return g; }
export function grains(n, mat, seed = 1) { const V_ = 5, ms = Array.from({ length: V_ }, (_, i) => { const m = new THREE.InstancedMesh(shard(seed * 31 + i, 2), mat, Math.ceil(n / V_)); m.castShadow = m.receiveShadow = true; m.frustumCulled = false; return m; });
  const g = new THREE.Group(); ms.forEach(m => g.add(m)); const M = new THREE.Matrix4(), S = V(); return { group: g, n, set(i, p, q, s, c) { const m = ms[i % V_], k = Math.floor(i / V_); m.setMatrixAt(k, M.compose(p, q, S.setScalar(s))); if (c) m.setColorAt(k, c); }, done() { ms.forEach(m => { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }); } }; }
export async function gltf(url, height) { const g = (await new GLTFLoader().loadAsync(url)).scene; g.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; } }); const w = new THREE.Group(); w.add(g); const b = new THREE.Box3().setFromObject(g), c = b.getCenter(V()), s = height ? height / (b.max.y - b.min.y) : 1; g.position.set(-c.x * s, -b.min.y * s, -c.z * s); g.scale.multiplyScalar(s); w.size = b.getSize(V()).multiplyScalar(s); return w; }
/** mud on legs + channel name on the chest, painted in the person's rest pose */
export function dress(p, print) {
  const u = p.u = { coat: { value: new THREE.Vector2(-1, -1) }, tx: { value: null }, tr: { value: new THREE.Vector4(0, 0, 0, 0) } }; const v = V(); p.group.updateMatrixWorld(true);
  if (print) { const c = document.createElement('canvas'); c.width = 1024; c.height = 160; const x = c.getContext('2d'); x.font = '800 118px Montserrat, Arial Black'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = '#fff'; x.fillText('@WhyInsideFilms', 512, 84, 1000); u.tx.value = new THREE.CanvasTexture(c); u.tx.value.anisotropy = 16; u.tr.value.set(...print); }
  const inv = p.group.matrixWorld.clone().invert();
  for (const m of p.meshes) { m.skeleton.update(); const n = m.geometry.attributes.position.count, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { m.getVertexPosition(i, v); v.applyMatrix4(m.matrixWorld).applyMatrix4(inv); a.set([v.x, v.y, v.z], i * 3); } m.geometry.setAttribute('aR', new THREE.BufferAttribute(a, 3));
    m.material = m.material.clone(); m.material.onBeforeCompile = s => { Object.assign(s.uniforms, u); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 aR;varying vec3 vA;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvA=aR;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vA;uniform vec2 coat;uniform vec4 tr;uniform sampler2D tx;float gC;' + GLSL)
        .replace('#include <map_fragment>', `#include <map_fragment>\nif(tr.z>0.&&vA.z>0.){vec2 q=(vA.xy-tr.xy)/tr.zw+.5;if(q.x>0.&&q.x<1.&&q.y>0.&&q.y<1.)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.92),texture2D(tx,q).a);}
          float cn=fbm(vec2(atan(vA.z,vA.x)*3.+vA.x*20.,vA.y*16.));gC=smoothstep(.02,-.02,vA.y-(vA.x>0.?coat.x:coat.y)-(cn-.5)*.13);float sp=fbm(vec2(atan(vA.z,abs(vA.x)-.12)*7.,vA.y*70.));gC=max(gC,smoothstep(.66,.69,sp)*smoothstep(.22,.02,vA.y-(vA.x>0.?coat.x:coat.y))*step(0.,vA.x>0.?coat.x:coat.y));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.085,.081,.074)*(.7+.6*cn),gC);`)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.50+.2*vn(vA.xy*30.),gC);').replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor*=1.-gC;'); }; m.material.customProgramCacheKey = () => 'dress'; }
}
