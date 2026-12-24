# Human Studio R1 Unified Runtime · Final internal inspection and inspection（Batch 6）

**Conclusions：R1 Technical main line is processed through internal inspection and inspection. Blender The real link of the autonomous asset to the independent browser editor。** No, it’s not. AAA Final role art acceptance, and not a commercial license.。

## 1. Full consistency and geometry validation
- 92/92 Body parameters, all valid original algorithms;real grids 81 Measurements、27 Item Retrospect。
- Optimised Node Compared to actual Chromium We’re done. 578 A square. Python References：486 Legally adopted、92 Rejected according to the original rule, all of it. 92 ID of 276 Single Status、128 Group LHS Grouping and earmarking/Asymmetrical/Physical size case。
- Max body/The difference between the position of the film is about 0.00000373 mm，Same Reference Diverse Float32 Quantified error level; maximum value difference as measured in the original 4.44e-13 SI，Size solves the actual target maximum 0.21 mm（Original 0.30 mm Portability）。
- Blender 4.3.2 The practical implementation of the original rigorous procedure 159 Grouping method form (all) 128 LHS + 13 Special + 17 Asymmetric + default) pass; no non-neighbored triangles added BVH Candidates for exposure, degradation or reversal。108 Group Python/JS (a) Sharing the same performance scrutiny when the source coordinates are fully consistent; 51 The two chains are executed separately. A strict sample of the largest source→JS Bad 1.39e-17 m。
- Body 43,642 Top Point、54,627 Noodles, Haru 9 Geometry/Topology/UV Buffers are bytes consistent；20 Nail plates（17,320 vertex) Original weight binding/Keep the vertex. B3 The shape modification algorithm itself is unchanged, default recovery, error state rollback, left, and preset is fully maintained。
- V2 Head 19,740 Peaks, local geometry and primitive UV unchanged;old P1.8：294 The choreography is zero.；**Current V2 170 There’s still a date on the cross-section. 15.3 mm Difference, only preview rigidity and automaticity independently. Old ring results cannot be considered V2 Connected。**

## 2. Performance: Real factual co-ordination, reduction of duplication work，No downgrade model
Independent Module A/B（Same cloud. Linux AMD EPYC、Node v24.24、Chromium 158 SwiftShader；Different. QA And load, not all equipment）：

| Module (median)） | Front | Back |
|---|---:|---:|
| Source-consistent custom agular line calculation | 210.2 ms | 114.1 ms |
| Final geometric buffer update of the mouth（Node CPU） | 35.69 ms | 6.07 ms |
| Body+20 Diamond Buffer Update（Node CPU） | 58.68 ms | 8.22 ms |
| Preview→Final Image Cycle（Chromium Independence viewport，Projected posture） | 134 ms | 29 ms |
| Editor input event (only) UI/controller A/B） | 102.70 ms | 81.70 ms |
| Document-by-document integrity check+Load (Small Disk Reference)） | 2,076 ms | 931 ms |

- Front Line 12 Group Actual Form、8,635,824 The weight of the method corresponds to the order of the order of the order of the order; previous Blender The legal line verification is still applicable. 16 Frame contains grey models, lines, sides/Back and reality. UDIM Preview results are the same bytes; real polygon side is unchanged. Keep complete quality, not using low-mode or down-charts。
- Filter events to subscribe, avoid unused pose Cloning, Cache Practical Constraints, Updates only DOM。16 Edit the panel in a second round DOM Recording of the contract 5.1–5.8 - We’re down to... 34；Same group of events typed-array Copy the appointment 85.15→45.11 MB。
- Independence UI Final in sample settle ♪ Middle improvement, but only 3 Second P95 Not improved;forming samples P95 And it’s also vibrating, not claiming all tails are up.。
- Full Editor A/B（Same script, different times and separate times. QA Load: Actual WebGL2、Co-source parent service;source validation protocol 5.74→5.19 s，Page Initial Load 16.02→6.31 s；36 Sub-complete transformation+Authority of law+Nail plates+Measure Medium 338.8→132.6 ms；Visual Properties Update 83.5→9.6 ms；12 Sub-entry Event Bit 89.6→30.4 ms、Enter to final high quality median 874→448.9 ms；Continuous 60 The final accuracy of the minor editing is maintained, medium 70.7→15.4 ms，Total time 5.60→1.77 s。I’ve got it. JS heap Proxy 553→521 MB（Browser particle size, not stored in the system; skin preview 22 A real map. 3.04→2.84 s，No size of the map optimized。
- Software WebGL2 Force render submission 45→62 Number of times/s Only indicates the frequency of submission during the test, not the same as hardware GPU FPS Or the editor’s final frame rate, and it’s not claimed to have been achieved. AAA Production of real-time performance。GPU Actual visible not searchable；22×2048²、Assumptions RGBA8 And the whole thing. mip The chain is only theoretical. 492 MB，Do not contain drivers and other buffers。Windows/macOS/Entities ARM Cell phones and hardware GPU No. No. The browser desktop and cell phone size response layout; final equipment performance requires a live test。

## 3. Prototype editor, export and distribution integrity
- Optimized Actual Chromium Full Editor 9 Group function test passed.；92 Show Controls、81 Measurement、27 cm Respond, random, independent, preset import/Save, Undo/Redo, error rollback, view, line frame, real 22 Chang! body map and move-end layout, no page error or external request。
- Real user interface downloads before and after optimization 3 A different physical state.（Tall_Narrow、One-sided toes and upper arms.、173cm (and independence) V2 Chief, Cong 8 individual GLB，Actual Blender Revert all passes。4 (a) The same bytes before and after the document optimization; Float32 Surface Location Error 0m；canonical/corner ID、UV、raw The order of the legal lines and triangles is accurate。GLB Static trigonometry is not a master, informal integration or bone production/Skinned material。
- 45 Article-source assets、752 individual payload 179,040,418 Bytes SHA Maintain;only R1 B6 Branch Optimization 9 Self-code modules (sources) B1–5 retaining); no new import Or run dependent. ZIP 1013 Archive entries SHA/CRC All pass.，28 Local HTTP Security clearance cleared.，loopback Read-only, no public hosting.。Humanoit Precise fixation MIT Common Code, original notices and Three 0.181.2 Hold on.。
- Original AI Physical origin permits not finally confirmed; new V2 Source GLB 20261222130955_b8f52e94.glb It’s an independent source. Generating models./The references and commercial provisions are not sufficiently recognized, nor are old body permits used. MIT The software licence is a licence for artistic assets.。
- Original P23M Body material is only previewed with a verified adhesion; new head is missing, oral and material still need to be formally produced P2.3R；Default training coverage is visual shader It’s not the clothes geometry. GLB Export。

## 4. R1 After completion
We have completed the original desired stand-alone asset agreement, data export loading, real-time body resolution, components and generic rendering./Static export, direct-action editor and technical authentication. Future sculpture, eyelids, skeletons, hair, fabric、XPBD Only clearly marked interfaces, not production functions。
**Next Recovery P2.3R New head project Batch 3**：Prioritize Readaptation V2 The eyeball and the eyelid, the mouth, the neck interface are a real anatomy; the material and the new face are part of the final body. UV Not due R1 Technical optimization changes; no early head freeze or start to squeeze face, bones, clothing volume。
