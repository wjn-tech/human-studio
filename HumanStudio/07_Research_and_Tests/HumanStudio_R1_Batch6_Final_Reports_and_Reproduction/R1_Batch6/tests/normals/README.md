# R1 Batch6 normal hot path optimization

Isolated modification: B6_Work/R1_Batch3/runtime/normals/index.mjs only; original B6_baseline/R1_Batch3 source untouched. No new dependencies, no changes to canonical mesh, split/sharp metadata, source custom-normal calibration, deformation, UV, measurement, nail or head geometry algorithms.

## Change

The original normal evaluator allocated transient arrays and objects for each polygon, corner and smoothing fan. The optimized path retains the identical Newell face normal float32 accumulation, corner-angle weighting, exact fan topology, angular frame reconstruction and custom-normal transport arithmetic, but uses scalar vector components and direct typed array writes. It skips redundant per-corner transcendental calculations only when both stored alpha and beta coefficients in the same fan compare exactly equal; otherwise it computes that corner independently. The original rest calibration and exact neutral copy are unchanged. This is neither a low quality preview normal method nor replacing corner normals with vertex normals.

## Actual benchmark

Run on one Node process and same machine, same actual native B3 body geometry poses, 2 warmup sweeps, 5 measured runs per pose, with alternating baseline/optimized order and rotated pose order. Benchmark excludes deformation and data loading; includes the entire computeNormals call and allocation of returned normal buffers. Baseline and optimized topology identity and fields are loaded independently. CPU contention may affect absolute times, but pairing helps limit bias.

- 12 cases: exact prior eight Blender-verified normal comparison states (neutral + seven real parameter combinations), plus four additional real B3 body parameter states.
- Every Float32 coordinate returned from both vertex and corner arrays was bit-exact across all 12 states. Every old vs optimized angular median, p95 and max was 0°. Neutral output matches the original source vertex/corner normal arrays exactly.
- Previous actual Blender 4.3.2 comparison on eight reference states remains applicable by output equality: worst vertex error 0.024094°, worst split-corner error 0.005883°, both below 0.1° reference threshold. No new Blender run is claimed in this benchmark.
- 55 non-neutral samples per implementation: old median 210.215 ms vs optimized 114.060 ms (**1.84×**); P95 247.678 ms vs 157.634 ms (**1.57×**); max 265.666 ms vs 170.341 ms. This is specifically the CPU normal hot path, not a browser FPS promise or whole-editor timing.

Detailed per-case angular errors, exact coordinate counts, raw timings, median/p95/max, CPU, Node version, source/output module hashes and comparison status: Normal_Optimization_Report.json. See benchmark_normals.log.

## Reproduce

From the workspace with B6_baseline, B6_Work, B6_reference and R1_Batch6 siblings:

```sh
node R1_Batch6/tests/normals/benchmark_normals.mjs
```

The benchmark reads previous standalone runtime and prior reference Blender report. It writes only test output/report. No baseline files modified. It exits nonzero if any bitwise normal parity check fails, neutral changes, or median/P95 speedup is not observed.
