# Avatar Studio workflow

[한국어](../SKILL.md) · [Download all sheet templates](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.zip) · [Print A3 pages](https://raw.githubusercontent.com/ListenJae/codex-avatar-studio/main/templates/Avatar-Studio-Sheets.pdf) · [Offline editor](../assets/sheets.html)

For a template request, share these files first. The [sheet guide](sheets.en.md) explains which references help with each part. Accept existing artwork in its current layout. If the user wants to make or edit an avatar, establish the scope, inspect the actual images and keep refining the model in rendered views. Ask only about choices that matter and cannot be resolved from the available art and context.

## Choose the starting point

- **New character** — Start with an empty scene. Match each reference to the face, head, hair, body, outfit, hands, expressions or materials. One sheet can cover several roles. Mark mirror flips, conflicting versions and missing angles.
- **Independent build followed by a comparison** — Isolate earlier models, renders, construction code and measurements derived from them. Compare only the allowed sheets during production. Save, reopen and [seal the independent result](review.en.md#seal) before accessing the previous work. Keep experiments informed by the comparison in a separate branch of the project.
- **Revision** — Save the original and branch from the last accepted file. If an earlier project sets a quality target, compare the visible form, surfaces, movement and export under matching conditions once permitted. The current character's art determines proportions, colors and individual details.
- **Resuming** — Copy the [session template](../assets/session.en.md) into the project. Start with the last accepted build, the user's rejected versions and reasons, protected traits, open issues and matching images. Keep rejections out of the acceptance criteria.

## Build a full character

1. Use two corresponding heights to calibrate each view. Compare [landmarks and outlines](sheets.en.md) at the same scale. Resolve pose changes and occlusion before combining conflicting measurements.
2. Shape the bare head with functional openings for the eyes and mouth. Include the neck, underside of the jaw and relaxed hands. Test a demanding expression and gesture early. Inspect untextured forms with the hair hidden, including both oblique views.
3. Build the main hair volumes and tips, body, base layers, lined outer garments and accessories as editable parts. Leave clearance for the arms, jaw and hair to move.
4. Include both directions, intermediate poses, extremes and return in a [pose sweep](review.en.md#sweep). Verify that each joint actually moved before interpreting collision or contact results. Play secondary motion in sequence through reversal and rest. For rig comparisons, [use one input track](review.en.md#take) and watch acceleration and settling.
5. Reopen the editable scene and inspect the export in the intended loader. If a wrist, eyelid or accessory changes, compare the deformed surfaces to locate the error in the source, export or reduction.

## Review each change

1. Separate camera, lighting, pose and expression effects. Name a visible feature you can check again, such as the outer eye angle, arc of fingertips or crossing order of bangs. Distinguish observations from inferences.
2. Hide occluders. Compare neutral shading and final materials, close-ups and streaming size. Rest defects usually call for shape or topology changes. For motion issues check axes, weights and corrective shapes. For export-only failures check the conversion and loader.
3. Keep editable geometry and character-specific Blender code in the working directory. Replace all example measurements with observations from the current art. If a defect persists, revisit cross sections, connectivity or attachments before adding surface detail.
4. Open the actual reference, previous accepted PNG and revised PNG from [fixed cameras](review.en.md). Check the failing angle, opposite side, adjacent features and streaming framing. If a protected trait regresses or only one view improves, narrow the change from the last accepted version.
5. Record the evidence, edit, remaining gap and decision. Keep user-reported issues open until you have rechecked the same view. Preserve both runs in a [comparison gallery](review.en.md#gallery). Share useful comparisons and stop at a user-requested checkpoint.

## What to inspect

Read the guide for each part in scope. Mark visible issues as provisional and fix their causes. Other independent work may continue.

| Part | Views to open | Reasons to hold a revision |
| --- | --- | --- |
| [Face](modeling.en.md#face) | Unobstructed front, both 45° and 65° views, profiles and final materials | Hollow cheeks, misplaced lips or jaw, bent eye contours, lighting-dependent likeness |
| [Eyelids and expressions](expressions.en.md) | Neutral, half, nearly closed, closed, smiling eyes and speech with gaze | Leaking sclera or highlights, detached lashes, lip gaps, doubled corrections |
| [Hair and accessories](groom.en.md) | Major locks alone, full groom, top and rear oblique views at rest and in motion | Visible support shell, excess gloss, floating roots or collisions with ears, glasses or collar |
| [Hands](hands.en.md) | Both bare hands before rigging from palm, back, both edges and oblique angles, then relaxed and posed with sleeves | Hooked tips, fused fingers, thin thumb base, lifted nails or failed contact |
| [Body and garments](modeling.en.md#outfit) | Outer layer on and off, arms raised, inside cuffs, [lining](modeling.en.md#lining) and grounded shoes | Holes, exposed forearms, fabric intersections or floating trim |
| [Rig](studio.en.md) and [GLB](exchange.en.md) | Combined turns and return, reopened scene and reimported export | Accumulating rotations, rigid shoulders, clothing pulled by the head, lost skin, morphs or strands, holes after reduction |
| [Secondary motion](secondary.en.md) | Start, reversal, delay and return to rest | Drifting roots, instability, clipping or a motion rule missing from the target viewer |

## Deliver

Provide the requested editable and streaming files, controls, actual comparison images and outstanding issues. A script finishing or a mesh and morph audit passing does not prove visual parity. Report tool fixtures, integrated character review and live app tests separately. When the user reserves the live test, leave the camera, microphone and broadcast off. Keep private material within the authorized scope.
