# Improvement Brief: Reusable 3D Production System for Science YouTube Shorts

> **Purpose:** Give Claude Code a practical specification for auditing
> and improving the existing video-production project. The target is
> original, high-retention, science-focused vertical Shorts (typically
> 45--50 seconds) using a hybrid workflow: AI-assisted
> research/script/shot planning, generated narration, reusable 3D
> assets, Blender animation/rendering, and FFmpeg post-production.
>
> **Important:** This is an improvement specification, not an
> instruction to replace the project. Inspect the current repository,
> scripts, installed software, asset folders, and working pipeline
> first. Preserve working components. Implement only missing or weak
> capabilities, and report what was reused, changed, added, or deferred.

------------------------------------------------------------------------

## 1. First task: audit the existing project

Before changing files or installing anything:

1.  Inspect the repository structure, README, configuration, scripts,
    Blender files, asset directories, render outputs, and automation
    entry points.
2.  Identify the current workflow end-to-end:
    -   Topic/research and science fact-checking
    -   Script and shot-list generation
    -   Voice generation (the existing VoxCPM2 + nanoVLLM workflow, if
        present)
    -   Scene/shot specification
    -   Blender scene creation and animation
    -   Rendering
    -   FFmpeg assembly, captions, sound effects, music, and export
3.  Record which components are working, partially working, absent, or
    unreliable.
4.  Check the actual Blender version, Python environment, GPU
    availability, FFmpeg version, and installed dependencies. Do not
    assume versions or paths.
5.  Do not overwrite existing assets, scripts, project files, or user
    settings. Back up files before any destructive migration.
6.  Create or update a concise `PROJECT_AUDIT.md` with:
    -   Current architecture
    -   Existing reusable assets
    -   Existing camera/animation/render capabilities
    -   Gaps against this specification
    -   Proposed implementation order
7.  Then implement the highest-value gaps in small, testable steps. Ask
    before any costly download, paid service, destructive change, or
    major dependency replacement.

### Hardware constraints to account for

The target workstation is: - NVIDIA RTX 4070 Super, 12 GB VRAM - Intel
Core i7-12700F - 32 GB RAM - Windows 11 - 2 TB NVMe storage

Design for this hardware, but benchmark the actual scenes rather than
promising fixed render times. Avoid running GPU-heavy TTS generation and
Blender rendering simultaneously unless measured VRAM headroom makes it
safe. Prefer narration generation first, then rendering. Keep previews
lightweight.

------------------------------------------------------------------------

## 2. Creative direction and visual identity

Create an original visual language inspired by the *general strengths*
of polished science-explainer Shorts: immediate visual hooks, clear 3D
demonstrations, dramatic close-ups, readable motion, fast but controlled
pacing, and satisfying visual reveals.

Do **not** copy another creator's exact characters, models, scripts,
branding, compositions, or signature scenes. Build a distinct,
consistent identity for this project.

### Recommended look

Use a hybrid style: - **Main subjects:** polished, appealing, slightly
stylized 3D humans and objects. - **Science visuals:** more anatomically
or physically accurate where accuracy matters (organs, cells, molecules,
mechanisms), while remaining visually clear. - **Materials:** clean,
high-quality surfaces; controlled roughness; convincing skin, glass,
liquid, metal, rubber, and organic materials. - **Lighting:** cinematic
key/fill/rim setup, readable silhouettes, deliberate highlights, and
controlled contrast. - **Backgrounds:** simple and uncluttered unless
the environment itself is important. - **Color:** establish a small
project palette and reuse it. Use color coding consistently for concepts
(for example, oxygen-rich vs oxygen-poor blood only where scientifically
appropriate). - **Composition:** one main subject or action per shot.
Keep the key subject clear on a phone screen.

The visual identity should be configurable through a central style
profile rather than hard-coded separately in every scene.

### Create a style profile

