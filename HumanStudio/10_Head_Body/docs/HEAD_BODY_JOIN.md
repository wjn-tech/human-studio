# Joining the R9 face and the body: report

**Approved by the owner on 26 December 2026, with head size 0.95 (B).** The text below is the report as it was handed in. What came after is in `H2_FACE_FOLLOWS_FAT.md`.

26 December 2026. Branch `head-body-join`, based on the approved R4.5b (tag `r4.5b-approved`). The owner ordered this step on 25 December.

## Result

| Part | Status |
|---|---|
| Neck piece between the R9 head and the frozen body | Completed, passed engineering validation |
| Neck follows every face slider and every body slider, without a script | Completed, passed engineering validation |
| New sliders: head size, neck length, head forward | Completed, passed engineering validation |
| Body skin takes the tone of the face, soft change on the neck | Completed, passed engineering validation |
| One file with body, face and figure controls | Completed, tested by mouse in a real Blender window |
| Face and neck follow body fat | Not completed. On heavy bodies they stay slim |
| Hair on a full figure | Completed in stage R8 (2026-12-30), `15_Hair_R8`. The R9 hair in this file has no crown and is hidden at the start |
| Export to a game engine | Not started. The joined figure exists in Blender only |
| Manual artistic approval | **Open. This is what the review sheets are for** |

## How it works

The body ends in a flat ring of 294 vertices. The head has a ring of 40 vertices under the jaw. The neck piece runs from one to the other. At the top it leaves in the direction the head already has, at the bottom it arrives in the direction the body already has.

Every point of the neck piece is a fixed weighted sum of three rows of head vertices plus a constant. That is why each of the 178 shape keys of the face has an exact counterpart on the neck. They run on the drivers of the face file. The three new sliders are exact shape keys in the same way.

The body only lifts its ring when the figure gets taller or the torso longer, it never changes the shape of the ring. So the head simply hangs on the old head that Body Lab already moves. The old head is hidden.

## What was decided

The interface document of R9 left three questions.

| Question | Now | Can be changed by |
|---|---|---|
| Head size | 0.95. The head is then as high as the old one, about 21 cm | The slider. **The owner should choose** |
| May the bust be dropped? | Dropped in the joined copy only. The R9 file keeps it | |
| Neck width | R9 width under the jaw, narrowing to the ring of the body | Slider *Neck width* in Face Lab |

The figure is now 1.72 m instead of 1.70 m. The new head carries more neck under the chin than the old one, so it has to sit about 2 cm higher.

## Numbers

| | |
|---|---|
| Joined head | 16,167 vertices: 15,553 of the R9 head unchanged, 614 new ones on the neck |
| Neck piece | 17 mm long in front, 30 mm at the back at the start value |
| Figure at the start value | 1.72 m, 8.1 heads |
| Automatic tests | 22 of 22 in Blender 4.3.0 and in 5.2.2, with 152 checked combinations of people, sliders and bodies. No gap, no turned triangle, no contact |
| Mouse test in a window, Blender 4.3.2 | 15 of 15 |
| Takeover files | 1,785 compared, only the 36 of the approved default body differ, as before |
| One step of a face slider | about 0.16 s on the test machine without a graphics card, 0.07 s in the face file alone. The joined file carries more skin data |
| File size | 41 MB |

## Checks from the interface document

| Check | Result |
|---|---|
| Body positions, faces and UVs unchanged | Passed, identical |
| Head vertices above the ring unchanged to 0.01 mm | Passed, identical in all 179 keys |
| Seam gap 0 | Passed. Largest value 0.06 micrometres, the limit of the number format |
| Normals across the seam within 2 degrees | **Not fully met.** Typical difference under 1 degree, 90 percent under 4, worst single point 6 over all four faces. The ring of the body itself is uneven by up to 4 degrees, so 2 cannot be reached without changing the body. The seam is not visible in the review pictures |
| No contacts for 4 faces, 12 characters and body extremes | Passed |
| No step in the side view | Passed by eye, see `H1_2_Neck.jpg` |

## Known limits

- **Heavy bodies keep a slim face and neck.** *Fullness* in Face Lab helps by hand. An automatic link is possible as a next step.
- **Two small dents on the right side of the body's neck** show in hard side light. They were there before, see the lower row of `H1_2_Neck.jpg`. Repairing them would change the default body, so it needs the owner's order.
- At the ends of *Neck length* and *Head forward* the neck bends more sharply at the seam, up to 11 degrees.
- Loading a character in Face Lab does not change the head size. It belongs to the figure.
- Not tested: Windows, a real graphics card, game engines.

## Not used

Hiding the upper rings of the body would have allowed a lower head. Rejected, because it changes the body. A neck without smoothing was not possible either, because the head is shown smoothed. The first version of the lowest row lay flat at the ring and showed as a line. The last strip is now made of triangles, so that every point of the ring has its own edge going up.

## Files

New: `10_Head_Body/`. Changed elsewhere: documents only, and the script `08_R4_Tissue/build/build_r45b.py`, which is now locked because its shapes are approved.
