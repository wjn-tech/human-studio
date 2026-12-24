# R1 Batch 3 Technical acceptance and inspection reports

**Conclusion: original of autonomous body parameter engines JS Migration through internal technical inspection。** No more. Python Service supports real-time body shape change, original Python/Blender The next batch is subject to user approval.。

| Item | Actual results |
|---|---|
| Parameter Registration | 92/92 ID，27 Physical dimensions can be reversed，17 One pair of controls.、34 Left-right offset；444 Article Batch5 Constraints |
| Original algorithm | P2.2 12 Item、P2.3 B1/B2 15 Item、B3–5 65 Item is achieved in original order; four old combinations of amendments, non-linear chest hip endpoints, local body changes, and stickers are retained |
| Full consistency | 578 Cases；486 Legal、92 Original engine denied.，JS identical;of which 276 Single Status，128 Multiple Parameters LHS、13 Specialized group、34 Asymmetric/Offset、33 Single/Conformity size solver, default and zero. |
| Body/Alpha Coordinates | Max. Error 3.7252e-9 / 3.7247e-9 m，Shift with Reference Float32 Quantified error level; worst forms P95 3.10e-9 m、Worst medium. 7.99e-11 m |
| Measurement | 81 Full real grid measurement (cross, load, percentage) of the item, maximum value difference 4.44e-13 SI；Size Retrospect Target Maximum Disable 0.21 mm（Original solver 0.30 mm Incoming） |
| Front Line | Original Blender 134 The sharp edge of the strip custom corner normal Reconstruction，8 Group measurements, neutral, and homogenous; vertex 0.0241°/corner 0.00589°，Non-neutral is a high precision approximation |
| Geometric Mass | 19 Group extract actual native JS Output Execute Original Blender BVH Mass check, all passed, identical to source algorithm decision-making; no new non-neighbourhood exposure candidate, flip, degradation or old interface gap is added. 486 The team is strictly collision-proof. |
| Real Browser | Chromium 158 Actual run complete 578 Case, none Python backend;symmetric lock, zero, preset、canonical/corner Show Maps worker Test passed. |
| Source asset protection | R1-1–2 ZIP SHA It’s all the same, original. 752 Document integrity approved，59 Authority Python/NPZ Hashi Convergence; new head, texture, pounce and master unmodified |
| Commercial segregation | Use audited only MIT helper（optional float point thin preview) and its own source data; not introduced MetaHuman DNA、Private Student、SAFE-Hair、External AI Weight. The rights of the original art are not clear, but still internal-only |

## Performance Boundaries
Node The cloud environment is a pure geometry medium by mid-species. 4.6 ms、Group 6.1 ms；Add Real Measurements and 20 The diamond. 28 ms。Complete high-quality method plus render stream About 187 ms，The neutral precision line does not need to be recalculated. The browser ’s full real measurements are about 25 ms Middle，Full normals About 0.19 s，Still need to be finally optimized; already used Worker Verify the step execution and stale revision Avoid overlaying. The number here is CPU Update timescale, not final frame rate。

## Art and the Treading Border
New head. V2 Still P2.3R Batch2；170 And the body. 294 The dots are not integrated. This time only old ones are coming out. P1.8 of rigid offset and body rim，We can’t misjudge it. V2 The neck is fixed. Real. Blender The leg comparison evidence only proves the origin of the transformation and the JS Output same; original details of source assets are retained without any additional carving or new art acceptance. Batch4 Fit-up modules and assembly capabilities, no early freezing of new head, no complete bone, hair, cut-off, soft tissue simulation or production UI。