Add a central configuration (for example, `config/style_profile.json`)
for: - Character proportions and overall stylization - Material/shader
presets - Main and accent colors - Lighting presets - Camera lens
defaults - Depth-of-field defaults - Motion blur settings - Outline/toon
settings, if used - Subtitle safe areas and visual overlays - Render
resolution and frame rate

Do not force a toon outline or exaggerated look onto every science
scene. The style profile should support both clean stylized scenes and
more realistic scientific close-ups.

------------------------------------------------------------------------

## 3. Reusable asset library: characters

Build an organized library of reusable, rigged characters. Do not model
every character from scratch for every video.

### Core character set (priority order)

  ----------------------------------------------------------------------------------------
  Asset ID               Character                     Purpose           Required
                                                                         variations
  ---------------------- ----------------------------- ----------------- -----------------
  `human_male_adult`     Generic adult male            Everyday science  Neutral,
                                                       scenarios         surprised,
                                                                         scared, confused,
                                                                         happy

  `human_female_adult`   Generic adult female          Everyday science  Neutral,
                                                       scenarios         surprised,
                                                                         scared, confused,
                                                                         happy

  `human_child`          Generic child                 Age-related or    Neutral, curious,
                                                       family science    surprised
                                                       examples          

  `scientist`            Generic scientist             Lab               Lab coat, safety
                                                       demonstrations    glasses, neutral
                                                       and explanations  and explaining
                                                                         poses

  `anatomy_human`        Semi-transparent/anatomical   Body-system       Skin-on, cutaway,
                         human                         explanations      transparent,
                                                                         isolated organ
                                                                         views

  `human_silhouette`     Simple generic human          Scale, body maps, Front, side, back
                         silhouette                    diagram           
                                                       transitions       
  ----------------------------------------------------------------------------------------

### Character requirements

Each character should ideally have: - Clean topology and usable UVs - A
consistent scale and origin - A usable armature/rig - Separate or
controllable facial expressions - Basic hand poses - Material variants -
A neutral/rest pose - A documented license and source - A preview image
and metadata file

### Reusable actions

Create a small action library that can be retargeted to the available
rigs:

**Everyday actions** - Idle / breathing - Walk and run - Turn toward
camera - Look up / look down - Point at an object - Reach, grab, hold,
release - Sit down / stand up - Eat / drink / swallow - Cough / sneeze -
Fall or stumble (non-graphic) - React with surprise, confusion, fear,
relief, or excitement

**Science demonstration actions** - Hold a test tube - Look through a
microscope - Press a button or switch - Touch or point to a body
location - Hold an object near camera - Demonstrate a simple
cause-and-effect action

Use Mixamo or other properly licensed motion sources as an initial
source where suitable. Retarget and clean motion before adding it to the
library. Do not assume a downloaded animation is licensed for commercial
use; track the license.

### Character asset metadata

For each asset, store: - Asset ID and display name - Source
URL/provider - License and commercial-use status - File format and file
path - Rig/armature name - Scale and forward axis - Available actions
and expressions - Texture dependencies - Known limitations

If a suitable asset is not available, create a clearly labeled
placeholder rather than silently substituting a poor-quality model.

------------------------------------------------------------------------

## 4. Reusable asset library: environments

Build modular environments that can be reused and redressed. Prioritize
a small number of flexible environments over a huge collection of
one-off scenes.

