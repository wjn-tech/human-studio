# Connecting the new head to the Human Studio body

**Status: proposal only. Nothing has been connected, cut or changed.** Integration waits until the owner has approved the R9 faces. The numbers come from the frozen files in `body_interface/` and from the R9 mesh; the raw data is in `reports/body_interface_facts.json`.

## What must stay untouched

- Body: 43,642 vertices, 54,627 faces, UV `Body_UV_v14`, face index SHA-256 `957aec80...a0e4b25`, and the whole parameter engine.
- Body neck rim: 294 vertices listed in `Neck_Interface_V2.json` under `mapping.body.source`.
- The V2 head and its 1,304-vertex collar stay as a legacy reference. The new face is not fitted to the old head topology.

## The two sides

| | Vertices | Width | Depth | Length around | Height |
|---|---|---|---|---|---|
| Body neck rim | 294 | 80.6 mm | 89.6 mm | 267 mm | flat, 1488 mm above the floor |
| Old head rim (reference only) | 170 | 80.2 mm | 90.4 mm | 267 mm | flat, 1494 mm |
| New head, upper neck loop, the four faces | 40 | 94 to 95 mm | 104 to 118 mm | about 317 mm (base face) | about 100 mm below the eye origin, slopes by about 26 mm |
| New head, lower neck loop, base face | 56 | 129.0 mm | 102.4 mm | 371 mm | 149 mm below the eye origin, slopes by 21 mm |

Both frames use Z up and front at -Y. The R9 file and the body are both in metres; the head's origin lies between the eyes.

**The new neck is about 17 percent wider and 16 to 32 percent deeper than the body's neck rim at scale 1**, so the connection needs a scale decision and a tapered neck piece. It is not a simple weld.

## Proposed connection

1. **Head object.** Copy the evaluated `HS_Face`, keep everything above the 40-vertex loop, drop the bust. Topology, UVs, vertex order and all shape keys stay the same above the loop.
2. **Scale and place.** One uniform scale and one position for the whole head. The four R9 heads are 220 to 223 mm from crown to chin at scale 1. The scale decides the head-to-height ratio of the character, so it is an art decision for the owner.
3. **Neck adapter.** A new, separate mesh from 40 to 294 vertices, about 40 to 60 mm tall, with its own small UV area. Its lower edge copies the body rim exactly, its upper edge copies the head loop exactly.
4. **Live link.** After any body change (height, neck length, shoulders) move the head rigidly and recompute the adapter only. After any face change recompute the adapter's upper edge only. Neither side writes to the other.
5. **Normals and skin.** Share normals across both seams. Blend the head's plain neck colour into the body skin inside the adapter.

## What the face controls do at the connection

At the 40-vertex loop:

- The four faces move single points of it by 12 to 22 mm against the base face, mostly up or down, through their jaw part.
- Sliders that move it: Neck width 5.3, Lower face height 5.3, Middle face height 4.7, Jaw taper 4.6, Slim V 3.8, Jawline definition 3.7, Face width 3.5 mm. All others less than 0.3 mm.
- The refined sculpt moves it by 1.2 to 1.5 mm.

So the adapter must be recomputed for each character. It cannot be a fixed piece.

## Checks to run before accepting a connection

- Body vertex positions, face index hash, UVs and parameters unchanged.
- Head vertices above the loop unchanged against the R9 file, to 0.01 mm.
- Seam gap 0, normals across each seam within 2 degrees.
- No contacts for 4 faces, 12 starter characters and the body extremes (height, neck length, shoulder width at -1 and +1).
- Side view: no step between neck and shoulder.

## Decisions needed from the owner

1. Head size against the body.
2. Whether the bust in the R9 file may be dropped after integration.
3. Whether the neck keeps the R9 width or slims towards the body's rim.
