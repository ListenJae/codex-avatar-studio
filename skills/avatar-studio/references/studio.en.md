# Editable scene and streaming GLB handoff

[한국어](studio.md) · [English workflow](workflow.en.md)

Find the intended app and version, side conventions, expression and bone names, file budget and supported materials. Read the actual loader or acceptance tests when available. Keep naming and tracking requirements specific to the project.

## Editable scene

- Separate the body, face, hair, base clothing, removable garments, accessories, controls and review setup. Keep brows, ears, eyes and gear attached to the head. Document neutral values and reset steps.
- Observe how the upper and lower neck share rotation. Apply the head turn once. Connect shoulders and clavicles to the torso. Check shirt, jaw and hair clearance during a nod or tilt.
- Example ranges are ±45° turn, ±18° nod and ±16° tilt. Adjust to the actual rig. Include midpoints, reversals and stops, with and without the outer layer.
- Test gaze, each wink, bilateral blink, smile and speech individually and in combinations. Inspect mid-blink, teeth, lips and lash attachment. Where in scope, check wrist axes, thumb and finger flexion, cuffs and props when a hand nears the face.
- Save a new version and reopen it. Look for missing images or links, broken drivers, unintended animation and reordered shape keys. Move each control and reset it. Preserve the original.

Play [hair and cloth follow-through](secondary.en.md) in the editable scene and runtime independently. Rapid reversals and stops reveal failures that are invisible in a single pose.

## Distribute head rotation

[turn_chain.py](../scripts/turn_chain.py) adds Blender Copy Rotation constraints to a clean FK chain. Inspect existing IK or tracking controls before adapting an existing rig. The neutral chain needs contiguous parent-to-child order, inherited rotation and uniform positive scale. Existing bone directions and rolls are preserved.

```python
from turn_chain import install

names = ["Spine", "Chest", "Neck", "Upper neck", "Head"]
shares = [.06, .15, .22, .24, .33]  # Example shares for a movement test
control = install(rig, names, shares, name="Turn")
```

The additional shares sum to one. In this example, a 40° turn reaches 8.4° through the chest and 40° at the head. Each bone adds a fraction of what remains after inherited rotation. Neutral means local XYZ rotation zero on `Turn`. Pelvis rotation below the chain establishes the reference direction.

1. Mark the lower neck, chin underside and both shoulder tips. Record a short turn and stop, reversal, combined nod and tilt, and return to neutral. Use the tracking range when specified.
2. Typically attach clavicles to the chest and add arm-specific rotation separately. For pinching under the chin, adjust upper cervical shares and weights together. If only the neck twists, distribute rotation starting in the rib cage.
3. Distinguish torso collars and shoulder accessories, head mounts and moving cloth. From the side and rear oblique, check for the whole coat following the face or the chin sinking into lining. Inspect the neck connection without the coat.
4. Controls and helper empties do not automatically transfer. Verify the bones and rotation shares consumed by the app. For motion exports, bake only requested actions onto output bones and inspect the result.

## Runtime export

1. Derive a separate export scene. Exclude art, image planes, inspection cameras and rig helpers. Verify default pose, units and facing direction.
2. Decide how to represent unsupported curves, shaders, drivers and simulations. Convert export curves to meshes as needed and retain colors, normals and UVs. Drive supported bones and morphs. Test [hair meshes](groom.en.md) and [blink corrections](expressions.en.md) in the reopened file. Document editable-only features.
3. Integrate the [hands and wrists](hands.en.md) into the body rig with matching axes. Keep moving regions connected. Preserve eyes, fringe and silhouette. Remove hidden surfaces and surplus subdivisions first. Inspect weight and morph correspondence, duplicate and zero-area faces, winding and holes.
4. Import into a new scene and compare matched angles. Inspect lens transparency, hair grain, shading on white clothes, mouth interior and foot contact. Check motion as well as names.
5. Where possible load the local file with the actual target loader and sample tracking input. Leave cameras, microphones and broadcast off if the user reserves the final test. State what was verified and what remains.

Locate [surface changes](exchange.en.md) before assigning more geometry to hands or face. Compare the base export and reduced file separately in actual gestures.

## Optional structural checks

[check_glb.py](../scripts/check_glb.py) uses the Python standard library. Run from the skill directory.

```sh
python scripts/check_glb.py /project/avatar.glb
python scripts/check_glb.py /project/avatar.glb --contract /project/required.json --deep
```

The report covers default scene primitives, skin attributes and joint names, morph names in `extras.targetNames`, and external resources. Exit 0 means the selected structural checks passed, 1 signals a contract or structure mismatch and 2 a file or argument error. Test intersections, expression quality and app compatibility separately. Run an existing project glTF validator when available.

`--deep` reads uncompressed vertex, triangle, skin and morph data from one embedded BIN. It checks sparse morphs, index ranges, finite values, joint/weight pairs, weight sums and the last row of inverse bind matrices. A mesh drawn twice counts twice in scene totals. `zeroPositionDeltas` lists morphs with zero position change in every affected draw. Distinguish normal-only targets from lost movement. `weightedJointCount` can exclude unweighted helper joints.

```json
{
  "skinned": true,
  "embedded": true,
  "joints": ["head", "neck"],
  "morphs": ["blinkLeft", "blinkRight", "aa"]
}
```

Specify the required fields only. `skinned` requires a skin and first joint/weight attributes on every draw. Omit it for permitted rigid accessories. `embedded` rejects external buffer and image paths. Name matching is case sensitive and permits extras. The [extended example](../assets/example-contract.json) requires 39 upper-body and hand joints and 17 expression names. Adapt a separate copy to the real app.
