# Review revisions from matched cameras

[한국어](review.md) · [English workflow](workflow.en.md)

The tools are optional. Run PowerShell from the project directory, keeping the installed skill's `scripts` folder separate. These examples use Blender 4.5 in the background and a separate Python 3.10 or newer.

## Lock framing

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$tools = Join-Path $homeDir 'skills/avatar-studio/scripts'
$blender = 'blender'
$review = Join-Path $tools 'render_views.py'

& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $review -- v01.blend --out review/v01 --mode scene
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $review -- v02.blend --out review/v02 --mode scene --match review/v01/views.json
```

If Blender is outside PATH, set `$blender` to its executable. Run [render_views.py](../scripts/render_views.py) in a fresh process. It opens the specified editable file or imports an embedded GLB, changes temporary settings and leaves the source unsaved. Choose a fresh output directory each time.

| Option | Usage |
| --- | --- |
| Views | Default full-body front, ±45°, ±90° and back. +90° looks from +X. Try `--yaw 0 45 -45 65 -65 90 -90 135 180`. |
| Face framing | `--center 0 0 1.42 --height 0.38 --size 900 900 --pitch 8` sets center, vertical span, pixel dimensions and downward angle. Remeasure on the character. |
| Match | Pass the first `views.json` to `--match`. Tails, floor and visible background can change automatic framing. Specify the head center for close-ups. |
| Lighting | `--mode scene` uses scene lights and materials, `studio` uses controlled lighting and `clay` neutral shading. Cycles CPU orthographic review excludes original compositing and camera effects. Check final color in the app. |
| Occlusion | Try `--hide 'Hair*' --hide 'Glasses'` for real object or collection names. Compare with everything restored. |
| Expression | Use real scene controls such as `--frame 12`, `--prop 'Face_Control:Blink.L=0.75'` or `--shape 'blinkLeft=1'`. Drive each effect once. |
| Isolation | `--only 'Hand.L' --only 'Nails.L'` retains lights and rig but leaves originally render-hidden objects hidden. See [hand cameras](hands.en.md). |
| Rotation | `--rotate 'Turn=12,-8,35'` or `--rotate 'Rig:Head=0,0,12'` sets object or pose bone local XYZ degrees. Check the rig axes. |
| Contact | Repeat `--check 'Hand.L' 'Hand.L' --check 'Forearm.L' 'Sleeve.L'` with exact mesh names. |
| Quality | Four samples help set framing. Raise to `--samples 16` or more to distinguish fine hair and eyelid detail from noise. |

`--match` restores only the camera. Match pose, visibility, lighting and samples separately. Open each PNG to check that drivers or actions did not override inputs. Record any unavailable behavior requiring external scripts or add-ons with auto-execution off.

[mesh_audit.py](../scripts/mesh_audit.py) checks evaluated view-layer meshes in world space. In `views.json`, `contacts` records face pairs, dominant groups and example evaluated face numbers. These can differ from source indices. Inspect flagged regions from front, side and rear. Intended contact may register. Complete containment, folds sharing a vertex and render-only subdivision changes can be missed.

<a id="sweep"></a>

## Pose sweeps and contact

Use [pose_sweep.py](../scripts/pose_sweep.py) for intermediate states. In a separate working file inspect neutral, return, a closing hand, a held prop and both neck tilts. Adapt the scene names in `path.json`.

```json
{
  "rig": "Body",
  "pairs": [
    ["Palm.?", "$self"],
    ["Palm.L", "Handle"],
    ["@Forelocks*", "Lens"],
    ["Sleeve.?", "Cape"]
  ],
  "gaps": [
    {"name":"index", "a":"Palm.L", "source":["Index.03.L"], "target":["Hand.L"]},
    {"name":"prop", "a":"Handle", "b":"Palm.L", "target":["Thumb.03.L"]}
  ],
  "cases": [
    {"name":"grip", "intervals":12, "prop":{"Gesture:Grip.L":1}},
    {"name":"return", "intervals":8},
    {"name":"carry", "prop":{"Gesture:Carry":1}},
    {"name":"left", "intervals":4, "prop":{"Gesture:Carry":1}, "rotate":{"Look":[12,8,-30]}},
    {"name":"right", "intervals":8, "prop":{"Gesture:Carry":1}, "rotate":{"Look":[-9,4,30]}}
  ]
}
```

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/pose_sweep.py" -- actor.blend path.json --out review/path.json
```

