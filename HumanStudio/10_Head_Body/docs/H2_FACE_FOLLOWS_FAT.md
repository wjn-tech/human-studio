# Face and neck follow body fat: report

**Approved by the owner on 26 December 2026. The neck repair became part of the default body the same day, the switch is gone.**

26 December 2026. Branch `face-fat-link`, based on the approved H1 (tag `h1-approved`).

## Result

| Part | Status |
|---|---|
| Cheeks, jaw, chin and neck get fuller with body fat and slimmer on lean bodies | Completed, passed engineering validation |
| The neck of the body and its rim move with it | Completed, passed engineering validation |
| Slider *Face follows body fat*, 0 gives the approved H1 | Completed, passed engineering validation |
| Repair of small faults in the upper neck, as a switch | Completed, passed engineering validation. Off at the start |
| The figure file connects the Tissue Lab by itself when it opens | Completed, tested in a real Blender window |
| The same neck shapes in the JavaScript runtime | Completed, equal to Python. The web editor does not use them yet |
| Skin folds at the chin and neck of very heavy bodies | Not completed. The skin stays smooth |
| Manual artistic approval | **Open. This is what the review sheets are for** |

## How it works

One smooth movement field covers face, neck piece and body neck. It is spanned by 188 handles: pads on cheeks, jaw, under the chin and round the neck, and points that stay, such as nose, mouth, skull and shoulders. The field fades out to nothing at the lids. Eyeballs, teeth and the hollow of the mouth do not take part, and the lips lead over from the moving skin to the still hollow. The field was computed once and stored as shapes in two stages, soft (body fat 0 to 1) and heavy (1 to 2), like the fat of the body. Lean bodies use half of the soft stage with the other sign.

How far it goes depends on the fat of chest, back and upper arms. A body whose fat sits at hips and legs therefore keeps a slimmer face.

Because both sides of the seam read the same field, the rim of the body and the lower edge of the neck piece move by the same amount. The part that belongs to the rim is a shape key of its own, so the seam also stays closed when the head size changes. Brows, lashes and hair get the same movement as the skin.

The face identity stays with the face sliders. The eyes do not move.

## The repair of the neck

The upper neck of the default body has two dents and some fine scratches. They come from very narrow triangles that stand at up to 60 degrees to their neighbours. The switch *Repair the neck* moves 443 points along the skin by up to 0.96 mm to where the skin bends least. The sharpest fold at the two dents goes from 60 to 19 degrees. The rim, the faces of the mesh and the UVs do not change.

If the owner makes it the default body, the neck piece should be built again on it. Until then the seam can show slightly more in hard side light while the switch is on.

## Numbers

| Check | Result |
|---|---|
| Figure tests, Blender 4.3.0 and 5.2.2 | 31 of 31 each |
| Figure panel in a real Blender 4.3.2 window | 20 of 20 |
| Tissue tests | 83 of 83 |
| Tissue Lab panel, Blender 4.3.0 and 5.2.2 | 60 of 60 each |
| Python against JavaScript | 125 body states, largest difference under 0.000001 mm |
| Seam | closed in every tested state, largest gap 0.0001 mm |
| Neck width at the seam, body fat -1, 0, 1, 2 | 76.2, 80.6, 89.5, 105.8 mm |
| Largest movement on the face at the fullest body | 21.9 mm, under the chin |
| Lids at the fullest body | move by up to 0.24 mm |
| Eyeballs, teeth, hollow of the mouth | do not move |

After the last test the Blender 4.3.0 Python module crashes while it closes. All results are written before that, and 5.2.2 closes normally.

## Known limits

- At the fullest body the chin looks rather pointed from the side.
- Very heavy bodies have no folds in the skin of chin and neck.
- At the fullest body together with the largest head the skin bends by up to about 17 degrees at the seam. At the start size it is 8.
- With the smallest head, the shortest neck and the fullest body together, the skin under the chin overlaps the neck by about 0.6 mm.
- Inside the closed mouth a few tiny triangles, under 0.05 square millimetres each, can turn over on some faces at the fullest body.
- The neck does not get thicker with muscle yet, only with fat.
- The old Tissue Lab file with the V2 head does not use this. Its head cannot follow.
- Not tested: Windows, a real graphics card, game engines.

## Files

New: `headbody/fat.py`, `headbody/dents.py`, `build/build_fat.py`, `data/Face_Fat_H2.npz`, `review/make_sheets_h2.py`, `HS_Figure.blend` in place of H1. In `08_R4_Tissue`: `data/Tissue_Neck_R4.json` and `.npz`, two switches in the controls, `tissue/layer.py`, `runtime/`, the add-on 4.6.0, `tests/golden_r45b.json`. All approved shape files are unchanged byte for byte. No new third-party material.
