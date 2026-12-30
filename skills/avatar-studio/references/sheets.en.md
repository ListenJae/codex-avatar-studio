# Preparing and reading character sheets

[한국어](sheets.md) · [English workflow](workflow.en.md)

[Download the bilingual V2 kit](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets-V2.zip) · [Print the A3 PDF](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets-V2.pdf) · [Open the installed editor](../assets/sheets.html)

Extract the ZIP and open `sheets.html`. The V2 example shows a cassette player. Add drawings and save each page as a PNG, or draw on the **Artwork** layer in a PSD. Save different hands as `09_hands_L.png` and `09_hands_R.png`. Gather only completed art in your input folder. Choose **Save project** to keep a local JSON file for **Open project**. Project files and exported SVGs include original images outside the visible crop.

Use the references available. A face study can start with face art alone. For a full character, look first for a close-up and front, side and back views in the same outfit. Use this list to organize existing files or request new drawings.

| Reference | Example file | Useful drawings | What to read |
| --- | --- | --- | --- |
| Likeness | `01_face.png` | Neutral front, both oblique angles and unobstructed eyes | Eye spacing and tilt, jaw width, mouth height and asymmetry |
| Head | `02_head.png` | Front, both profiles and back without hair and ornaments | Forehead, nose, lips, chin, ear attachment and back of skull |
| Hair | `03_hair.png` | Front, side, back, crown, parting and crossings | Lock roots, tips and color transitions |
| Body | `04_base.png` | A-pose in base clothes at a common scale | Shoulders, elbows, wrists, hips, knees and ankles |
| Outfit | `05_outfit.png` | Full turnaround including shoes and heels | Proportions, silhouette, hem length and ground contact |
| Garments | `06_layers.png` | Inner and outer fronts and backs, lining, sleeves, fasteners, sections and boots | Layer order, seams, removable parts, applied trim and print |
| Expressions | `07_face_parts.png` | Both irises, blink stages, smiling eyes, brows, neutral lips and vowels | Curves, color, closure path, lip, teeth and tongue exposure |
| Accessories | `08_props.png` | Placement, exploded and side views, palette and pivot | Size, thickness, attachment and travel, if present |
| Hands | `09_hands.png` | Matched palm, back, thumb side, relaxed hand and cuff, spread, fist, pinch and prop contact | Wrist width, arch, joint lengths, webs, nail direction and thumb depth |
| Motion | `10_motion.png` | Head turn, lifted arm, removed outer layer, close-ups of hair, metal and fabric | What follows the body, joint clearance, surface relief and painted shadows |

## Arrange the views

Use the character's own sides. A full turnaround can read front, character's left, back and character's right. Keep the top and bottom anchors and scale aligned. Track the crown separately from hair tips and the foot separately from the bottom of the heel. Keep notes and palette outside the art panels. Mark shared and variant-specific parts. Check both iris colors individually.

Match arm angles before comparing cuffs in an A-pose and a relaxed stance. Read finger lengths and web heights from a spread hand, depth and curvature from a relaxed profile. Overlapping fingers in a side view hide joint positions. If hand art is absent, start from the visible full-body silhouette and log the estimates. See the [editable hand study](hands.en.md).

## Resolve a conflict

In an unmirrored front view, Rue's gold eye and pin appear on the viewer's right. Record both as **L**. Without a bare side view, keep skull depth provisional. If the back hair passes behind a collar in the hair drawing, check their contact in a rear three-quarter render.

A cream shirt can resemble skin. Trace the seam across the neck, edge thickness in profile and top button without the coat before choosing a neckline. Check whether a cape or long hair obscures the true arm width. Read eyelid shape from the detailed eye sheet and eye spacing from the full face. If the chin differs in profile, record the residual instead of stretching each view independently.

## Measure the same point across views

