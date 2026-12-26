# Default body, change of 2026-12-26

The owner ordered the neck repair as part of the default body. Two dents and the scratches around them in the upper neck are gone.

| | Old | New |
|---|---|---|
| Points SHA-256 | 7cbd2f0e... | 2d6a0616... |
| Body Lab fingerprint | 208c670a... | 5bb16069... |
| Moved vertices | | 443 of 43,642, at most 0.96 mm |

Topology, vertex order, UVs, materials, all 92 parameters, the rim of the neck and all other vertices are unchanged. In 72 body states with the approved sliders nothing outside these 443 vertices differs, not even in the last digit.

Work files saved with the old body are refused by Body Lab with a clear message. Open the new master and set the sliders again.

`points.npz` holds the old and new positions, `migrate.py` is the exact description of the change, `report.json` lists every file with its old and new hash. The points were computed by `10_Head_Body/headbody/dents.py`. Going back: Git tag `h2-approved`.
