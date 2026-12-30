# Compare deformed surfaces and reduce mesh cost

[한국어](exchange.md) · [English workflow](workflow.en.md)

Trace changes through the stages you actually produced. Compare the modeled source, reopened scene, high-detail GLB without unsupported effects and reduced streaming GLB in that order. Look behind lips, eyelids, wrists, palms, lining and props. Identical rest counts and joint names can conceal different posed shapes.

## Capture what the loader displays

1. Choose rest, intermediate, extreme and return poses. Keep the inputs. For a wrist or closed palm capture finger flexion alone and with the arm raised.
2. Apply matching joint and morph values in the target app. Compare world transforms and effective morph weights first. Align angular units, character sides, bind pose and evaluation time.
3. For Three.js use [three_surface.mjs](../scripts/three_surface.mjs) to capture deformed surfaces per pose. Inspect actual object names and draw ranges after loading. Here is a Node example.

```js
import {writeFileSync} from "node:fs";
import {posedPly} from "./three_surface.mjs";

applyPose(params);
scene.updateMatrixWorld(true);
writeFileSync("grip.ply", posedPly([hand, nails]), {flag:"wx"});
```

The tool supports ordinary triangle meshes and SkinnedMesh. Exclude instances, partial draws and GPU-only vertex effects. It transforms world coordinates to Blender axes while retaining units and origin. The small PLY contains geometry. Inspect color and outlines in the loader's actual render.

For merged parts, record each first vertex and count during export and update ranges after reduction. Use `posedPly([{mesh:batch, first, count}])` for a continuous independent range. If triangles cross it, choose an entire component or corresponding face boundary. Avoid arbitrary cuts through a hand or arm.

4. In Blender isolate the same parts in the same pose. Include nails on both sides of a hand comparison. Narrow areas where a nearest-point query could jump from face to neck.

```python
from mesh_audit import physical
from surface_fit import Sample

with physical(meshes):
    native = Sample.evaluated(meshes)
web = Sample.ply("grip.ply")
distances = native.compare(web)
for direction, row in distances.items():
    print(direction, row["p95"], row["maximum"], row["start"], row["end"])
```

[surface_fit.py](../scripts/surface_fit.py) samples nearest distance to the opposite surface from vertices and triangle centroids in **both directions**. Index counts may differ. These samples measure proximity. They cannot establish vertex correspondence, signed clearance, an exact maximum or visual likeness. Report scene units and inspect even small outliers at the worst coordinates. Use `centroids=False` for vertices only and run [intersection checks](review.en.md) separately.

## Locate a change

| Observation | Next check |
| --- | --- |
| Constant shift at rest | Verify parents, units, axes, bind pose and neutral morphs. Avoid automatic alignment that masks the shift. |
| One wrist diverges in flexion | Check truncated weights, volume preservation, interpolation and skinning order. Try subdivision before skinning on a copy. Recheck fist, V, arm raise, intersections and nails. |
| Lining or trim penetrates during arm elevation | Check rounded weights across thin sections. Compare modifier orders. Re-evaluate smooth weights at final positions and quantize only at export. Track shell, lining and trim separately. |
| One eyelid or lip opens | Inspect original sparse morph indices, target correspondence and doubled corrections. |
| Only the reduced file fails | Restart from dense geometry. Pin joint and contact areas. Redistribute triangles and check fingertips, glasses and outline shells separately. |

## Quads that invert during flexion

Inspect the triangulation diagonal in a failing web or joint. Blender can change the split with shape while exported indices stay fixed. [triangle_fit.py](../scripts/triangle_fit.py) compares both splits at their worst sampled pose using identical vertex order.

```python
from triangle_fit import split_quads
indices, loops, quality = split_quads(quads, [rest_xyz, half_xyz, fist_xyz])
corner_uv = source_uv.reshape(-1, 2)[loops]
```

- `quads` contains N×4 source indices. `indices` gives 2N×3 vertex indices and `loops` indexes the original flattened face corners. Remap corner UVs, colors and normals together. With mixed triangles, isolate quads and restore face and slot order afterward.
- `quality` considers the two face directions and skinny triangles. A value at or below zero indicates a direction difference of at least 90° or a collapsed face. Correct sections and weights first. Distant parts can still intersect with positive values. Inspect final vertices and indices in the loader.

## Use pose samples in reduction

When a project supplies MeshoptSimplifier, [mesh_budget.mjs](../scripts/mesh_budget.mjs) supports reduction with pose features. The tool was tested with meshoptimizer 0.24. Use independent indexed triangles and tightly packed arrays.

