# Modeling and revision

[한국어](modeling.md) · [English workflow](workflow.en.md)

One convenient scene convention is Blender +Z up, −Y forward, +X toward the character's left and one unit per meter. When editing an existing project, record its axes and units first. Identify the landmarks and asymmetries that distinguish the character.

<a id="face"></a>

## Head and expression

### Examine the bare form

1. Anchor the chin and center line. At the underside of the jaw, lips, cheeks, eyes, temples, forehead and crown, measure left/right widths from the front and front/back depths in profile. Exclude protruding hair and ears from skull width.
2. Connect cross sections with independent front and back curvature. Reserve deformation loops around eyes and mouth corners. An abrupt transition from chin to neck can flatten the philtrum and lips.
3. Rotate a neutral-shaded head. For cheek bulges at 45° or hollows at 65°, ease the depth from the cheek to just in front of the ear. Pin lid borders, nose tip, lips and chin. Correct a narrow jaw locally.
4. Restore skin color, blush, nose highlights and eyeliner one at a time. Check reflections and unintended creases below the eye, around the mouth or in profile. Trace the eyelids and lashes through the middle of their [expression path](expressions.en.md).

### Create real openings

[face_grid.py](../scripts/face_grid.py) separates the upper and lower margins of both eyes and the mouth. Lay out columns from rear center through −X, the front at −Y and then +X. Work from crown downward. Use your own points or start with `face_grid.section`. Assign columns at each corner and enough intermediate points. Replace the values and variables below with the current character's measurements.

```python
from face_grid import FaceGrid
from surfaces import loft

head = FaceGrid(columns)
for ring in crown_to_brow:
    head.add(ring)
head.add(upper_lids)  # Full ring through both upper lid arcs and corners
head.split({
    "right": (right_start, lower_right[1:-1]),
    "left": (left_start, lower_left[1:-1]),
})
for ring in cheeks_to_philtrum:
    head.add(ring)
head.add(upper_lip)
head.split({"mouth": (mouth_start, lower_lip[1:-1])})
for ring in lower_face:
    head.add(ring)

# Use the last two cheek rings for the incoming direction.
entry, last = [[head.points[i] for i in r] for r in head.rows[-2:]]
sections = [entry, last, jaw_rim, underside, throat, neck, collar]
for ring in loft(sections, [1.33, 1.67, 2., 2.25, 2.5, 2.75, 3.,
                            3.25, 3.5, 3.75, 4., 4.5, 5., 5.5, 6.]):
    head.add(ring)
# Use 0 to 1. Pin the nose tip, chin and preauricular anchors with 0.
head.fair([mobility(p) for p in head.points], passes=6, max_travel=allowed_distance)
obj = head.object("Face")
lip_loop = head.margins["mouth"].loop
```

- Call `split` once for all openings on a row immediately after adding the upper ring. The endpoints are shared. For columns 19 through 26, pass 19 and the six **interior** coordinates. Keep the same column order below. Areas beside the nose and behind the ears remain single.
- `head.margins[name].upper` and `.lower` include the corners. Fit internal walls, lashes and lip lines to them. `finish()` caps only the first and last rings. Add eyeballs, lashes, wet lines, teeth and tongue where visible. `object()` can finish and unwrap with rear and cap seams. Rework UVs that distort during motion.
- Vary jaw height at the lips, under the ear and toward the rear. Draw the inward return below the chin and transition down to the neck in profile. Columns may reverse in height. A separate overlapping neck can expose a seam when looking up.
- `fair` accounts for unequal spacing and caps total displacement from the start in scene units. First and last rings and opening borders stay fixed. Fair the base before expression keys. Fade jaw movement toward the neck and blend head, upper neck and lower neck weights. Hide the collar and inspect an open mouth with the chin tucked during a turn.

### Test eye shape and speech

Read both corners, upper and lower curves, iris position and visible sclera. If an eye seems high, compare its center and lower lid independently. Inspect the iris from below and in profile for excess bending around the face.

Trace relaxed and smiling closures separately. Keep lash roots, lids and skin together and isolate the two sides. Check blinks and winks at 0, .25, .5, .75, just before closure and 1. Correct only the leaking segment. Look for duplicate corrections. Restore bangs and frames and change the gaze. Close lip gaps at rest, allow room for the mouth cavity, teeth and tongue, then test smiles with vowels from oblique angles. Watch jaw movement and lip inversion.

