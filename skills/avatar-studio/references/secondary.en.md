# Hair and cloth follow-through

[한국어](secondary.md) · [English workflow](workflow.en.md)

Choose moving regions based on the reference and request. Earrings, rigid plates, tied roots and long hems need different pivots and ranges. Inspect mass, anchors and available space in profile and oblique views. The rest form should work with motion off.

## Limited rotation for short locks and hems

After reviewing [primary rotation](studio.en.md), use [spring_nodes.py](../scripts/spring_nodes.py) for damped response to continuous XYZ Euler inputs in Blender 4.5 Geometry Nodes. One point per response stores the lag angles shared by secondary bones. Playback works without Python auto-execution. Use distinct collision or fabric tools when you need contact, stretching or bending constraints.

1. Add dedicated bones under the motion source. Limit root influence and increase rotation through the middle. Move locks, highlights, fibers and outlines together. Enable only one dynamics system for a given part.
2. Put the pivot at the real attachment. `response_matrix` maps small rotational gains from armature rest space to local bone axes. Use a 3×3 matrix to combine axes per input. Fit gains to the character, tip length and nearby surfaces.

```python
import bpy
import spring_nodes as sn

# rig is the armature. turn provides XYZ Euler input.
panel = bpy.data.objects.new("Secondary", None)
collection = bpy.context.collection
collection.objects.link(panel)
gain = sn.response_matrix(rig, "Wisp", [.12, .15, .08])
spec = {
    "responses": {"hair": {"hz": 3.2, "damping": .57}},
    "targets": {"Wisp": {"response": "hair", "strength": "Hair",
                         "limits": [2.5, 2., 2.], "matrix": gain}},
}
signals = sn.install(rig, turn, panel, spec, collection=collection)
```

3. Work in Object mode on unconstrained neutral helper bones with three distinct objects. `turn.rotation_euler` takes local radians and `limits` sets local maxima in degrees. `hz` is natural frequency. `damping` lies strictly between zero and one. `panel["Hair"]` runs from ordinary FK at 0 to full effect at 1. Keep the sensor collection in the view layer. Exclude sensors and reader empties from skinning and the GLB.
4. Measure clearance to lining, ears, lenses and hands. A 3° rotation at 100 mm moves a tip about 5.2 mm. Chains accumulate and fibers may project farther. Reposition the anchor or reduce individual gains and limits. For long hair sliding over shoulders or cloth over arms, design contact controls, corrective shapes or colliders.

## Correct a directional collision

Repeat the input at strengths 0 and 1. For rest contact, fix anchors, collar interior or hair tips first. For tilt-only contact, check local weights and how much lining follows the neck. Measure the minimum correction at the failing angle. For a hidden root or movable accessory try the following.

```python
# 0.004 means 4 mm only in a meter-based scene. Leave local translation channels free.
guard = sn.clearance_offset(rig, "Wisp", (0., 0., .004),
                            [(-1.6, 1.7, -.04), (.55, 1.5, 0.)])
sn.install_clearance(rig, turn, "Wisp", guard)
```

- `delta` gives maximum translation in neutral armature space. Multiply each row by the XYZ input in **radians**. Clamp the largest dot product to 0–1 for the displacement factor. Measure both sides independently. Use a dedicated bone with free local location, unconnected to the parent tail. Install once before adding actions and NLA.
- The correction responds to measured poses without sampling surrounding geometry at runtime. Test separately from inertia. Check root lift, lining inversion and oscillation. With visible fixed roots limit the change to weights below a middle bone.
- Include diagonals both ways, immediate reversal, deceleration and neutral return. Inspect middle fringe against nose pads, side fibers against temple arms and nape hair inside the hood. Carry failing intermediate frames into the next review.

## Test continuous playback

