# Material Lab · P2.3M

Yes. Blender 4.3+ Open P2.3M Project. Enabled Material Lab After, in 3D View Press **N → Human Studio → Material Lab**。Point ”Contract” / Refresh material and switch to material preview; there are also a visual button in the panel。Body Lab Independent, old buttons and parameters need not be migrated。

- **Skin-skin-skin.**：Original skin node output。
- **Clay preview**：Harmonized number of grey materials, overwrite the project marked target, leave the grey module and automatically restore the original material slot (including whether the original slot is a data or object level); keep the light source and environment as it is. Only two skin sets are covered when no role tags are available。
- **Basic colour, legal line, roughness, subsurface dispersion, area mask**：View the connected actual node group channel; subsurface scatter is only a weight-grandscale。
- **UV Inspect**：Read original Body_UV_v14，Every one. UDIM Different tone to allow for the identification of adjacent blocks; no UV Head, iris, mouth, not forged board, not written. UV。
- **Details intensity**：The current project shares the head and body adjustment. Detail Strength。
- **Restore master material**：Exit diagnostic view, restore initial detail strength of each set of materials and clean up the interim diagnostic nodes。
- **Preset**：Saved in Project Same Directory MaterialLab_Presets；The preset with the same name is not covered. Save mode and detail strength without changing body parameters。

If manual access is required：Python Console Center the current project side Human_Studio_Core/blender_addon Add sys.path，Implementation import material_lab; material_lab.register()。
