/** Human Studio R4 tissue layer for the standalone runtime. Same order and same numbers as tissue/layer.py.
 *
 *   const body   = await createBodyRuntime(readBody);            // the existing, unchanged R1 runtime
 *   const tissue = await loadTissue(readBundle);                 // readBundle(name) -> ArrayBuffer | Uint8Array
 *   const rt     = createTissueRuntime(body, tissue);
 *   const {v, h} = rt.deform({height: .3}, {muscle_deltoid: .6, fat_abdomen: .4});
 *
 *   const w      = rt.detailWeight({muscle_abdominal: .8, definition: .6});   // per vertex, null when the fine lines are off
 *
 * Main sliders: body_fat, body_fat_place, body_muscle, body_muscle_place. Areas act on each other (R4.4); plain: 1 switches that off.
 * edges: transitions of the body sliders (R4.5). -1 = as they are, 0 = smooth where muscle or fat is used, 1 = smooth everywhere.
 * breast_size: -1 smallest, 0 follows the fat of the chest, 1 largest. breast_fixed: 1 stops the following.
 * bust: 0..1 grows round breasts, bust_lift: -1 hangs, 1 lifted, bust_close: 0..1 together.
 * head_follow: 0..1, the neck and its rim get fuller with body fat. Only for a head that takes the same movement, see neckWeights.
 * model_figure: 0..1, leads the default body to the proportions of a fashion model. Everything else works on top.
 *
 * The fine lines are a height map: normal or bump strength = map height * w. Files and scale: manifest.detail.
 * Static shapes only. No solver, no rig. With all tissue controls at zero the body result is returned unchanged. */
const FORMAT = 'humanstudio.tissue.r4';
const u8 = b => b instanceof ArrayBuffer ? new Uint8Array(b) : new Uint8Array(b.buffer, b.byteOffset, b.byteLength);
async function sha256(b) {
  if (!globalThis.crypto?.subtle) throw Error('Tissue data check needs Web Crypto');
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', b)), x => x.toString(16).padStart(2, '0')).join('');
}

/** Controls that have no shape of their own name. */
const SIZES = ['breast_size', 'bust', 'bust_lift', 'bust_close'];
export async function loadTissue(read) {
  const m = JSON.parse(new TextDecoder().decode(u8(await read('tissue-bundle.json'))));
  if (m.format !== FORMAT) throw Error('Not a tissue bundle: ' + m.format);
  const bin = {};
  for (const [name, f] of Object.entries(m.files)) {
    const b = u8(await read(name));
    if (b.byteLength !== f.bytes || await sha256(b) !== f.sha256) throw Error('Tissue file damaged: ' + name);
    bin[name] = b.slice().buffer;                                             // own, aligned copy
  }
  const block = (file, r, width = 1) => ({index: new Uint16Array(bin[file], r.idx, r.n), value: new Float32Array(bin[file], r.val, r.val === bin[file].byteLength ? 0 : r.n * width)});
  const shapes = {};
  for (const [k, r] of Object.entries(m.shapes)) {
    if (k === 'guard_inner_thigh') continue;
    const [name, part] = k.split('.'); (shapes[name] ??= {})[part] = block('tissue-shapes.bin', r, 3);
  }
  const detail = Object.fromEntries(Object.entries(m.detail?.areas ?? {}).map(([k, r]) => [k, block('tissue-detail.bin', r)]));
  const cover = Object.fromEntries([['coupling', m.coupling.correctives], ['correctives', m.correct.shapes], ['breast', m.breast.shapes], ['bust', m.bust?.shapes ?? {}], ['neck', m.neck.shapes], ['model', m.model.shapes]].flatMap(([f, t]) => Object.entries(t).map(([k, r]) => [k, block(`tissue-${f}.bin`, r, 3)])));
  const rings = Object.entries(m.coupling.frame.rings).map(([name, r]) => ({name, axes: [0, 1, 2].filter(a => a !== r.axis), index: Uint32Array.from(r.vertices), radius: r.radius}));
  const g = m.shapes.guard_inner_thigh, guard = new Uint16Array(bin['tissue-shapes.bin'], g.idx, g.n);
  /** One field as a dense Float32Array, for heat maps, masks and later solvers. */
  const field = name => {
    const r = m.fields[name]; if (!r) throw Error('Unknown tissue field: ' + name);
    const {index, value} = block('tissue-fields.bin', r), out = new Float32Array(m.vertexCount);
    for (let i = 0; i < index.length; i++) out[index[i]] = value[i];
    return out;
  };
  const ids = name => {
    const r = m.ids[name]; if (!r) throw Error('Unknown id map: ' + name);
    return {names: r.names, value: new Int16Array(bin['tissue-ids.bin'], r.order * m.vertexCount * 2, m.vertexCount)};
  };
  return Object.freeze({manifest: m, controls: m.controls, bases: Object.keys(m.controls).filter(k => !m.controls[k].parent && ['muscle', 'fat', 'detail', 'breast'].includes(m.controls[k].tissue)), coupling: m.coupling, cover, rings, shapes, detail, guard, field, ids, fieldNames: Object.keys(m.fields)});
}