Use [matched input and comparison video](review.en.md#take) to compare rigs with different controls. Track continuous response separately from discrete pose checks.

- Save and reopen with automatic script execution disabled. Initialize at rest and advance **one frame at a time**. Turn in both directions, stop, reverse, return to neutral and leave time for settling.
- Compare `Oscillator(**row).step(angles, seconds)` to sensor world position. Compare `angles_for(target, lag, strength)` with each local rotation. For random access bake the native cache in a separate copy or run from the start each time.
- Measure peak tip displacement, settling time, left/right differences and post-stop contact. Inspect the real mesh and fibers at rest, extreme and reversal. Recheck static clearance first. Exclude only display outlines from [contact review](review.en.md).

## Vary individual fiber tips

If tips move as a single rigid edge, [strand_flex.py](../scripts/strand_flex.py) adds bending to open Blender Hair Curves. Related objects can share a node group. Each strand keeps its own control points and 0–1 response factor.

```python
import numpy as np
from strand_flex import flex_group, attach
panel["Fibre"] = 1.
panel.id_properties_ui("Fibre").update(min=0., max=1., default=1.)
tree = flex_group()
factors = np.random.default_rng(7).uniform(.25, 1., len(full.data.curves))
attach(full, tree, signals["quick"], factors, gain=.14, limit=1.3,
       control=(panel, "Fibre"))
# The preview takes every sixth strand from the original.
attach(preview, tree, signals["quick"], factors[::6], gain=.14, limit=1.3,
       control=(panel, "Fibre"))
```

- `signals` contains the named responses returned by `install`. Sensor world positions should represent radians along the neutral local axes of the curves. Align axes at rest or convert signals.
- Rotations accumulate per segment of each strand. Roots and control polygon segment lengths are retained. Interpolated arc length can change. `gain` controls response, `limit` caps bend in degrees and `control` is overall weight. Zero leaves the underlying lock movement.
- Measure at peak signal and just after reversal. Compare corresponding preview and full strands near pins and glasses. Check [fiber intersections](groom.en.md) and tune regional clearance and bend. No automatic collision avoidance is applied.
- GLB does not execute these nodes. Compare the lock-bone approximation with the per-strand result at the angles where they diverge.

## Reproduce motion in a browser

If the app supports custom code, save the same `spec` as JSON and copy [spring-player.mjs](../assets/spring-player.mjs) into the app. Verify exported parents and local axes. Map renamed bones explicitly. A static viewer opens the neutral model.

```js
import {SpringBank} from './spring-player.mjs';
const follow = new SpringBank(spec);

function afterPose(angles, seconds, levels) {
  // Call immediately after reapplying primary motion and FK each frame.
  const local = follow.step(angles, seconds, levels);
  for (const [key, xyz] of Object.entries(local)) {
    const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(...xyz, 'ZYX'));
    bones.get(key).quaternion.multiply(q);
  }
}
```

`angles` is the continuous XYZ control input in radians. `seconds` gives elapsed time since the previous update. Pass strengths such as `{Hair: 0.7}` in `levels`. Continue updating while `follow.active` even after a stop. Use zero seconds on initialization, tracking reconnection and seeking. Reapply the baseline FK every frame to avoid drift. Distinguish camera conversion from local bone rotation and compare the exported file with Blender at matching times.

Save `guard` for bones using translation correction. In the same module, `clearanceOffset(guard, angles)` returns local translation. Rotate by the rest quaternion before adding it to the parent-relative position in Three.js. This assumes preserved bone axes and units.

```js
import {clearanceOffset} from './spring-player.mjs';
// Start from the original restPosition and restQuaternion on every frame.
const v = new THREE.Vector3(...clearanceOffset(guard, angles));
bone.position.copy(restPosition).add(v.applyQuaternion(restQuaternion));
```

## Make room for a bending limb

A prop aligned to a standing pose can cross a leg's path. First match depth from the rear view. For contact even in extension, correct the attachment or curvature. For contact only in deep flexion, a joint-dependent swing may be appropriate.

1. In a [pose sweep](review.en.md#sweep), flex the knee with the thigh forward, vertical and behind. Check both boots, trouser cuffs and back of the outer garment. Repeat for arms as needed.
2. Test several pivots and rotation amounts. More rotation can clear a boot but hit the back fabric. Look for a pivot leaving space between the lower and upper angle limits.
3. Set axis, maximum, response interval and angle inputs in `swing_rule` from [spring_nodes.py](../scripts/spring_nodes.py). Call `install_swing` once on a neutral new rig. Check axis and constraint order before adapting an existing rig.

```python
from spring_nodes import swing_rule, install_swing

# In this rig the knee bends toward negative local X and the thigh lifts toward positive X.
rule = swing_rule(rig, "Ribbon.03", (1., 0., 0.), 37., (35., 108.), [
    [("Shin.L","X",-1.), ("Thigh.L","X",-0.8)],
    [("Shin.R","X",-1.), ("Thigh.R","X",-0.8)],
])
helper = install_swing(rig, rule)
```

Python takes armature rest axes and angles in degrees. Each row sums weighted local XYZ pose rotation components. The largest row drives a smooth ramp across the response interval. Refit angles and coefficients to the rig. If XYZ decomposition is unstable or crosses ±180°, use a continuous control instead.

The helper and Copy Rotation constraint do not transfer to standard GLB. Save `rule` as JSON for `swingAngle` in [spring-player.mjs](../assets/spring-player.mjs). With local axes preserved, `local` maps each joint to XYZ radians. Missing values are neutral.

```js
import {swingAngle} from "./spring-player.mjs";
const angle = swingAngle(rule, local);
const axis = new THREE.Vector3(...rule.axis).normalize();
const correction = new THREE.Quaternion().setFromAxisAngle(axis, angle);
bone.quaternion.copy(rest).multiply(correction).multiply(manual).multiply(spring);
```

Check onset, midpoint, maximum, side changes and return after reopening Blender and in the target loader. Inspect folded limb volume, prop self-overlap, other equipment and outerwear. For unsupported controls [export a test clip](exchange.en.md#clips) or state the limitation.
