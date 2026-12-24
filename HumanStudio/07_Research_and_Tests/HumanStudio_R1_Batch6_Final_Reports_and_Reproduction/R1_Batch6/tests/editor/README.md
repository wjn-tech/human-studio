# R1 B6 editor hot-path optimization

Only the B6 work copy of these authorized B5 editor files was changed:
- `editor/controller.mjs` — subscription projection before cloning; preserve full independently cloned events by default; exact same-parameter drag reuse; lightweight internal measurement snapshots for preset export/target solving.
- `editor/body-panel.mjs` — state/quality/error subscription without geometry payload, range cache per revision, skip duplicate state refresh, cache searchable text and refresh filter only as necessary, diff-update DOM.
- `editor/inspector.mjs` — skip preview/pose payload, update existing measurement output values rather than reconstructing 81 rows, avoid duplicate pending/warning DOM rebuilds.

`subscribe(fn,{types:null|Array<string>,includeResult:true,includePose:true})` is backward-compatible. Every participating listener continues receiving its own cloned data; no shared mutable arrays. New exact deformations, stale worker revision rejection, original assembly validation and measurement calculation remain untouched. Internal reuse applies only if all 92 current normalized values equal the previously validated exact preview values.

## Isolated comparative browser benchmark

`node R1_Batch6/tests/editor/benchmark-editor.mjs`

The harness uses actual baseline portable B5 runtime, B4 assembly, assets, viewport and app, serving only the three editor code overrides for optimized condition. It is not a final whole-B6 benchmark; no synthetic models. Browser is actual Chromium on this software-rendered cloud setup, sequential runs, loopback only. Three repeated bursts of 16 real range input events. The event clone audit is a separate untimed five-edit run. DOM mutation records count observed attributes/children/character changes, not all property updates. Settling is three after-burst observations and sensitive to worker, rendering and cloud contention.

| Measure | baseline | optimized |
|---|---:|---:|
| slider handler p50, 48 events | 102.70 ms | 81.70 ms |
| slider handler p95 | 210.40 ms | 141.60 ms |
| undo/redo p50, 6 actions | 86.70 ms | 50.00 ms |
| undo/redo p95 | 186.90 ms | 130.50 ms |
| drag commit p50, 3 bursts | 16.80 ms | 2.10 ms |
| drag commit p95 | 29.50 ms | 6.10 ms |
| settle p50, 3 bursts | 1246.34 ms | 879.13 ms |
| settle p95 (n=3 maximum) | 1382.84 ms | 1533.16 ms |
| event clones, audit | 42 | 32 |
| typed-array event bytes copied, audit | 85,152,276 | 45,111,048 |
| panel DOM mutation records per burst | 51,427–58,350 | 34 |
| inspector mutation records per burst | 1,530–2,160 | 84 |

Important limitations: exact settle tail did not improve in this small run; no universal real-time frame-rate or performance guarantee. The separate full-B6 renderer/runtime performance effort is outside this isolated test. No source data or geometry quality was changed. Final state sliders, measured height and topology signature identical across conditions. Actual preset/JSON roundtrip, unit target solve, rejection rollback and listener mutation isolation passed. Zero page errors and no external requests.

## Controller isolation regression

`node R1_Batch6/tests/editor/controller-isolation.mjs`

Actual authoritative B3 native runtime + verified B4 assets (baseline) and optimized controller. Five regression cases passed: filtered subscriptions, independently cloned full events, exact drag transitions and history, measurement-only internal quality reads, rejection preserves state/error metadata. Reports and raw timing are the JSON files in this directory.
