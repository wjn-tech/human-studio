# Audit of optional upstream sparse morph kernel

- Origin: https://github.com/azakhary/humanoit/blob/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4/src/character/morph.js
- Version: Humanoit 1.2.0, commit `7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4`.
- This directory contains exact public raw files retrieved from the pinned GitHub commit. SHA-256 values verified against archived `HumanStudio_R1/research/R0/Humanoit_Public_Source_Manifest.json`:
  - morph.js: 680 bytes, `4383aaadfcf4c7df8fe7ea5ac46e17c8d1d9574e211a92da6ffd7f83ee80247f`
  - LICENSE: 1099 bytes, `9383f48cce69ddbcb58f54a24a61bb4b6a9602b239a4b60c7ef98a276a7b7a5e`
- Classification A for this standalone original-code kernel only (MIT). Keep complete license beside copies or substantial portions, including adapted output. No claim over Humanoit artwork, body/head model, DNA, morph assets, private student calibration, weights, or training data. None retrieved.
- Algorithm: per-vertex sparse CSR-style channels and 3-vector weights; no imports or side effects apart from writing supplied destination. `Math.fround` explicitly rounds each weighted product and addition to Float32. Its native accuracy/semantics differ from NumPy's Float64 additive computation and subsequent ordered anatomical/tissue/constraint transforms. This kernel alone does not implement the full Human Studio engine, nonlinear correction, physical targets, attachment synchronization or measurement.
- Exact public file is included as an independent provenance/comparison artifact, not asserted to be the production runtime. Production runtime reuse must carry source/notice and be tested with Human Studio authored arrays. A precision-preserving port can implement the public algorithm independently in Float64 if needed; state that it is adapted and not bit-identical to upstream.