### Core environments

  ----------------------------------------------------------------------------
  Environment ID         Environment       Typical use       Modular elements
  ---------------------- ----------------- ----------------- -----------------
  `env_studio_neutral`   Clean studio /    Product-like      Floor, backdrop,
                         infinite backdrop object            platforms, lights
                                           demonstrations,   
                                           isolated subjects 

  `env_home_living`      Modern home       Everyday human    Sofa, table,
                         interior          behavior          doors, windows,
                                                             lamps

  `env_home_kitchen`     Kitchen           Food, digestion,  Counter,
                                           heat, household   cabinets, sink,
                                           science           utensils, food

  `env_bedroom`          Bedroom           Sleep, dreams,    Bed, bedside
                                           breathing, body   table, window,
                                           clock             clock

  `env_science_lab`      Modern science    Experiments,      Benches,
                         lab               scientist scenes  glassware,
                                                             microscope,
                                                             monitors

  `env_human_body`       Abstract          Organ and         Tissue walls,
                         human-body        body-system       vessels, organ
                         interior          explanations      mounts

  `env_bloodstream`      Blood vessel      Blood cells,      Vessel geometry,
                         interior          circulation,      fluid shader,
                                           immune response   particles

  `env_cellular`         Microscopic       Cells, bacteria,  Cell membranes,
                         cellular world    viruses,          organelles,
                                           molecules         particles

  `env_nature`           Outdoor natural   Weather, plants,  Ground, sky,
                         environment       animals, ecology  vegetation, water

  `env_space`            Space / planetary Astronomy and     Stars, planets,
                         scene             physics           orbits,
                                                             atmospheric glow
  ----------------------------------------------------------------------------

### Environment requirements

-   Use reusable modular geometry and material presets.
-   Support quick changes to lighting, background color, camera
    position, and prop placement.
-   Keep scene scale consistent.
-   Create optimized versions for preview rendering.
-   Separate static set dressing from animated objects.
-   Use collections or linked assets so a change to a shared asset can
    propagate safely.
-   Avoid loading every environment and every asset into every Blender
    file. Load only what the shot needs.

------------------------------------------------------------------------

## 5. Reusable science props and visual assets

Create a categorized prop library. Start with the high-reuse items and
expand based on actual video topics.

### Human anatomy

-   Full skeleton
-   Brain
-   Heart
-   Lungs
-   Stomach
-   Liver
-   Kidneys
-   Intestines
-   Skin cross-section
-   Eye cross-section
-   Ear cross-section
-   Teeth and jaw
-   Muscles
-   Blood vessels
-   Nerve cells / neurons

### Microscopic and biological

-   Red blood cells
-   White blood cells
-   Platelets
-   Generic bacteria (multiple shapes)
-   Generic virus models (clearly labeled as illustrative, not a
    specific pathogen unless verified)
-   Cell membrane
-   Nucleus
-   Mitochondria
-   DNA double helix
-   Protein / molecule representations
-   Pollen and spores

### Everyday science objects

-   Water droplet
-   Ice cube
-   Steam / vapor
-   Flame
-   Smoke
-   Glass of water
-   Food items
-   Chewing gum
-   Soap
-   Toothbrush
-   Phone
-   Clock
-   Mirror
-   Magnet
-   Battery
-   Light bulb
-   Ball / bouncing object
-   Household cleaning items

### Laboratory props

-   Test tubes
-   Beakers
-   Flasks
-   Petri dishes
-   Microscope
-   Pipette
-   Syringe (for neutral educational use)
-   Lab bench
-   Digital display
-   Protective goggles and gloves

### Physics and abstract visualization

-   Arrows and force vectors
-   Orbit paths
-   Magnetic field lines
-   Electric arcs (stylized and clearly illustrative)
-   Particle trails
-   Waveforms
-   Grids and coordinate axes
-   Transparent cutaway objects
-   Measurement rulers and scale markers

Each prop should have a consistent origin, scale, material setup,
preview, metadata, and license record. Prefer procedural geometry for
simple reusable objects.

------------------------------------------------------------------------

## 6. Camera language: required reusable camera moves

Camera motion should clarify the science and create visual energy. Avoid
random movement. Every camera move must have a reason: reveal, follow,
compare, emphasize, explain scale, or transition.

Build reusable camera rigs/helpers for the following moves.

### Essential camera moves

1.  **Push-in / dolly-in:** move toward the subject to emphasize a
    detail or reveal.
2.  **Pull-back / dolly-out:** reveal context after a close-up or show
    the full object.
