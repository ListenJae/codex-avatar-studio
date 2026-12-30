# Shape the hands before rigging

[한국어](hands.md) · [English workflow](workflow.en.md)

## Isolate the cause

**Judge a relaxed hanging hand first.** A working grip can conceal a poor rest shape. Enlarge the hand and its reference separately, align the wrist and middle finger base, then use a side view to separate foreshortening from bending.

| Observation | Inspect first | Edit and recheck |
| --- | --- | --- |
| Claw-like curl | Both edge views with rig and keys off | Match segment lengths, then ease each joint. Check abrupt inward turns of the ring and little fingertips. |
| Mitten or fork | Knuckle arch from behind, webs from the palm | Vary root heights and first segment directions. Lower excessive webs and repair connectivity if spreading opens holes. |
| Stick-like thumb | Diagonal from the inner wrist pad to the first joint and depth of the thumb–index web | Start the base in the broad palm. Set an independent thumb axis and nail orientation. |
| Abrupt taper or blunt ends | Width and depth at each segment, fingertip pad and nail curvature | Add loops on either side of joints. Keep a flatter back and rounded pads. Check nail travel with the last segment. |
| Disconnected wrist | Forearm transition without the sleeve, then inside the cuff | Match the section and axis. Join the geometry or verify designed coverage at rest and in a wrist twist. |

This example assumes five fingers. Design the connections for the actual function and silhouette of a glove, mechanical hand, different digit count or exaggerated proportions.

## Build a connected mesh from measurements

[hand-study.json](../assets/hand-study.json) holds **fictional practice data**. Copy it into the project and replace the dimensions from the sheet. [hand_cage.py](../scripts/hand_cage.py) builds shared vertices through the palm, webs, thumb and nail borders.

- Place the origin at the wrist center. +X runs from index to little finger, +Z toward fingertips and −Y out of the palm. L and R refer to the character. Both inputs use the same axes. The tool reflects X and corrects winding for R. Measure the hands separately when they differ.
- `wrist` gives full width and thickness. `cuff` extends below the wrist. Per-digit `width` and `depth` give full root dimensions. Default measurements are millimeters. `dorsal` points toward the nail.
- For long fingers, `points` run MCP → PIP → DIP → tip. For the thumb use CMC → MCP → IP → tip. Start with open lengths to avoid bias from bent projections.
- `web` sets web height relative to digit thickness. `cup` sets hollowing relative to wrist thickness. Refine contours, creases, nails and tendons on the editable mesh.

Set `scripts_dir` and `work` to real paths in the Blender project script.

```python
import json, sys
from pathlib import Path
sys.path.insert(0, str(scripts_dir))
from hand_cage import measurements, build_hand, landmarks, bind_preview, pose_preview

digits, palm = measurements(Path(work) / "hand.json")
side = "L"
hand = build_hand("Palm.L", digits, side=side, **palm)
# Call bpy.context.view_layer.update() after placement.
points = landmarks(digits, side, hand.matrix_world)
(Path(work) / "rest_L.json").write_text(json.dumps(points), encoding="utf8")
# After shape review, rig only a separate test copy.
rig = bind_preview(hand, digits, side)
pose_preview(rig, side, {"Index": (16, 25, 10)}, spread={"Thumb": -8})
pose_preview(rig, side, {})  # Return to neutral
```

- Use `materials=(skin, nail, rim)` or skin alone with `nails=False`. Set `levels=0` for the original cage. `cap=False` leaves a 30-vertex wrist perimeter for the forearm. Unwrap the new shape separately.
- In the standalone rig, bend angles are degrees relative to neutral. `spread` and `twist` affect the first joint. Vary speeds and limits by finger. Make room for the index, then route the thumb around it. Inspect grip start, midpoint, end and release.
- Before joining the body, match wrist sections. Map groups such as `Hand.L`, `Index.01.L` through `Thumb.03.L` to real bones. Match axes, rolls and neutral pose. Bind to the arm rig once and remove the preview rig from evaluation. If export applies subdivision first, also test an editable copy with armature deformation after subdivision. Compare the fold to deformation before smoothing and [verify the loader](exchange.en.md).
- Recreate gestures in the art, including waves, V signs, grips and pinches. Place the contact patch on a prop first. Check apparent floating fingers with the distance queries below.

