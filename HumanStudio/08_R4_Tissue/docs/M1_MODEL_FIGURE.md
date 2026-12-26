# Model figure: report

26 December 2026. Branch `model-figure`, based on the approved H2 (tag `h2-approved`).

## Question of the owner

Can the project make a flawless figure like a supermodel? Most users will want that, few will want extreme bodies.

## Answer

With the old sliders: no. A search over 21 sliders reached the measures, but not the shape. The hips stayed widest at the thighs, the waist kept a kink, the calves stayed heavy above thin ankles. The default body also had 779 sharp folds in its skin.

With the new slider *Model figure*: yes, as a static figure in the T-pose. The owner approved it on 2026-12-26 and ordered that every new character starts with it.

| Part | Status |
|---|---|
| Slider *Model figure*, 0 to 1, and the build *Model* | Completed, passed engineering validation |
| Other sliders on top of it (height, fat, muscle, breast size, waist, hips) | Completed, passed engineering validation in 30 combinations |
| Same shape in the JavaScript runtime | Completed. The web editor does not use the tissue sliders yet |
| Dents in the upper neck removed from the default body | Completed, ordered by the owner, see `docs/default_body_2026-12-26` |
| Manual artistic approval | **Passed on 2026-12-26** |

## Measures

Tape measures around the skin, scaled to 177 cm. European agencies ask for about 80 to 94, 55 to 65 and 85 to 93 cm at 174 to 180 cm (Metro Models, https://www.metromodels.com/en/news/8439-wie-man-in-europa-ein-model-wird-masse-und-alle-details).

| | Bust | Waist | Hips |
|---|---|---|---|
| Default body | 83.6 | 49.7 | 94.6 |
| Model figure | 86.3 | 58.3 | 89.1 |

## How it is made

`build/model_figure.py` measures the outer, inner, front and back line of the default body at every height and leads them onto designed curves. Shoulders are 18 mm broader on each side, the legs are straight from hip to ankle. Then folded and needle-shaped triangles are relaxed and the points near sharp folds move to where the skin bends least. Soft collar bones are added last. The result is one shape with 42,895 moved points. Vertex order, faces and UVs do not change.

Widths and depths were compared with the MakeHuman base mesh (CC0). None of its files, points or shapes is part of the project.

In the figure file a few stored normals at spine and armpit follow the skin again, because they showed as specks. The Blender masters keep theirs.

## Checks

| Check | Result |
|---|---|
| Tissue tests | 88 of 88 |
| Figure tests, Blender 4.3.0 | 31 of 31 |
| Figure panel in a real Blender 4.3.2 window, with the new slider | 20 of 20 |
| Python against JavaScript | equal |
| Sharp folds in the skin, default body and model figure | 779 and 16 |
| Web editor after the change of the default body | file check and launch test passed |

## Faults found after the approval

Found and repaired on 26 December 2026 during the skeleton stage. The approved shape itself was not touched.

| Fault | Effect | Repair |
|---|---|---|
| Moving the slider *Model figure* left the nails behind | Toenails 29 mm and fingernails 18 mm beside their place, until a proportion slider moved. The file as opened and all review pictures were right | The slider moves the nails too |
| In `HS_Figure.blend` a proportion slider moved first after opening dropped the model figure and all other tissue settings, while the panel still showed them | Up to 36 mm difference | The engine gets the settings when it connects |
| The same after undo | Body Lab used the settings from before undo | The engine gets the settings after undo and redo |

The tests of M1 did not look at the nails and always moved a tissue slider first. Both are tested now.

Not run in M1: the figure tests and the Tissue Lab panel test in Blender 5.2.2. They follow at the end of the next big stage.

## Known limits

- Wrists, ankles and neck stay slimmer than on real models. The head has the approved size 0.95, so the figure is about 8.9 heads tall at 177 cm.
- In hard side light a small dark line is left at the base of the neck.
- The collar bones are very soft.
- Only the T-pose exists. How the figure looks in motion is a question for the skeleton stage.
- The example skeleton was made for the default body. Its joints have to follow this shape.
- Seven triangles at the right ankle turn over. They were folded inwards on the default body and lie flat now.
- Not tested: Windows, a real graphics card, game engines.