- `intervals` subdivides the path from the previous target to this one. Omit it for just the endpoint. `prop` controls object custom properties, `rotate` sets object or `Rig:Bone` local XYZ degrees and `shape` controls matching keys. Missing channels return to file-open values. Integers and switches change at interval ends. Set the inputs of driven values and let Blender evaluate constraints.
- `pairs` takes mesh pattern pairs. Use `@` for a collection and `"$self"` on the right to compare each left mesh to itself. Reserve `--fail-on-contact` for pairs with no allowed intersections. Group related body regions for large checks. `world_bounds` bounds the overlap candidates in space. It gives neither penetration depth nor volume.
- `gaps` samples vertices of named mesh A against faces of B. Limit by dominant group lists `source` and `target`. Supply both for one mesh. `distance` is in world units and is directional. Inspect `start`, `end` and the matching `pairs` at unexpectedly small values.
- For [strands and equipment](groom.en.md), try `"fibres":[["Fine.*","Frame*"]], "fibre_gap":{"clearance":0,"tolerance":0.00002,"catmull":true}`. Make curves visible in the view layer. Review near or uncertain spans in `fibre_hits`. Check mesh wisps in `pairs` and evaluate [inertia in sequence](secondary.en.md).
- Declare joints that must move, for example `"moves":["UpperArm.L","Forearm.L","Index.01.L"]` with a real `rig`. The last sample's parent-relative matrix is compared to the initial one. A maximum change of 0.00001 or less reports `no_motion` and fails. Following a parent alone is insufficient. Verify actual direction and angle separately.
- With `rig`, check the largest component difference in bone world matrices between opening and return. Use `"record_matrices": true` for every sample. Check shape keys, invalid drivers and external images too. Zero reported contacts cannot rule out events between samples.
- Marked [toon outlines](../scripts/toon.py) are normally excluded from contact and clay review. Use `--include-ink` to include them or `--omit-shell 'Stroke'` for a confirmed legacy shell. The plan keys are `include_ink` and `omit_shell`. Keep real lining and physical parts in scope.

### Intersections after GLB export

Material, UV and normal splits can store identical positions under different vertex indices. In a self-check, `pairs` counts all candidates. `coincident_corner_pairs` counts those with exactly matching XYZ at a corner under distinct indices. Inspect `other_examples` too. Real touching fingertips can coincide.

Preserve the original. Isolate display lines and compare the nail or material border to a separate test copy with shared positions welded. In [loader surface analysis](exchange.en.md), compare indexed and position-grouped topology via `Sample.topology()`.

### Render a pose list

Pass the plan to `render_views.py --poses` to render just its `cases` path with one camera setup. Adapt this example of blink stages and release.

