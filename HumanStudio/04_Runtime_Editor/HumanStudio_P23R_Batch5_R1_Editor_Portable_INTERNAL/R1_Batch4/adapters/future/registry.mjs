// R1 Batch 4: versioned capability contracts, not implementations.
// No private runtime, model, solver or network dependency.
export const API_VERSION='1.0.0'
export const COORDINATE=Object.freeze({up:'Z',forward:'-Y',handedness:'right'})
const make=(id,interfaces,requires,evidence,blockers,request,output)=>Object.freeze({
 id,version:API_VERSION,status:'INTERFACE_ONLY',implemented:false,productionReady:false,
 interfaces:Object.freeze(interfaces),requires:Object.freeze(requires),priorEvidence:Object.freeze(evidence),
 blockers:Object.freeze(blockers),request,output
})
export const CAPABILITIES=Object.freeze({
 'face.sculpt':make('face.sculpt',['head.regions.interface.v2','head.landmarks.interface.v2'],['head.canonical.v2'],
 {test:4,status:'PASS_ADAPTED_ALGORITHM',scope:'R0 original createSculpt factor/solve on HS V2 with synthetic local basis; no native PCA/identity model'},
 ['V2 landmarks and region fields not approved','native readHead fixed HEAD=24049 and 22 regional models','no reviewed HS face basis or identity/expressions'],
 'head reference + semantic region ID + sparse vertex displacement records in m + request mode=preview',
 'Topology-preserving shape preview with full source reference, finite deltas, unchanged UV/connectivity; no canonical overwrite'),
 'face.landmark.edit':make('face.landmark.edit',['head.landmarks.interface.v2','head.regions.interface.v2'],['head.canonical.v2'],
 {test:4,status:'PASS_ADAPTED_ALGORITHM',scope:'3 HS-specific surface landmarks; 0.000996–0.001100mm residual in synthetic basis, pinned neck unchanged'},
 ['No accepted full landmark atlas/semantic region data','R0 native conform rejected source template units/vertex count','no production identity rig'],
 'head reference + named topology-bound surface anchors + world-metre targets',
 'Read-only source plus preview displacement and residual; same canonical topology'),
 'eye.eyelid.follow':make('eye.eyelid.follow',['eye.v2.interface','head.landmarks.interface.v2'],['head.canonical.v2'],
 {test:5,status:'PARTIAL_PASS_SURFACE_FOLLOWER',scope:'R0 ordered 27-point eyelid surface curves; neutral seam 0mm; provisional globe shift response 0.058779mm; closure remains >4mm'},
 ['V2 true eye/globe/rotation center and accepted eyelid arcs not integrated','provisional old eyes and review caps are not V2 anatomical eyes','native fitEyes requires fixed head/eye/lid IDs','no signed-contact/rotation/closure certification'],
 'head reference + side + ordered upper/lower outer and inner anchored arrays + provisional globe center/radius (m)',
 'Independent derived eyelid shell/tear surface preview, with source references; no replacement of approved head'),
 'skeleton.convert':make('skeleton.convert',['skeleton.interface.v1','skinning.interface.v1'],['body.canonical.v14','head.canonical.v2'],
 {test:6,status:'PARTIAL_PASS_GAME_RIG_ADAPTER',scope:'R0 original temporary HS rig 57→52 Godot bones, 4-weight conversion, 20deg arm test, geometry indices exact'},
 ['No production skeleton or skin weights','native buildRig/posedRig require epic and fixed 342/870-joint structures','170/294 head/body neck mapping pending','no pose corrective, retargeting or full joint stress test'],
 'body/head references + original local joint hierarchy, rest affine matrices, explicit influence weights + target profile',
 'Independent profile-conversion preview: explicit joint map and skinned surface weights, frozen mesh references'),
 'hair.curves.edit':make('hair.curves.edit',['hair.interface.v1','head.regions.interface.v2'],['head.canonical.v2'],
 {test:7,status:'PASS_MODULE_LEVEL_ACTUAL_HS_HEAD',scope:'R0 actual HS head 480 native guides / 20k followers; max root distance 0.000118mm; 120 finite preview steps'},
 ['No approved scalp/ear/neck region data or exported hair asset','hardcoded head cap, ear bounds, scalp center and follower indices need adapter','researchHair export defaults research-only; provenance review required','no full UI, motion/contact certification'],
 'head reference + original/legal source declaration + anchored guides, stable guide IDs and world-metre xyz curve points',
 'Separate hair guide data, root anchor mapping and preview report; no fixed default head indices'),
 'clothing.pattern.edit':make('clothing.pattern.edit',['clothing.interface.v1'],['body.canonical.v14'],
 {test:8,status:'PARTIAL_PASS_GEOMETRY_NATIVE_SOLVER_BLOCKED',scope:'R0 actual HS body two-panel pattern geometry, pins and seams; no simulation'},
 ['No approved garments or production solver','Humanoit stature/waist nominal-block fit assumptions and fixed cm measurement slot','no dynamic fit/drape verification'],
 'body reference + stable panel IDs + 2D points in m (x-right/y-down) + actual HS waist measurements m',
 'Independent pattern/mesh preview and anchor report; explicitly not clothing simulation'),
 'clothing.seam.edit':make('clothing.seam.edit',['clothing.interface.v1'],['body.canonical.v14'],
 {test:8,status:'PARTIAL_PASS_GEOMETRY_NATIVE_SOLVER_BLOCKED',scope:'R0 two panels; 46 paired seam constraints, 38 pins, max initial gap 2.186mm, topology weld only'},
 ['No dynamic stitched garment or strain validation','garment seam groups are independent of body indices','no verified complex seam/tack/gather production system'],
 'body reference + named 2D panels + directed edge/arc interval pairs + dimensionless strength',
 'Independent seam constraint/particle weld graph; not cloth equilibrium'),
 'cloth.solve':make('cloth.solve',['clothing.interface.v1','physics.interface.v1'],['body.canonical.v14'],
 {test:8,status:'PARTIAL_PASS_GEOMETRY_NATIVE_SOLVER_BLOCKED',scope:'R0 CPU probe exited 1: ModuleNotFoundError: No module named warp'},
 ['NeDO/Warp solver and native dependency licensing not yet verified','no approved collision proxy, solver config, moving contact validation','geometry projection/weld is not simulation'],
 'body reference + independent proxy mesh ref + cloth mesh ref + seam constraints and SI timestep/material coefficients',
 'Separate simulated cloth proxy frame and mapping; no canonical body edits or solver claim'),
 'physics.xpbd.solve':make('physics.xpbd.solve',['physics.interface.v1'],['body.canonical.v14','body.soft_tissue.v01'],
 {test:null,status:'NOT_RUN',scope:'R0 no soft-tissue tetrahedral proxy or XPBD tissue solver; hair-only preview steps are not tissue validation'},
 ['No independent volumetric proxy or approved surface transfer','stiffness/damping/attachment fields are art estimates, not medical','no solver, continuous collision, tissue/cloth coupling or validation'],
 'body reference + tissue field asset ref + independent proxy ref + constraints SI and timestep seconds',
 'Separate proxy state and topology-bound surface displacement preview; not clinical or production solver')
})
export const describeCapability=id=>CAPABILITIES[id]??null
export function listCapabilities(){return Object.values(CAPABILITIES)}
