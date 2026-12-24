# Reproducible minimal handoff

Python 3.11+ with numpy and scipy; Blender 4.3.2 was used. Do not run scripts on production assets. This directory is self-contained for examining primary target and evidence. It deliberately avoids duplicate large original scan textures and ICT source modes.

## Zero-download examination

- Open the Gold_Target_Exact_Geometry.glb in Blender. It has the original positions and indices, no textures, normals or UVs. Importer may display different vertex count due to glTF processing; the raw binary accessor hashes are preserved and verified in Gold_Target_Geometry_Integrity.json. Use the supplied restored Gold JPG for appearance and the same camera/pose transform for comparison. Original source GLB SHA256 is recorded. Original GLB has 395,116 vertices (including UV splits), 483,346 triangles. Compact target is raw full reconstructed head/upper armor/hair geometry; no cleaning or topology changes, internally only.
- Open models/R3I_MH_Native_ReverseFit_RESEARCH.blend. Hidden canonical object contains source full native topology and actual signed-branch shape key endpoints. Visible mesh is fitted static review with source eye proxy; not interactive live proxy sync. The original model files remain unchanged.
- Export actual ICT static fit or default with: python tools/export_ict_snapshot_obj.py fit ICT_fit_snapshot.obj (or "default"). Stored topology and UV preserve native indexing, original coordinates aligned; output in metres. No network or approximation.
- The four observed-skin OBJ files in reference are aligned world metres (Z up front -Y). They are direct trustworthy samples only; gaps intentionally unfilled. Do not treat them as head templates.
- Body neutral snapshot includes exact body face counts/connectivity, original per-corner UV, body world coordinates, collar and old head vertex/index arrays. Its body registry is an English-only informative subset (localized fields removed; identifiers, English labels, numeric ranges preserved), rather than a modified production registry. Do not reinterpret the snapshot as full runtime.

## Replay the prior native inverse experiments

The original final R3I native solver and parameter tests are included unchanged except paths. The final corrected landmark correspondence files are provided (do not revert to prior incorrect MH upper lid ray). Existing output reports and fits are evidence. Run a copy if you want to replay (avoid overwriting evidence). This is a baseline, not the requested new solution.

1. python solve.py MH (uses existing out/MH_native.npz, Gold_target_observed.npz and MH_anchors.json; no network required).
2. python post_tests.py (both candidates required; skip until the ICT basis is present).
3. For ICT or regeneration of MH, fetch only the explicitly licensed public versions first:
   git clone --depth 1 https://github.com/makehumancommunity/makehuman.git vendor/MH
   git -C vendor/MH rev-parse HEAD
   Expected a8bc2d54ff0ac92e78ff71431b1023eda42bf482; checkout that exact commit if necessary.
   git clone --depth 1 https://github.com/USC-ICT/ICT-FaceKit.git vendor/ICT
   git -C vendor/ICT rev-parse HEAD
   Expected da5f95a607f5e6b37755b38d3385d7f2853732e5; checkout exact commit if necessary.
   python prepare_native_assets.py
   This regenerates original source arrays only; precomputed observed target points are preserved. No scan-target topology fitting.
4. python solve.py ICT; python post_tests.py.
5. blender -b --python qa.py; blender -b --python normal_profile_qa.py. These use existing original source triangle topology, fit arrays, target mask and post-state coefficients.
6. JSON output contains full parameter vectors, native ranges, exact pose, solver history and quality stats. Compare to actual provided evidence images. To inspect previous fit states in Blender without replicating the complete render environment, use the saved MH Blend, export_ict_snapshot_obj.py, and actual source GLB. Complete rendering scripts and all 146+ independent render states reside in the larger R3I archive if needed.

## How to align reference and native fits

The original GLB imported by Blender already undergoes its normal Y-up to Z-up transform. Earlier actual source alignment was world vertex row-vector transform: (vertex @ R - eye) * scale + base_eye, with R, eye, scale, base_eye from Gold_Alignment_and_Landmarks.json. Local solver target points in out/Gold_target_observed.npz are millimetres RELATIVE to base_eye (not full world metres). Formula: (vertex @ R - eye) * scale * 1000. Native fitted default and fitted arrays in *_fit.npz use the same local millimetre frame. Use global rigid alignment added to native fit only; do not compare unscaled frames. Restore global world by fitted_mm / 1000 + base_eye. Body neutral coordinates already world metres.

## Package limits

Not all body assets or runtime are in the minimal package; main project is preserved separately. No private services/data, no user credentials, no need to reconstruct paid software or game reference intellectual property. Original scan textures and full ICT shape library are intentionally not duplicated. If missing full source assets are needed, request the exact archived package rather than making unsupported claims.

All archive paths, docs and labels are English. No Chinese UI screenshots included.