```json
{
  "cases": [
    {"name": "open"},
    {"name": "blink", "prop": {"Face:Close": 1}, "intervals": 4},
    {"name": "release"}
  ]
}
```

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $review -- v02.blend --out review/eyes --poses checks/blink.json --yaw 0 45 -45 --center 0 0 1.42 --height .24 --size 720 512
```

Include initial and return states. Missing controls target their opening values. Integer controls and switches change at segment ends. `--frame` does not advance a timeline between poses. Inspect dynamic response with [continuous playback](secondary.en.md).

`series.json` stores inputs by stage. Time-ordered directories such as `000` and `001` contain one `views.json` and angle PNGs each. Reopen the next revision and match the original first stage with `--match review/eyes/000/views.json`. Use `pose_sweep.py` for `moves`, contact and return error. Convert to supported joints and morphs for the actual GLB loader.

### Separate attachments from new penetrations

When a tail passes through clothing at its base, retain the entire pair for inspection. Identify the original intersecting faces in neutral. Test arm elevation with an open hand and knee flexion with the thigh vertical and then behind.

```json
{
  "rig": "Body",
  "pairs": [["Cord","Coat"], ["Cord","Boot.?"], ["Cord","$self"]],
  "attachments": [
    {"a":"Cord","b":"Coat","center":[0,0.08,0.87],"radius":0.025}
  ],
  "cases":[
    {"name":"bend","intervals":12,"rotate":{"Body:LowerLeg.L":[-90,0,0]},"moves":["LowerLeg.L"]},
    {"name":"back","intervals":6,"rotate":{"Body:UpperLeg.L":[-10,0,0],"Body:LowerLeg.L":[-85,0,0]}},
    {"name":"return","intervals":10}
  ]
}
```

Both mesh names must appear in `pairs`. `center` and `radius` describe a world-space sphere at file open. A real initial intersection is required, and all corners of the relevant faces must be inside the same sphere. This tracks face numbers, so keep topology stable.

`pairs` still includes attachments. Review `outside_attachment` and `outside_examples`. The strict `--fail-on-contact` includes attachments. `--fail-outside-attachments` flags intersections outside the assigned connections and strand contacts. New penetration inside the assigned region may be invisible to that distinction. Fit the sphere tightly and check the images.

<a id="take"></a>

## Compare two rigs on one input track

[motion_take.py](../scripts/motion_take.py) runs every frame from the start in a separate Blender process. [motion_pair.py](../scripts/motion_pair.py) verifies camera, timing and requested input before placing two clips side by side. For an independent build, open the benchmark only after sealing the new work.

1. Save common input as `track.json`. This example turns, closes and opens the eyes, reverses, returns and stops. Fit framing and angle ranges. Align units, forward directions, local axes and positive signs first.

```json
{
  "fps": 30,
  "camera": {"size":[720,768], "center":[0,0,1.35], "height":0.72, "pitch":0, "yaw":[0]},
  "curve": "smooth",
  "keys": [
    {"frame":1,  "values":{"turn":[0,0,0],    "blink":0}},
    {"frame":15, "values":{"turn":[10,-5,35], "blink":0}},
    {"frame":18, "values":{"turn":[10,-5,35], "blink":1}},
    {"frame":22, "values":{"turn":[10,-5,35], "blink":0}},
    {"frame":40, "values":{"turn":[-8,4,-30], "blink":0}},
    {"frame":54, "values":{"turn":[0,0,0],    "blink":0}},
    {"frame":80, "values":{"turn":[0,0,0],    "blink":0}}
  ]
}
```

2. Give each rig a mapping such as `a.json` or `b.json`. Preserve the meaning and timing of channels while mapping names. Drive each property only once.

```json
{
  "channels": {"turn":["Turn"], "blink":["Face:Close.L","Face:Close.R"]},
  "hold": {"Secondary:Hair":1},
  "watch": ["Body:Neck","Body:Wisp"]
}
```

Three-element arrays specify object-local degrees on **XYZ Euler objects**. Numbers control floating-point object properties. Include every channel on every key. Add speech, independent eyes or arm elevation as needed. Frames start at 1 and increase. Use integer fps from 1 to 240. Interpolation is linear by default. `smooth` reaches zero speed at each segment boundary. For recorded tracking, supply every frame.

Optional `hold` fixes controls for the entire take and records original values. Optional `watch` compares parent-relative matrices to the first frame. A watched joint that never moves fails. Use neutral sources without actions or NLA on target objects, drivers overriding inputs, time remapping or camera switching. Use one fixed viewing direction per take.

3. Test first with `--check-only`. Alternatively `--frames 1 15 18 40 80` advances the whole sequence and renders only selected frames. Keep those output folders separate. For the full video use the following.

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/motion_take.py" -- a.blend track.json a.json --samples 16 --out review/take-a
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/motion_take.py" -- b.blend track.json b.json --samples 16 --out review/take-b
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$tools/motion_pair.py" -- review/take-a/take.json review/take-b/take.json --labels "A" "B" --out review/motion.mp4
```

4. Read applied errors, joint motion and inputs from `take.json`. Output is silent 1920×1080 H.264. Supply `--font` with Hangul support for Korean titles. The pairing tool checks camera, per-frame inputs, fps, PNG dimensions and complete frame availability. Other renderers may provide the same `fps`, `camera` and `rows` containing `frame`, `values` and `file`. Use one local PNG per frame and filenames without directories.

Watch extremes, reversal and settling slowly. Record differences in eyelids, tips, neck and clothing. Matching input metadata cannot establish the response, lighting or simulation state.

## Overlay art and two revisions

