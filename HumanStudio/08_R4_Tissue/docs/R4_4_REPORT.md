# R4.4 report: muscle, fat and body proportions act on each other

**Approved by the owner on 25 December 2026.** The text below is the report as it was handed in.

25 December 2026. Branch `r4.4-coupling`, based on the approved R4.3 (tag `r4.3-approved`).

## Result

Until now every slider worked alone. Now four main sliders shape the whole figure, neighbouring areas follow each other, and fat adapts to the frame it sits on. The approved shapes themselves are unchanged.

| Part | Status |
|---|---|
| Four main sliders: body fat, where the fat sits, muscle, where the muscle sits | Completed, passed engineering validation |
| Same height and same weight with a different build | Completed, passed engineering validation |
| Fat follows the frame and covers the edges of the Body Lab sliders | Completed, passed engineering validation |
| Even slope between hip and waist | Completed, passed engineering validation. Softer, not perfect, at the far end of the range |
| Tissue Lab with main sliders, twelve builds, weight display and kept weight | Completed, passed engineering validation |
| JavaScript layer with the same behaviour | Completed as a separate module, passed engineering validation. **Not connected to the web editor** |
| R4.1, R4.2 and R4.3 shapes | Approved by the owner on 2026-12-25, unchanged byte for byte |
| Manual artistic approval of R4.4 | **None yet. This is what the review sheets are for** |
| Weight in kg | Experimental. An estimate from volume, not a medical value |
| Tissue on the posed example skeleton | Experimental, for review pictures only. No product rig |

## What to look at

All pictures in `review/sheets/` named `R4_4_...` are plain Blender renders of the real model with the project's own light and cover.

| Sheet | Question for the review |
|---|---|
| 01 body types | Do these eight builds read as different, believable women? Shown standing, posed with your example skeleton |
| 02 same height, same weight | Are these six clearly different people? |
| 03 where it sits | Does moving fat and muscle between legs and trunk look natural? |
| 04 frame and fat | Before and now on small, large and narrow frames |
| 05 hip line | Before and now at full hips. At 1.8 a small step remains |
| 06 neighbours | Before and now with extreme single sliders |
| 07, 08 transitions | Is every step on the way natural? |

## How it behaves

**Main sliders.** *Body fat* from -1 to 2 and *Muscle* from -1 to 1 move all areas together. *Where the fat sits* goes from hips and legs (-1) to the belly (+1), *Where the muscle sits* from the legs to the upper body. Moving tissue around keeps its mass, the largest change found is 4.2 percent. The single sliders are still there and add to the main ones.

**Neighbours.** Two fat areas side by side may differ by about 1 without any effect. Beyond that the leaner one is lifted by a little less than half of the excess and the fuller one gives back about an eighth. It works along the body, never from the left side to the right.

**Frame.** The thickness of fat and muscle follows the size of the frame at that place, not the height. Small frame: ribs 0.86, waist 0.93. Large frame: ribs 1.15, waist 1.07. The limits are 0.80 and 1.20.

**Covered frame.** Fat smooths the edges that the ribs, waist and pelvis sliders leave on the flank. A side effect: under fat the waist slider has about two thirds of its usual effect. That is intended, a layer of fat hides part of a narrow waist.

**Kept weight.** With *Keep the weight* on, the body fat slider moves by itself so that the estimated weight stays the same while you change muscle or proportions.

**Off switch.** With *Areas act on each other* switched off, everything is exactly the approved R4.3 result.

## Numbers

| Build | Chest | Waist | Hips | Upper arm | Thigh | Muscle kg | Fat kg | Weight kg |
|---|---|---|---|---|---|---|---|---|
| Default | 78.1 | 48.6 | 91.0 | 20.4 | 47.3 | +0.0 | +0.0 | 41 |
| Slim | 76.2 | 44.9 | 88.4 | 18.9 | 44.8 | -0.5 | -1.7 | 39 |
| Athletic | 78.8 | 48.8 | 91.8 | 22.3 | 48.9 | +2.1 | -0.8 | 42 |
| Strong | 80.2 | 50.7 | 93.7 | 24.4 | 51.2 | +3.8 | -0.5 | 44 |
| Muscular | 79.9 | 49.6 | 93.2 | 25.0 | 51.3 | +4.8 | -1.5 | 44 |
| Powerful | 90.6 | 77.8 | 109.0 | 30.7 | 61.4 | +4.3 | +13.1 | 58 |
| Soft | 81.6 | 59.3 | 95.9 | 23.0 | 51.0 | +0.0 | +4.4 | 45 |
| Full | 86.0 | 71.3 | 102.5 | 26.7 | 56.2 | +1.4 | +9.2 | 51 |
| Heavy | 95.0 | 85.6 | 114.5 | 31.7 | 63.4 | +1.4 | +21.6 | 64 |
| Pear | 83.0 | 60.9 | 109.1 | 25.3 | 61.4 | +0.7 | +11.1 | 53 |
| Apple | 93.7 | 85.2 | 100.7 | 28.2 | 52.4 | +0.7 | +13.6 | 55 |
| Swimmer | 81.0 | 51.5 | 92.0 | 25.8 | 48.9 | +2.8 | -0.3 | 43 |

