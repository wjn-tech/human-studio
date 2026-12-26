# Breast shapes: report

**Approved by the owner on 26 December 2026.** The text below is the report as it was handed in.

26 December 2026. Branch `r4.5b-breast`, based on the approved R4.5 (tag `r4.5-approved`).

## Why

The owner asked why the chest hardly changes. The measurement showed a real fault in the R4.3 fat: the breasts got about the same layer of fat as the ribs around them, so they moved outward but did not grow. Compared with the ribs, heavier figures even became flatter. The sentence "the breast grows fuller" in the R4.3 report was too strong. The tests had looked at the chest girth only, and that grew because of the ribs.

## Result

| Part | Status |
|---|---|
| Breasts follow the body fat: fuller, wider and lower with more, smaller with less | Completed, passed engineering validation |
| New slider *Breast size*, independent of body fat, left and right separately if wanted | Completed, passed engineering validation |
| Same behaviour in Python, JavaScript and the Tissue Lab | Completed, passed engineering validation |
| R4.1 to R4.5 | Approved by the owner, files unchanged byte for byte. *Breasts follow body fat* off and size 0 gives R4.5 exactly |
| Manual artistic approval of the breast shapes | **Approved on 26 December 2026** |

## Numbers

Girths in cm, projection in mm: how far the breast stands out from the breastbone.

| Body fat | Chest before | Chest now | Under the bust | Difference before | Difference now | Projection before | Projection now |
|---|---|---|---|---|---|---|---|
| -1 | 75.8 | 73.5 | 57.2 | 18.5 | 16.3 | 20 | 14 |
| 0 | 78.1 | 78.1 | 59.7 | 18.4 | 18.4 | 22 | 22 |
| 1 | 85.2 | 88.6 | 68.9 | 16.3 | 19.7 | 25 | 35 |
| 2 | 100.3 | 108.3 | 87.2 | 13.1 | 21.1 | 28 | 50 |

| Body fat | Breast size | Chest | Difference | Projection |
|---|---|---|---|---|
| 0 | -1 | 73.2 | 13.5 | 10 |
| 0 | +1 | 90.7 | 30.9 | 56 |
| 1 | -1 | 80.2 | 11.3 | 14 |
| 1 | +1 | 99.6 | 30.7 | 65 |
| 2 | -1 | 95.3 | 8.1 | 18 |
| 2 | +1 | 115.7 | 28.5 | 73 |

From the smallest to the largest size at body fat 1 the added tissue changes by 1.13 kg.

## How it is made

The chest wall behind each breast is reconstructed as the smoothest surface through the skin around it. The breast is what lies in front of that wall. *Smaller* takes height away. *Fuller* adds height and width in the lower half, and moves the skin forward with a long slope from below the collarbone. The heaviest stage rests lower. The fold under the breast and the breastbone hold the skin. Six morph targets, three per side.

At zero the size follows the fat of the chest: 0.55 up to fat 1, then 0.75 per unit, 0.45 on lean figures. The slider moves from there towards the smallest or the largest size, so its whole range works on every body.

**A small repair on the way.** The new validation turned over one needle-thin triangle beside the spine (0.05 square millimetres) on one of 3,264 bodies. The cause was older, in the R4.4 shapes for covered slider edges. Four tiny additions, at most 0.23 mm, keep those triangles stiff. The approved files are not changed.

The older Body Lab sliders for bust volume, upper and lower fill still work and add to this.

## Tests

| Test | Result |
|---|---|
| Data, shapes, coupling, breasts (`tests/test_tissue.py`) | 73 of 73 |
| Smallest to largest breast on eleven frames, lean to heavy, with and without muscle | 352 bodies, 0 faults |
| Whole female range again, breast size included (`tests/validate_female.py`) | 3,264 bodies, 0 new faults, 11 of 11 checks |
| Breasts fixed gives R4.5 exactly | 16 recorded states, identical bit for bit |
| Python against JavaScript | 119 states, largest difference 4e-16 m |
| Tissue Lab, scripted | 60 of 60 in Blender 4.3, 60 of 60 in 5.2.2 |
| Tissue Lab, real window with mouse and keyboard | 34 of 34 in Blender 4.3.2 on Linux |
| Zip installed in an empty profile, Body Lab check, Face Lab and Tissue Lab together | Passed |
| 1,785 takeover files in 01_Face_R8 and 02 to 06 | None changed by this step |

**Not tested:** Windows, a graphics card, any game engine, and the web editor with tissue.

## Known limits

1. **No gravity.** The shapes are for the T-pose and rest only a little lower. Real hanging, and change with posture, belong to the physics stage R6.
2. **Few points.** Each breast has only a few hundred vertices. At the largest size the outline is made of longer edges and the skin is stretched by up to 1.97.
3. **Left and right are not perfectly equal,** because the body mesh itself is not.
4. **The small crease under the right breast** is an old fault of the body and still there.
5. **The amounts are artistic values,** not measured on people.

## Files

`data/Tissue_Breast_R4.json` and `.npz`, `build/breast_r45.py`, `build/build_r45b.py`, `tissue/layer.py`, `runtime/tissue-runtime.mjs`, `blender/hs_tissue_lab/`, `HS_Tissue_Lab_R4_5b.blend`, `tests/golden_r45.json`. No new third-party material.