## Fit the thumb root and short digits

A long palm on the index side with a low thumb can split the web visually. Adjust thumb axis and palm attachment independently. Deep pinching in a rear oblique view still needs a section edit even if the faces never intersect.

- Optional `thumb_socket` specifies lower and upper attachment Z above the wrist, for example `[14,46]` in mm. Use the thickness and point where the thumb emerges freely. Keep the range above the wrist and below the index base.
- `digits.Index.diameters` may be `[[15,16],[13,14],[11,12]]` for full width and depth at PIP, DIP and tip pad. On the thumb these correspond to MCP, IP and tip pad. Root dimensions still come from `width` and `depth`. Omitted digits use default proportions.
- These are target sections. Rotation, rounding and subdivision affect final surface dimensions. Recheck the thumb in profile, web depth from the palm and pad spacing in flexion.

## Refine the palm and sections

Set bone lengths from the centerline before adjusting thickness. `hand_cage.reshape` keeps the mesh connected. Run it before renaming bones and groups or adding shape keys. The example narrows the tip and pushes the pad outward. Determine the amount from both side renders and the drawings.

```python
from hand_cage import reshape

def refine(s):
    if not s.digit:
        return  # Preserve the palm
    f = max(0., min(1., (s.station - 2.35) / .5))
    d = digits[s.digit]
    h = (s.point - s.center).dot(s.normal)/d.depth
    pad = f * max(0., min(1., -2*h))
    return s.offset(width=1.-.06*f, depth=1.-.035*f,
                    lift=-.028*d.depth*pad, straighten=.18*f)

reshape(hand, digits, refine, side)
```

- `point` uses unmirrored coordinates even on R. `palm` gives palm influence. `station` runs from root 0 through joints 1 and 2 to tip 3. `center` follows the curve and `chord` follows the straight line between joints. Palm-only vertices have no such centerline values.
- `normal` points toward the nail and `lateral` across the section. In `offset`, width and thickness are factors. `lift` is an input length and `straighten` blends toward the chord. Nails move with the section. Avoid shrinking enough to invert rings.
- For a square corner at the thumb web, shape the **saddle surface** connecting the two roots. Ease the deepest row and one or two neighbors to preserve the pinch location. Inspect the middle–ring web in a V sign and ring–little web in a fist.
- Let creases curve across the palm and taper at flexor joints. Reduce shading toward the back if an open hand has dark bands all around. Keep pose-dependent shadows separate. Vary outlines between the fingers and inside the wrist.

## Set directions from a gesture drawing

[hand_pose.py](../scripts/hand_pose.py) converts **target segment directions** to rig-local rotations. `pose_preview` instead adds bends to a rest shape. Read joint positions and nail directions and reset the preview rig first.

```python
import bpy
from hand_pose import curl, through, solve, tracks, at, install

panel = bpy.data.objects.new("Gesture", None)
bpy.context.collection.objects.link(panel)
target = {"Index": curl(-8, 8, 6, 2)}
rot = solve(rig, side, target)
paths = tracks(rot)
install(rig, panel, "Point."+side, paths)
panel["Point."+side] = .5
panel.update_tag()
bpy.context.view_layer.update()
```

