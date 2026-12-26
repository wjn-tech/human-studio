# R4.3 report: fat for the whole body and heavier figures

**Approved by the owner on 25 December 2026: "Natural, and heavy enough."** The text below is the report as it was handed in. Correction of 26 December 2026: the breasts moved outward with the ribs but hardly grew themselves. See `R4_5b_BREASTS.md`.

25 December 2026. Branch `r4.3-fat`, based on the approved R4.2 (tag `r4.2-approved`).

## Result

Fat now covers the whole body with eight sliders. Four are new: chest, back, forearm, lower leg. All fat sliders now go to 2. Up to 1 they give the shape you know, from 1 to 2 a second shape is added for heavy figures. With all fat at 2 the waist grows from 48.6 to 94.5 cm.

The default body is the repaired one, without the chest spike, everywhere in the project.

| Part | Status |
|---|---|
| New default body without the chest spike | Completed, ordered by the owner, passed engineering validation |
| Four new fat controls | Completed, passed engineering validation |
| Heavier stage from 1 to 2 for all eight fat controls | Completed, passed engineering validation with its own stretch limit, see below |
| Muscle edges disappear under the new fat areas too | Completed, passed engineering validation |
| Tissue Lab with 24 sliders and nine builds | Completed, passed engineering validation |
| JavaScript layer with the new data | Completed as a separate module, passed engineering validation. **Not connected to the web editor** |
| R4.1 and R4.2 shapes and lines | Approved by the owner on 2026-12-25, unchanged byte for byte |
| Manual artistic approval of R4.3 | **None yet. This is what the review sheets are for** |
| Fat on neck, face, hands and feet | Not completed. Neck and face belong to the head-body integration, because the seam must not move |
| Example skeleton | Tested as a reference, see `09_R5_Rig_Example/EXAMPLE_SKELETON_CHECK.md`. Experimental |
| Male body | On hold by the owner's order, no reference yet |

## What to look at

All pictures in `review/sheets/` named `R4_3_...` are plain Blender renders of the real model with the project's own light and cover.

| Sheet | Question for the review |
|---|---|
| 01 builds | Are Soft, Full, Heavy and Powerful believable people? |
| 02 fat range | Is the way from 0 to 2 natural, and is 2 heavy enough or too much? |
| 03 to 07 | Is each area natural at 1, and still acceptable at 2? |
| 08 fat and muscle | Does muscle under fat look right? |
| 09 other bodies | The same sliders on tall, short, broad and narrow bodies |
| 10 limits | Old faults of the mesh, seen close |

## Numbers

| State | Chest | Waist | Hips | Upper arm | Forearm | Thigh | Calf | Muscle | Fat |
|---|---|---|---|---|---|---|---|---|---|
| All fat at -1 | 75.8 | 43.8 | 87.9 | 19.0 | 16.5 | 44.6 | 33.5 | +0.0 kg | -2.5 kg |
| All fat at 0 | 78.1 | 48.6 | 91.0 | 20.4 | 17.4 | 47.3 | 34.4 | +0.0 kg | +0.0 kg |
| All fat at 0.5 | 81.6 | 59.3 | 95.9 | 23.0 | 18.8 | 51.0 | 35.8 | +0.0 kg | +4.4 kg |
| All fat at 1 | 85.2 | 70.4 | 101.2 | 25.6 | 20.2 | 54.8 | 37.3 | +0.0 kg | +9.2 kg |
| All fat at 1.5 | 92.7 | 82.4 | 111.1 | 29.7 | 22.1 | 60.9 | 39.5 | +0.0 kg | +19.4 kg |
| All fat at 2 | 100.3 | 94.5 | 121.9 | 33.9 | 24.0 | 66.7 | 41.7 | +0.0 kg | +30.8 kg |
| Build Slim | 76.2 | 44.9 | 88.4 | 18.9 | 16.5 | 44.8 | 33.5 | -0.5 kg | -1.7 kg |
| Build Athletic | 78.8 | 48.8 | 91.8 | 22.3 | 18.6 | 48.9 | 35.4 | +2.1 kg | -0.8 kg |
| Build Strong | 80.2 | 50.7 | 93.7 | 24.4 | 19.8 | 51.2 | 36.4 | +3.8 kg | -0.5 kg |
| Build Muscular | 79.9 | 49.6 | 93.2 | 25.0 | 20.1 | 51.3 | 36.6 | +4.8 kg | -1.5 kg |
| Build Powerful | 90.6 | 77.8 | 109.0 | 30.7 | 22.8 | 61.4 | 40.2 | +4.3 kg | +13.1 kg |
| Build Soft | 81.6 | 59.3 | 95.9 | 23.0 | 18.8 | 51.0 | 35.8 | +0.0 kg | +4.4 kg |
| Build Full | 86.0 | 71.3 | 102.5 | 26.7 | 20.8 | 56.2 | 37.9 | +1.4 kg | +9.2 kg |
| Build Heavy | 95.0 | 85.6 | 114.5 | 31.7 | 23.1 | 63.4 | 40.6 | +1.4 kg | +21.6 kg |

