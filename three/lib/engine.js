// Offline renderer: every frame is the average of N sub-frames. Each sub-frame moves the clock (motion blur), the lens
// (depth of field, anti-aliasing), the sun (soft edges) and ONE shadowed sky light drawn from the sky dome (true ambient
// shading and contact shadows). Scenes must be pure functions of time: update(t) may be called in any order.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

// Sky diffuse comes from the sampled, shadowed sky light; the unshadowed environment diffuse is only a small fill.
THREE.ShaderChunk.lights_fragment_maps = THREE.ShaderChunk.lights_fragment_maps
  .replace('iblIrradiance += getIBLIrradiance( geometryNormal );', 'iblIrradiance += 0.22 * getIBLIrradiance( geometryNormal );');

const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const V = (x, y, z) => new THREE.Vector3(x, y, z);

export class Engine {
  constructor(w, h) {
    this.w = w; this.h = h;
    const r = this.r = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
    r.setPixelRatio(1); r.setSize(w, h); document.body.appendChild(r.domElement);
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; r.info.autoReset = true;
    const opt = { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter };
    this.rt = new THREE.WebGLRenderTarget(w, h, { ...opt, depthBuffer: true });
    this.acc = new THREE.WebGLRenderTarget(w, h, { ...opt, type: THREE.FloatType, depthBuffer: false });
    this.rr = new THREE.WebGLRenderTarget(w >> 1, h >> 1, { type: THREE.HalfFloatType, depthBuffer: true, generateMipmaps: false });
    this.refl = { tex: { value: this.rr.texture }, mat: { value: new THREE.Matrix4() } }; this.rcam = new THREE.PerspectiveCamera(); this.clip = [new THREE.Plane(V(0, 1, 0), -.004)];
    this.quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const vs = 'varying vec2 u_;void main(){u_=uv;gl_Position=vec4(position.xy,0.,1.);}';
    this.add = new THREE.ShaderMaterial({ uniforms: { m: { value: this.rt.texture }, k: { value: 1 } }, vertexShader: vs, depthTest: false, depthWrite: false,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation,
      fragmentShader: 'varying vec2 u_;uniform sampler2D m;uniform float k;void main(){vec3 c=texture2D(m,u_).rgb;c=clamp(c,0.,12.);gl_FragColor=vec4(c*k,k);}' });
    this.out = new THREE.ShaderMaterial({ uniforms: { m: { value: this.acc.texture }, ex: { value: 1 } }, vertexShader: vs, depthTest: false,
      // Khronos PBR Neutral, the same view transform as the Blender pipeline
      fragmentShader: `varying vec2 u_;uniform sampler2D m;uniform float ex;
      vec3 neutral(vec3 c){float s=.8-.04,d=.15;float x=min(c.r,min(c.g,c.b));float o=x<.08?x-6.25*x*x:.04;c-=o;float p=max(c.r,max(c.g,c.b));
       if(p<s)return c;float dd=1.-s;float np=1.-dd*dd/(p+dd-s);c*=np/p;float g=1.-1./(d*(p-np)+1.);return mix(c,vec3(np),g);}
      void main(){vec3 c=neutral(texture2D(m,u_).rgb*ex);c=mix(c*12.92,1.055*pow(max(c,0.),vec3(1./2.4))-.055,step(.0031308,c));gl_FragColor=vec4(c,1.);}` });
    this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.add);
    this.qs = new THREE.Scene(); this.qs.add(this.quad);
    this.cam = new THREE.PerspectiveCamera(30, w / h, 0.02, 30000);
    this.sun = new THREE.DirectionalLight(0xffffff, 3); this.sky = new THREE.DirectionalLight(0xffffff, 1.5);
    for (const l of [this.sun, this.sky]) { l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.bias = -0.0004; l.shadow.normalBias = 0.006; }
  }
  async hdri(url) {
    const t = await new HDRLoader().loadAsync(url); t.mapping = THREE.EquirectangularReflectionMapping;
    const g = new THREE.PMREMGenerator(this.r); const env = g.fromEquirectangular(t).texture; return { bg: t, env };
  }
  // look = {sunDir, sunColor, sunI, skyColor, skyI, sunSize, exposure, shadowCenter, shadowR}
  render(scene, update, t, shutter, look, N) {
    const { r, cam, sun, sky } = this;
    for (const l of [sun, sky]) { scene.add(l, l.target); }
    r.setRenderTarget(this.acc); r.setClearColor(0, 0); r.clear();
    this.add.uniforms.k.value = 1 / N; const old = r.autoClear;
    for (let i = 0; i < N; i++) {
      const a = halton(i + 1, 2), b = halton(i + 1, 3), c = halton(i + 1, 5), d = halton(i + 1, 7), e = halton(i + 1, 11), f = halton(i + 1, 13);
      const view = update(t + shutter * ((i + .5) / N - .5));       // {pos, look, fov, focus, aperture, roll}
      const pos = view.pos.clone(), dir = view.look.clone().sub(pos).normalize();
      const right = dir.clone().cross(V(0, 1, 0)).normalize(), up = right.clone().cross(dir);
      const fd = view.focus ?? view.look.distanceTo(pos), fp = pos.clone().addScaledVector(dir, fd);
      const ap = (view.aperture ?? 0) * Math.sqrt(c), an = d * 6.28318;
      cam.position.copy(pos).addScaledVector(right, ap * Math.cos(an)).addScaledVector(up, ap * Math.sin(an));
      cam.up.set(0, 1, 0); cam.lookAt(fp); if (view.roll) cam.rotateZ(view.roll);
      cam.fov = view.fov; cam.near = view.near ?? 0.03; cam.far = 30000;
      cam.setViewOffset(this.w, this.h, a - .5, b - .5, this.w, this.h); cam.updateProjectionMatrix();
      const ce = view.shadowCenter ?? look.shadowCenter ?? view.look, R = view.shadowR ?? look.shadowR ?? 3;
      const place = (l, v) => { l.position.copy(ce).addScaledVector(v, 40); l.target.position.copy(ce); const s = l.shadow.camera;
        if (s.right !== R) { s.left = s.bottom = -R; s.right = s.top = R; s.near = 1; s.far = 80; s.updateProjectionMatrix(); } l.updateMatrixWorld(); l.target.updateMatrixWorld(); };
      const sd = look.sunDir.clone().normalize(), s1 = sd.clone().cross(V(0, 1, .01)).normalize(), s2 = s1.clone().cross(sd), sr = (look.sunSize ?? .03) * Math.sqrt(e);
      place(sun, sd.addScaledVector(s1, sr * Math.cos(f * 6.283)).addScaledVector(s2, sr * Math.sin(f * 6.283)).normalize());
      // uniform over the dome (y = height), so vertical faces are lit from the horizon too
      const y = .04 + .96 * halton(i + 1, 17), q = halton(i + 1, 19) * 6.28318, rr = Math.sqrt(1 - y * y);
      place(sky, V(rr * Math.cos(q), y, rr * Math.sin(q)));
      sun.color.copy(look.sunColor); sun.intensity = look.sunI; sky.color.copy(look.skyColor); sky.intensity = look.skyI;
      r.autoClear = true; r.shadowMap.autoUpdate = true;
      if (view.mirror) { const rc = this.rcam, h0 = view.mirror.map(o => o.visible); view.mirror.forEach(o => o.visible = false);
        rc.fov = view.fov + 14; rc.aspect = this.w / this.h; rc.near = .03; rc.far = 30000; rc.position.set(cam.position.x, -cam.position.y, cam.position.z); rc.lookAt(fp.x, -fp.y, fp.z); rc.updateProjectionMatrix(); rc.updateMatrixWorld();
        this.refl.mat.value.multiplyMatrices(rc.projectionMatrix, rc.matrixWorldInverse); r.clippingPlanes = this.clip; r.setRenderTarget(this.rr); r.render(scene, rc); r.clippingPlanes = [];
        view.mirror.forEach((o, k) => o.visible = h0[k]); }
      r.setRenderTarget(this.rt); r.render(scene, cam);
      this.quad.material = this.add; r.autoClear = false; r.setRenderTarget(this.acc); r.render(this.qs, this.quadCam); r.autoClear = old;
    }
    this.out.uniforms.ex.value = look.exposure ?? 1; this.quad.material = this.out;
    r.setRenderTarget(null); r.autoClear = true; r.render(this.qs, this.quadCam);
  }
  async save(name) {
    const b = await new Promise(k => this.r.domElement.toBlob(k, 'image/png'));
    const x = await fetch('/save?name=' + encodeURIComponent(name), { method: 'POST', body: b }); if (!x.ok) throw Error('save failed ' + name);
  }
}