```js
import {MeshoptSimplifier as S} from "meshoptimizer";
import {reduceTriangles, selectRows, poseFeatures} from "./mesh_budget.mjs";
import {worldPositions} from "./three_surface.mjs";
await S.ready;
const sample = pose => {
  applyPose(pose);
  scene.updateMatrixWorld(true);
  return worldPositions(mesh);
};
const rest = sample(neutral);
const posed = [halfGrip, fist, raisedWave].map(sample);
sample(neutral);
const plan = reduceTriangles(S, {
  indices, positions, locks,
  attributes: [{data:normals, width:3, weight:.1}, ...poseFeatures(rest, posed)],
  fraction:.55, maxError:.01, lockBorder:true
});
const result = {indices:plan.indices, position:selectRows(positions, 3, plan.source),
                joints:selectRows(joints, 4, plan.source)};
```

- Use Uint32Array for `indices` and Float32Array for `positions` and posed samples. Preserve ordering. Normalized relative displacements use three additional columns per pose. Total attribute width is limited to 32. Use a Uint8Array for `locks`, with 1 on protected points such as wrist and nail boundaries and 0 elsewhere.
- The result selects original vertices. Apply the same `source` mapping to **every** attribute, expanded morph and auxiliary color or lighting table. Recalculate ranges, sparse indices and counts. Verify correspondence for separate inside-out shells.
- For newly folded skin use `foldPins(indices, [rest, ...posed], plan)` to flag original points around flattened triangles or faces diverging from neighboring directions. Merge with existing pins and restart from dense geometry. Inspect sharp seams and rigid metal separately.
- Ratios and target errors are experiments. Measure the reloaded asset. For performance, inspect frame time and memory in the actual app as well as bytes and triangle counts.

## Repair reduced cloth

Test the same pose on the dense version. If the problem exists there, fix pattern, clearance and weights. For a reduction-only collision, locate both offending faces back in the rest pose and preserve their neighborhoods.

```python
import numpy as np
from surface_fit import Sample

# Two poses of one reduced component. Keep its face indices separate from the original.
rest = Sample.ply("rest_panel.ply")
bent = Sample.ply("bent_panel.ply")
other = Sample.ply("bent_sleeve.ply")
assert np.array_equal(rest.f, bent.f)
pairs = bent.tree.overlap(other.tree)
balls = rest.protect([a for a, b in pairs], expand=1.2, margin=local_margin)
```

`balls` contains XYZ centers and radii suitable for JSON. Compute the opposite side separately. For self-contact start with both face numbers in `bent.topology(limit=None)` under `other_examples`. Even seam candidates in `coincident_corner_pairs` may touch physically. Cross-check original faces and UVs. `local_margin` adds rest-space protection. Inspect large spheres around long thin triangles.

```js
import {regionPins} from "./mesh_budget.mjs";
const extra = regionPins(denseRestXYZ, balls);
for (let i=0; i<extra.length; i++) locks[i] |= extra[i];
```

- Use the **pre-reduction** rest positions for `denseRestXYZ`. For Blender-world PLY use `worldPositions(denseMesh, {toBlender:true})`. Match units and axes. Confine masks to the original part.
- Increase the triangle allowance with extra pins. If the old fraction is `fraction` and the locked share is `share`, try `share + (1-share)*fraction`. A fixed total can transfer distortion elsewhere.
- Combine poses, restart from dense triangles and repeat checks of previously passing regions. Include intermediate angles and continuous playback.

<a id="regions"></a>

### Many overlapping regions

Use `ContactSweep` on multiple poses of the same export to check stable face indices and movement of required parts. Pass `posedPly` captures without reversed outline shells to `check`.

```python
from surface_fit import Sample, ContactSweep

def read_pose(pose):
    return {k: Sample.ply(f"check/{pose}_{k}.ply") for k in ("sleeve", "cloak")}

rest = read_pose("neutral")
test = ContactSweep(rest, [("sleeve", "sleeve"), ("cloak", "cloak"), ("sleeve", "cloak")])
test.test("neutral", rest)
for pose in ("raise25", "raise50", "raise75", "raise100"):
    for row in test.test(pose, read_pose(pose), moving=["sleeve"], epsilon=1e-5):
        if row["pairs"]:
            print(pose, row)
balls_per_part = test.protect(expand=1.2, margin=local_margin)
```