/** What the main sliders give each area. Same rule as TissueData._main in tissue/layer.py. */
function mainShare(coupling, p) {
  const out = {}, hold = (x, lo, hi) => Math.min(hi, Math.max(lo, x));
  for (const c of Object.values(coupling.main)) {
    const m = p[c.amount] ?? 0, q = p[c.pattern] ?? 0, share = Object.entries(q > 0 ? c.share_plus : c.share_minus), [lo, hi] = c.range;
    if (!q || !(m + 1)) { if (m) for (const [k] of share) out[k] = m; continue; }
    const e = share.map(([k, x]) => [k, m + Math.abs(q) * (x - 1) * (m + 1) / 2]), mass = (k, a) => c.kg[k][0] * Math.min(a, 0) + c.kg[k][1] * hold(a, 0, 1) + c.kg[k][2] * Math.max(a - 1, 0);
    let want = 0, u = -c.shift, w = c.shift; for (const [k] of e) want += mass(k, m);
    for (let i = 0; i < 40; i++) { const t = (u + w) / 2; let sum = 0; for (const [k, x] of e) sum += mass(k, hold(x + t, lo, hi)); if (sum < want) u = t; else w = t; }
    for (const [k, x] of e) out[k] = x + (u + w) / 2;
  }
  return out;
}

/** Fat does not stop at a border: beyond a free difference the leaner neighbour is lifted and the fuller one gives a little. */
function link(c, act, on) {
  if (!(on > 0) || ![...act.keys()].some(k => k.startsWith('fat_'))) return act;
  const out = new Map(act);
  for (const s of 'lr') {
    const up = {}, down = {}, at = k => act.get(k + '_' + s) ?? 0;
    for (const [a, b, w] of c.pairs) {
      const x = at(a), y = at(b), hi = x > y ? a : b, lo = x > y ? b : a; let d = Math.abs(x - y) - c.free;
      if (d > 0) { d = on * w * d * d / (d + c.soft); up[lo] = Math.max(up[lo] ?? 0, c.lift * d); down[hi] = Math.max(down[hi] ?? 0, c.give * d); }
    }
    for (const k of new Set([...Object.keys(up), ...Object.keys(down)])) out.set(k + '_' + s, at(k) + (up[k] ?? 0) - (down[k] ?? 0));
  }
  return out;
}

export function resolve(tissue, values = {}) {
  const p = {};
  for (const [k, a] of Object.entries(values)) {
    if (!Object.hasOwn(tissue.controls, k)) throw Error(k + ': unknown tissue control');
    const [lo, hi] = tissue.controls[k].hard;
    if (typeof a !== 'number' || !Number.isFinite(a) || a < lo - 1e-9 || a > hi + 1e-9) throw Error(`${k}: outside [${lo}, ${hi}]`);
    p[k] = Math.min(hi, Math.max(lo, a));
  }
  const act = new Map(), main = mainShare(tissue.coupling, p);
  for (const b of tissue.bases) for (const s of 'lr') {
    const e = (p[b] ?? 0) + (p[b + '_' + s] ?? 0);
    const [lo, hi] = tissue.controls[b].hard;
    if (e > hi + 1e-6 || e < lo - 1e-6) throw Error(`${b}: shared value plus ${s === 'l' ? 'left' : 'right'} offset is ${e.toFixed(2)}, outside [${lo}, ${hi}]`);
    const x = Math.min(hi, Math.max(lo, e + (main[b] ?? 0))); if (x) act.set(b + '_' + s, x);
  }
  return [...link(tissue.coupling.link, act, 1 - (p.plain ?? 0))].filter(([, x]) => x).map(([k, value]) => ({base: k.slice(0, -2), side: k.slice(-1), value}));
}

