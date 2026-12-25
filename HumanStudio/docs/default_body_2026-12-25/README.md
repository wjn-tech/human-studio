# Default body, change of 2026-12-25

The owner ordered the chest repair as the new default. The spike at the right side of the chest is gone.

| | Old | New |
|---|---|---|
| Points SHA-256 | 93b72862... | 7cbd2f0e... |
| Body Lab fingerprint | b16409f9... | 208c670a... |
| Moved vertices | | 11 of 43,642, at most 12.1 mm |

Topology, vertex order, UVs, materials, all 92 parameters and all other vertices are unchanged. In 473 tested body states nothing outside these 11 vertices differs, not even in the last digit.

**What you notice:** the chest tape reads 78.1 cm instead of 78.7 cm on the default body, because it no longer runs over the spike. Work files saved with the old body are refused by Body Lab with a clear message. Open the new master and set the sliders again.

**Changed copies:** both Blender masters, the body engine data (twice), the web editor's mesh, normals, tangents, GLB, precomputed fields and all hash lists. `report.json` lists every file with its old and new hash.

**Kept with the old body on purpose:** the archives in 05, 06 and 07, everything named ARCHIVE or source_history, and older reports.

**Going back:** Git tag `r4.2-approved` is the last state with the old body. `points.npz` holds the 11 old and new positions.

`migrate.py` made the change and can be read as its exact description. After it, `node rebuild-v2-manifest.mjs` renews the editor's file list.