[compare_views.py](../scripts/compare_views.py) requires matching render framing. Its local HTML uses relative paths. Switch between the art and the earlier version, adjust opacity and click to zoom corresponding points together.

```powershell
python "$tools/compare_views.py" review/v01 review/v02 --labels "Accepted" "Trial" --out review/changes.html
python "$tools/compare_views.py" review/v01 review/v02 --refs alignment.json --out review/with-art.html
```

For different heights or units choose actual scale or one two-anchor alignment in advance. Label any reframing. Match hand side, span, center and resolution for local hand review.

For art, create `alignment.json`. Keys are angles. Image paths resolve from the JSON file. Both `source` and `render` use pixel **center X, upper Y and lower Y**.

```json
{
  "0":  {"image":"sheets/outfit.png", "source":[340,90,1290], "render":[360,50,850]},
  "90": {"image":"sheets/outfit.png", "source":[920,90,1290], "render":[350,50,850]}
}
```

Here a 1200 px crown-to-sole height becomes 800 px. Apply the same 2/3 scale to both axes, then align center and height. Preserve the registration across edits. Do not resize individual features to hide a discrepancy.

## Record the decision

> Revision 03 kept the intended frontal jaw. Only the right 65° view showed a hollow under the eye. In 04 I pinned the lower lid and increased the outer cheek depth slightly. Both oblique clay views and the front showed less hollowing, but the mouth corner shifted. I held 04 and returned to 03 for a smaller cheek edit.

Record what changed in form, camera, occlusion, color and expression. Keep unobserved angles unverified. For the actual posed GLB, locate [intersections and rest positions](exchange.en.md#regions). Separate joins from first contacts during motion. Repeat after reduction and record the file hash and app.

<a id="gallery"></a>

## Review several parts and versions together

[review_gallery.py](../scripts/review_gallery.py) groups runs by region and checks camera center, vertical span, pitch, aspect and selected angles before creating a gallery. Use render folders with `views.json` and their PNGs.

```json
{
  "title": "Character comparison",
  "note": "Choose the versions in the left and right lists.",
  "sections": [
    {
      "title": "Head",
      "note": "Inspect cheek and nose depth in oblique views.",
      "angles": [0, 45, -45, 90],
      "runs": {
        "Previous": "review/before",
        "Current": "review/after",
        "Reimported": "review/loaded"
      }
    },
    {
      "title": "Half blink",
      "runs": {"Previous": "review/eyes1/002", "Current": "review/eyes2/002"}
    }
  ]
}
```

```powershell
python (Join-Path $tools 'review_gallery.py') gallery.json --out review.html --embed
```

Resolve paths relative to the plan. Give each part at least two runs. Omit `angles` to follow the first run. The default uses relative PNG links. `--embed` packages selected images in one HTML file. Include only artwork approved for the intended audience.

Use left/right arrows to switch views, move the wipe, blend images or zoom a matching point. Check lighting, pose, wrist axes and placement separately. Write actual observations and remaining differences for each comparison.

<a id="seal"></a>

## Seal an independent build

Gather only permitted inputs in a separate project. Leave benchmark models, code, images and measurements inaccessible during production. Record the source sheets before work and verify them again immediately after production. Finish expression and pose checks and stop editing before creating the output manifest.

[freeze.py](../scripts/freeze.py) records relative paths, SHA-256 and time for selected project files and directories. Keep manifests outside the selected directories.

```powershell
python (Join-Path $tools 'freeze.py') create inputs.json sheets
# Build, render, export and reopen the independent avatar.
python (Join-Path $tools 'freeze.py') verify inputs.json
python (Join-Path $tools 'freeze.py') create independent.json inputs.json sheets source edit/avatar.blend stage/avatar.glb checks
python (Join-Path $tools 'freeze.py') verify independent.json
```

Copy the manifest hash printed by the command into the session notes. Only then open the reference read-only in a separate process. Save changes informed by the comparison separately and reverify the original manifest before delivery.

Use `/` separators. Directory checks include added, changed and removed files. Where backups, temporary files or caches change often, select specific files. Omit symlinks and empty folders. The manifest detects file changes. Record the first benchmark access and later edits separately since the manifest cannot establish access history or independence. Treat paths and hashes as potentially private project information.