/** Weights of the soft and the heavy stage of neck and face. Same rule as TissueData.neck_weights in tissue/layer.py. */
export function neckWeights(tissue, values = {}, act = null) {
  const a = values.head_follow ?? 0, c = tissue.manifest.neck; if (!a) return [0, 0];
  const at = new Map((act ?? resolve(tissue, values)).map(x => [x.base + '_' + x.side, x.value])); let f = 0;
  for (const k of c.by) for (const s of 'lr') f += at.get(k + '_' + s) ?? 0; f /= 2 * c.by.length;
  return [a * (c.lean * Math.min(f, 0) + Math.min(Math.max(f, 0), 1)), a * Math.max(f - 1, 0)];
}

export function createTissueRuntime(body, tissue) {
  const canon = body.canonical(), base = canon.v, tri = canon.triangles, rim = canon.bodyRim, n = tissue.manifest.vertexCount;
  if (base.length !== n * 3) throw Error('Tissue data belongs to another mesh');
  const ready = (async () => {                                                // full identity check against the loaded mesh
    const c = canon.faceCounts, f = canon.cornerIndices, a = new Int32Array(c.length + f.length); a.set(c); a.set(f, c.length);
    if (await sha256(new Uint8Array(a.buffer)) !== tissue.manifest.topologySha256) throw Error('Tissue data belongs to another topology');
    if (await sha256(new Uint8Array(Float32Array.from(base).buffer)) !== tissue.manifest.pointsSha256) throw Error('Tissue data was built on another default body');
    return true;
  })();
  ready.catch(() => {});
  /** Size of the frame at each ring, 1 = default body. */
  function frame(v, on) {
    const [lo, hi] = tissue.coupling.frame.limits, out = {};
    for (const {name, axes: [a, b], index, radius} of tissue.rings) {
      let p = 0, q = 0, r = 0; for (const i of index) { p += v[3 * i + a]; q += v[3 * i + b]; } p /= index.length; q /= index.length;
      for (const i of index) r += Math.sqrt((v[3 * i + a] - p) ** 2 + (v[3 * i + b] - q) ** 2);
      out[name] = 1 + on * (Math.min(hi, Math.max(lo, r / index.length / radius)) - 1);
    }
    return (b, s) => { const k = tissue.coupling.frame.of[b]; return out[k] ?? out[k + '_' + s] ?? 1; };
  }
  /** Weights of the corrective shapes: covered edges of the body sliders, and bridges between full and lean areas. */
  function correctives(amount, params, on, edges, tissueOnly) {
    const at = (k, s) => amount.get(k + '_' + s) ?? 0, c = tissue.coupling.covered, b = tissue.coupling.bridge, out = {}, f = on ? Math.min(1, Math.max(0, (at(c.by, 'l') + at(c.by, 'r')) / 2)) : 0;
    if (f) for (const k of c.sliders) if (params[k]) out[k] = on * f * params[k];
    if (on) for (const [n, q] of Object.entries(b.shapes)) for (const s of 'lr') for (const [stage, lo] of [['', 0], ['_heavy', 1]]) {
      const part = k => Math.min(1, Math.max(0, at(k, s) - lo)); let d = 0; for (const k of q.full) d += part(k); d = d / q.full.length - part(q.lean);
      if (d > 0) out[n + stage + '_' + s] = on * d * d / (d + b.soft);
    }
    const r = tissue.manifest.correct, h = r.hip; on *= Math.min(1, 1 + edges); if (!on) return out;
    for (const s of 'lr') { const w = Math.min(1, (at(h.by, s) - h.start) / (h.end - h.start)); if (w > 0) out['hip_line_' + s] = on * h.top * w; }
    if (tissueOnly) return out;
    const much = (a, s) => Math.max(...r.areas[a].map(k => Math.abs(at(k, s)))), full = a => { const x = Math.min(1, a / r.full_at); return x * (2 - x); }, there = {};
    for (const a of Object.keys(r.areas)) if (r.split.includes(a)) for (const s of 'lr') there[a + '_' + s] = full(much(a, s)); else there[a] = full((much(a, 'l') + much(a, 'r')) / 2);
    for (const k of r.edges) {
      const j = k.indexOf('.'), slider = k.slice(0, j), area = k.slice(j + 1), w = Math.max(there[area], edges) - (area === 'waist' && c.sliders.includes(slider) && Object.values(params).length ? f : 0);
      if (w > 0 && params[slider]) out[k] = on * w * params[slider];
    }
    return out;
  }
  const idle = (values, params) => !resolve(tissue, values).length && !(values.edges > 0 && Object.values(params).some(x => x)) && !values.model_figure;
  /** Weights of the breast shapes: size from the fat of the chest, moved towards the smallest or largest size by the control. */
  function breasts(amount, follow, size) {
    const c = tissue.manifest.breast, g = c.follow, [lo, hi] = c.limits, out = {};
    for (const s of 'lr') {
      const f = amount.get(c.by + '_' + s) ?? 0, e = amount.get('breast_size_' + s) ?? 0;
      let a = follow * (g.lean * Math.min(f, 0) + g.soft * Math.min(Math.max(f, 0), 1) + g.heavy * Math.max(f - 1, 0)); a += e * (e > 0 ? hi + c.room * Math.max(f, 0) - a : a - lo);
      const k = size(c.by, s), B = tissue.manifest.bust, u = amount.get('bust_' + s) ?? 0;
      if (B) { if (a > 0 && u) a *= 1 - (1 - B.old_size_left) * u; for (const [n, w] of bust(B.levels, u, amount.get('bust_lift_' + s) ?? 0, amount.get('bust_close_' + s) ?? 0, s)) out[n] = k * w; }
      for (const [n, w] of [['small', -Math.min(a, 0)], ['full', Math.min(Math.max(a, 0), 1)], ['heavy', Math.max(a - 1, 0)]]) if (w > 0) out[`breast_${n}_${s}`] = k * w;
    }
    return out;
  }
  /** Weights of the grown breasts: straight lines between the sizes, and at every size its own way to lift, to hang and to come together. */
  function bust(n, size, lift, close, s) {
    const x = size * n, i = Math.min(Math.floor(x), n - 1), part = [[i, 1 - (x - i)], [i + 1, x - i]], out = [];
    for (const [j, w] of part) if (j && w) out.push([`bust_${j}_${s}`, w]);
    for (const [name, a] of [['lift', Math.max(lift, 0)], ['hang', Math.max(-lift, 0)], ['close', close]]) if (a) for (const [j, w] of part) if (w) out.push([`bust_${name}_${j}_${s}`, a * w]);
    return out;
  }
  /** tissueOnly leaves out the shapes that only fair the body itself, used for the mass of muscle and fat. */
  function apply(v, values, params = {}, tissueOnly = false) {
    const every = resolve(tissue, values), act = every.filter(a => tissue.shapes[a.base + '_' + a.side] || SIZES.includes(a.base)); if (!act.length && idle(values, params)) return v;
    const D = new Float64Array(n * 3), amount = new Map(act.map(a => [a.base + '_' + a.side, a.value])), on = 1 - (values.plain ?? 0), size = on ? frame(v, on) : () => 1;
    for (const {base: b, side, value: a} of act) {
      if (SIZES.includes(b)) continue;
      const g = size(b, side);
      const z = tissue.shapes[b + '_' + side], c = tissue.controls[b], {index, value: d} = a < 0 ? z.neg : z.pos;
      const fat = a > 0 && c.covered_by ? Math.min(1, Math.max(0, amount.get(c.covered_by + '_' + side) ?? 0)) : 0, x = (c.beyond ? Math.min(a, 1) : a) * g;
      if (a < 0) for (let i = 0; i < index.length; i++) { const o = index[i] * 3; for (let j = 0; j < 3; j++) D[o + j] += -a * g * d[3 * i + j]; }
      else if (fat > 0 && z.soft) { const s = z.soft.value, w = c.cover_share * fat; for (let i = 0; i < index.length; i++) { const o = index[i] * 3; for (let j = 0; j < 3; j++) { const e = d[3 * i + j]; D[o + j] += a * g * (e + w * (s[3 * i + j] - e)); } } }
      else for (let i = 0; i < index.length; i++) { const o = index[i] * 3; for (let j = 0; j < 3; j++) D[o + j] += x * d[3 * i + j]; }
      if (a > 1 && c.beyond) { const {index, value} = tissue.shapes[c.beyond + '_' + side].pos; for (let i = 0; i < index.length; i++) { const o = index[i] * 3; for (let j = 0; j < 3; j++) D[o + j] += (a - 1) * g * value[3 * i + j]; } }
    }
    const fresh = 1 - (values.breast_fixed ?? 0), C = correctives(amount, params, on, tissueOnly ? 0 : values.edges ?? 0, tissueOnly);
    if (fresh) for (const k of tissue.manifest.breast.knots) if (k in C) C['knot.' + k] = fresh * C[k];
    for (const [k, w] of Object.entries({...C, ...breasts(amount, on * fresh, size)})) { const {index, value} = tissue.cover[k]; for (let i = 0; i < index.length; i++) { const o = index[i] * 3; for (let j = 0; j < 3; j++) D[o + j] += w * value[3 * i + j]; } }
    const q = new Float64Array(n * 3); for (let i = 0; i < q.length; i++) q[i] = v[i] + D[i];
    const margin = tissue.manifest.guard.margin;                              // thighs press together, they do not cross
    for (const g of tissue.guard) {
      const s = Math.sign(base[3 * g]), a = s * v[3 * g], i = a - s * q[3 * g];
      if (i > 0) { const r = Math.max(a - margin, 1e-5); q[3 * g] = s * (a - i / (1 + (i / r) ** 4) ** .25); }
    }
    for (const r of rim) for (let j = 0; j < 3; j++) q[3 * r + j] = v[3 * r + j];
    const [soft, heavy] = neckWeights(tissue, values, every);
    for (const [k, w] of [['neck_soft', soft], ['neck_heavy', heavy], ['model_figure', tissueOnly ? 0 : values.model_figure ?? 0]]) if (w) { const {index, value} = tissue.cover[k]; for (let i = 0; i < index.length; i++) { const o = index[i] * 3; for (let j = 0; j < 3; j++) q[o + j] += w * value[3 * i + j]; } }
    return q;
  }
  /** How visible the fine lines are at each vertex, 0..1. More muscle shows more, fat hides it. Same rule as tissue/layer.py. */
  function detailWeight(values = {}) {
    const amount = new Map(resolve(tissue, values).map(a => [a.base + '_' + a.side, a.value])), d = amount.get('definition_l') ?? 0; if (!(d > 0)) return null;
    const r = tissue.manifest.detail.weight, num = new Float64Array(n), den = new Float64Array(n), kind = t => tissue.bases.filter(b => tissue.controls[b].tissue === t), fats = kind('fat');
    for (const s of 'lr') {
      let mean = 0; for (const k of fats) mean += Math.min(1, Math.max(amount.get(k + '_' + s) ?? 0, 0)); mean /= fats.length;
      for (const b of kind('muscle')) {
        const z = tissue.detail[b + '_' + s]; if (!z) continue;
        const m = amount.get(b + '_' + s) ?? 0, f = Math.min(1, Math.max(amount.get(tissue.controls[b].covered_by + '_' + s) ?? 0, .8 * mean, 0)), a = d * (m >= 0 ? r.base + (1 - r.base) * m ** r.power : r.base * (1 + m)) * (1 - f) ** 2;
        for (let i = 0; i < z.index.length; i++) { num[z.index[i]] += z.value[i] * a; den[z.index[i]] += z.value[i]; }
      }
    }
    return num.map((x, i) => x / Math.max(den[i], 1e-6) * Math.min(den[i], 1));
  }
  const volume = w => {                                                       // measured from the middle of the neck rim, so the open neck counts zero
    const o = [0, 0, 0]; for (const r of rim) for (let j = 0; j < 3; j++) o[j] += w[3 * r + j] / rim.length;
    const v = Float64Array.from(w, (x, i) => x - o[i % 3]); let V = 0;
    for (let t = 0; t < tri.length; t += 3) { const a = tri[t] * 3, b = tri[t + 1] * 3, c = tri[t + 2] * 3; V += v[a] * (v[b + 1] * v[c + 2] - v[b + 2] * v[c + 1]) + v[a + 1] * (v[b + 2] * v[c] - v[b] * v[c + 2]) + v[a + 2] * (v[b] * v[c + 1] - v[b + 1] * v[c]); }
    return V / 6;
  };
  function deform(params = {}, values = {}) { const {v, h} = body.deform(params); return {v: apply(v, values, params), h}; }
  /** Volume (cm3) and mass (kg) added by muscle and by fat, each measured alone on the same body. weight_kg estimates the whole figure. */
  function composition(params = {}, values = {}) {
    const {v} = body.deform(params), V = volume(v), out = {};
    for (const kind of ['muscle', 'fat']) { const part = Object.fromEntries(Object.entries(values).filter(([k]) => [kind, 'main_' + kind, 'switch', kind === 'fat' ? 'breast' : ''].includes(tissue.controls[k].tissue))); const d = resolve(tissue, part).length ? (volume(apply(v, part, params, true)) - V) * 1e6 : 0; out[kind + '_cm3'] = d; out[kind + '_kg'] = d * tissue.manifest.density[kind] * 1e-3; }
    out.added_kg = out.muscle_kg + out.fat_kg; out.weight_kg = (V * 1e3 + tissue.coupling.mass.head_litres) * tissue.manifest.density.body + out.added_kg; return out;
  }
  return Object.freeze({ready, deform, apply, composition, detailWeight, neckWeights: values => neckWeights(tissue, values), tissue});
}