- `curl(spread, first, middle, last)` uses 0° for straight, positive spread toward the little finger and positive bend toward the palm. For the thumb and twisted fingers use `through(four_points, three_dorsals)`. Only directions change. Bone lengths remain fixed. Supply pre-mirror hand-local coordinates.
- On a full character, use `solve(rig, side, target, basis=R, joints=names)`. Supply a pure 3×3 rotation from the neutral hand to armature space, without reflection or scale. Map each digit to its three actual bones from root to tip. The parent controls wrist orientation.
- For a fist, solve a separate intermediate target where the thumb clears the index. With matching bones use `tracks(final, via={k:[(.48,q)] for k,q in mid.items()}, end=finish)`. Include only early-closing bones in `finish`, for example `{name:.9}`. Compare candidates with `at(paths, t)` before installation.
- Install on fingers free of constraints and local poses. Keep gesture properties on a separate controller. Enable one gesture per hand, returning through zero to switch. At zero all digits permit manual FK. When an app supplies simultaneous gestures, define a transition policy. GLB does not carry Blender constraints and drivers.

## Inspect six views and contacts

Use the [review path setup](review.en.md). Isolate one hand and its nails. [hand_review.py](../scripts/hand_review.py) points wrist to middle finger base upward. It captures palm, thumb oblique, thumb edge, back, little finger edge and little finger oblique.

```powershell
$hand = Join-Path $tools 'hand_review.py'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $hand -- rest.blend --side L --only 'Palm.L' --landmarks rest_L.json --span 3 --out review/restL
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P $hand -- posed.blend --side L --only 'Palm.L' --rig 'Palm.L rig' --check 'Palm.L' 'Palm.L' --span 3 --out review/posedL
python "$tools/compare_views.py" review/restL review/posedL --labels 'Rest' 'Grip' --out review/grip.html
```

`--landmarks` takes current world points `wrist, index, middle, little`. Alternatively `--rig` reads the evaluated wrist and three first finger bone heads. Override names in the order `--bones Wrist IndexBase MiddleBase PinkyBase`. Add `--only` for detached nails. Separate or mask a hand on a working copy of a one-piece body.

`--span` and `--offset` use wrist-to-middle-base length. If clipping is reported, retake **both** versions and check scale in full-body framing too. For rigs with different anatomical origins, mark corresponding points manually on both.

```python
from mesh_audit import Surface
snapshot = Surface(hand)  # Re-evaluate for each pose.
print(snapshot.contacts())
print(snapshot.gap(["Index.03.L"], ["Hand.L"]))
```

`snapshot.closest(["Index.03.L"], ["Hand.L"])` returns distance and the two positions. Between separate objects, try `Surface(rim).closest(target=["Index.03.L"], other=snapshot)`. The sampled `gap` is the minimum distance from vertices dominated by the first group to faces dominated by the second, in scene units. A nail or side surface can be closest. Inspect [intersection candidates](review.en.md), pad contact, palm compression and the prop in close-up.

Run [pose and contact sweeps](review.en.md#sweep) on the isolated hand and full body. Subdivision order and transforms can move contacts. Check the thumb against the other digits and each fingertip against the palm. Turn and raise a gripped prop. A near-zero gap can still mean a crossing, wrong-side contact or a caught nail.

Restore both hands. Inspect streaming size and GLB. After reduction, use [bidirectional comparison](exchange.en.md) to locate wrist and joint drift. Save the failing angle in unobstructed gray, with the cuff and final materials, and in the loader.

## Remove lingering shadows

Baked crevice shading can darken fingers that have already opened. Separate creases, fingertip color and nails from temporary contact shadows. Compare rest and extension under fixed lighting with occlusion on and off.

In a material with vertex color nodes, [toon.py](../scripts/toon.py) can replace one color connection using `tint_blend`. Keep separate materials for independently controlled hands.

```python
from toon import tint_blend

# Paint both layers first. The first color node needs exactly one outgoing Color link.
factor = tint_blend(material, "Relaxed", "Open")
factor.default_value = 1.0
```

Connect the actual gesture or extension weight to `factor`. Zero selects the first layer and one the second. Trace the connected socket through any multiplication nodes and check lighting in the final material. Verify a rendered open palm even when the driver already reads one. Standard GLB omits this node control. Record the compromise for static color or the extra behavior needed in the app.
