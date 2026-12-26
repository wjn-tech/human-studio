# R4 report: end of the female body stage

**R4.5 approved by the owner on 26 December 2026.** The text below is the report as it was handed in. The breast shapes that followed have their own report, `R4_5b_BREASTS.md`.

25 December 2026. Branch `r4.5-correctives`, based on the approved R4.4 (tag `r4.4-approved`).

This report covers R4.5 (corrective shapes for combinations) and the female half of R4.8 (validation of the whole range). R4.1 to R4.4 have their own reports.

## Where R4 stands

| Step | Status |
|---|---|
| R4.1 to R4.4: tissue data, muscles, fat, coupling | Approved by the owner on 2026-12-25, files unchanged byte for byte |
| R4.5: corrective shapes for combinations | Completed, passed engineering validation. **Artistic approval open** |
| R4.6, R4.7: male body | On hold by the owner's order, no reference yet |
| R4.8: validation, female half | Completed, passed engineering validation |
| R4.8: validation, male half | Not completed, waits for the male body |
| Tissue sliders in the web editor | Not completed. The JavaScript layer is ready and tested as a separate module |

## What is new in R4.5

**Edges of the body sliders.** Some Body Lab sliders end in a visible edge: a ledge at the shoulder blades (rib depth), a ring at the waist (rib length), a step at the outer thigh, a crease beside the buttocks. Wherever an area has more or less muscle or fat than the default body, these edges are now smooth. Measured girths change by at most 1.15 cm.

**Full hips.** The corner above very full hips is gone, and the hollow behind the hip joint fills with fat. This closes the point left open in the R4.4 report.

**One switch.** *Smooth* in the Tissue Lab: *Where muscle or fat is* (standard), *Everywhere* (the bare body too), *Off* (exactly R4.4). The approved body library itself is not changed.

Sharpest bend that the slider adds, before and now. Lower is smoother:

| Case | Before | Now |
|---|---|---|
| Rib depth +0.8, fat | 0.59 | 0.17 |
| Rib depth -0.8, muscle | 0.59 | 0.17 |
| Rib length +0.8, fat | 0.27 | 0.07 |
| Buttocks -0.8, fat | 0.58 | 0.28 |
| Thigh +0.8, fat | 0.33 | 0.18 |
| Thigh +0.8, muscle | 0.35 | 0.2 |

Sharpest bend of the outline above the hip:

| Case | Before | Now |
|---|---|---|
| Hips and legs 1.5 | 3.35 | 2.12 |
| Hips and legs 1.8 | 3.13 | 1.73 |
| Hips and legs 2 | 2.89 | 1.59 |
| Even 2 | 2.27 | 1.25 |
| Belly 2 | 2.33 | 1.35 |

## What to look at

Pictures in `review/sheets/`, plain Blender renders of the real model.

| Sheet | Question for the review |
|---|---|
| R4_5_01 slider edges | Before and now at the back and the waist |
| R4_5_02 hips | Is the new line above full hips right? |
| R4_5_03 women | Do these eight read as different, believable women? |
| R4_5_04 random | Eight people from a random generator, none picked. Is anything odd? |

## Validation of the female body

`tests/validate_female.py`, 11 of 11 checks passed. A fault is a reversed triangle, new contact between body parts, or skin stretched beyond the limit.

| Check | Bodies | New faults |
|---|---|---|
| All 92 body sliders at both ends, each with six kinds of muscle and fat | 1,104 | 0 |
| All stored body presets, each with six kinds of muscle and fat | 264 | 0 |
| Random people from all sliders | 1,200 | 0 |
| Sliders at the very end of their range, muscle and fat too | 240 | 0 |

| Check | Result |
|---|---|
| Six people of 1.70 m and 50 kg (estimate) | Clearly different, see below |
| Muscle and fat | Neither changes the mass of the other |
| Bone lengths | Largest shift of a surface length 4.7 mm |
| Equal settings left and right | Largest extra difference in a girth or length 1.8 mm |
| Body Lab targets, for example waist 60 cm, on six builds | 36 targets, largest error 0.3 mm |
| From any person to any other | No jumps |
| Another process | Same bodies bit for bit |

