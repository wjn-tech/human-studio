# Skin, eyes and makeup (R7)

One skin for face and body. The colour is worked out from what is in skin, brown melanin and red blood. Everything is in the tab **Skin** of `../11_Rig_R5/HS_Character.blend`.

| Part | State |
|---|---|
| Skin tone, undertone, blood, natural redness, pores, skin grain, fine hair on the skin, shine, flush, one skin for head and body | Passed the engineering checks. **Waiting for the owner's art review** |
| Freckles, moles and beauty mark, only on request | Passed the engineering checks. **Waiting for the owner's art review** |
| Own maps for face, lips, eyes. The maps sampled from the four reference pictures are out of the character file | Done, tested |
| Makeup: lips, gloss, eye shadow, liner, blush, contour, highlighter, nails, beauty mark | Passed the engineering checks. **Waiting for the owner's art review** |
| Blushing with laughing and anger, fine lines that stay | Passed the engineering checks. **Waiting for the owner's art review** |
| GLB with baked pictures, brows, lashes, eye makeup | Experiment, opened in Godot 4.4.1 |
| Scars, tattoos, new teeth and tongue colours, freckles below the neck | Not started |
| Hair colours | Still the ones of R9, sampled from the references. They are replaced with the hair, stage R8 |

## Use it

1. Open `HS_Character.blend`, press **Allow Execution**, put the mouse over the figure, press N, tab **Skin**.
2. **Colours** shows the skin while you work. **Shape** is the grey view, **Picture** the slow, exact one. The magnifying glass brings the view to the face.
3. The small pictures put on a whole look. With **Makeup only** the person stays and only the makeup changes.
4. **Random look** makes a new one whose colours fit the skin. The number beside it brings the same look back.
5. Below are the sliders: **Skin**, **Eyes and brows**, **Makeup**, **Freckles, moles, beauty mark**, **Nails**. The small colour fields are quick choices.
6. Freckles, moles and beauty mark are off. Only you switch them on, **None, A few, Many** or the slider. No look and no random look changes them.
7. **Save look** and **Load look** use a small text file.

## Files

| File | What it is |
|---|---|
| `skin/optics.py` | Colour of skin from melanin and blood. NumPy only |
| `skin/values.py` | Every slider with its limits, ready looks, random looks |
| `skin/blend.py` | The materials in Blender |
| `skin/bake.py` | The materials as pictures for game engines |
| `skin_panel.py` | The tab |
| `build/paint_relief.py` | Paints pores, furrows and lines of the face, and the repeating piece of skin for the body |
| `build/paint_face.py`, `build/paint_eye.py` | Paint the maps, no photo is used |
| `data/` | The maps, the two colour tables, the small pictures of the buttons |
| `tests/`, `review/`, `reports/` | Tests, sheets, results. `tests/godot` opens an exported file |
| `docs/R7_SKIN.md` | Report |
| `LICENSE_REGISTRY_R7.json` | Licences |

## Rebuild

| Command | Does |
|---|---|
| `python build/paint_relief.py`, `paint_face.py`, `paint_eye.py` | The maps, about three minutes |
| delete `data/HS_Skin_Table_*.png` | The colour tables are made again with the next build |
| `python review/make_thumbs.py` | The small pictures of the buttons |
| `../11_Rig_R5/build/build_character.py` in Blender 4.3 | The character file, see its README |
| `python ../11_Rig_R5/build/export_glb.py OUT.glb Walk Model Evening` | A GLB with a movement, a ready figure and a ready look |
| `python tests/test_skin.py` | 17 checks, Blender 4.3 or 5.2 |
| `python review/make_sheets.py FOLDER` | The review pictures |
| `python review/make_film.py FOLDER` | Single pictures of a short film |
