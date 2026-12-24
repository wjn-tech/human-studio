# Independent authoritative Python reference fixture

This oracle calls the archived P2.3M/P2.3 Batch 5 production Python implementation directly. It does not call the JS port, perform static endpoint interpolation, rewrite Python sources, mutate the Blender model, or add new anatomy. It emits deterministic input values and expected acceptance/rejection, evaluated geometry, head common Z translation, all 81 scalar measurements and nail attachment positions. Source input hashes and exact test seed are recorded.

Regenerate with:

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python reference/generate_reference.py --core /path/to/Human_Studio_Core --output reference
```

## Format and test contract

- `fixtures.json`: authoritative case index and metadata. `expected_status` controls pass/fail; `kind` is a sampling category, not an acceptance assertion.
- `geometry/<id>.f32le.gz`: gzip of little-endian IEEE754 Float32 XYZ displacements, C contiguous in canonical body vertex order. Add each to the exact `canonical/body.npz` baseline coordinate to reconstruct expected world positions. No interpolated or random approximation of deformed shape is used. Float32 packing discrepancy is measured against actual Python Float64 result for every case and reported in metres.
- `nails/<id>.f32le.gz`: gzip of little-endian IEEE754 Float32 XYZ displacements, concatenated in exact `canonical/nails.npz` name order. The offsets and names are listed in index. Compute each nail position as archived rest plus sum of the deformed donor triangle displacements weighted by archived barycentrics, matching Body Lab. This verifies attachment transport; it does not independently validate nail collisions.
- `head_z_m`: exact Python scalar interface shift of entire head along canonical Z, not head remodelling. `neck_max_gap_m` compares the 294 body ring vertices against canonical positions plus head shift.
- `measurements`: all native Python scalar values, SI length and documented dimensionless ratio/angle cases. JSON null means unavailable/nonfinite, not zero.
- `targets`, `initial`, `solved_sliders`, `solver_return_measurements` for physical dimension cases: reference engine itself determines target solution, coefficients and return measurements. Compare both returned measurements and target residual; do not substitute requested dimensions or claim coefficient identity when alternate mathematically equivalent root is permitted.
- Explicit invalid-value JSON cases use strings "NaN"/"Infinity" and null so fixture remains valid strict JSON. The Python engine's actual exceptions are recorded; matching status is mandatory, exact localized error text need not be.
- Source hashes and per-file compressed/uncompressed SHA-256 fields verify reproducibility and transport integrity. Baseline shape 43,642×3; 20 nail plates ×866 vertices. No source archive is modified (scripts run with bytecode writing disabled).

Static render/mechanical collision testing, artist inspection and commercial approval remain separate gates. This compares the native implementation to an authoritative prior model, not the semantic correctness of anatomy definitions.

The pinned optional public MIT Humanoit sparse kernel and exact license are in `upstream_humanoit/` with a self-contained smoke test. No private Humanoit asset or data was downloaded.
