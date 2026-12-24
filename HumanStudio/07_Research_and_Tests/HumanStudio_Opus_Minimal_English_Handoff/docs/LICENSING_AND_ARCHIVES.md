# Commercial-use constraints and archived inputs

## License gate (engineering assessment, not legal advice)

- MakeHuman bundled mesh, targets and skins: CC0, actual official repository asset license. MakeHuman app AGPL, MPFB add-on GPLv3; do not assume code can be embedded in a proprietary runtime. We reimplemented the simple target evaluation and used source data, not the vendor's AGPL program inside the game. Community assets each need separate verification.
  https://github.com/makehumancommunity/makehuman/blob/master/LICENSE.md
  https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md
- ICT FaceKit Light: MIT source, native neutral and 100 identity OBJs have original MIT header; 53 original expressions distinct. Preserve copyright and MIT notice. Full ICT model and raw scans/other textures are not automatically covered. Actual Light only.
  https://github.com/USC-ICT/ICT-FaceKit
  https://vgl.ict.usc.edu/Data/ICTFaceModel/download.php
- FLAME: official FLAME 2023 Open listed as CC BY 4.0 with additional explicit use conditions (credit/license/change notice and restrictions on prohibited content). Old 2017/2019/2020/2023 models are noncommercial. Official access required account, actual Open file NOT obtained/tested. Do not replace original FLAME with an unverified internet mirror. No rights to original raw data/texture or old model-derived ML weights inferred.
  https://flame.is.tuebingen.mpg.de/modellicense.html
  https://flame.is.tue.mpg.de/
- Basel Face Model: official model license noncommercial research, commercial separate. DECA, EMOCA, MICA original weights/code noncommercial research, training datasets not necessarily cleared (MICA unified data explicitly academic/noncommercial). FaceWarehouse original licensing not accessible, treat as unknown/no integration. A differently licensed wrapper or code cannot clean the data license.
  https://faces.dmi.unibas.ch/bfm/bfm2019.html
  https://github.com/yfeng95/DECA/blob/master/LICENSE
  https://emoca.is.tuebingen.mpg.de/license.html
  https://github.com/Zielon/MICA/blob/master/LICENSE
  https://pubmed.ncbi.nlm.nih.gov/24434222/
- CharMorph code GPL, each character separate. MB-Lab data AGPL with copyleft restrictions; not accepted as closed game data by default. Vitruvian config says CC0, inspect actual model/morph assets and third-party provenance separately. Not downloaded/tested in R3I.
  https://github.com/Upliner/CharMorph/blob/master/license.txt
  https://github.com/Upliner/CharMorph-Vitruvian/blob/main/config.yaml
- MetaHuman current license allows certain commercially created characters and cross-engine use under stated Epic terms, but proprietary DNA, Core Data and tools are NOT automatically open independent redistributable shape space. Humanoit whole editor blocked by private CharacterRuntime and topology coupling. Use only explicitly licensed code modules. Do not extract or distribute private proprietary shapes.
  https://www.metahuman.com/license?lang=en-US
  https://github.com/azakhary/humanoit

All four game-derived restored reference images and related reconstructed meshes are **internal research only**. No verified commercial rights to those original characters or AI reconstructed derivative assets are established. This compact package is intended for the owner's authorized research handoff, not public redistribution or production training data. Production original characters and assets need rights independently confirmed. Licenses for actual selected MakeHuman and ICT sources and source hashes are in licenses/.

## Archived project resources (not duplicated in this compact package)

All these original packages still exist in the owner's file space. If you need the full production code, request the relevant archive from the owner instead of guessing or starting a duplicate implementation.

- HumanStudio_P23R_Batch5_Blender_INTERNAL.zip: full legacy integrated Blender engineering state, frozen Human Studio Core (body, materials, head and neck), body 43,642 vertices and current V2 head. This state is not the target head appearance.
- HumanStudio_P23R_Batch5_R1_Editor_Portable_INTERNAL.zip: standalone runtime editor integrated state.
- HumanStudio_R1_Batch3_Native_Runtime_INTERNAL.zip and HumanStudio_R1_Batch3_Review_Reports.zip: native JS morph engine and regression evidence.
- HumanStudio_R0_Humanoit_Research_Complete.zip and HumanStudio_R0_Humanoit_Audit_Reports.zip: source, audit, coupling and POCs.
- HumanStudio_R3_V3_Dual_Identity_Research_INTERNAL.zip, HumanStudio_R3_V3R_Craniofacial_Research_INTERNAL.zip, HumanStudio_R3_V4_Four_Source_Identity_Research_INTERNAL.zip, HumanStudio_R3_V5A_Four_Source_ReTopology_RESEARCH_INTERNAL.zip, HumanStudio_R3_V6_Inverse_Face_Experiment_INTERNAL.zip and HumanStudio_R3_V7_Source_Type_Lab_Research_INTERNAL.zip: rejected research history. Do not reuse as production assets.
- HumanStudio_R3R_Asset_Audit_and_Transfer_RESEARCH_INTERNAL.zip: licensing research and negative real-source-morph migration experiment (35 states).
- HumanStudio_R3I_Native_ReverseFit_RESEARCH_INTERNAL.zip (187 MB): complete latest reverse fit archive, all original data, evaluation scripts, actual Blender research files and all rendered states. This handoff is intentionally reduced from it.
- Original complete textured benchmark GLBs: Gold 20261222225119_04455014.glb; SilverShort 20261222230633_cdcd8bc4.glb; SilverLong 20261222225115_24bc56c9.glb; PurpleBlue 20261222230518_2120f036.glb. The first exact scan geometry is included here without colors/textures, and the other three are observed skin patches only, to keep this package compact. Ask for complete sources only if needed in the later multi-identity stage.
