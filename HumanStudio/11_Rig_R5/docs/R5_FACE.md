# Moving face: report

26 December 2026. Branch `r5-face`, based on the approved skeleton (tag `r5-body-approved`).

## Result

The face of `HS_Character.blend` moves: expressions, blinking, gaze, jaw, lips, tongue and speech, on all four refined faces and all twelve characters. A resting face is the approved R9 face without any change.

| Part | Status |
|---|---|
| 47 controls with the names of Apple's ARKit list, plus the eight gaze shapes | Completed, passed engineering validation |
| Lids that close the opening each face has and rest on the eyeball | Completed, passed engineering validation |
| Gaze with following lids, live eyes, looking at the viewer | Completed, passed engineering validation |
| 16 ready expressions with soft change, strength, undo | Completed, passed engineering validation |
| Speech from an English sentence, without sound. One sample sentence with a voice | Completed, passed engineering validation. English only |
| Fine lines on the forehead, between the brows, beside nose and eyes | Completed, passed engineering validation. Part of the skin material |
| Face shapes in the GLB export | Experimental. Tried in Godot 4.4.1, plain colours |
| Speech from a recording, face capture by camera | Not completed. The names fit, nothing was tried |
| Moving cheeks and lips by touch or gravity, sticky lips | Not completed. Soft tissue is stage R6 |
| Manual artistic approval | **Open** |

## References that set the goal

| Seen | What was taken from it |
|---|---|
| MetaHuman film on metahuman.com/animate | Small jaw movement while speaking, upper teeth at the edge of the lip, lips forward for "o", soft forehead lines, eyes and head never quite still |
| Humanoit editor 1.3, tried in the browser | Ready expressions, gaze, eye motion off, idle or following, sliders for single movements |
| ICT FaceKit, the only open source of real scanned movement with a licence for commercial use | The movement itself, see below |

No file, picture or code of MetaHuman or Humanoit is in the project.

## How it works

**Movement from scans.** ICT FaceKit has an average head made from scans and a full set of measured expressions (MIT licence). `build/face/` lays that head over the mean of the four approved faces (0.09 mm mean distance) and carries every movement over triangle by triangle. The project keeps only the resulting movements on its own vertices. No scan and no scanned person is in the files.

**Teeth and tongue.** The lower teeth turn with the jaw as one solid piece, up to 25 degrees. Tongue and lining follow smoothly. With closed lips the rows of teeth stood edge to edge, so behind the closed mouth the lower teeth were moved down by 4 mm and the upper ones by 2 mm. Nothing of that is visible from outside.

**Lids.** A blink is not a stored shape. Each point of the lid edge knows its partner on the other lid, and the blink closes the distance that is there. So wide, narrow and slanted eyes all close. Then every lid point is placed on the turned eyeball with a small distance.

**Neck.** All movement ends above the lower edge of the neck piece. The seam to the body does not change.

**Fine lines.** The mesh of the head has points every 4 to 6 mm on the forehead, too few for skin lines. They are a height picture in the skin material that follows the movements.

**Speech.** Words are looked up in the CMU dictionary, sounds are timed by rule, and neighbouring sounds melt into each other. Lips that must touch win against the vowels around them.

## Tests

| Check | Result |
|---|---|
| `tests/test_face.py`, Blender 4.3 and 5.2 | 16 of 16 in both |
| `tests/window_face.py`, real window with real mouse | 22 of 22 |
| Skeleton tests again with the moving face | 25 of 25 in both versions, window 35 of 35 |
| Resting face against the approved face, 17 faces | no difference (below 0.00001 mm) |
| Blender against the reference code | 0.0001 mm |
| Eyeball visible through closed lids, 17 faces, nine directions of view, also looking down and aside | at most 0.16 percent of the lines of sight, a hairline in the corner |
| Lips on m, b and p | closed |
| Godot 4.4.1 | 55 face shapes found by name, laugh, surprise and closed eyes shown |
| Building the data again from the scan files | identical to the shipped data |

Speed: one change of the face takes about 45 milliseconds without a graphics card, drawing not counted. **Fast preview** in the panel switches the smoothing off.

## Changes to approved parts

| Part | Change |
|---|---|
| Teeth | Ivory instead of deep yellow. They had never been visible before. Gums and tongue keep their colour |
| Paint of the upper lid | While a lid closes, its paint changes to a smoothed copy. The strip on the lid is only about 15 pixels high, and a blink stretched its brush strokes to stripes. With open eyes the painting is as before |
| Painted shadow of the lid on the eyeball | Sinks into the eyeball while the lid closes. Open eyes unchanged |
| `HS_Figure.blend` and the R9 files | Not changed |

## Known limits

- The colours of the face are still the first ones. Repainting belongs to the materials stage.
- The preview colours of Blender's Solid view show brows and lashes as speckles. Material view and renders show them properly.
- The mouth cavity of R9 is open at the sides, towards the cheeks. In Blender it looks dark, as it should. In a game engine without shadows a light spot can show there.
- Speech knows English words. Other words are read letter by letter with simple rules.
- The clip in the GLB blinks and smiles. In an engine a half closed lid moves in a straight line, without the contact with the eyeball.
- Not tested: Windows, a real graphics card, Unreal, Unity.

## Build again

`python build/face/make.py ICT_FACEKIT/FaceXModel WORK_FOLDER OUT_FOLDER` makes the data. ICT FaceKit must be downloaded first (github.com/ICT-VGL/ICT-FaceKit). Then `build/build_character.py` makes the .blend (with `build/lid_paint.py` for the closed lids) and `build/export_glb.py` the GLB.
