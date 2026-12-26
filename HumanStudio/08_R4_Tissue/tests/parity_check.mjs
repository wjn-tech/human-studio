/** Compare the JavaScript tissue runtime with the Python reference.   node tests/parity_check.mjs REF_FOLDER [REPORT.json] */
import {readFile, open, writeFile} from 'node:fs/promises';
import {dirname, resolve, join} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
const here = dirname(fileURLToPath(import.meta.url)), root = resolve(here, '..');
const R1 = resolve(root, '../04_Runtime_Editor/HumanStudio_P23R_Batch5_R1_Editor_Portable_INTERNAL/R1_Batch3');
const {createBodyRuntime} = await import(pathToFileURL(join(R1, 'runtime/body-runtime.mjs')).href);
const {loadTissue, createTissueRuntime} = await import(pathToFileURL(join(root, 'runtime/tissue-runtime.mjs')).href);
const ref = process.argv[2], rows = JSON.parse(await readFile(join(ref, 'states.json'), 'utf8'));
const body = await createBodyRuntime(async p => readFile(join(R1, p)), {cacheSize: 2});
const tissue = await loadTissue(async p => readFile(join(root, 'runtime/bundle', p)));
const rt = createTissueRuntime(body, tissue); await rt.ready;
const f = await open(join(ref, 'positions.f64')), g = await open(join(ref, 'detail.f64')), wbuf = Buffer.alloc(tissue.manifest.vertexCount * 8), N = tissue.manifest.vertexCount * 3, buf = Buffer.alloc(N * 8);
let worst = 0, worstMass = 0, worstDetail = 0, detailStates = 0, detailWrong = 0, ms = 0; const list = [];
for (const [k, r] of rows.entries()) {
  await f.read(buf, 0, buf.length, k * buf.length); const want = new Float64Array(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length));
  const t = performance.now(), {v, h} = rt.deform(r.sliders, r.tissue); ms += performance.now() - t; let e = Math.abs(h - r.h);
  for (let i = 0; i < N; i++) e = Math.max(e, Math.abs(v[i] - want[i]));
  await g.read(wbuf, 0, wbuf.length, k * wbuf.length); const ww = new Float64Array(wbuf.buffer.slice(wbuf.byteOffset, wbuf.byteOffset + wbuf.length)), got = rt.detailWeight(r.tissue);
  if ((got !== null) !== r.detail) detailWrong++; if (got) { detailStates++; for (let i = 0; i < got.length; i++) worstDetail = Math.max(worstDetail, Math.abs(got[i] - ww[i])); }
  const c = rt.composition(r.sliders, r.tissue); worstMass = Math.max(worstMass, Math.abs(c.added_kg - r.composition.added_kg), Math.abs(c.weight_kg - r.composition.weight_kg)); worst = Math.max(worst, e); list.push(e);
}
await f.close(); await g.close();
const neutral = rt.deform({}, {}).v, plain = body.deform({}).v, same = neutral.every((x, i) => x === plain[i]);
let refused = 0; for (const bad of [{nope: 1}, {fat_abdomen: 2.1}, {fat_abdomen: 1.8, fat_abdomen_l: .5}, {muscle_calf: 1.1}, {fat_abdomen: NaN}, {definition: -.2}, {repair_master: 1.1}, {toString: .1}, {body_fat: 2.1}, {plain: -.1}, {edges: 1.1}, {breast_size: 1.2}, {breast_size: .8, breast_size_l: .5}, {head_follow: 1.1}, {model_figure: -.1}]) { try { rt.deform({}, bad); } catch { refused++; } }
const damaged = await loadTissue(async p => { const b = Buffer.from(await readFile(join(root, 'runtime/bundle', p))); if (p === 'tissue-shapes.bin') b[1000] ^= 1; return b; }).then(() => false, () => true);
const report = {states: rows.length, vertices: N / 3, max_position_difference_m: worst, max_mass_difference_kg: worstMass, max_definition_weight_difference: worstDetail, definition_states: detailStates, neutral_identical: same, bad_input_refused: `${refused} of 15`, damaged_file_refused: damaged, mean_ms_per_state_body_plus_tissue: +(ms / rows.length).toFixed(2), pass: worst < 1e-8 && worstMass < 1e-6 && same && refused === 15 && worstDetail < 1e-7 && !detailWrong && damaged};
console.log(report); if (process.argv[3]) await writeFile(process.argv[3], JSON.stringify(report, null, 1) + '\n'); process.exit(report.pass ? 0 : 1);