3.  **Optical zoom:** change focal length while keeping the camera
    position fixed. Use sparingly; distinguish it from a dolly move.
4.  **Orbit / arc:** move around an object to reveal its shape or show a
    mechanism from multiple sides.
5.  **Truck left/right:** move laterally while maintaining subject
    framing.
6.  **Pedestal up/down:** move vertically to reveal height or move
    between layers.
7.  **Tilt up/down:** rotate the camera to reveal an object's vertical
    extent.
8.  **Pan / follow:** rotate or track to follow a moving subject.
9.  **Top-down / overhead:** useful for processes, layouts, and
    comparisons.
10. **POV / first-person approach:** useful for entering a mouth, room,
    pipe, vessel, or machine.
11. **Macro push-in:** transition from a normal object into a
    microscopic or internal view.
12. **Reveal around occluder:** move past a foreground object to reveal
    the main subject.

### Camera move implementation

Create reusable Blender camera functions or rig presets. Each move
should accept: - Start and end frame - Start and end position or
target - Subject/target object - Duration and easing curve - Optional
focal length / depth-of-field settings - Optional motion blur - Optional
overshoot and settle amount

Use animation curves with controlled easing (ease-in/ease-out,
smoothstep, or Bezier). Avoid abrupt starts/stops unless intentionally
used as a punchy impact.

### Camera discipline

-   Keep the subject readable and inside the vertical safe area.
-   Avoid excessive camera shake.
-   Avoid motion that makes the viewer lose spatial orientation.
-   Use depth of field to direct attention, not to hide important
    science details.
-   Use a stable camera for diagrams or complex mechanisms when movement
    would reduce comprehension.
-   Ensure camera movement does not clip through geometry or reveal
    unfinished backsides of assets.
-   Provide a static-camera option for every shot.

------------------------------------------------------------------------

## 7. Object and subject animation

Create reusable animation helpers and presets.

### Core motion presets

-   Slow rotation / turntable
-   Fast spin with controlled ease-in/ease-out
-   Float / hover
-   Bounce
-   Drop and impact
-   Expand / contract
-   Inflate / deflate
-   Open / close
-   Break-apart / explode-view (non-destructive, explanatory)
-   Assemble / disassemble
-   Follow a curve/path
-   Pulse / heartbeat
-   Flow along a path
-   Particle emission
-   Reveal / dissolve
-   Fade in/out
-   Scale pop
-   Wiggle / vibration
-   Mechanical rotation / gear motion

### Science-specific animation examples

-   Heartbeat: visible contraction/expansion synchronized to a
    controllable rhythm.
-   Lungs: inhale/exhale expansion with a clear diaphragm relationship
    where shown.
-   Blood flow: particles or cells moving through a vessel in the
    correct direction.
-   Digestion: food movement through a simplified digestive path; do not
    imply inaccurate anatomy.
-   Cell division: staged, readable sequence.
-   Molecules: clearly illustrative bonds and motion.
-   Heat: thermal glow/particle motion only when appropriate; do not use
    color alone as a literal temperature measurement.
-   Gravity: object falling with physically plausible acceleration
    unless the scene intentionally exaggerates it.
-   Sound: wave visualization tied to narration or a sound source.

For every animation preset, expose duration, intensity, direction, and
easing as parameters. Avoid baking topic-specific assumptions into
generic animation code.

------------------------------------------------------------------------

## 8. Pacing, speed ramps, and transitions

The target is a fast, engaging Short, but the audience must understand
the science. Motion should support the narration rather than compete
with it.

### Recommended pacing for a 45--50 second Short

