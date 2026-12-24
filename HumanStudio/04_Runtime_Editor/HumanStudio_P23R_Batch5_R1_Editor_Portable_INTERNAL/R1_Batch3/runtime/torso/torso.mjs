// Human Studio native deterministic port of AnatomyFields, Batch 2 local fields and
// corresponding ordered stage transformations. All arrays flattened Float64 xyz in meters.
export const B1_IDS=['body_width','body_depth','torso_length','neck_length','neck_width','neck_depth','shoulder_slope','rib_length','pelvis_depth'];
export const B2_IDS=['bust_upper_fill','bust_lower_fill','waist_width','abdomen_lower','glute_projection','glute_upper_fill'];
export const B1_PAIRS=[
 ['body_width','rib_width',1.50],['body_width','shoulder_width',1.57],['body_width','pelvis_width',1.55],
 ['body_depth','rib_depth',1.48],['body_depth','pelvis_depth',1.46],['neck_width','neck_depth',1.54],
 ['torso_length','neck_length',1.49],['torso_length','height',1.67],['torso_length','rib_length',1.54],
 ['shoulder_slope','neck_length',1.64],['rib_length','rib_depth',1.55],['pelvis_depth','glute_volume',1.63]
];
export const B2_PAIRS=[
 ['bust_upper_fill','bust_lower_fill',1.42],['bust_upper_fill','bust_volume',1.48],['bust_lower_fill','bust_volume',1.44],
 ['bust_upper_fill','rib_depth',1.57],['bust_lower_fill','rib_width',1.56],
 ['waist_width','waist',1.48],['waist_width','body_width',1.56],['waist_width','pelvis_width',1.68],
 ['abdomen_lower','waist',1.60],['abdomen_lower','body_depth',1.48],['abdomen_lower','pelvis_depth',1.60],
 ['glute_projection','glute_upper_fill',1.46],['glute_projection','glute_volume',1.44],['glute_upper_fill','glute_volume',1.49],
 ['glute_projection','pelvis_depth',1.53],['glute_upper_fill','pelvis_width',1.63],['glute_projection','thigh_circ',1.62]
];
export const clip=(x,a,b)=>Math.min(b,Math.max(a,x));
export const ramp=(x,a,b)=>{let t=clip((x-a)/(b-a),0,1);return t*t*t*(10+t*(-15+6*t));};
export const window=(x,a,b,c,d)=>ramp(x,a,b)*(1-ramp(x,c,d));
export const gaussian=(x,c,d)=>Math.exp(-.5*((x-c)/d)**2);
const get=(p,k)=>p[k]??0;
export function buildTorso(base) {
 const n=base.length/3;
 const fieldNames=['floor','torso','tlen','necklen','neckcross','slope','ribwin','ribdist','pelvis'];
 const frames=Object.fromEntries(fieldNames.map(k=>[k,new Float64Array(n)]));
 const local=Object.fromEntries(B2_IDS.map(k=>[k,new Float64Array(base.length)]));
 const rounded={glute_projection:new Float64Array(base.length),bust_lower_fill:new Float64Array(base.length)};
 let maxProjection=0,maxFill=0;
 for(let i=0;i<n;i++){
  const j=3*i,x=base[j],y=base[j+1],z=base[j+2],ax=Math.abs(x),sy=Math.sign(x);
  frames.floor[i]=z<.035?1:0;
  frames.torso[i]=window(z,.675,.948,1.337,1.453)*(1-ramp(ax,.132,.262));
  frames.tlen[i]=(ax>.29&&z>1.245)?1:ramp(z,.955,1.392);
  frames.necklen[i]=ramp(z,1.401,1.477)*(1-ramp(ax,.059,.100));
  frames.neckcross[i]=window(z,1.404,1.449,1.468,1.488)*(1-ramp(ax,.047,.101));
  frames.slope[i]=(ax>.29&&z>1.245)?1:ramp(ax,.056,.238)*window(z,1.254,1.324,1.443,1.475);
  frames.ribwin[i]=window(z,1.115,1.186,1.323,1.381)*(1-ramp(ax,.144,.227));
  frames.ribdist[i]=clip((z-1.253)/.071,-1.45,1.45);
  frames.pelvis[i]=window(z,.730,.841,.961,1.066);

  const flank=ramp(ax,.021,.086)*window(z,1.033,1.129,1.158,1.226);
  local.waist_width[j]=.0062*sy*flank;
  const yc=y+.0365;
  const face=(1-ramp(ax,.037,.089))*window(z,1.072,1.132,1.157,1.217);
  local.waist_width[j+1]=-.00125*clip(yc/.055,-1,1)*face;
  const anatomy=window(z,1.005,1.048,1.070,1.113);
  const anterior=1-ramp(y,-.078,-.030),center=1-ramp(ax,.036,.106);
  local.abdomen_lower[j+1]=-.0055*anatomy*anterior*center;

  const ab=Math.sqrt(x*x+.005**2);
  const ant=(1-ramp(y,-.088,-.030))*(1-ramp(ab,.107,.147));
  const sternum=.26+.74*ramp(ab,.006,.050);
  const upper=1-ramp(((ab-.067)/.081)**2+((z-1.306)/.056)**2,.035,1);
  const lower=1-ramp(((ab-.070)/.076)**2+((z-(1.273+.006*((ab-.070)/.072)**2))/.047)**2,.04,1);
  const lowerGate=ramp(z,1.221,1.260),topGate=1-ramp(z,1.329,1.369);
  const H=upper*ant*sternum*topGate,L=lower*ant*sternum*lowerGate;
  const fb=ramp(ab,.039,.100);
  local.bust_upper_fill.set([.0014*sy*fb*H,-.0068*H+.0009*L,.0012*H],j);
  local.bust_lower_fill.set([.0020*sy*fb*L,-.0085*L+.0012*H,-.0017*L],j);

  const side=window(ax,.012,.041,.111,.161),posterior=ramp(y,.047,.085);
  const vertical=window(z,.824,.857,1.001,1.040),active=side*posterior*vertical;
  const main=gaussian(z,.932,.033)*gaussian(ax,.084,.035);
  const skirt=((.84*gaussian(z,.865,.020))**4+(.69*gaussian(z,1.004,.022))**4+(.81*gaussian(ax,.132,.017))**4)**.25;
  const projection=active*(main-.72*skirt),fill=active*gaussian(ax,.084,.044)*(gaussian(z,.991,.024)-1.05*gaussian(z,.879,.021));
  local.glute_projection[j+1]=projection; maxProjection=Math.max(maxProjection,Math.abs(projection));
  local.glute_upper_fill[j+1]=fill; maxFill=Math.max(maxFill,Math.abs(fill));

  const ar=Math.sqrt(x*x+.004**2);
  const shape=window(ar,.012,.042,.113,.161)*ramp(y,.049,.099)*window(z,.832,.891,.957,1.026);
  rounded.glute_projection[j+1]=-.0043*shape;
  const start=ramp(z,1.226,1.258);
  const ellipse=(1-ramp(((ar-.066)/.083)**2+((z-1.287)/.079)**2,.05,1.33))*start*(1-ramp(y,-.085,-.040))*(.58+.42*ramp(ar,.006,.052))*(1-ramp(z,1.327,1.367));
  rounded.bust_lower_fill[j+1]=.0074*ellipse;
  rounded.bust_lower_fill[j+2]=.00095*ellipse;
 }
 for(let i=1;i<base.length;i+=3){
  local.glute_projection[i]=.010*local.glute_projection[i]/Math.max(maxProjection,1e-12);
  local.glute_upper_fill[i]=.009*local.glute_upper_fill[i]/Math.max(maxFill,1e-12);
 }
 return {frames,local,rounded};
}
export function applyBatch1(body,p,fields,amp,headZ,rim,base){
 if(!B1_IDS.some(k=>get(p,k)))return {body,headZ};
 const f=fields.frames,q=body.slice();
 const a=n=>get(p,n)*amp[n];
 const bw=a('body_width'),bd=a('body_depth'),l=a('torso_length');
 const coupling=1-.20*Math.max(0,get(p,'body_depth')*get(p,'pelvis_depth'));
 const pd=a('pelvis_depth'),rlen=a('rib_length'),ribcoupling=1-.17*Math.max(0,get(p,'torso_length')*get(p,'rib_length'));
 const sh=a('shoulder_slope'),nw=a('neck_width'),nd=a('neck_depth'),nz=a('neck_length');
 for(let i=0;i<f.floor.length;i++){
  const j=i*3;
  if(f.floor[i])continue;
  q[j]*=1+bw*f.torso[i];
  q[j+1]+=(q[j+1]+.024)*bd*f.torso[i];
  q[j+2]+=l*f.tlen[i];
  q[j+1]+=(q[j+1]-.009)*pd*f.pelvis[i]*coupling;
  q[j+2]+=f.ribdist[i]*rlen*f.ribwin[i]*ribcoupling;
  q[j+2]+=sh*f.slope[i];
  q[j]*=1+nw*f.neckcross[i];
  q[j+1]+=(q[j+1]-.015)*nd*f.neckcross[i];
  q[j+2]+=nz*f.necklen[i];
 }
 const h=headZ+l+nz;
 for(const i of rim){const j=3*i;q[j]=base[j];q[j+1]=base[j+1];q[j+2]=base[j+2]+h;}
 return {body:q,headZ:h};
}
const B2_GROUPS=[
 [B2_IDS.slice(0,2),'bust_volume',['rib_width','body_width'],['rib_depth','body_depth']],
 [B2_IDS.slice(2,4),'waist',['body_width','pelvis_width'],['body_depth','pelvis_depth']],
 [B2_IDS.slice(4),'glute_volume',['pelvis_width','body_width'],['pelvis_depth','body_depth']],
];
const blend=z=>z*(.86+.14*Math.abs(z)**2);
export function applyBatch2(body,p,fields,rim){
 if(!B2_IDS.some(k=>get(p,k)))return body;
 const q=body.slice(),{local,rounded}=fields;
 for(const [[a,b],parentId,geomX,geomY] of B2_GROUPS){
  const u=get(p,a),w=get(p,b),parent=get(p,parentId);
  const scx=1+.06*get(p,geomX[0])+.04*get(p,geomX[1]);
  const scy=1+.06*get(p,geomY[0])+.03*get(p,geomY[1]);
  const stretch=[scx,scy,a.startsWith('bust')?1+.10*get(p,'rib_length'):1];
  const ga=(1-.22*Math.abs(u)*Math.abs(parent))*(1-.18*Math.max(0,u*w));
  const gb=(1-.22*Math.abs(w)*Math.abs(parent))*(1-.18*Math.max(0,u*w));
  let uw=blend(u);
  if(a==='glute_projection')uw*=1-(u<0?.35:.10)*u*u;
  const ta=(a==='glute_projection'&&u<-.60)?ramp(-u,.60,1):0;
  const tb=(b==='bust_lower_fill'&&w<-.60)?ramp(-w,.60,1):0;
  for(let j=0;j<q.length;j++){
   let da=uw*ga*local[a][j], db=blend(w)*gb*local[b][j];
   if(ta)da=(1-ta)*da+ta*Math.abs(blend(u))*ga*rounded[a][j];
   if(tb)db=(1-tb)*db+tb*Math.abs(blend(w))*gb*rounded[b][j];
   q[j]+=(da+db)*stretch[j%3];
  }
 }
 for(const i of rim){let j=3*i;q[j]=body[j];q[j+1]=body[j+1];q[j+2]=body[j+2];}
 return q;
}
// ctx.torso contains deterministic invariant fields built once from ctx.base.
// Registry is the actual parameter registry keyed by IDs, no approximated amplitude.
export function applyTorso(v,h,p,ctx){
 const amp=Object.fromEntries(B1_IDS.map(k=>[k,ctx.registry[k].amplitude_m]));
 const b1=applyBatch1(v,p,ctx.torso,amp,h,ctx.bodyRim,ctx.base);
 return {v:applyBatch2(b1.body,p,ctx.torso,ctx.bodyRim),h:b1.headZ};
}
