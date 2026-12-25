# R4.1 report: anatomical regions, tissue data and first static muscle and fat shapes

**Approved by the owner on 25 December 2026.** The statuses below are those of the report date.

24 December 2026. Branch `r4.1-tissue-foundation`, checkpoint tag `r4-takeover-checkpoint`.

## Result

The frozen body now has anatomical regions, tissue data and 12 test controls for muscle and fat. All of it can be seen, painted and tested in Blender. All controls at zero give the approved body back exactly. No existing asset was changed.

| Part | Status |
|---|---|
| Takeover, valid asset versions, checkpoint, branch | Completed |
| Anatomical regions, 28 per side, plus 34 muscles and 16 fat areas per side | Completed, passed engineering validation |
| Tissue data: bone, muscle and fat influence, attachment, mobility, thickness, stiffness, damping, volume, contact and pressure areas | Completed, passed engineering validation. Proxies, not medical data |
| Blender Tissue Lab: view, paint, sliders, export | Completed, passed engineering validation |
| Muscle and fat shapes for shoulder, upper arm, thigh, belly and buttocks | **Experimental**, passed engineering validation |
| JavaScript layer | Completed as a separate module, passed engineering validation. **Not connected to the web editor** |
| Manual artistic approval | **None yet. This is what the review sheets are for** |
| Full muscle library, fine definition, skeleton, soft-tissue solver | Not completed, not started |

## What to look at

All pictures in `review/sheets/` are plain Blender renders of the real model with the project's own light and cover.

| Sheet | Question for the review |
|---|---|
| 01 builds | Do the five builds read as different people of the same height? |
| 02 same size, arm, thigh, hips | Can you tell muscle from fat at the same tape measure? |
| 03 to 06 | Is each area natural at 0.5 and at 1? |
| 07 and 08 | Do the regions sit where you expect them? |
| 09 | Does it hold on other body types? |
| 10 and 11 | Slider ends, and faults that were already in the approved body |

## Numbers

| Build | Upper arm | Waist | Hips | Thigh | Muscle | Fat |
|---|---|---|---|---|---|---|
| Default | 20.4 | 48.6 | 91.0 | 47.3 | +0.0 kg | +0.0 kg |
| Athletic | 23.1 | 48.4 | 92.4 | 49.8 | +1.8 kg | -0.5 kg |
| Strong | 25.9 | 50.0 | 95.3 | 52.9 | +3.1 kg | +0.0 kg |
| Soft | 23.0 | 57.4 | 95.9 | 51.0 | +0.0 kg | +3.3 kg |
| Full | 26.7 | 66.9 | 102.5 | 56.2 | +0.9 kg | +6.9 kg |

Girths in cm. Mass is an estimate from added volume with textbook densities (fat 0.90, muscle 1.06 g per cm3).

| Same size, two ways | Tape measure | Mean difference of the skin | Largest | Similarity of the two patterns (1 = same) |
|---|---|---|---|---|
| upper arm +3 cm | 23.4 cm | 1.85 mm | 4.77 mm | 0.62 |
| thigh +3.5 cm | 50.8 cm | 2.5 mm | 8.72 mm | 0.02 |
| hips +3 cm | 94.0 cm | 2.45 mm | 5.4 mm | 0.67 |

| Control | Skin moves at +1 | Skin moves at -1 | Role |
|---|---|---|---|
| Shoulder (deltoid) muscle | 15.2 mm | 5.5 mm | requested test region |
| Front of upper arm muscle | 12.1 mm | 3.9 mm | requested test region |
| Back of upper arm muscle | 12.1 mm | 3.9 mm | requested test region |
| Front of thigh muscle | 16.3 mm | 6.5 mm | requested test region |
| Back of thigh muscle | 12.9 mm | 5.2 mm | requested test region |
| Inner thigh muscle | 6.9 mm | 3.1 mm | requested test region |
| Glutes muscle | 14.9 mm | 6.7 mm | counterpart |
| Abdominals muscle | 4.9 mm | 1.5 mm | counterpart |
| Belly and waist fat | 38.5 mm | 9.1 mm | requested test region |
| Buttocks fat | 24.1 mm | 8.4 mm | requested test region |
| Upper arm fat | 14.3 mm | 3.9 mm | counterpart |
| Thigh fat | 17.5 mm | 5.8 mm | counterpart |