1. Assign the strongest source per region. A coat front, rear slit and relaxed cuff may each need different drawings. Keep strongly perspective or differently posed art for visual inspection outside the numerical fit.
2. Copy [landmarks.json](../assets/landmarks.json) into your project and replace all sample data. Pixel coordinates start at the upper left and increase right and down. `origin` is the projected world origin in pixels. `scale` is pixels per world unit. Front is 0°, a camera on the character's left is 90°, back is 180°. Positive `pitch` looks down. Blender +X points to the character's left, +Y back and +Z up.
3. Pair `[u,v]` marks at the **same 3D location**. An ear tip, pin corner or eyelet can correspond. The silhouette of a cheek usually touches different points in different views. Omit hidden points, verify outfit and side, and keep calibration from the same two heights across edits.
4. Run [sheet_fit.py](../scripts/sheet_fit.py). View `weight` and the optional third number per point specify relative confidence, both defaulting to 1. Least squares minimizes errors in world units so image resolution alone does not set priority. Opposed views such as ±90° alone give `rank: 2` and a `null` coordinate. Add a different direction.
5. In `views`, `fit.offset` is the fitted reprojection minus the drawing. Investigate large discrepancies in side, scale, pose and variant. Preserve genuine asymmetry and record the interpretation.

Set `$tools` to the installed skill's `scripts` folder. The [camera guide](review.en.md) shows how.

```powershell
python "$tools/sheet_fit.py" marks.json --out measurements.json
python "$tools/sheet_fit.py" marks.json --model picked.json --renders review/test --out measured-test.json
```

Optional `picked.json` holds measured model world points such as `{"chin":[0,-0.09,1.48]}`. Compare the actual `model.offset` with the proposed fit.

## Narrow a silhouette difference

Under `profiles`, enter the source row `y` and horizontal ends `extent` per part. Use a `window` to isolate disconnected regions such as arm and torso. The first pixel center is 0.5. For `--renders`, supply the [fixed-camera](review.en.md) folder with transparent PNGs and `views.json`. This part needs Pillow. Match orientation, world origin and units. Avoid hand-local cameras and composited backgrounds.

- `offset` measures left and right differences in source pixels. Negative left and positive right indicate excess width. Similar shifts on both sides suggest an axis or pose issue.
- `clipped` means the surface touches a measurement boundary. Visually check `off_frame`, `no_surface` and `empty_window`. Render occluded parts and overlapping objects separately. Alpha below 0.5 can exclude wisps or glass.
- A small outline error can hide incorrect cheek depth, palm structure or fit. Inspect oblique views, rotation and isolated layers.

## Inspect measured rows over the art

[profile_review.py](../scripts/profile_review.py) displays one set of marks and multiple rounds of transparent renders offline. Select rows, zoom into either end, blend images and sort by largest differences. Save this as `inspect.json` in the project. Sheet keys must exist in both `views` and `profiles` in the marks file. Paths resolve relative to the plan.

```json
{
  "title": "Collar and shoulder",
  "marks": "marks.json",
  "runs": {"Revision": "review/new", "Previous": "review/previous"},
  "sheets": {
    "front": {"image": "art/front.jpg", "label": "Front"},
    "left": {"image": "art/turn.png", "label": "Profile", "crop": [480, 0, 960, 1024]}
  },
  "labels": {"shoulder": "Shoulder", "collar": "Collar"}
}
```

```powershell
python "$tools/profile_review.py" inspect.json --out outline.html
```

- Optional `crop` uses left, top, right and bottom in original image coordinates. All landmarks and measurements stay relative to the **uncropped image** and must lie within the displayed area. Use upright PNG or JPEG art with no rotation tag. Labels are optional.
- **The output embeds the whole source, including the area beyond the crop, and selected renders.** Keep it in the private project. Do not put project artwork in a public repository or example.
- The viewer accounts for changes in resolution and framing with matched orthographic angles, units and origin. The median pools absolute errors of both endpoints from valid rows. Read the valid count and source pixel scale alongside it. Clipped and missing rows are flagged and excluded.
- If differences cluster at the last line of a hand or hem, inspect a row or two above and below. The outermost surface can change from fingertip to cape. Cross-check other angles before moving a digit or a prop.