Girths in cm at 1.70 m. Muscle and fat are the difference to the default body. **The weight is an estimate:** volume of the whole model times 1.0 kg per litre, plus the added tissue at textbook densities. The default figure comes to about 41 kg, which is far below a normal weight for that height. That is no error in the sum: the volume was checked a second way with rays through the closed body (38.1 litres without the head both times). The base figure is stylised and very slender, and even Heavy stays in the normal range. Use the number to compare figures.

Sharpest bend of the outline, before and now. Lower is smoother:

| Case | Before | Now |
|---|---|---|
| Small frame | 3.71 | 0.85 |
| Large frame | 2.33 | 1.24 |
| Waist -0.85 | 2.44 | 0.95 |
| Ribs -0.8 | 4.06 | 1.05 |
| Waist +0.8 | 2.05 | 1.47 |
| Hips and legs 1.2 | 4.86 | 2.21 |
| Hips and legs 1.8 | 4.56 | 3.13 |
| Belly 1.2 | 2.17 | 1.07 |

## Tests

| Test | Result |
|---|---|
| Data, shapes, coupling (`tests/test_tissue.py`) | 58 of 58 |
| Systematic builds, lean to heavy, legs to belly, on small, default and large frames | 144 bodies, 0 faults |
| Random main sliders on random legal bodies | 150 bodies, 0 faults |
| Earlier sweeps: strict, random, heavy, heavy random | 332, 300, 126, 100 bodies, 0 faults |
| Switch off gives R4.3 exactly | 12 recorded states, identical bit for bit |
| No jumps while a main slider moves from end to end | Largest skin movement 5.09 mm per 60th of the way |
| Kept weight | Largest error 9 g against its own estimate |
| Python against JavaScript | 97 states, largest difference 4e-16 m |
| Tissue Lab, scripted | 56 of 56 in Blender 4.3, 56 of 56 in 5.2.2 |
| Tissue Lab, real window with mouse and keyboard | 32 of 32 in Blender 4.3.2 on Linux |
| Zip installed in an empty profile, file scripts blocked | Passed in 4.3 and 5.2.2 |
| 1,785 takeover files in 01_Face_R8 and 02 to 06 | 1,749 unchanged. The other 36 are the new default body from R4.3, none changed in R4.4 |
| Body Lab check, web editor check, Face Lab and Tissue Lab together | Passed |

A fault is a reversed triangle, new contact between body parts, or stretching beyond the limit. The stretch limit for values above 1 went from 1.95 to 2.0, because a full figure on a small frame needs a little more. The highest value found is 1.97.

**Not tested:** Windows, a graphics card, any game engine, and the web editor with tissue. All tests ran on Linux.

## Performance

| Step | Time |
|---|---|
| Tissue layer, all controls active | 2.44 ms |
| One slider step in Blender, mesh written, without drawing | 5.8 ms in 4.3, 8.5 ms in 5.2.2 |
| One step with *Keep the weight* on | About 60 ms, because the weight is searched for |
| New runtime file | 0.3 MB |

Times vary with the load of the test machine.

## Known limits and defects

1. **Face, neck, hands and feet stay slim.** At Heavy the head looks small. The neck seam must not move before the head-body integration.
2. **Hips and legs above about 1.5** still show a soft step above the hip (sheet 05, sheet 07 at 100 percent). It is clearly smaller than before. R4.5 takes it up again.
3. **A faint line across the lower back** at the waist shows in side light. It is already in the approved body and gets a little clearer with the waist and rib sliders.
4. **The shares between the areas are artistic values,** chosen by eye, not measured on people.
5. **T-pose shapes.** No belly fold, no hanging. In the standing pictures plain skinning is used without corrective shapes. In the armpit and groin the skin passes through itself a little.
6. **Navel, spine, right ankle and left armpit** keep the small old mesh faults listed in the R4.3 report.

## Changed on purpose since R4.3

- The builds are now made with the main sliders. Three are new: Pear, Apple, Swimmer. The others differ slightly from R4.3.
- A single hip or belly slider at 1 changes the skin above the hip by up to 3.99 mm, because of the softer hip line.
- The single sliders are folded away under *Single muscles* and *Single fat areas*.
- Files saved with the R4.3 lab open, but their bodies look slightly different until the switch is off.

## New and changed files

| File | Content |
|---|---|
| `data/Tissue_Coupling_R4.json`, `.npz` | Shares, neighbours, limits and the new corrective shapes |
| `build/coupling_r44.py`, `build/build_r44.py` | Make that data. `build_r43.py` is locked |
| `tissue/layer.py`, `runtime/tissue-runtime.mjs` | The coupling in Python and JavaScript |
| `blender/hs_tissue_lab/`, `HS_Tissue_Lab_R4_4.blend` | The new panel |
| `../09_R5_Rig_Example/` | Bones and weights of the example skeleton, a posable copy of the body, a small loader |

## Licences

No new third-party tool, model or data set in the tissue work. The example skeleton made with AccuRIG is now in the repository, after the owner cleared it for commercial use on 2026-12-25. See `LICENSE_REGISTRY_R4.json`.

## Next, after the review

1. Apply the corrections from the review.
2. R4.5: corrective shapes for difficult combinations of muscle, fat and proportions.
3. Connect the tissue sliders to the web editor.