The four counterpart controls were added because muscle and fat can only be compared where both exist.

## Tests

| Test | Result |
|---|---|
| Tissue data and shapes (`tests/test_tissue.py`) | 28 of 28 |
| Of these: strict geometry check on single controls, all pairs and full mixes | 98 states, 0 faults |
| Of these: random tissue on random legal bodies | 300 bodies, 0 faults caused by tissue |
| Height and bone lengths | Height exact, largest drift of a surface length 2.55 mm (rib length right) |
| Python against JavaScript | 56 states, largest difference 2e-16 m |
| Tissue Lab, scripted | 32 of 32 in Blender 4.3, 32 of 32 in 5.2.2 |
| Tissue Lab, real window with mouse and keyboard | 18 of 18 in Blender 4.3.2 on Linux |
| Zip installed in an empty profile, file scripts blocked | Passed in 4.3 and 5.2.2 |
| Paint a field, rebuild, check the shape | Passed: only the painted place changed |

Existing systems after the work:

| System | Result |
|---|---|
| All 1,785 files in folders 01 to 06 | Byte-identical |
| Body engine, 473 states | Identical |
| The project's own Body Lab check | Passed in both Blender versions, also with the tissue layer attached |
| Web editor integrity check | Passed |
| R9 face file with its own test | 50 of 50 in both Blender versions |

**Not tested:** Windows, a graphics card, any game engine, and the web editor with tissue. All tests ran on Linux.

## Performance

| Step | Time |
|---|---|
| Body engine alone | 2.52 ms |
| Tissue layer, all 12 controls active | 0.98 ms on top |
| One slider step in Blender, mesh written | 6.4 ms in 4.3, 10.2 ms in 5.2.2, without drawing |
| Body plus tissue in JavaScript | 11.82 ms |
| Rebuild of all data | about 1 minute |

At zero the tissue layer adds no work. Runtime files: 0.9 MB for the shapes, 6.2 MB more if the fields are needed.

## Known limits and defects

1. **No sharp muscle definition.** Mesh edges on the limbs are about 10 mm long, so forms under about 30 mm cannot be shown. Visible separation needs a normal or displacement map. Finer topology is not an option because it is frozen.
2. **The upper arm is the weakest comparison.** At +3 cm, muscle and fat differ by 1.85 mm on average. It is visible in outline and in the movement map, but subtle.
3. **Outer thigh above the knee** keeps a slight corner at full muscle: 15 degrees against 10 in the default.
4. **The default body is very slim** (waist 48.6 cm). At +1, belly fat reaches about 67 cm. For a real person that is still a slim to average waist, not a heavy figure. Heavier bodies need their own sculpted shapes.
5. **T-pose only.** Nothing here shows a bent or tensed muscle. That needs the skeleton.
6. **Only the test areas move.** Chest, back, forearm, calf, face and neck do not gain muscle or fat yet, so full builds look slim there.
7. **Placed by eye.** Muscle outlines and bone proxies were set by hand on this sculpt. They are not medically validated.
8. **Older faults in the approved body:** a small spike at the right side of the chest, folds at the right ankle, small creases in the left armpit and beside the spine (sheet 11). They were there before and were not changed.
9. The head in the file is the older V2 head, kept as a size reference.

## Licences

No new third-party content, no new paid or restricted dependency. The state of existing assets is unchanged, including their open clearance points. Details: `LICENSE_REGISTRY_R4.json`.

## Files

New: the folder `HumanStudio/08_R4_Tissue/`, `HumanStudio/docs/ASSET_INVENTORY.md`, `.gitattributes`, `.gitignore`.
Changed, text only: `README.md`, `HumanStudio/START_HERE.md`, `HumanStudio/docs/MASTER_ROADMAP.md`, `HumanStudio/docs/ENGINEERING_HANDOFF.md`. They still named R8 as the current face and blocked later stages.

## Next, after the review

1. Apply the corrections from the review.
2. Fine muscle definition as a normal or displacement layer, driven by the same muscle areas.
3. Remaining areas: chest, back, forearm, calf.
4. Connect the tissue sliders to the web editor.
