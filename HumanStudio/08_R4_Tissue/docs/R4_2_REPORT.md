# R4.2 report: muscles for the rest of the body and fine definition

**Approved by the owner on 25 December 2026, with the chest repair as the new default body.** The text below is the report as it was handed in.

25 December 2026. Branch `r4.2-muscle-shapes`, based on the approved R4.1 (tag `r4.1-approved`).

## Result

Every large muscle group of the body now has a slider: 16 for muscle, 4 for fat. A new slider, Definition, shows the fine lines between the muscles. Muscle brings the lines out, fat hides them. All sliders at zero still give the approved body back exactly, and the shapes approved in R4.1 are unchanged byte for byte.

| Part | Status |
|---|---|
| Eight new muscle controls: chest, neck and trapezius, upper back, side of the back, lower back, forearm, calf, shin | Completed, passed engineering validation |
| Fine definition as a height map with a weight per vertex | Completed as data and as a view in the Tissue Lab, passed engineering validation |
| Definition in the final skin material | Not completed. Belongs to the material stage (R7) |
| Tissue Lab with new sliders, six builds, definition view, repair switch | Completed, passed engineering validation |
| JavaScript layer with the new data | Completed as a separate module, passed engineering validation. **Not connected to the web editor** |
| Repair of the chest spike | Proposal, off by default. Needs the owner's decision |
| Manual artistic approval | **None yet. This is what the review sheets are for** |
| Fat for arms, legs, back and chest beyond R4.1, heavy figures (R4.3) | Not started |
| Male body, skeleton, soft-tissue solver | Not started |

## What to look at

All pictures in `review/sheets/` named `R4_2_...` are plain Blender renders of the real model with the project's own light and cover.

| Sheet | Question for the review |
|---|---|
| 01 builds | Do Athletic, Strong and Muscular look like the same person after training? |
| 02 to 05 | Is each new area natural at 0.5 to 0.6, and still acceptable at 1? |
| 06 and 07 | Are the lines strong enough, or too strong? Does fat hide them as you expect? |
| 08 repair | Should the repaired chest become the default? |
| 09 and 10 | Other body types and slider ends |

## Numbers

| Build | Chest | Waist | Hips | Upper arm | Forearm | Thigh | Calf | Muscle | Fat | Definition |
|---|---|---|---|---|---|---|---|---|---|---|
| Default | 78.7 | 48.6 | 91.0 | 20.4 | 17.4 | 47.3 | 34.4 | +0.0 kg | +0.0 kg | 0.00 |
| Athletic | 80.1 | 49.2 | 91.8 | 22.3 | 18.9 | 48.9 | 35.6 | +2.1 kg | -0.5 kg | 0.25 |
| Strong | 81.3 | 51.0 | 93.7 | 24.4 | 20.0 | 51.2 | 36.6 | +3.8 kg | -0.4 kg | 0.50 |
| Muscular | 82.0 | 50.4 | 93.2 | 25.0 | 20.6 | 51.3 | 37.2 | +4.8 kg | -1.1 kg | 0.90 |
| Soft | 78.7 | 57.4 | 95.9 | 23.0 | 17.4 | 51.0 | 34.4 | +0.0 kg | +3.3 kg | 0.00 |
| Full | 79.7 | 67.6 | 102.5 | 26.7 | 18.4 | 56.2 | 35.2 | +1.4 kg | +6.9 kg | 0.00 |

Girths in cm. Mass is an estimate from added volume with textbook densities (fat 0.90, muscle 1.06 g per cm3).

| New control | Skin moves at +1 | Skin moves at -1 | Tape measure at -1 / 0 / +1 |
|---|---|---|---|
| Chest | 8.7 mm | 2.6 mm | chest: 78.4 / 78.7 / 79.5 cm |
| Neck and trapezius | 9.8 mm | 2.8 mm | neck: 28.2 / 28.4 / 29.6 cm |
| Upper back | 8.4 mm | 2.5 mm | chest: 78.7 / 78.7 / 78.8 cm |
| Side of the back | 10.6 mm | 3.2 mm | under the bust: 59.0 / 59.7 / 62.5 cm |
| Lower back | 6.5 mm | 1.9 mm | waist: 48.4 / 48.6 / 49.6 cm |
| Forearm | 7.5 mm | 2.3 mm | forearm: 16.5 / 17.4 / 20.6 cm |
| Calf | 10.9 mm | 3.7 mm | calf: 33.8 / 34.4 / 36.6 cm |
| Shin | 4.4 mm | 1.3 mm | calf: 34.3 / 34.4 / 35.0 cm |

The definition map has 125 lines, 1.5 mm deep at most, in 11 small PNG files of 1.8 MB together.

## Tests