Use this as a starting template, not a rigid formula:

  -----------------------------------------------------------------------
  Time                    Editorial purpose       Visual approach
  ----------------------- ----------------------- -----------------------
  0--2 s                  Visual hook             Immediate unusual
                                                  image, close-up, or
                                                  surprising action

  2--7 s                  Establish the question  Reveal the subject and
                                                  the central mystery

  7--15 s                 First explanation       Clear demonstration
                                                  with a push-in or
                                                  cutaway

  15--25 s                Escalation / mechanism  Macro view, orbit,
                                                  internal visualization,
                                                  or comparison

  25--37 s                Key reveal              Strongest visual
                                                  demonstration; use a
                                                  deliberate camera move

  37--46 s                Payoff / consequence    Pull back, show result,
                                                  or connect to everyday
                                                  life

  46--50 s                Closing beat            Short conclusion or
                                                  curiosity loop; avoid a
                                                  long logo outro
  -----------------------------------------------------------------------

Adapt the timing to the narration. Do not force a 50-second structure if
the actual voiceover is shorter or longer.

### Speed ramps

Implement speed ramps as an optional, reusable effect---not a default on
every shot.

Good uses: - Accelerate a camera move into a reveal, then slow down at
the important detail. - Speed up travel through a tunnel, vessel, or
environment. - Accelerate an object's approach, then use a brief
slow-motion impact or reveal. - Compress an otherwise boring movement
between two meaningful visual states.

Rules: - Preserve the important scientific action at a speed the viewer
can understand. - Do not speed-ramp dialogue or narration audio unless
explicitly intended. - Avoid constant slow motion; it reduces impact. -
Use a smooth time-remapping curve and avoid accidental jerks. - For
Blender animation, prefer retiming animation curves or controlling
camera/object speed in a predictable way. For final footage, use FFmpeg
`setpts` only where the source frame rate and timing support it. - Keep
the final narration timing authoritative. Visual retiming must not
desynchronize the explanation.

### Transitions

Build a small, consistent transition toolkit: - Hard cut on a meaningful
action or narration beat - Match cut between similar shapes or motions -
Whip pan (only when spatially motivated) - Fast push-through / macro
dive - Object wipe / foreground occlusion - Shape or scale match
transition - Brief flash or impact cut (use sparingly) - Dissolve for
conceptual/time transitions, not as the default

Avoid using a different flashy transition between every shot. Strong
editing often comes from well-timed cuts, not effects.

------------------------------------------------------------------------

## 9. Lighting, materials, and rendering quality

Create reusable lighting presets: - `light_studio_soft`: soft key, fill,
rim - `light_dramatic`: stronger contrast and controlled rim -
`light_lab_clean`: bright, neutral, readable - `light_macro`: controlled
highlights for small objects - `light_body_interior`: readable organic
forms without excessive darkness - `light_nature_day`: natural outdoor
daylight - `light_night`: motivated low-key lighting

Create reusable material presets: - Skin - Subsurface organic tissue -
Bone - Muscle - Blood (avoid gratuitous gore) - Water - Glass - Metal -
Plastic - Rubber - Ice - Smoke / vapor - Emissive display - Cell
membrane - Organic translucent material

### Rendering policy

-   Start with Blender EEVEE for the standard production path; use
    Cycles selectively when the visual gain justifies the render cost.
-   Use a vertical 9:16 output, normally 1080 × 1920 at 30 fps.
-   Render image sequences for production masters so interrupted renders
    can resume and individual frames can be replaced.
-   Use lower resolution/sample settings for previews.
-   Benchmark representative shots before selecting final quality
    settings.
-   Use denoising only where it improves the result and does not destroy
    fine detail.
-   Set consistent color management (for example, AgX) and document the
    choice.
-   Avoid expensive volumetrics, high subdivision, unnecessary geometry,
    and excessive transparent layers on every shot.
-   Use instancing/particles efficiently for repeated cells, particles,
    or debris.
-   Clean temporary files only after confirming final outputs are safely
    produced.

### Render profiles

Provide at least: - `preview`: fast low-resolution review - `standard`:
production quality for most Shorts - `hero`: higher quality for a few
key close-ups

Store profile values centrally and allow command-line overrides. Do not
hard-code settings in every scene script.

------------------------------------------------------------------------

## 10. Sound, narration, subtitles, and editorial finishing

