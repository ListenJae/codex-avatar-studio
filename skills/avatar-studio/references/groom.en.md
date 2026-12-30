# Translate a hair sheet into a groom

[한국어](groom.md) · [English workflow](workflow.en.md)

## Match the silhouette first

1. Mark the part, whorl and exposed areas at the forehead, brows, ears and nape. Set 3D points in order at root, direction changes, crossings and tip. Add depth from profile, then inspect above and from the rear oblique.
2. Measure width and thickness for fringe, temple pieces, sides, back, nape and independent ornaments. Split paths where locks overlap, even within one color. Confirm the part, accessories and color boundaries before mirroring.
3. Inspect [large locks](modeling.en.md#surfaces) alone. For exposed scalp, correct root spacing and support. Recess protruding support surfaces and stagger the lengths and split points of repeated ends.
4. Decide whether the art calls for clean sculpted pieces or visible fibers. Add strands where needed. Check stray hair against eyebrows and pupils at actual streaming size.

## Two outputs from one measured path

[strand_groom.py](../scripts/strand_groom.py) uses Blender's NumPy. Supply the project's path coordinates, full widths and depths, colors, counts and radii. `axis` is a width direction perpendicular to the first tangent. Repair twists and abrupt section changes before increasing density.

```python
from strand_groom import Guide, groom, fibre_palette, portable_lock, strand_material

guide = Guide(points, widths, depths, axis=width_axis)
fibres = groom(guide, count, radius, seed=seed, clumps=12, steps=24)
# Share one palette and texture per color region.
palette = fibre_palette("Fringe", linear_rgb, sheen=.22)
full = fibres.curves("Fringe full", palette)
draft = fibres.curves("Fringe preview", palette, stride=6)
full.hide_viewport = True
draft.hide_render = True

# Use an export collection and hide the editable strands for this view.
swatch = strand_material("Fringe portable", linear_rgb, seed=seed)
body = portable_lock("Fringe shell", guide, [swatch], seed=seed, scale=.9, collection=export)
tips = fibres.wisps("Fringe accents", guide, count=12, width=radius*5,
                    samples=18, material=swatch, collection=export)
```

- `groom` transports sections by accumulated length and groups nearby roots. `count` is the total on this path. Record a stable `seed` per lock. Vary only `stride` for a preview subset. Preserve any direct edits separately before regenerating.
- Roots begin at the first section. Place it slightly inside the scalp, use the same coordinates and bind deforming roots. Check ear, glasses and collar clearance in a head turn and stop before adding simulation.
- Fewer `clumps` give larger groups. `spread` controls tip variation and dispersion. `stray` sets the fraction departing from the main flow. Localize irregularity. Follow surrounding tangents around crowns, horns and fringe crossings.
- `fibre_palette` varies color from root through middle to tip. Excess `fill` flattens shadows. Tune light and dark hair separately and inspect density, reflection and saturation inside and out.
- `portable_lock` creates an open UV mesh. Join or cap exposed ends. `wisps` converts selected outer strands to thin meshes. Adjust `samples` and the path for faceting. `strand_material` embeds a directional color texture. Inspect gloss separately from the Blender curve shader.
- Export only required meshes. Bind to scalp, head and moving bones. Compare front, in front of the ear, high and rear oblique views and head turns before and after export. Reuse images and materials across locks to limit file size.

See [hair and accessories](modeling.en.md#hair) for contact, two-tone hair and moving parts.

## Resolve hidden fibers or striping

At one angle, inspect the support alone, curves alone and both together. If fibers disappear in combination, seed them on the **actual surface sections**. Check side, color, radius, support gloss and outline thickness before adding density.

```python
import numpy as np
from strand_groom import surface_groom, flow_uv, strand_grain

# The sample portable_lock has 24 vertices per ring with no repeated endpoint.
rings = np.asarray([v.co[:] for v in portable.data.vertices]).reshape(-1, 24, 3)
# Share a 2D brightness grid in ring order per color region.
root_to_tip = np.linspace(.72, 1., len(rings))[:, None]
light = root_to_tip * np.ones(rings.shape[:2])
palette = fibre_palette("Lit locks", linear_rgb, surface_light=True)
top = surface_groom(rings, 650, radius=.00006, seed=seed, steps=30,
                    lift=.00051, spread=.0013, turns=(-.04,.54),
                    stray=.033, grouping=.43, light=light)
detail = top.curves("Fine layer", palette)
preview = top.curves("View layer", palette, stride=7)
detail.hide_viewport = True
preview.hide_render = True
```

- `turns` specifies a range with one full circuit equal to 1. Locate outward-facing columns. Maintain section order and seam along the path. Apply the same transforms and bindings to the new strands as to the mesh.
- On `surface_groom`, `lift` sets height from the surface and `spread` sets lateral end dispersion, both in scene units. `length_jitter` is a fraction. The volume-based `groom` uses relative `spread`. Lower `grouping` for heavy stripes. For flat white hair, check fiber emission and support brightness independently.
- For a mesh with contiguous section vertices, `flow_uv(mesh, 24, seam=.2)` writes a `Flow` UV set with roots at V=1. `strand_grain(seed=seed)` returns linear brightness factors for vertex colors, starting with the root row. Verify image orientation and color space. Split range between texture and vertex color to avoid clipping highlights. A kink on one side suggests a seam or section-order error.

## Separate tip shapes and highlights

Supply nonnegative `light` values in a grid of shape (section count, vertices per ring). Each fiber samples its actual location. Use a palette with `surface_light=True` and check all sharing strands for `flow_light`. For white bands, isolate emission, inner shadow and surface gloss in turn. A bright band should follow the curvature around the side.

Shape the large tip first. Split ends should retain common roots and longitudinal color. Use separate guides for distinct roots or locks diverging early around the face. Apply this before calling `top.curves` in the previous example.

```python
# From negative to positive width. Offsets use (width, depth, tip tangent).
top = top.split_tips(guide,
    [(-.0028, .0008, -.0032), (0., .0011, .0005), (.002, .0015, .003)],
    start=.62, shares=[2, 5, 2], soften=.18)
```

- Offsets use scene units in the tip section frame. `start` sets the length fraction where the split begins, `shares` the relative fiber counts and `soften` the 0–0.5 blend near adjacent groups. Generate the new array once from the accepted source. Use it for `wisps` too. Check mesh wisps separately because thickness, selection and interpolation differ.
- If the fringe grazes equipment, tune local depth, tip variation and wisp width. For collisions during turns, test [inertia and contact correction](secondary.en.md).

## White hair, speckle and broad highlights

Compare the large locks, sparse preview and full fibers from one camera. Match base and strand brightness before increasing counts. Start with `fibre_palette` for individually reflective hair. For cel shading transfer the broad lock's normals and brightness pattern to the curves.

```python
from strand_groom import surface_groom, comb_palette

strand = surface_groom(
    rings, count, radius, seed=seed, lift=lift, spread=spread,
    normals=normals, light=field, tone_group=.76)
palette = comb_palette("Ribbon", stops, light=key_direction)
native = strand.curves("Comb", palette)
```

- Provide local XYZ `normals` in the order of `rings`. Avoid flipped or opposed normals in one interval. `field` supplies a nonnegative factor per point. Set `tone_group` closer to 1 for shared color within nearby groups while preserving counts and positions.
- Give `comb_palette` the same ordered pairs of normal/light dot product and linear RGB used for the [main locks](modeling.en.md), plus a world light direction. It requires `flow_normal` and `flow_light`. Object rotation is supported. Strong bending can invalidate rest normals. Check both extreme poses and attribute support in preview and final rendering.
- For speckle, narrow the range of `gains` and carry direction through larger clumps. Inspect light colors for clipping. Validate UVs, colors and wisps on the GLB since the shader nodes do not transfer directly.

## Check contact

- Add `"fibres":[["View layer*", "Ear.*"], ["View layer*", "Frame"]]` to the [sweep plan](review.en.md#sweep). Patterns name visible Hair Curves and meshes. `fibre_hits` counts intersections along line segments between control points on the same strand.
- With explicit radii, add `"fibre_gap":{"clearance":0, "tolerance":0.00002, "catmull":true}`. Values use scene units. Choose `true` for uniform open Catmull–Rom with endpoints repeated once or `false` for lines. Radii interpolate linearly and nonuniform scaling uses maximum stretch. Inspect `grazes` for contacts and `uncertain` for unresolved spans within tolerance or search limits. Fully embedded roots, renderer subdivision and material shells still require visual review.
- Correct large locks against clothes and glasses first. Behind the ear consider the nearest section edge and scatter range. Narrow motion with preview samples, then enable viewport visibility in a separate check process for all strands. Keep the failing lock visible in final renders.

For independent lock inertia and tip bending see [secondary motion](secondary.en.md). Compare close-up rest and immediate reversal. If tips appear stretched, measure root-to-control-point distances.
