# V2 head source projection: internal validation

The approved active UV and mesh are read only. Run Blender 4.3.2 from shared workspace root, load Neck_R4/revised/Female_Integrated_Master_V2_NeckSeamRefined.blend, and run P23R_B4/bakes/bake_head.py. HS_BAKE_RES=1024 by default.

The high source is the restored V2 art master; an initially unlinked Blender object cannot be relied on for its saved world matrix, so the source coordinate mapping is taken from archived V10 topology metadata. This maps source to the 1.70m frame. No in-place changes or writes to either input blend.

The 16-bit OpenGL tangent normal fades to neutral outside reliable locations; optional .2–.25 strength for visual review. Apertures and V2 seam-adjusted neck suppress sampling; add a fail-safe shader neck fade if connected. Displacement is a diagnostic only, not linked to geometry. Base color / eye crop are internal references of unknown provenance, not to be assigned or shipped. The normal derives from source reconstruction geometry, not source texture normal/depth. Procedural skin is the default.

review_head.py fills scope/file hashes and renders a matched neutral clay comparison. atlas_board.py lays out actual maps. Static neutral only; no pose tangent transport or runtime imports validated.