Keep the existing narration system if it is already functioning. The
production pipeline should treat the final approved narration file as
the timing source.

### Audio workflow

1.  Generate narration from the approved script.
2.  Inspect the audio duration and detect pauses/phrases.
3.  Create a narration timing map (manual or automated; human-editable).
4.  Assign shots to narration segments.
5.  Add sound effects that reinforce visible actions:
    -   Whoosh for a motivated camera move
    -   Soft impact for a reveal or collision
    -   Subtle mechanical sounds for mechanisms
    -   Liquid / bubbling / airflow only when relevant
    -   UI beeps for lab instruments, used sparingly
6.  Add background music at a low level that does not compete with
    speech.
7.  Mix and normalize to a consistent loudness target suitable for
    Shorts. Preserve headroom and avoid clipping.
8.  Export a clean master and a final upload file.

Do not add a sound effect to every movement. Silence or a restrained
soundscape can make a reveal stronger.

### Captions

-   Generate captions from the final narration/transcript.
-   Use concise phrase-based captions, not a wall of text.
-   Highlight only a few important words.
-   Keep text away from the bottom UI region and right-side platform
    controls.
-   Use a consistent font, stroke/shadow, size, and animation style.
-   Provide a no-captions render for review and a captioned final
    render.
-   Verify spelling of scientific terms and units.

### FFmpeg finishing

Use FFmpeg for: - Combining rendered shots - Audio mixing - Caption
burn-in or subtitle track generation - Final frame rate and pixel
format - Loudness normalization - Final H.264/H.265 export as
appropriate

Keep an intermediate high-quality master before the compressed upload
encode. Validate the final file's duration, resolution, frame rate,
audio stream, and playback.

------------------------------------------------------------------------

## 11. Shot manifest: make every video data-driven

Do not ask Claude Code to generate a completely new, unrestricted
Blender script for every Short. Separate creative decisions from the
stable execution engine.

Use a structured shot manifest (JSON or YAML) that describes what each
shot needs. The Blender automation layer decides how to build it using
reusable assets and functions.

Example conceptual schema:

``` json
{
  "project": {
    "title": "Why doesn't your stomach digest itself?",
    "aspect_ratio": "9:16",
    "resolution": [1080, 1920],
    "fps": 30,
    "style_profile": "science_hybrid",
    "voiceover": "audio/narration_final.wav"
  },
  "shots": [
    {
      "id": "shot_001",
      "purpose": "hook",
      "narration_segment": "seg_001",
      "duration_seconds": 2.5,
      "environment": "env_studio_neutral",
      "assets": ["human_male_adult", "prop_food"],
      "action": "human_eating",
      "camera": {
        "move": "push_in",
        "start": "medium",
        "end": "close_up",
        "easing": "ease_in_out"
      },
      "lighting": "light_studio_soft",
      "transition_out": "hard_cut"
    }
  ]
}
```

The schema is illustrative. Adapt it to the project's current
implementation rather than replacing a working schema without reason.

### Manifest capabilities

Support: - Project metadata and style profile - Narration file and
phrase/segment timing - Shot IDs and purpose - Environment and asset
references - Character actions and expressions - Object animation
presets - Camera move and target - Lighting/material overrides -
Start/end frames - Transition and speed-ramp settings - Sound-effect
cues - Caption cues - Render profile - Notes and validation status

Use actual narration timing to drive shot lengths. Estimated script word
counts are not precise enough for final synchronization.

------------------------------------------------------------------------

## 12. Blender automation architecture

Create or improve a stable Blender execution layer with reusable
operations. Prefer a small number of well-tested functions over a giant
generated script.