<a id="hair"></a>

## Hair and accessories

See [hair curves and GLB locks](groom.en.md) for measured paths.

- Mark the part, fringe tips, pieces at the ear and nape. Confirm crossings from above and behind. Build the large flow over a scalp cover with editable roots, turns, crossings and tips.
- Vary width and depth along each lock and stagger split ends. If a solid mass dominates, turn off gloss and color the support temporarily. Narrow exposed support before adding strands.
- Comb locally by mixing similar tangents in the same color region. Preserve root anchors and crossing order. Reduce displacement around ornaments. Restart each attempt from the same unmodified state.
- For two-tone hair, verify both roots and the layer order independently. Place a streak starting mid-lock by accumulated path length. Splitting geometry just to change color can open a seam during motion.
- For dynamics, share the major motion while varying delay and amplitude by length and flexibility. Turn and stop to check hood, collar and ear clearance. Limit motion where it actually fails.

Only add accessories present in the design. For glasses, separate lenses, rims, nose pads, hinges and temple attachments. Fit frontal size and side depth independently. Hide lenses, frames and fringe in turn to distinguish intersections from transparency artifacts. Check both ends of chains and pins, and hair flow around ears or horns from above and behind.

<a id="outfit"></a>

## Body and clothing

Inspect [both hands](hands.en.md) before closing cuffs. Check the wrist joint and sleeve opening together.

1. Align chin, shoulders, elbows, wrists, waist, pelvis, knees, ankles and soles. If the head looks large, verify camera, height reference and neck length. Inspect thumb roots, knuckles, arches and heel contact from the side.
2. Start with the body and closest clothing. Split garments, sleeves, outerwear and shoes according to removal and movement. Read widths and fold direction in all views. Use color as supporting evidence for boundaries.
3. Connect outer cloth, lining, thickness and borders. Hide each outer layer to expose missing body surfaces or patterns painted across removable parts. Give plates, buckles and buttons visible depth and attachment. Use UVs for prints.
4. Separate weights for head props, clavicle accessories and hems following the pelvis. Raise the arms and tuck the chin to check cuffs, hands and collars.
5. Color variants of one character may branch from a common editable shape. Verify meshes, UVs, strand order, expressions and rig, then isolate intended iris, streak and material changes. Establish fresh geometry for a different character.

### Material and coverage checks

Trace folds to tension and compression at elbows, wrists, waist and knees. Check seam relief, overlaps and collar thickness in oblique silhouette. Under one light, distinguish soft skin, flat eyeliner, broad cloth shading and narrow metal highlights. Turn the model to separate painted patterns from form shading.

Inspect sleeve penetration and lining reversals with arms lowered and partly raised. Use [intersection tests](review.en.md) to locate problems, then inspect the actual exposure. Add outline shells after skinning and subdivision. Check webs and eyelids for lines swallowing surfaces. Adjust sidedness or alpha on a separate export copy when necessary.

### Optional cel shading

Use [toon.py](../scripts/toon.py) for cel art. Choose shadow, midtone and light colors in linear RGB. The ramp uses the angle between vertex normals and a world direction. It does not sample scene lights. Update this direction in the material when changing the key. Tune brightness and transition widths per material.

```python
from toon import ramp, outline

skin = ramp("Complexion", [(-1, shadow), (-.15, half), (.2, base), (1, light_color)],
            light=key_direction, occlusion=amount, distance=radius)
# Here skin is material slot 0 on the hand.
hand.data.materials[0] = skin
ink = outline(hand, width, ink_rgb)
```

`occlusion` ranges from 0 to 1. `distance` and shell `width` use scene units. Reduce occlusion range or strength if cuffs, finger webs or brows turn black. Inspect broken outlines at streaming resolution. Compare a shell-free neutral copy and check a separate runtime mesh with loader-supported materials.

<a id="surfaces"></a>

## Connect measured sections in Blender Python

Import [surfaces.py](../scripts/surfaces.py) as needed. Pass the skill's scripts directory as an argument and use scene units throughout.

```python
import sys
sys.path.insert(0, str(scripts_dir))
from surfaces import section, lock_sections, surface

# Bottom up, with positive distances from the center to each side.
rings = [section(z, left, right, front, back, center=(cx, cy), count=64)
         for z, cx, cy, left, right, front, back in stations]
shell = surface("Torso study", rings)
# Pass points, full widths and full depths in root-to-tip order.
rows = lock_sections(guide, widths, depths, axis=width_axis)
lock = surface("Side lock L", rows)
# Open cloth from shoulders to hem with left and right borders.
coat = surface("Overcoat panel", panel_rows, wrap=False)
```

