# R9 report

Waiting for the owner's art review. This report does not call R9 successful. That is the owner's decision.

## 1. What the clay test showed about R8

R8 looked good because its texture carried a lot of painted shading. In plain clay the same faces were weak:

- Noses were slab-like from the front and hooked in profile. Face 2 was the worst.
- Mouth corners drooped, and the groove above the lip was almost gone.
- Cheekbones, eye sockets and brow bones were flat.
- The original base sculpt had better detail. The R8 fitting had ironed it out.

## 2. What R9 changes

Every change is a separate layer. With `Refine` at 0 the file is R8: mesh within 0.004 mm, pictures equal apart from render noise (under 0.04 percent of pixels differ visibly).

| Layer | Purpose |
|---|---|
| Refined sculpt (`REF_` keys) | Brings back the base sculpt's detail while the R8 eyelids, most of the lips and all outlines stay. Adds cheekbones, a cleaner nose underside, level mouth corners, a softer chin and a slightly slimmer neck |
| Feature seating | A swapped feature keeps its shape but takes its depth from the face it is put on. R8 moved Face 4's whole eye area up to 10 mm forward, which left a V-shaped ridge above the brows |
| Cleaned skin maps | Removes picture stains around lips, nose and brows |
| Left/right keys (`SIDE_`) | Lets 30 of the 60 sliders work on one side |
| Blink corrective (`FIX_`) | Eyes still close when the lids are set wide open |
| Longer reach | 11 timid sliders move further, only with the refined sculpt |
| Hair follows the head | Up to 1.8 mm on the refined faces, more on other heads. Exactly still at the R8 presets |
| Conditional limits | Used by the panel and the random button. They depend on the face mix and on the other sliders |

No unconstrained fitting was run, no MakeHuman asset was used, no slider was added. The body files were only read.

## 3. Four faces, my honest reading

See `sheets/R9_01` and `R9_02`.

- **Clay:** clearly better than R8 on all four. Faces 2 and 4 gain most.
- **Full look:** noses and lips are more natural. Eyes are unchanged.
- **Likeness** by a face-recognition model (smaller is closer). Each face is still closest to its own picture at front and 45 degrees.

| | Face 1 | Face 2 | Face 3 | Face 4 |
|---|---|---|---|---|
| R8 front | 0.36 | 0.38 | 0.46 | 0.33 |
| Refined front | 0.38 | 0.32 | 0.48 | 0.30 |
| R8 45 degrees | 0.43 | 0.36 | 0.44 | 0.32 |
| Refined 45 degrees | 0.45 | 0.36 | 0.49 | 0.38 |

- **The trade-off:** without make-up and hair the four faces are a little more alike than in R8 (average distance 0.26 against 0.31). They share one base sculpt, and restoring its detail also restores some of its character. The front view of Faces 2 and 4 is closer to the pictures, the 45 degree view of Faces 3 and 4 is further away.

## 4. Tests

Geometry was measured on the real mesh for folds, contacts, lip and tooth crossing, creases, lid gaps, mouth opening and blinking. Limits used are in `reports/geometry_summary.json`.

| Test, refined sculpt | Cases | Flagged |
|---|---|---|
| Mixes: 6 pairs at 0, 25, 50, 75, 100 percent, 3-way, 4-way | 44 | 0 |
| One feature from another face | 72 | 0 |
| Every slider at both ends on 5 faces, limits on | 615 | 0 |
| The same, limits off | 615 | 5 |
| Slider pairs at both ends, limits on | 1,964 | 2 |
| The same, limits off | 1,964 | 26 |
| Random button, strength 0.55 | 150 | 0 |
| Random button, strength 1.0 | 150 | 0 |
| Random button, left and right different | 80 | 0 |
| All 58 shape sliders random at once, limits on | 150 | 1 |
| All 58 at an end stop at once, limits on | 150 | 4 |
| The same, limits off | 150 | 76 |

R8 for comparison: 0 of 44, 0 of 72 and 5 of 615 with limits off.

| Other checks | Result |
|---|---|
| Saved file against the maths, 40 states | largest error 0.004 mm |
| Drivers | 234, none invalid, all work without script permission |
| Brows, lashes, make-up, metal and hair on 60 random characters | brows stay within 0.7 mm of their starting distance to the skin, metal within 0.01 mm, hair near the scalp within 6.4 mm |
| Panel, scripted | 50 of 50, in Blender 4.3.0 and 5.3.1 |
| Panel in a real Blender 4.3.2 window with mouse and keyboard | 15 of 15: clicks, drags, undo, redo, clay, symmetry, save |
| Panel as installed add-on with file scripts blocked | works |

Visual review: every slider (`R9_08`), every mix (`R9_03`, `R9_04`), 24 feature swaps (`R9_05`) and 36 random characters in a row without picking (`R9_06`).

## 5. Open problems

- **Hair is still the weakest part.** Fringe of Face 1 is lumpy, ends are rough, and hair pieces switch between faces instead of blending. In mixes the hair and Face 2's metal jump at the halfway point.
- **Hair on another head** follows the shape, but a hairline can sit slightly off.
- **The four clay heads** have the same skull and a similar forehead. That is hidden by hair.
- **Variety has a limit.** Random characters are clearly different with make-up and hair (average distance 0.41, against 0.47 between the four refined faces). In clay the average is 0.24, so make-up and hair carry part of the variety.
- **Depth sliders** such as cheek volume, chin forward and bridge height show little from the front. Judge them from 45 degrees or the side.
- **Face 4's ears sit low.** The R8 fit to her pictures put them there. I left them.
- **Face 2's skin and thin brows** look pale and drawn-on when used without a fringe.
- **No earrings.** The pictures have them, the model does not.
- **Limits are for the panel.** Typing values directly on `FACE_PANEL` or on shape keys bypasses them.
- **Speed.** One slider step takes about 0.07 s in calculation on the test machine, more with hair visible. Not measured on a real graphics card.
- **Blender versions.** Pictures were rendered in 4.3.0. In 5.3.1 only the panel logic was tested, not the look.
- **Expressions** were not reviewed beyond blinking.

## 6. Decisions for the review

1. Should **Refined** become the default look of the four faces?
2. Is the drop in difference between the bare clay heads acceptable, or should the next round push the four apart again?
3. Is the face quality good enough to start planning the body connection?