Suggested operations (adapt names to the current project): -
`load_asset(asset_id)` - `load_environment(environment_id)` -
`place_asset(asset_id, position, rotation, scale)` -
`apply_character_action(character_id, action_id, start_frame, end_frame)` -
`set_expression(character_id, expression_id)` -
`animate_object(object_id, preset, parameters)` -
`create_camera_rig(preset, target, parameters)` -
`apply_lighting_preset(preset)` -
`apply_material_preset(object_id, preset)` -
`set_shot_timing(start_frame, end_frame)` - `render_preview(shot_id)` -
`render_shot(shot_id, profile)` - `validate_scene(shot_id)`

### Reliability requirements

-   Every operation should validate required inputs and return useful
    errors.
-   Missing assets should produce a clear error and a placeholder only
    when explicitly allowed.
-   Scripts should be repeatable and safe to run twice where possible.
-   Avoid relying on Blender UI clicks if the same operation can be
    performed through the Python API.
-   Keep Blender-specific code isolated from topic/script generation.
-   Log actions, warnings, render settings, and output paths.
-   Save a `.blend` project or recoverable scene state for each
    production.
-   Support rendering a single shot independently.
-   Support resuming a partially completed render.
-   Add a test scene that exercises one character, one environment, one
    prop, one camera move, and one export.

If the current project uses a Blender MCP server or another integration,
audit it and retain it if reliable. Do not add a second control
mechanism without a clear need.

------------------------------------------------------------------------

## 13. Suggested project structure

Adapt this to the existing repository; do not force a disruptive
restructure if a good structure already exists.

``` text
project/
├── README.md
├── PROJECT_AUDIT.md
├── config/
│   ├── style_profile.json
│   ├── render_profiles.json
│   └── project_defaults.json
├── assets/
│   ├── characters/
│   ├── environments/
│   ├── anatomy/
│   ├── biology/
│   ├── props/
│   ├── materials/
│   ├── animations/
│   ├── audio/
│   └── manifests/
├── templates/
│   ├── shot_manifest.schema.json
│   └── sample_short/
├── scripts/
│   ├── blender/
│   ├── audio/
│   ├── subtitles/
│   ├── editing/
│   └── validation/
├── projects/
│   └── <video_id>/
│       ├── research/
│       ├── script/
│       ├── audio/
│       ├── manifest/
│       ├── blender/
│       ├── renders/
│       ├── edit/
│       └── export/
├── tests/
└── docs/
    ├── ASSET_CATALOG.md
    ├── CAMERA_AND_ANIMATION.md
    └── PRODUCTION_WORKFLOW.md
```

------------------------------------------------------------------------

## 14. Asset sourcing, licensing, and quality control

Use a mixture of: - Procedural Blender assets for simple objects and
diagrams - Properly licensed character/environment/prop packs - Mixamo
or other licensed motion libraries where appropriate - Custom Blender
modeling for distinctive recurring assets - AI-generated assets only
after checking topology, UVs, rigging, consistency, and license/usage
terms

Do not assume that a model being downloadable means it can be used in
monetized videos. Track: - Asset name and source - Author/provider -
License type - Commercial-use permission - Attribution requirement -
Modification permission - Download date - Local file path

Create `ASSET_CATALOG.md` with a table of available assets and missing
priorities. Do not download hundreds of assets before the pipeline has
proven which categories are used most often.

### Quality-control checks

Automate checks where practical: - Missing asset references - Missing
textures - Broken or unassigned materials - Camera clipping - Subject
outside the frame/safe area - Unexpected black frames - Missing rendered
frames - Audio/video duration mismatch - Audio clipping or silence -
Subtitle overflow or unsafe placement - Incorrect export
resolution/frame rate - Final file decode/playback check

Add a contact sheet or storyboard preview so the creator can review all
shots quickly before a full render.

------------------------------------------------------------------------

## 15. Science accuracy and editorial safeguards

The visuals must not make a scientific explanation less accurate.

-   Research claims from credible sources and keep source URLs/notes
    with the project.
-   Distinguish established facts from hypotheses, simplifications, and
    illustrative metaphors.
-   Do not invent numerical values, biological mechanisms, or medical
    claims.
