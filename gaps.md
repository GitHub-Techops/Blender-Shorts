# 10 topics to choose from (14 Dec 2026)

**Pick 4.** Nothing is scripted or rendered until you do.

"Evidence" is views on the same subject by @zackdfilms (30M subscribers, as shown on 11 Dec; see `analysis.md`).
It shows people watch the subject. **It does not predict views on your channel.** Scripts, characters and visuals will
be our own. Hooks are drafts; every claim gets sourced before it goes in a script.

| # | Working title | Gap | Evidence | First 2 seconds (hook) | Overlap with your uploads | Build cost |
|---|---|---|---|---|---|---|
| 1 | The Ring That Won't Come Off 💍 | Fix / removal | Stuck-ring Short, 30M, about 1 year old | "If your ring won't come off, stop pulling." | Hands: knuckles, wrinkles. New subject | **Low** (hand, x-ray finger ready) |
| 2 | Your Skin Is Pushing That Splinter Out 🪵 | Fix / removal | Splinter Short, 217M, 2 years; suction removal 54M | "That splinter you ignored? Your skin noticed." | Close to paper cuts (finger, skin block) | **Low** |
| 3 | How The Pump Knows Your Tank Is Full ⛽ | Object design | Gas-pump Short, 88M, 2 years | "When the pump clicks off, who told it?" | None; same "safety trick" idea as the saw | Medium (car, nozzle cutaway) |
| 4 | The Real Job Of The Soda Tab Hole 🥤 | Object design | Soda-tab Short, 83M, 2 years | "If you think that hole is just a hole..." | None | **Low** |
| 5 | If You Fall Through The Ice 🧊 | Survival | Fall-through-ice Short, 64M, 2 years | "If the ice breaks, don't climb out forward." | Survival like bees and tornado; water like the pool shot | Medium (frozen lake) |
| 6 | Can You Jump Just Before The Elevator Lands? 🛗 | Could it work? | Elevator-fall Short, 32M, 2 years | "If your elevator falls, you'll want to jump." | None | Medium (shaft, x-ray body ready) |
| 7 | Can You Breathe Through A Very Long Hose? 🤿 | Could it work? | **Untested** (no matching benchmark video found) | "If you stay underwater with a long hose..." | Water, like ear and bees; x-ray lungs from yawn | Low to medium |
| 8 | Why Some Graves Got Bells 🔔 | History oddity | Grave-bell Short, 109M, 2 years | "If you woke up underground, you'd want a bell." | None | High (graveyard, period props) |
| 9 | Do Cats Really Land On Their Feet? 🐱 | Animal weirdness | Cat-landing Short, 38M, 2 years; cove3D's pet videos 16K–3.4M | "If your cat falls upside down, watch the middle." | Cat model from goosebumps | Medium (cat has to twist) |
| 10 | Why A Mosquito Picked You 🦟 | Animal weirdness | Mosquito-targeting Short, 35M, 2 years; mosquito-bite 39M | "When one person gets bitten, it's always you." | Insect like bees; skin block like paper cuts | **Low to medium** |

Things to check before scripting:
- **5:** survival advice has to match a current rescue source exactly; the hook above is a placeholder until then.
- **8:** "saved by the bell" is widely said to come from boxing, not graves. The script must not repeat the grave story as fact.
- **All evidence is old** (1–2 years). I have no recent-hit evidence for these ten.

**My suggestion: 1, 4, 6, 10.** One each of fix, object design, could-it-work and animal, none mainly a body explainer,
and mostly cheap to build.

## Before you pick

- **Fix the distribution and credit problems first** (top of `analysis.md`). Better topics will not help a video that
  gets 5 views.
- **Length:** you asked for 25–35 s. The project is set to 45–50 s, and `config/narration_style.json` makes
  `make.py voice` reject scripts under 145 words. At the voice's 3.6 words a second, 25–35 s is about 90–125 words.
  I will treat 25–35 s as the rule for these four and lower the minimum, unless you say otherwise.
- **Pipeline:** the project already has one (`tools/make.py`, VoxCPM2 voice, Blender), so I will use it. Nothing new to build.
