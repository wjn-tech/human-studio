# Human Studio R1 / Batch 3 — Native Body Runtime

**Internal acceptance project. P2.3M and R1 Batch1–2 Source assets fully retained; not yet entered Batch 4。**

## Run
This one. Native JS runtime It’s run independently. The core doesn’t need it. NumPy、Python Service、Humanoit Private CharacterRuntime、Third parties npm Modules or networking models。

```sh
node runtime/node-body-runtime.mjs '{}'
node runtime/node-body-runtime.mjs '{"height":0.3,"waist":-0.25,"thumb_length_l":0.35}'
node tests/full_parity.mjs
node --test tests/parameters.test.mjs tests/integrity.test.mjs
node tests/runtime_benchmark.mjs
```

All output coordinates/Size is rice. Some indicators are angles or scales. Specific indices, fields are maintained. Python The original engine is the real definition. The complete parameter registration form is the original one. P2.2–P2.3 JSON/AST A list of definitive generation, non-handwritten parameters。

Pass HTTP Local view of browser independent diagnostic pages：

```sh
python -m http.server 8765 --bind 127.0.0.1
# Browser Open http://127.0.0.1:8765/diagnostics/
```

It actually executes all of it. 578 Original Group Python References and Web Worker Status test, but**No, it’s not. Batch 5 Final Editor**。Optional Revert Auto Chromium Test: In tests/browser_tools/ Lower npm ci --ignore-scripts，Test only the tool chain, again node run_browser.mjs。Real Chromium 158.0.8127.0 Test tools and browser binary are not packaged。

## API
- createBodyRuntime(reader) or createBrowserBodyRuntime(baseURL) Acquiring independence runtime。
- model.deform(sliders[,stage]) → {v: Float64Array,h: scalar}；Every time from immutable canonical Calculating, Cache Returned Copy。h Just old. P1.8 Head rigid vertically offset, not new head connections。
- model.evaluate(sliders,{measurements:true,nails:true,normals:true,render:true}) Selective Return 81 Measurements、20 Nail plates and vertices/Angular Line and Press canonical ID Map current（X,Z,-Y）。
- model.solve(targets,initial) Use the same measurement path as the original engine to solve the true dimensions, supporting the conditioned domain, single and condensed dimensions；targets Anonyms for registration parameters or original measurements, made of rice。
- model.rangeFor、model.createState() Support parameter domains, symmetric switches, object rejection, undoing, presample saving/Restore. Status model with Body Lab Actual float32 Quantified Panels。
- body-worker-client.mjs For Browser UI Reserve worker Heave Call；revision The final method is still high-quality, as the results are up to date。
- optional humanoit-adapter.mjs Reuse pinned MIT Original Float32 Slight helper，(a) Only for linear preview channels; and Human Studio Actual non-linear/Conclude/Retrogressively, keep it isolated. It’s no substitute for authority.。
- production:true The assets that are not subject to internal liquidation are clearly rejected.。

## Actual validation evidence
- Morph_Parity_Report.json：Complete 578 Group Node Contrast，486 It’s legal.、92 All should be rejected. All through. All in. 92 ID of 276 Boundary and intermediate state、128 A combination multi-parameter random combination, specific non-linear and left- and right-wing differences、33 Minor physical dimension retrospect。
- tests/Browser_Parity_Report.json & Browser_Runtime_QA.png：Actual Chromium Run Same 578 Group, none Python Backend；Worker Latest revision Validate, reject, reset and point zero。
- tests/Normal_Update_Parity_Report.json：Blender 4.3.2 Actual recalculation of custom lines，134 Keep the sharp edge，8 Group form. Moderately neutral method line-by-line; re-constructed with high precision of the shape-post-modification method line (Non-same by place)。
- tests/quality/Strict_Quality_Parity_Report.json：19 Group Real Run Output & Original Blender BVH The verification is entirely consistent, with no new non-neighborship exposure, flipping, degradation or old neck gaps. Not all 486 State by Side BVH。
- tests/visual/R1_B3_Actual_Foot_Parity.jpg：Python and JS Same asymmetric toe preset, used Blender Select a regional grey model with the foot of the plane, with the vertex fully aligned and retrofitting of the pixels. It is not a new foot sculpture, nor is it compared with the original line of the art of the line of the foot; the problem of the inheritance is not the problem of the art of the source. Batch 3 Modify。
- Runtime_Performance_Report.json：Real CPU Work. Pure geometric light; full mass agglomeration 0.17–0.2 sec，Worker Avoid main-line blocking, but not a committed editor 60 FPS。GPU、Batch grid, final real time rendering performance Batch 6。
- reference/fixtures.json + reference/geometry + reference/nails：Independence Python , store as gzip Float32 Shift. The maximum error should be combined with the reference code (most approximate) 3.725e-9 m），No misperception of full status. f64 Compare. Base source file Hash saved together。

## Revert the original model source export and Blender Check
Use original delivered HumanStudio_R1_Batch1-2_INTERNAL.zip (SHA256 19530a0d344c54e5a2d3249359cc61af81d281cdf47e0877697cef84d3375bb5)，Unpressure to peer level R1_input；Roots are R1_input/HumanStudio_R1/assets/bundle/body/core/Human_Studio_Core。
- python tests/prepare_frozen_mesh.py SOURCE_BUNDLE
- python reference/generate_reference.py --core SOURCE_CORE --output reference
- python reference/verify_reference.py --help / viewing script parameters;old 59 Source File 972 payload Verifyed。
- Each module Test directory contains definitive export and actual independence parity，Details on the corresponding code; test reference sources must use original package versions。
- node tests/export_quality_cases.mjs Back，Blender -b --python tests/quality/strict_compare.py -- SOURCE_CORE ABSOLUTE_TEST_QUALITY_DIR Run Original BVH；Blender -b --python tests/visual/render_foot_comparison.py -- SOURCE_CORE ABSOLUTE_TEST_VISUAL_DIR Render co-location evidence。

## Next batch.
Batch 3 You will not enter until you have approved the user-based approval. Batch 4：Modularized head-hatting and clearance Humanoit Fit Component。V2 Head bumps are still frozen.、170 and 294 The formal eye, skin continuity, bones, animation, clothing, and dynamic tissue systems are not developed in advance.。