-   When simplifying anatomy, label the scene as a simplified
    visualization where necessary.
-   Do not use a generic virus/bacteria model to imply a specific
    organism.
-   Avoid presenting color, glow, particles, or arrows as literal
    physical phenomena unless they are scientifically justified.
-   Have a human review the final script and any high-stakes
    health/science claim before publishing.
-   Visual metaphors should be visually clear but must not contradict
    the narration.

------------------------------------------------------------------------

## 16. Implementation roadmap

Implement in this order, adjusting to what the audit finds.

### Phase 1 --- Audit and foundation

-   Complete `PROJECT_AUDIT.md`.
-   Identify existing assets and reusable code.
-   Define or adapt the style profile and render profiles.
-   Create/validate the shot-manifest schema.
-   Build a simple end-to-end test shot.

### Phase 2 --- Minimum reusable asset pack

Prioritize: 1. One adult male and one adult female rigged character 2.
One scientist character 3. Neutral studio, home/kitchen, lab, and
human-body environments 4. Heart, brain, lungs, stomach, skeleton, blood
cells, generic cell, bacteria, DNA 5. Water, fire, smoke, ice, food,
glass, clock, phone, and basic lab props 6. Basic character actions and
object motion presets

Do not block the workflow waiting for the entire asset catalog. Use
placeholders for lower-priority items.

### Phase 3 --- Camera and animation toolkit

-   Implement the essential camera moves.
-   Add easing and optional speed ramps.
-   Add reusable object animation presets.
-   Validate vertical framing and camera collision.
-   Create preview renders for each preset.

### Phase 4 --- Narration-driven shot planning and post-production

-   Use final narration duration and phrase timing.
-   Generate shot manifests.
-   Render shots independently.
-   Assemble with FFmpeg.
-   Add captions, sound effects, music, and final QC.

### Phase 5 --- Optimize from real production data

For each Short, record: - Time spent on script/approval - Voice
generation time - Scene setup time - Render time - Post-production
time - Number of manual fixes - Reused vs newly created assets - Final
quality issues

Use these measurements to decide what to automate next. Do not optimize
based on guesses alone.

------------------------------------------------------------------------

## 17. Definition of done

The project is materially improved when it can:

1.  Create a new 45--50-second science Short from a structured manifest.
2.  Reuse characters, environments, props, materials, and animation
    presets across videos.
3.  Generate consistent camera movement (push-in, pull-back, orbit,
    tracking, macro dive) with optional speed ramps.
4.  Drive shot timing from the approved narration.
5.  Render shots independently and resume failed/incomplete work.
6.  Assemble narration, visuals, SFX, music, and captions into a
    vertical final video.
7.  Run automated technical QC and provide a storyboard/contact sheet
    for human review.
8.  Preserve an editable/recoverable Blender project and all source
    assets.
9.  Track third-party asset licenses and science references.
10. Avoid replacing working project components unnecessarily.

------------------------------------------------------------------------

## 18. Instructions to Claude Code

Work as a senior technical artist and pipeline engineer.

1.  Start by auditing the existing project. Do not immediately start
    coding or downloading assets.
2.  Compare the current implementation against this document.
3.  Produce a prioritized gap report: `already exists`,
    `needs improvement`, `missing`, and
    `not currently worth implementing`.
4.  Recommend the smallest safe implementation plan.
5.  Implement in small increments. After each increment, run a test and
    report the result.
6.  Reuse current tools and dependencies where they work. Do not
    introduce duplicate frameworks or services.
7.  Do not invent asset paths, Blender APIs, model availability, or
    licenses. Verify them.
8.  Do not overwrite user data or remove existing functionality.
9.  For downloaded assets, save source and license metadata.
10. At the end, update the README and asset catalog with exact setup/run
    instructions, implemented features, limitations, and the next
    recommended task.

**First deliverable:** an audit report and a prioritized implementation
plan. Wait for approval before large downloads, destructive changes, or
a major architecture rewrite.