- `section` starts at rear center toward the character's right. For complex asymmetry adjust points or pass equal-length arrays of 3D points. Rework facial sections for anatomical detail and deformation.
- `loft(rows, stations, corners=())` connects corresponding columns with 3D curves. Supply increasing fractional row indices. Position 2.5 lies halfway between indices 2 and 3. Integers preserve the original rings. Use `corners=[2, 4]` for tangent breaks such as a turned cuff. Unequal spacing can cause overshoot. Inspect winding and intersections before adding thickness.
- In `lock_sections`, `axis` sets the root width direction. Keep it away from the tangent. Separate crossing fringe paths. Leave a small nonzero end width and finish the tip.
- Keep point counts equal across `surface` rows. Omit the repeated endpoint on closed rings. Check order and `flip` for reversed normals. For a folded quad, repair correspondence between the reported rows.
- These tools yield editable UV surfaces with open ends. Add caps, joins, thickness, materials and rigging as required. Recheck normals and overlap after sculpting.

<a id="lining"></a>

## Lining, thickness and edges

[garment.py](../scripts/garment.py) connects an inward lining with the same vertex order as the outer pattern. It adds thickness around openings such as necklines and armholes and checks thickness orientation per triangle. Keep the outer silhouette fixed while adjusting inner folds.

```python
from garment import boundary, even_lining, lined_panel

# Sample facing -Y. Create the wool, satin and piping materials first.
shell = [(-.09, 0, .8), (.09, 0, .8), (.08, -.02, 1.), (-.08, -.02, 1.)]
cuts = [(0, 1, 2, 3)]
seams = boundary(cuts, len(shell))
inner = [(x, y+.003, z) for x, y, z in shell]
inner = even_lining(shell, inner, cuts)
panel = lined_panel("Collar", shell, inner, cuts, [wool, satin, piping],
                    pattern=[(0, 0), (1, 0), (1, 1), (0, 1)])
```

- `cuts` lists outer faces counterclockwise as viewed from outside. For a fully mirrored winding use `flip=True`. Fix local inversions by adjusting correspondence and clearance. Inspect the opening count and paths in `seams` first.
- `pattern` gives 0–1 UVs per vertex or face corner, allowing a shared vertex to have a UV seam. The shell occupies the left, lining the right and edges the lower strip by perimeter distance. Account for this when packing an atlas. Check both sides with a checker texture.
- `even_lining` reduces changes in thickness vectors across neighbors. Tight folds can still stretch or invert. Check [self-intersections and adjacent cloth](review.en.md) before fitting sleeves and after extending arms. Include physical lining when excluding outline shells.

### Moving folds and highlights

Trace folds from tension points such as the inner elbow, buttons, fasteners, waist and knees. Model folds that affect the silhouette and paint smaller planes that follow the surface. [fold_mask.py](../scripts/fold_mask.py) builds a UV-bound linear brightness multiplier.

```python
from pathlib import Path
from fold_mask import FoldMask

atlas = FoldMask(1024, 1024)
atlas.plane((.07,.73,.96), (.36,.55,.43), (.46,.29,1.), (.31,.54,.70))
atlas.plane((.08,.70,1.), (.31,.49,1.36), (.45,.27,1.))
with Path("folds.png").open("xb") as file:
    file.write(atlas.png(neutral=.57))
```

- UV origin is bottom left. The third value multiplies brightness. Supply triangles or ordered convex polygons. Overlapping strokes multiply. Avoid accidental zero values. For metal, establish the main reflective planes and rim before adding glints.
- `neutral` stores the linear value for unchanged color. Read the PNG as sRGB on the intended UV channel. Multiply the base by the texture RGB and divide by the same `neutral`. Values above `1/neutral` clip. Pack the image into the source scene.
- In glTF the base factor, vertex color and texture multiply. Check the corrected range. On bright metal consider a white patch with only darker marks. Read colors and normals in their source order and UVs by split corners.
- Test folds from the side, rear and with raised arms. When the anchor moves, use corrective keys or skinning to move the fold. Only keep painted highlights locked to rotating fabric if the art calls for it.
