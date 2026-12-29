# Clothes (R9)

Nine outfits that fit every figure by themselves, with cloth simulation, stockings and shoes.

| Part | State |
|---|---|
| Nine outfits: light meshes, own textures, fitted on the character | Passed the engineering checks. **Waiting for the owner's art review** |
| They follow every figure, pose, movement and touch | Passed the engineering checks. **Waiting for the owner's art review** |
| Cloth simulation with soft armor and hard armor | Passed the engineering checks. **Waiting for the owner's art review** |
| Stockings and tights, eight looks and free settings, band that presses into the thigh | Passed the engineering checks. **Waiting for the owner's art review** |
| Shoes: eleven own designs and the boots of the pilot armour, flat and with heels, four free colours | Passed the engineering checks. **Waiting for the owner's art review** |
| Export of an outfit for game engines | Experiment |
| Clothes that press into the body, sewing patterns, own designs | Not started |
| Commercial use of the outfits | **Open: the owner has to name the service and the plan that made them** |

## Use
1. Open `11_Rig_R5/HS_Character.blend`, press **Allow Execution**, put the mouse over the 3D view, press N, tab **Clothes**.
2. Click an outfit. **No outfit** brings the sportswear back.
   Pilot armour, evening gown and bow blouse bring their own shoes. Shoes you chose yourself stay.
3. **Coat over it** puts the trench coat over the knit dress or over T-shirt and jeans.
4. Change her figure in any other tab. The clothes follow at once. A moment later the cloth is worked out again.
5. **Walk, Run, Jump, Turn, Sitting**: the bar shows how far the clothes are worked out.
6. Under the name of the outfit are its pieces. Click one to take it off or put it on. The colour field next to the name tints the whole outfit.
7. **Stretch, Stiffness, Weight** change all cloth, 1 is as chosen for each material. **Breeze** is wind from the front, press play to see it. **Live** lets the clothes answer at once while you pull a handle.
8. An animation of your own: first **Work out this animation** in the tab Body motion, then the same button here.
9. **Stockings**, further down in the same tab: click a look, then change what you like. They stay on when you change the outfit. **No stockings** takes them off.
10. **Shoes**, between the two: click a pair. The four colour fields change them. **No shoes** gives the outfit its own shoes back.

## Files
| File | What it is |
|---|---|
| `clothes/fit.py` | How clothes follow the skin. NumPy only |
| `clothes/cloth.py`, `clothes/materials.py` | Cloth solver and the values of every material |
| `clothes/skin.py` | The skin as the solver needs it, in every pose |
| `clothes/blend.py`, `clothes_panel.py` | The same inside Blender, the tab |
| `clothes/stockings.py`, `data/stockings.npz` | Stockings: mesh, knit, dent of the band. Made by `build/build_stockings.py` and `build/make_lace.py` |
| `clothes/shoes.py`, `data/shoes/` | Shoes: how they are held, colours, heels, what the hems lie on |
| `build/shoes/`, `build/build_shoes.py` | The shapes, parts, pictures and the designs, makes `data/shoes/`. `build/import_shoes.py` brings the supplied boots in |
| `data/<outfit>.npz`, `data/textures/` | The outfits |
| `build/prepare/`, `build/prepare/second/` | The way from the original files to the light fitted pieces, first and second package |
| `build/plan.py`, `build/build_outfits.py` | What every part is made of, makes `data/` |
| `build/export_outfit.py`, `export/` | An outfit as GLB with skeleton, movement and paint for cloth tools |
| `docs/R9_CLOTHES.md` | Report |
| `review/` | Sheets and film |

| Command | Does |
|---|---|
| `python tests/test_clothes.py` | All outfits on 14 random figures (or the number you give) and in three movements, about 40 minutes. Names after the number test only these outfits. Needs Python with bpy |
| `python tests/test_shoes.py` | All shoes on seven figures, in poses and movements, with outfits, about 9 minutes |
| `python tests/test_stockings.py` | Stockings on five figures, in movement and below all outfits, about 5 minutes |
| `blender --enable-autoexec HS_Character.blend --python tests/window_clothes.py` | The tab with a real mouse, Linux |
| `python build/export_outfit.py qipao_armor Walk "Full curves"` | One outfit for a game engine. `tests/godot` loads it in Godot |
| `python build/export_stockings.py "Fishnet" "Full curves"` | Stockings for a game engine |
| `python build/export_shoes.py pumps` | Shoes for a game engine |
| `python review/make_sheets.py FOLDER`, `review/make_film.py FOLDER` | Pictures and film |

The original files of both packages are not in this folder. Their names and fingerprints are in `LICENSE_REGISTRY_R9.json`.