Girths in cm. Mass is an estimate from added volume with textbook densities (fat 0.90, muscle 1.06 g per cm3).

| Fat control | Stage | Skin moves at 1 | From 1 to 2 | Tape measure at -1 / 0 / 1 / 2 |
|---|---|---|---|---|
| Chest and breast | new | 11.7 mm | 29.9 mm more | chest: 76.6 / 78.0 / 82.5 / 92.8 cm |
| Back | new | 11.5 mm | 24.3 mm more | under the bust: 58.4 / 59.7 / 63.6 / 68.8 cm |
| Upper arm | approved, heavy half new | 14.3 mm | 22.1 mm more | upper arm: 19.0 / 20.4 / 25.6 / 33.9 cm |
| Forearm | new | 5.2 mm | 6.9 mm more | forearm: 16.5 / 17.4 / 20.2 / 23.9 cm |
| Belly and waist | approved, heavy half new | 38.5 mm | 55.7 mm more | waist: 45.1 / 48.6 / 66.6 / 90.4 cm |
| Buttocks | approved, heavy half new | 24.1 mm | 31.5 mm more | hips: 89.0 / 91.0 / 97.5 / 110.8 cm |
| Thigh | approved, heavy half new | 17.5 mm | 30.9 mm more | thigh: 44.9 / 47.3 / 54.0 / 65.8 cm |
| Lower leg | new | 7.2 mm | 10.8 mm more | calf: 33.5 / 34.4 / 37.3 / 41.7 cm |

## How the shapes are made

Thickness landmarks in millimetres are placed on the skin of this body, for the back at 1 for example 4 mm beside the spine and 11 mm at the shoulder blade. The smoothest surface through them gives the growth, which is added in small steps so that neighbouring areas do not run into each other. Only fine unevenness is smoothed afterwards. Then the whole figure is divided among the eight sliders so that the parts add up exactly to the full shape. No part is a global scaling.

The heavy stage is one figure sculpted as a whole and then divided. Single sliders at 2 are therefore less balanced than all of them together.

## Tests

| Test | Result |
|---|---|
| Data, shapes and definition (`tests/test_tissue.py`) | 42 of 42 |
| Strict geometry check up to 1: single controls, all pairs, full mixes | 332 states, 0 faults |
| Random tissue up to 1 on random legal bodies | 300 bodies, 0 faults caused by tissue |
| Heavy half, single, in pairs, one-sided, with muscle at -1, 0.6 and 1 | 126 states, 0 faults |
| Heavy fat on random legal bodies | 100 bodies, 0 faults caused by tissue |
| Smallest distance of a thigh to the middle, all fat at 2 | 1.05 mm on each side, the legs never cross |
| Height and bone lengths | Height exact, largest drift of a surface length 1.85 mm with all sliders at 1, 4.7 mm (torso) with all fat at 2 |
| Python against JavaScript | 84 states, largest difference 3e-17 m |
| Tissue Lab, scripted | 44 of 44 in Blender 4.3, 44 of 44 in 5.2.2 |
| Tissue Lab, real window with mouse and keyboard | 24 of 24 in Blender 4.3.2 on Linux |
| Zip installed in an empty profile, file scripts blocked | Passed in 4.3 and 5.2.2 |

