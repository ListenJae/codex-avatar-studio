# Facial depth and expressions

[한국어](expressions.md) · [English workflow](workflow.en.md)

Start with the [bare head](modeling.en.md#face). Hide hair, accessories and blush. Read the section through brow ridge, side of nose, cheekbone, lips and chin. If the face looks flat in neutral shading, preserve cheek depth when reshaping the front. Fix gaze and highlights and compare lid and pupil depth at 45°, 65° and in profile.

## Shape and motion

- Measure inner and outer corners, iris coverage, upper and lower lines, relaxed closure and smiling closure independently on each side. Mark closure and oblique depth as estimates where art is missing.
- Bring the upper and lower inner edges to one line. Connect surrounding skin and lashes on separate rows. Limit influence so the brow stays independent.
- Check both eyes together and individually at open, 25%, 50%, 75%, just before closure, closed and back. Mix smiling eyes, vertical gaze and head tilt. Restore lenses and fringe. Zoom in on bright specks from highlights and dark gaps along the lashes.
- For speech, establish neutral corners, lip tangents and the jaw pivot. Separate vowels driven by jaw opening, spreading and pursing. Check mouth cavity, lips, teeth, tongue and jawline together. If smiling speech causes lip gaps or exposed teeth, correct the specific combination.

## Fit a closure path

[lid_fit.py](../scripts/lid_fit.py) keeps existing vertex order. Use relative shape keys on a single-user mesh. Coordinates are **object local** with X horizontal, −Y front and Z up. Transform positions for lashes in a different space. Match names to the loader.

```python
from lid_fit import ellipsoid, fit

# Measure the current eye and margins.
front = ellipsoid(eye_center, eye_radii)
bands = [(upper_rows, [1., .74, .36, 0.]), (lower_rows, [1., .61, .2, 0.])]
close, arc = fit(face, "blinkLeft", closed_edge, bands, profile=front)
joy, joy_arc = fit(face, "joyLeft", smiling_edge, bands, profile=front)
```

`upper_rows` and `lower_rows` each contain lists of vertex indices. In the four-row example the first row follows the lash root and the last is fixed. Keep counts and order identical from inner to outer corner, including the target curve. Shared vertices need matching targets. Give lashes a slightly forward boundary and preserve liner width.

`profile(x, z)` returns the eye's front Y at that point. Supply a function sampled from the actual surface if an ellipsoid is unsuitable. `fit` creates an `.arc` correction and driver to keep straight interpolation from cutting through the eye. A full blink and full smiling closure add together. Set a priority or cap the sum and inspect intermediate combinations.

## Preserve closure in GLB

GLB does not execute Blender drivers. Test the appropriate option in a duplicate export scene.

1. For a multi-morph loader, clamp blink `w` to 0–1. Apply `4*w*(1-w)` to `blinkLeft.arc` and use the corresponding name for smiling closure. Check every matching face and lash mesh. The correction peaks midway and reaches zero at both ends.
2. For a single blink channel, rebuild from neutral. Choose clearance based on the iris and highlight protrusion.

```python
from lid_fit import chord_guard, fit

# Use arrays for both open margins and the target closed margin.
guard = chord_guard([open_upper, open_lower], closed_edge, front, clearance=gap)
fit(export_face, "blinkLeft", closed_edge, bands, profile=front, guard=guard)
```

Apply the same correction per corresponding column on both lids and the eyeliner. This shifts the closure line in depth. For raised edges or excess width revisit globe curvature and iris projection. Surrounding skin can still fail. Reimport the GLB and inspect half, nearly closed and fully closed eyes head-on and from both sides.

## Combine expressions

Test each input alone at zero, middle and maximum, then combine them to reproduce problems such as lips passing through teeth or lids crossing the sclera. Choose the rule according to the intended movement and naming in the app.

```python
from shape_mix import ShapeMix
import json

speech = ["vowelA", "vowelU", "vowelI"]
mixer = ShapeMix(
    budgets=[speech, ["smile", "frown"], ["close", "squint"]],
    opposed=[["up", "down"]],
    priority=[["spark", "ring"]],
)
mixer.bind(upper_keys["smile"], panel)
mixer.bind(lip_keys["smile"], panel, fade=speech)
# Store these rules with the project or read them in the loader.
rules = json.dumps(mixer.spec, ensure_ascii=False)
```

- In [shape_mix.py](../scripts/shape_mix.py), `budgets` scales proportionally only when a sum exceeds one. `opposed` keeps the difference. `priority` keeps the first active input at its original value. Groups are disjoint. Ungrouped channels pass through clamped to 0–1.
- `fade` reduces only the specified key according to the sum of the named original inputs. Separate mouth, cheek and eye deltas into keys before mixing. Apply a cause once per region. Check whether a smile still needs jaw movement during open speech.
- `panel` needs scalar custom properties for the group. Use `key="smile"` when overriding a name. Call `bind` once on relative shape keys without existing drivers, actions or NLA. Split long expressions across auxiliary properties. Bind all affected lip and lash parts.
- For a multi-morph loader, supply the same rules to [shape-mix.mjs](../assets/shape-mix.mjs). Pass region-specific `fade` at call time. Record group assignments and affected areas. Here is one frame.

```js
import {shapeMix} from "./shape-mix.mjs";
const mix = shapeMix(JSON.parse(rules));
const weight = mix({vowelU:.6, smile:.8, frown:.2});
const cheek = weight("smile");  // .8
const mouth = weight("smile", ["vowelA","vowelU","vowelI"]);  // .32
```

Recompute from fresh input each frame. Missing channels are zero. Resolve the correct morph slot by name for each mesh. A single-key app may require a restricted control set or dedicated combination shapes.

Fix structural errors in the geometry. Apply intermediate corrections only where the combination needs them. Compare nearly closed eyes, smiling speech and the return to neutral in Blender and the loader.
