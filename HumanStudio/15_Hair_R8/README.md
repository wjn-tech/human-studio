# Hair (R8)

Thirteen hairstyles out of single strands that follow every face, figure and movement, and a light version for games. Report: `docs/R8_HAIR.md`.

## Use
1. Open `11_Rig_R5/HS_Character.blend`, press **Allow Execution**, put the mouse over the 3D view, press N, tab **Hair**.
2. Click a style. A moment later it comes to rest on her shoulders or clothes. **No hair** takes it off.
3. **Colour**: sixteen ready colours, or your own for roots, tips and lighter locks. **Brows to match** lets the brows go along.
4. **Cut and shape**: length, volume, extra curls, thickness, density. **As designed** brings the style back.
5. **Walk, Run, Jump, Turn** and poses as before: the hair is worked out after body and clothes, the bar shows how far it is. **Looseness** and **Breeze** are under **Movement**.
6. An animation of your own: first soft tissue (tab Body motion), then clothes, then **Work out this animation** here.
7. The window shows fine ribbons, pictures show all 75,000 strands. Render with Cycles for the real look.
8. **Version for games** shows the light version in three levels.

## Files
| File | What it is |
|---|---|
| `hair/head.py`, `hair/grow.py`, `hair/styles.py` | The generator: head, hairline, comb, and the thirteen designs. Needs numpy, scipy, numba |
| `build/read_head.py`, `build/build_hair.py`, `build/read_start.py` | Make `data/` |
| `hair/data.py`, `hair/fill.py` | From the leading strands to a full head, length, volume, curls. NumPy only |
| `hair/solve.py` | Hair in motion. NumPy only |
| `hair/blend.py`, `hair_panel.py` | The same inside Blender, the tab |
| `hair/cards.py` | Light version: strips and painted texture. NumPy only |
| `build/export_hair.py`, `export/` | A style as GLB with movement |
| `build/make_pictures.py`, `review/make_sheets.py` | Small pictures for the buttons, pictures for the review |

| Command | Does |
|---|---|
| `python tests/test_hair.py` | All styles, figures, movements, outfits, sliders, about 7 minutes. `short` for a quick run. Needs Python with bpy |
| `blender --enable-autoexec HS_Character.blend --python tests/window_hair.py` | The tab in a real window, Linux |
| `python build/export_hair.py waves Walk Chestnut 0` | One style for a game engine. `tests/godot` loads it in Godot |

After a change of `hair_panel.py` nothing has to be built: the folder wins over the text in the file.