| Test | Result |
|---|---|
| Data, shapes and definition (`tests/test_tissue.py`) | 36 of 36 |
| Of these: strict geometry check on single controls, all pairs and full mixes | 238 states, 0 faults |
| Of these: random tissue on random legal bodies | 300 bodies, 0 faults caused by tissue |
| Height and bone lengths | Height exact, largest drift of a surface length 1.74 mm |
| Python against JavaScript | 76 states, largest difference 3e-17 m, definition weight 1e-16 |
| Tissue Lab, scripted | 42 of 42 in Blender 4.3, 42 of 42 in 5.2.2 |
| Tissue Lab, real window with mouse and keyboard | 24 of 24 in Blender 4.3.2 on Linux |
| Zip installed in an empty profile, file scripts blocked | Passed in 4.3 and 5.2.2 |
| Rebuild from the frozen body | Approved R4.1 shapes and fields come out byte-identical |

Existing systems after the work:

| System | Result |
|---|---|
| All 1,785 files in 01_Face_R8 and 02 to 06 | Byte-identical |
| Body engine, 473 states | Identical |
| The project's own Body Lab check | Passed in both Blender versions, also with the tissue layer attached |
| Web editor integrity check | Passed |
| R9 face from its new place, with its own test | 50 of 50 in both Blender versions |
| Face Lab and Tissue Lab in one session | 4 of 4 in both Blender versions |

**Not tested:** Windows, a graphics card, any game engine, and the web editor with tissue. All tests ran on Linux.

## Performance

| Step | R4.1 | R4.2 |
|---|---|---|
| Tissue layer, all controls active | 0.98 ms | 1.86 ms |
| One slider step in Blender, mesh written, without drawing | 6.4 ms in 4.3, 10.2 ms in 5.2.2 | 6.9 ms in 4.3, 8.9 ms in 5.2.2 |
| Body plus tissue in JavaScript | 11.8 ms | 7.18 ms |
| Runtime files for shapes and lines | 0.9 MB | 3.1 MB, of these 1.8 MB for the lines |

Times vary with the load of the test machine. The weights for the lines take 0.4 ms, and only while Definition is above zero.

## Known limits and defects

1. **The lines are placed by eye** along the muscle outlines of this body. They are not scanned and not medically validated.
2. **Lines are shading, not shape.** They do not change the outline. In a game they need the height map in the skin material.
3. **Chest.** The muscle lies under the breast, so the chest slider changes the tape by less than 1 cm. That is intended.
4. **Full fat with much muscle** leaves a narrow, deep furrow along the spine, because there is no fat for the back yet (R4.3).
5. **The back near the spine** carries a knot of tiny triangles in the approved body. It is kept calm, but at full muscle a small step can be seen there in hard side light.
6. **Older faults that stay:** the folds at the right ankle, small creases in the left armpit, under the right breast and beside the spine. An automatic repair was tried at the ankle, armpit and spine and rejected, because it looked worse. The ankle needs sculpting by hand.
7. **T-pose only.** Nothing here shows a bent or tensed muscle. That needs the skeleton (R5).
8. **Still a slim base.** The approved body has a waist of 48.6 cm. Muscular on this body is an athlete, not a bodybuilder.
9. The head in the file is the older V2 head, kept as a size reference.

## Changed on purpose since R4.1

- The builds Athletic and Strong now use all 16 muscles at lower strength, with some definition. The old values would look overdone with twice as many muscles.
- The neck may now move above 1.47 m, but it fades out before the neck seam. The seam itself never moves.
- `build/build.py` no longer writes into `data/`, so the approved shapes cannot be replaced by accident.

## Licences

No new third-party content, no new paid or restricted dependency. Details: `LICENSE_REGISTRY_R4.json`. The R9 face keeps its own open points, see `01_Face_R9/ADDED_TO_PROJECT.md`.

## Files

New: `data/Tissue_Shapes_R4_2.npz`, `data/Tissue_Detail_R4_2.npz`, `data/detail/`, `build/build_r42.py`, `build/shapes_r42.py`, `build/detail.py`, `build/repair.py`, `review/make_sheets_r42.py`, the `R4_2_...` sheets, `runtime/bundle/tissue-detail.bin`, `runtime/bundle/detail/`, this report.
Replaced: `HS_Tissue_Lab_R4_1.blend` and the zip by their R4_2 versions. The old ones stay in the Git history.
Changed: the tissue layer in Python and JavaScript, the add-on, the tests, the controls and the specification.
Unchanged: `data/Tissue_Shapes_R4.npz` and `data/Tissue_Fields_R4.npz`.

## Next, after the review

1. Apply the corrections from the review.
2. R4.3: fat for the back, chest, forearm and lower leg, and sculpted shapes for heavier figures.
3. Connect the tissue sliders to the web editor.
