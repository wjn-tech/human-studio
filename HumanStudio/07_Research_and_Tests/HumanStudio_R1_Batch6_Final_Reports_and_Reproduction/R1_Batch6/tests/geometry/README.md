# Human Studio R1 Batch6 Independent integrity and geometric quality review

This directory test actual B6 Run-time instead of continuing with old B3 Test results. Three sets of inputs are kept.：B6_Work/R1_Batch3 It’s open for validation，B6_reference/R1_Batch3/reference It was frozen before. 578 Independent Python oracle，B6_baseline Medium P2.3M Python The body. engine and validation/quality.py Yes Blender Review the benchmark rigorously. No project document has been modified by this test before。

## Recurring (in three groups of jobs where the input has been restored)）

```sh
node R1_Batch6/tests/geometry/full_b6_parity.mjs
python R1_Batch6/tests/geometry/verify_source_nails.py
node R1_Batch6/tests/geometry/verify_runtime_nails.mjs
node R1_Batch6/tests/geometry/export_strict_inputs.mjs
bash R1_Batch6/tests/geometry/run_strict.sh 2
```

Blender 4.3.2（Real mathutils BVHTree；Original quality.py strict=True）and NumPy，Do not rely on new packages. Strictly test original JS Output f64 File by exporter Rebuilding as it is, list `strict_inputs/cases.json` Record every actual geometry SHA256 and when source runs SHA256。To reduce delivery volume, approximately 159 MB Runtime Temporary f64 File not contained in report package saved as independent local QA Intermediate data; after reconstruction if required strict_compare.py。

## Result

- 578 An original. oracle case Return All：486 Legal、92 Expected rejection；92 Independent Control Overwrite；128 Group LHS legal combination;all forms、81 Actual measurements of the Division、20 The original rules of the originals are the originals of the originals, the original sizes, and the refusals./The location of the film is approximately equal. 3.725e-9 m（Float32 delta oracle Quantified) and measure maximum error margin 4.441e-13 SI，The most error in the counter-target 0.21 mm。Freezing original 9 individual body mesh buffer SHA256 Match All；UV/Angle/Triangle/Map and vertex zero maintained。
- 159 Group Actual B6 JS Output（128 LHS、13 targeted、17 asymmetry、1 neutral）Use All original quality.py strict=True Check. original Python engine contrast; array-by-coordinate identical samples with identical head deviations only one time to enforce strictness QA，Otherwise, the two inputes will be strictly enforced. QA。159/159 Both ends pass without re-entry; source Python vs JS Maximum vertex error 1.3877788e-17 m，Maximum error in head vertical straightness 0。All BVH All non-neighborship candidates. 0（neutral=0），No new inheritance defect。
- 20 A single source.（17,320 vertex) corresponds to original canonical/nails.npz of rest/triangle/barycentric Bind arrays are completely consistent, and the default is the same, running the series SHA And it’s all the same. Note that this test is not worth the same amount as the continuous collision of the skin of the blade.。

## Borders for acceptance and acceptance

It’s a real static geometry check, not an uncensored body exercise, inter-temporal sequence, dynamic contact, head mass, independence. V2 New neck stitches or visual acceptances. P1.8 Rigorous offset authentication;can not be used 0 mm Consider it current V2 The real stitches of the candidate head. No changes in the range of parameters, master, model、UV This stage of performance optimization must not alter the autopsy and the results, and any subsequent conversion methods should rerun these tests.。
