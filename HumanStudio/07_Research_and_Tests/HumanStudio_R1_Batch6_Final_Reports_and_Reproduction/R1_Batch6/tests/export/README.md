# B6 optimized editor export regression (verified portable launcher)

Runs both original B5 portable baseline and frozen optimized B6 fork. No exporter, asset, runtime, or editor code mutations by this QA. Uses the exact existing browser test dependencies at `B6_browser/node_modules` (optional `B6_BROWSER_DEPS` override), existing Blender 4.3.2, native Node and source bundle. Each run makes newly downloaded GLB files through actual live UI buttons, not copied B5 evidence or mock DOM.

Four scenarios using actual editor controls:
1. Legal inherited Tall_Narrow preset through real preset selector.
2. Reset, symmetry unlocked, left thumb +0.35, right fourth toe +0.35, upper arm +0.2.
3. Reset, height/shoulder normalized controls, inverse solve height 173 cm, temporary waist +0.3 and undo to exact solved state.
4. Independent provisional V2 original local head from current body state (no weld or legacy eyes/oral).

The actual launch.mjs portable loopback server checks known manifest and resource hashes. Every download has its real Browser DownloadEvent hash/size/revision verified against in-app exporter status. Independent Node verifier decodes GLB bytes and compares against the protected B5 native B3 runtime evaluated with actual browser state, verifies tested runtime parity and SHA-256 of original body/head asset files before comparison. Actual official Blender imports use merge_vertices=False and mapped original corner IDs; source Float32 world positions, standard UV error, raw UV/custom-normal fields, triangle order and imported custom normals tested. No nearest-point approximations or production character claim.

Reproduce from workspace root with both package roots restored and final launcher manifest frozen:

    node R1_Batch6/tests/export/browser_multi_export.mjs B6_baseline R1_Batch6/tests/export/baseline
    node R1_Batch6/tests/export/verify_multi_download.mjs R1_Batch6/tests/export/baseline B6_baseline B6_baseline
    blender -b --python R1_Batch6/tests/export/blender_roundtrip.py -- R1_Batch6/tests/export/baseline
    node R1_Batch6/tests/export/browser_multi_export.mjs B6_Work R1_Batch6/tests/export/final
    node R1_Batch6/tests/export/verify_multi_download.mjs R1_Batch6/tests/export/final B6_baseline B6_Work
    blender -b --python R1_Batch6/tests/export/blender_roundtrip.py -- R1_Batch6/tests/export/final

The QA first attempt used incorrect strict JS equality for 0.35 even though legacy control state stores float32-rounded values. It was corrected to an absolute 1e-6 comparison for input validation; later full baseline completed. Actual reference geometry comparison remains exact. Earlier failed QA log preserved separately; it is not an application failure.

GLBs and reimported Blender meshes remain noncanonical triangulated preview geometry, separate body/head, internal-only. No production rig, animation, nail export, welded head/body, procedural shader equivalence or newly approved art quality.
