// A knitted hat as a loose prop. People are never dressed in added clothes: they wear what they were scanned in (user, 2026-12-23).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
/** recolour a photographed cloth: keep its light and dark, change the hue */
function tint(m, c, k) { const u = new THREE.Color(...c); if (!m.map) { m.color.copy(u); return; } m.onBeforeCompile = s => { s.uniforms.tc = { value: u }; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 tc;').replace('#include <map_fragment>', `#include <map_fragment>\n{float l=max(diffuseColor.r,max(diffuseColor.g,diffuseColor.b));diffuseColor.rgb=tc*${k ? 'l*1.25' : 'l'};}`); }; m.customProgramCacheKey = () => 'tint' + k; }
/** origin = middle of the brim; size 1 fits an adult head (and a seal) */
export async function hat(color = [.62, .02, .02], size = 1) {
  const g = (await new GLTFLoader().loadAsync('/three/lite/wear_beanie.glb')).scene; g.updateMatrixWorld(true); g.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.material.side = THREE.DoubleSide; tint(o.material, color.map(x => x * 1.9)); o.geometry.translate(0, -1.489, -.057); } });
  const w = new THREE.Group(); w.add(g); w.scale.set(size, size * .8, size); return w;
}