| Same height, same weight | Waist cm | Hips cm |
|---|---|---|
| Muscular | 62.6 | 100.2 |
| Soft | 70.7 | 100.8 |
| Hips | 57.0 | 106.1 |
| Belly | 78.6 | 96.2 |
| Broad | 69.5 | 103.2 |
| Narrow | 68.7 | 98.9 |

What the validation does not cover: the range of a real population. The base figure is stylised and slender, so there is no average or very heavy real body type in it. All checks are for the T-pose.

## Other tests

| Test | Result |
|---|---|
| Data, shapes, coupling, correctives (`tests/test_tissue.py`) | 66 of 66 |
| Smooth off gives R4.4 exactly, coupling off gives R4.3 exactly | 16 and 12 recorded states, identical bit for bit |
| Python against JavaScript | 105 states, largest difference 4e-16 m |
| Tissue Lab, scripted | 58 of 58 in Blender 4.3, 58 of 58 in 5.2.2 |
| Tissue Lab, real window with mouse and keyboard | 33 of 33 in Blender 4.3.2 on Linux |
| Zip installed in an empty profile, file scripts blocked | Passed in 4.3 and 5.2.2 |
| 1,785 takeover files in 01_Face_R8 and 02 to 06 | 1,749 unchanged. The other 36 are the new default body, none changed in R4.4 or R4.5 |
| Body Lab check, web editor check, Face Lab and Tissue Lab together | Passed |

**Not tested:** Windows, a graphics card, any game engine, and the web editor with tissue. All tests ran on Linux.

Speed: tissue layer with all controls 2.01 ms, one slider step in Blender without drawing 7.6 ms in 4.3 and 10.8 ms in 5.2.2. New runtime file 0.7 MB.

## Known limits and defects

1. **Face, neck, hands and feet stay slim.** On heavy figures the head looks small. This needs the head-body integration.
2. **The body carries the old V2 head.** The R9 face is a separate model until the integration.
3. **Weight is an estimate** from volume. The default figure comes to about 41 kg at 1.70 m.
4. **T-pose.** No belly fold, no hanging. Posing needs R5, hanging and contact need R6.
5. **Strong settings stretch the skin.** The highest stretch found is 1.97, the limit is 2.0. Skin texture on a very full belly is stretched by that factor.
6. **Navel, spine, right ankle and left armpit** keep the small old mesh faults listed in the R4.3 report.
7. **On the bare body,** without muscle or fat, the slider edges are still there unless *Smooth* is set to *Everywhere*.
8. **A faint line across the lower back** of the default body still shows in side light. Filling it was tried in several ways, and each one was easier to see than the line itself, so it was left out.
9. **Summation order:** the coupling of R4.4 added its parts in an order that could change from start to start, with differences far below a nanometre. The order is fixed now.

## New and changed files

| File | Content |
|---|---|
| `data/Tissue_Correctives_R4_5.json`, `.npz` | 47 corrective shapes and their rules |
| `build/correctives_r45.py`, `build/build_r45.py` | Make that data. `build_r44.py` is locked |
| `tissue/layer.py`, `runtime/tissue-runtime.mjs` | The control `edges` in Python and JavaScript |
| `tests/validate_female.py`, `reports/female_validation.json` | The validation of the female range |
| `HS_Tissue_Lab_R4_5.blend`, `blender/hs_tissue_lab_r4_5.zip` | The panel with *Smooth* |

## Licences

No new third-party tool, model or data set.

## Next

1. Join the R9 face with the body. The neck is protected, so its new shape goes to the owner for approval before anything is replaced.
2. R5: skeleton that follows the body sliders, starting from the example skeleton.
3. Tissue sliders in the web editor.
