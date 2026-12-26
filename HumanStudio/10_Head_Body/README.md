# Head and body, joined (H1)

The R9 face on the R4.5b body, as one figure with one set of controls. **Waiting for the owner's art review.** Nothing was replaced: the face file and the body files are unchanged.

| Step | State |
|---|---|
| Neck piece between the new head and the body, following every face and body slider | Passed its engineering checks |
| Sliders for head size, neck length and head position | Passed their engineering checks |
| Body skin takes the tone of the face | Passed its engineering checks. Colours are to be repainted later anyway |
| Art review and choice of the head size | Open |

## Open it

1. Open `HS_Figure_H1.blend` in Blender 4.3 or newer from inside the project folder and allow the scripts.
2. Press N over the 3D view. Tab **Figure**: head size, neck length, head forward, skin, hair, views, light.
3. Tab **Human Studio**: press Connect, then all body, muscle and fat sliders work as before.
4. Tab **Face Lab**: the four faces, all face sliders, the 12 starter characters.

The hair is hidden at the start. It was made for portraits and has no crown.

## Files

| File | What it is |
|---|---|
| `HS_Figure_H1.blend` | The joined figure |
| `figure_panel.py` | The Figure tab, also inside the .blend |
| `headbody/neck.py` | The maths of the neck piece. NumPy only |
| `headbody/join.py` | Puts the neck on a copy of the face and adds the sliders |
| `headbody/skin.py` | Skin tone across the seam |
| `build/build_join.py` | Makes the .blend from the two source files |
| `tests/test_join.py` | Test suite, results in `reports/` |
| `tests/window_join.py` | Mouse test in a real window |
| `review/make_sheets_h1.py` | Review sheets, in `review/sheets/` |
| `docs/HEAD_BODY_JOIN.md` | Report |
| `LICENSE_REGISTRY_H1.json` | Licences |

## Rebuild

| Command | Does |
|---|---|
| `blender --python build/build_join.py` | Builds the file. With `-b` it works too, but then the file does not open on its tab |
| `python tests/test_join.py` | Runs the tests, about 4 minutes. Needs the bpy wheel and SciPy |
| `python review/make_sheets_h1.py` | Renders the sheets |
