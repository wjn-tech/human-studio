# Face Lab: install and use

Works with **HS_Face_Customizer_R9.blend** in **Blender 4.3** (tested in 4.3.0 and 4.3.2).

## Open the panel

1. Open `HS_Face_Customizer_R9.blend`. If Blender asks about scripts, choose **Allow Execution**.
2. In the 3D View press **N** and click the tab **Face Lab**.

If you do not want to allow scripts inside files, install the add-on once:

1. **Edit > Preferences > Add-ons**, small arrow at the top right, **Install from Disk**.
2. Choose `hs_face_lab.py`, and tick **Human Studio Face Lab**.

Doing both is harmless. Every control also exists as a plain property on the object `FACE_PANEL`, so the file works without the panel.

## What is where

| Section | What it does |
|---|---|
| Top row | **R8 original / Refined** switches the new sculpt and the cleaned skin. **Safe** stops sliders before skin folds or touches. **Symmetry** off gives her left side its own sliders. **Clay** shows the bare sculpt. **Previous** undoes the last preset, random or reset button. **Start over** resets everything except the sculpt switch. |
| Identity | Click 1 to 4 or Base for a whole face. Drag the bars to mix. Shares are balanced automatically and shown in percent. |
| View | Front, 45 degrees, side, below, above. Framing: head, face, eyes, mouth. Viewport style. Blink test. Render picture. |
| Take features from | Take the outline, eyes, nose, mouth, jaw or ears from one face. **Mix** follows the bars above, **B** is the plain base face. |
| Shape the face | 7 face-shape types and 60 sliders in 8 groups. The cross resets one slider, the arrow in a group title resets the group. |
| Hair and make-up | Skin and make-up from any face, hair from any face or none, metal pieces, 9 colour and strength sliders. |
| Characters | **Random character**: same number, same character. **Vary this one** makes a close variation. Tick what may change. 12 starter characters are in the file. **Keep in this file** adds yours. **Save file / Load file** exchange small `.json` files. |

`Ctrl+Z` works on everything.

## Good to know

- The file opens as the accepted R8 Face 1. Click **Refined** to see the R9 sculpt.
- Safe limits depend on the face and on the other sliders. When one stops you, a note appears under the top buttons. Switch **Safe** off to go further at your own risk.
- If sliders feel slow, set **Hair follows head** to 0 or turn **Clay** on while you shape, then switch back.
- **Material** view is quick. **Rendered** view and **Render picture** show the final skin and hair.