- Repeating a part tests self-intersections excluding neighbors sharing vertex indices. `pairs` includes all candidates. `shared_corners` counts pairs where the same two indexed points coincide both at rest and in the current pose. New fingertip contact is retained. Between separate parts all contacts count.
- Inspect per-pose examples in `test.frames` against original topology. `test.protect()` collects both faces in rest space and skips shared corners by default. Pass `include_corners=True` to preserve them too.
- Parent motion can satisfy regional displacement alone. Check [joint rotation and return](review.en.md#sweep) as well. Inspect intentional connections, coplanar overlap and between-sample events with rendered views and sections.

### Moving attachments

For a partly embedded cord or fastener, use [attachment regions](review.en.md#separate-attachments-from-new-penetrations). Determine names and coordinates from the rest capture in the `posedPly` coordinate system.

```python
zone = dict(a="cord", b="coat", center=[0, .08, .87], radius=.025)
test = ContactSweep(rest, [("cord", "coat")], attachments=[zone])
row, = test.test("bend", bent, moving=["cord"])
print(row["pairs"], row["outside_attachment"], row["outside_examples"])
```

Attachment membership is fixed to faces completely inside the original sphere. Other pieces moving through the same place still register. A sphere covering an entire mesh or containing no initial contact pair is invalid. New contact inside an existing connection may be indistinguishable. Include the attachment in `protect()` as needed.

If reduced geometry has more outside contacts, map triangles back to rest. Identify stretched faces reaching beyond the attachment or actual penetration. Keep the judgment radius fixed and enlarge only the **preservation radius** on both sides with `regionPins`. Check nearby surfaces such as the neck and collar just before reduction too.

### Different counts after reimport

Compare the same triangle mesh, accounting for material splits and joint display helpers created by the importer. Check which skins are actually connected to the selected scene. In [check_glb.py](../scripts/check_glb.py) use `--deep` and inspect `geometry.indexOverlaps`.

- For indexed triangle lists, `repeated` counts reuse of three indices. `reversed` counts repeats facing opposite the first copy. A triangle containing a repeated index is `degenerate`. Example face IDs start at zero in each list.
- Double-sided geometry may be intentional. This check cannot identify identical positions at distinct indices, overlap across materials, strips or fans.
- New reversed duplicates can result from two thin layers collapsing together. Removing one face could expose the opposite side. Use [mesh_budget.mjs](../scripts/mesh_budget.mjs) on the original neighborhood.

```js
import {duplicatePins, reduceTriangles} from "./mesh_budget.mjs";

const count = input.positions.length / 3;
const report = duplicatePins(input.indices, count, plan, {rings: 2});
if (report.repeated) {
  const locks = input.locks?.slice() ?? new Uint8Array(count);
  for (let i = 0; i < count; i++) locks[i] |= report.locks[i];
  plan = reduceTriangles(simplifier, {...input, locks});
}
if (duplicatePins(input.indices, count, plan).repeated) {
  throw Error("Inspect the original layer and retain more of its geometry");
}
```

`plan` is the previous reduction result. `rings` expands protection along original face adjacency. Remap skin, morphs, colors and UVs to the new vertex table. Reopen and retest hands, clothes and attachments along the same paths.

### Restore a component without moving the budget elsewhere

When many independent layers share a batch, extra pins can change the budget for unrelated parts. Restore only the affected disconnected components at original resolution within an already reviewed plan. The triangle count increases accordingly.

```js
import {restoreParts, selectRows} from "./mesh_budget.mjs";

// ranges stores original starting rows and vertex counts.
// Include every range belonging to a component split by color or material.
const ranges = pieces.filter(part => restoreNames.has(part.name));
const result = restoreParts(indices, positions.length / 3, plan, ranges);
const xyz = selectRows(positions, 3, result.source);
```

Use the prior `reduceTriangles` result as `plan`. Both original and reduced triangles must respect the selection boundary. Keep connected fingers and continuous cloth intact. Restored triangles append at the end. Use a single-material triangle list, remap every attribute and rebuild the range table. `restored` counts restored source faces. `error` retains the earlier estimate for the reduced remainder. Replay the **full pose path** in the real loader, including nearby cloth.

## Joints agree but garments or accessories drift

Compare the editable scene to the highest-detail GLB first. Armature before Subdivision or Solidify creates new points after deformation. A final skinned triangle mesh applies joints to already-created vertices. Identical weights can give different results.

1. Match coordinate frames, bind matrices, rotations, scale and corrective key order. Fix neutral offsets or prop hinge axes first.
2. Capture fixed point positions before and after deformation at rest, both sides, mid-motion and extremes. Require **identical point order**. Never substitute nearest points from a reduced model. Limit changes to an export copy of the needed meshes.
3. For a region sharing at most four relevant joints, [pose_weights.py](../scripts/pose_weights.py) fits nonnegative linear skin weights summing to one. Select the joints yourself and separate left from right.

```python
from pose_weights import fit

# P poses, N vertices, K joints, all in one reference space.
# before[P,N,3] includes the morphs needed for each pose.
# after[P,N,3] records editable positions. prior[N,K] gives original weights.
# skin[P,K,4,4] gives affine column-vector transforms including inverse bind.
weights = fit(before, after, skin, prior, stiffness=control_length)
```

With identity mesh and rig transforms and common armature space, a bone matrix is `bone.matrix @ bone.bone.matrix_local.inverted()`. Include surrounding transforms for other spaces.

`control_length` gives the strength of the prior in length units. The objective adds its square times squared weight change to mean squared position error. Raising it favors original weights. Indistinguishable joint motion cannot identify individual proportions.

Reserve unused test poses. Inspect same-point drift, bidirectional surface distance, seams, rims and lining on those poses. Independent fits can fold neighboring faces in different directions. Recheck after quantization and reduction. Revert weights or add a corrective key if a hand intersects midway.

## Dark specks and holes after reduction

Render both versions as transparent PNGs with the **same loader, scale, pose, light, materials and resolution**. Toggle outlines separately. Persistent dark points on shoe tips or sleeves may come from an inner surface or shifted trim. If they vanish with outlines, compare the base and shell reductions.

[render_delta.py](../scripts/render_delta.py) uses Pillow to locate darkened or transparent clusters inside opaque reference areas.

```powershell
python (Join-Path $tools 'render_delta.py') dense.png reduced.png --out spots.json --drop 18 --area 4
```

- `--box 80 120 720 660` gives left, top, right and bottom pixels, excluding right and bottom. Origin is the full image's top left. `--inset` skips a border, default two pixels.
- `dark` requires both alpha values at least 250 and an 8-bit luminance drop meeting the threshold. `missing` tracks alpha dropping from at least 250 to at most 127. Diagonally connected pixels count toward minimum area. Camera, shadow or reflection changes can also trigger differences. Inspect both crops.
- Adjust reduction per mesh or preserve original triangles through thin layers. Recheck the matched angle and oblique views. This tool does not score character likeness.

<a id="clips"></a>

## Verify motion in a viewer without control code

When the arms and eyes do not move, check whether there is a playable animation. Custom properties, drivers and secondary motion do not become GLB clips automatically. [pose-clips.mjs](../scripts/pose-clips.mjs) writes sampled local transforms and morph weights from the actual exported rig.

1. Open the GLB in a loader such as Three.js. Feed the [matched motion track](review.en.md#take) from its first frame at uniform intervals. Capture only after applying each base pose, expression mix and inertia. Start at zero seconds. Two seconds at 30 intervals per second need 61 samples including both ends.
2. Use original glTF `nodes` indices, which can differ from skin joint order. Match `gltf.parser.associations.get(object)?.nodes` against original names in Three.js. Multiple primitives share morph weights at their parent glTF node. Create a single track there.
3. Copy the module from the skill. In this Node.js example, each `frames` row contains sampled `handQuaternion` and `weights` arrays. Supply actual node IDs in `handNode` and `faceNode`.

```js
import {readFileSync, writeFileSync} from "node:fs";
import {withPoseClips} from "./pose-clips.mjs";

function saveExample(frames, handNode, faceNode) {
  const clips = [{
    name: "Wave", fps: 30, tracks: [
      {node: handNode, path: "rotation", samples: frames.map(f => f.handQuaternion)},
      {node: faceNode, path: "weights", samples: frames.map(f => f.weights)}
    ]
  }];
  const example = withPoseClips(readFileSync("avatar.glb"), clips);
  writeFileSync("example.glb", example, {flag: "wx"});
}
```

- Each sample is the **final local value** relative to the parent. Use XYZ for `translation` and `scale`, unit XYZW quaternions for `rotation`. Keep consecutive quaternion signs in the same hemisphere. Supply all `weights` in mesh morph order. Use equal sample counts per track within a clip. Interpolation is LINEAR. Split abrupt switches into clips or design a transition.
- Start with JSON and one embedded BIN, no existing animations and local TRS targets. The writer appends animation data while preserving existing buffers and indices. Prepare separate copies for existing animations, external files or matrix-only targets. Shaders, live vertex colors and strand simulation require separate support.
- Reopen the result with original controls disabled. In a standard player verify onset, wrist reversal, half blink, neutral return and the last frame of each clip. Compare all track values with what you see and check the original model data. For loops, inspect initial and final positions, angles and speeds.
