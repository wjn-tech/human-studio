# P2.3R B5 Blender Return
Read-only `B5_input/B4/Female_Integrated_Master_V2_Batch4.blend`，do not save changes; report and test renderings are all written in this directory。
- `verify_body_lab.py`: Yes. Blender 4.3.2 Real Call Body Lab of `set_params`、Original neck method to synchronize, float, top point/Alpha Writing and Positive Recovery。190 Item acceptance status（92 control, and then do it separately. 12 Pre-set critical examination of the item (crowd) BVH Non-connection Area Plugin、81 Replay a measurement panel value with a direct calculation）。
- `verify_material_lab.py`: Real Call Material Lab Eight display modes, comparing all grids by mode, and verifying that you are tied to zero. No button text is used instead of actual output。
- `verify_source.py`: Recost B4 The actual head prints are not matched. B4 archives; comparing raw .blend Hashi file before and after testing。
- `replay_native_oracle.py`: Python Engine Contrast R1 Freezing test samples, re-aligning and rejecting cases, location differentials directly（Float32 Encoding, fingernail carriers, and measurements. Distinction from browser independent validation, not known as Blender UI Replay Row by Line。
- `render_pose_crops.py`: Four preset heads./Local geometry of the neck, consolidation of local lenses, not replacement of final art maps。

Rerun: Check root directory first in the workspace .blend Implementation `sha256sum ... > P23R_B5/blender_QA/source_before.sha256`，And then separate. `blender -b B5_input/B4/Female_Integrated_Master_V2_Batch4.blend -t 2 --python P23R_B5/blender_QA/<Script>`；Python oracle Use `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python P23R_B5/blender_QA/replay_native_oracle.py`。