**One limit is wider for heavy figures, on purpose.** The project's check allows 1 percent of the edges to grow by more than 35 percent. A belly that doubles its size cannot keep that. For values above 1 the limit is 1.95 instead, the highest value found is 1.85. Everything else in the check stays as strict as before: no reversed triangles, no new contact. In practice it means that skin texture on a very heavy belly is stretched by up to this factor.

Existing systems after the work:

| System | Result |
|---|---|
| 1,785 takeover files in 01_Face_R8 and 02 to 06 | 1,749 unchanged, 36 changed by the new default body, all listed in `reports/regression_existing_systems.json` |
| Body engine, 473 states | Identical outside the eleven repaired vertices |
| The project's own Body Lab check | Passed in both Blender versions |
| Web editor integrity check | Passed |
| R9 face | File unchanged |
| Face Lab and Tissue Lab in one session | 4 of 4 |

**Not tested:** Windows, a graphics card, any game engine, and the web editor with tissue. All tests ran on Linux.

## Performance

| Step | R4.2 | R4.3 |
|---|---|---|
| Tissue layer, all controls active | 1.86 ms | 1.82 ms |
| One slider step in Blender, mesh written, without drawing | see R4.2 report | 5.2 ms in 4.3, 7.1 ms in 5.2.2 |
| Runtime files for shapes and lines | 3.1 MB | 4.0 MB, of these 1.8 MB for the lines |

Times vary with the load of the test machine.

## Known limits and defects

1. **Face, neck, hands and feet stay slim.** At Heavy the head looks small for the body. The neck seam must not move before the head-body integration.
2. **T-pose.** Fat already has the look of a standing body at rest. The belly does not hang over the groin, and there are no skin folds or rolls. Those need the skeleton and the soft-tissue stage.
3. **The navel is coarse** in the original mesh, a few triangles. A fuller belly makes that easier to see. It needs more geometry or a texture, the topology is frozen.
4. **Beside the spine** the original mesh has a knot of needle-thin triangles. It is kept still, but at fat 2 with muscle a few faint marks can be seen in hard side light.
5. **Deep between the legs** the heavy stage is held back a little, where belly, buttocks and thighs meet. Otherwise two triangles would turn over at the very end of the range.
6. **Waist of the base.** The base has a very narrow waist of 48.6 cm. A heavy figure from it keeps a clear waist. A straighter type needs the Body Lab waist sliders in addition.
7. **Folds at the right ankle**, small creases in the left armpit and under the right breast are old faults of the body and still there.
8. The head in the file is the older V2 head, kept as a size reference.

## Changed on purpose since R4.2

- The switch Repair the chest spike is gone. The repair is the default body now, see `docs/default_body_2026-12-25/`. The default chest measures 78.1 cm instead of 78.7.
- Work files saved with the old body are refused with a message. Open the new lab file and set the sliders again.
- At the eleven moved vertices the stored data fields take the smooth value of the skin around them. All other field values are unchanged.
- The builds use the new fat areas too, so Athletic, Soft and Full differ slightly from R4.2. New builds: Slim, Powerful, Heavy.
- The scripts that made the approved data refuse to write into `data/`.

## Licences

No new third-party content, no new paid or restricted dependency. Details: `LICENSE_REGISTRY_R4.json`. The example skeleton from AccuRIG is a reference only and not part of the product.

## Next, after the review

1. Apply the corrections from the review.
2. R4.4: muscle, fat and proportions act on each other, for example a heavier body with a broader neck base, softer knees and matched limits.
3. Connect the tissue sliders to the web editor.
