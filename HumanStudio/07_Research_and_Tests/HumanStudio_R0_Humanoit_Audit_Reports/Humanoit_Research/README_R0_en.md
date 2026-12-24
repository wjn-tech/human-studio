# Human Studio R0 Technical audit and independence POC Delivery

Read first. Humanoit_Architecture_Review.md（General decision-making）；Integration_POC_Report.json（9 Details of the field survey）；Humanoit_License_Audit.json（Asset-level business authorization list）；HumanStudio_Integration_Options.md（Programme A/B/C）。

## Engineering preservation and source code

Study and Human Studio Main project separated. Freezing version is P2.3R Batch2 V10 UV Refined；Original Blend（Information space files Female_Head_Canonical_V2_UV_Refined.blend）and P23M Physical integrity Core INTERNAL.zip I must keep it.。HumanStudio_Frozen_Baseline_R0.json Recording of two separate data space deliveries and actual SHA256；Original Source Mesh/highpoly/Model backup is protected in historical delivery. The study contains only the extracts from the read-only canonical Location, Connection、UV and parameter sampling data for recurrence POC，Non-replacement of assets。R0 Do not automatically add any components to the product。

The complete open source has actually been cloned. humanoit/，commit 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4，Original tree unchanged。Humanoit_Public_Source_Manifest.json Records 2370 Track files, volume、SHA256，Easy to rebuild. Users can use that pinned commit The official warehouse has re-accessed the full public documents; we do not distribute unauthorized photographs./Model/Data or third-party raw package is repackaged as commercial assets. README Project level in place MIT The third-party code used must still be accompanied by the licence and the notice。

Recommendation implemented in a standalone directory：
    git clone https://github.com/azakhary/humanoit.git humanoit
    git -C humanoit checkout 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4
    cd humanoit
    npm ci --ignore-scripts --no-audit --no-fund
    npm run test:public

Native dev It needs legitimate private ownership. runtime，No real failure logs are available or forged in this round logs/dev_missing_pack.log；Public build:web Success. Do not try to solve with unknown sources。

## Re-emergence of autonomous assets POC

poc/assets Independent read-only extracted binary arrays and adapter_manifest.json The necessary map of the skin and preview components included/Parameter Base. The round is back-adapt at the front end localhost 5849：poc/core/index.html, adapter.js, vite.config.mjs。Dependency from already pin of humanoit/node_modules，Start after Linking or Configure This Directory Vite。Actual browser evidence is used locally Chromium + Playwright，capture.mjs to specify which machines are available executablePath。No browser binary or npm Cache。

The following command is executed in the research directory：
    node poc/core/test_morph.mjs
    node poc/core/export_glb.mjs
    blender -b -P poc/core/blender_roundtrip.py

Regeneration of binary data from the original asset: recovery body Core zip And unpressure to poc/assets/retained_body，Again. Blender Point V10 UV Refined Run poc/core/extract_head.py；Python Implementation prepare_body_assets.py。Need browser to show original review eyelashes/Extra execution on eyecaps extract_head_preview.py。This step can only read the source and does not save the original main project。

All the subdirectories. README and JSON Independent reporting face/eye/rig、hair/cloth tests The execution method is only active in the quarantine directory. POC；The source tag and authorization are issued. R0 Audit reports are applicable。

## Delivery structure

- User-specify 10 items .md / .json：Complete technical audit, risk/Topology/Reusable and route, time estimate。
- Runtime_Environment_Report.md / Runtime_Test_Report.json / source manifest / baseline protection。
- Core/Tools List of modules、logs/、Test Script、POC Output static surface GLB/OBJ、Blender Redirection, cut-off, original hair and cutter experiments。
- The full editor of the public original is not active (lack of legitimate private role resources). The adapter is running independently.6，Partially adopted 3；None of them are considered to be accepted or accepted by the official production system.。
