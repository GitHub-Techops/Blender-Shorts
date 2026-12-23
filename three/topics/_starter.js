// __TITLE__
// Made by `python tools/make.py scene __TOPIC__`. Fill in every shot: people act (fall, grab, shout), the danger climbs, the noun being spoken is in the
// picture, faces stay above the captions (69 % of the height). s = seconds inside the shot; no state, no random without rng(seed).
import { start, pose, walk, cam, wob, heave, headW, thigh, xray, glow, arrow, outdoor, THREE, V, C, kf, ss, mix, clamp, rng } from '../lib/topic.js';
const shots = {
__SHOTS__
};
export const init = () => start({ topic: '__TOPIC__', shots,
  sets: { main: '__SET__' },                 // park backyard street city forest beach; more sets: { main: 'park', road: ['street', { sunAt: 20 }] } or async t => ({ scene, look })
  extras: [],                                // more people: nathan manuel mike claudia carla sophia
  sceneOf: { __SCENES__ },                   // shot number -> 'stage' (light-blue cutaway) or another set
  async load(t) {                            // props: t.own('bench', await outdoor.prop('painted_wooden_bench')), then t.show('main', t.male, t.o.bench)
  } });
