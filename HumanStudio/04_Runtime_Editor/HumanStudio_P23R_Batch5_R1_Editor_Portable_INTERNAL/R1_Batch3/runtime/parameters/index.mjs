import {data} from './data.mjs';
const freeze=o=>{if(o&&typeof o==='object'&&!Object.isFrozen(o)){for(const v of Object.values(o))freeze(v);Object.freeze(o);}return o;};
freeze(data);
const stageList=['p22','b1','b2','b3','b4','b5'];
export const registry=data.stages.b5, ids=Object.freeze(Object.keys(registry));
export const paired=Object.freeze(ids.filter(k=>registry[k].paired===true));
export const sideIds=Object.freeze(ids.filter(k=>registry[k].parent&&['L','R'].includes(String(registry[k].side).toUpperCase())));
export const canonicalId=data.canonicalId, builtinPresets=data.builtinPresets;
const aliasesFor=stage=>Object.fromEntries(Object.entries(data.stages[stage]).filter(([,v])=>v.metric).map(([k,v])=>[v.metric,k]));
export const aliases=freeze(aliasesFor('b4')); // original B5 inherits B4 aliases
const rulesByKey=new Map();
for(const r of data.rules)for(const [k,a] of Object.entries(r.coef)){
 if(!rulesByKey.has(k))rulesByKey.set(k,[]);
 rulesByKey.get(k).push([r.coef,a,r.limit]);
}
const own=(o,k)=>Object.hasOwn(o,k);
const get=(o,k)=>own(o??{},k)?o[k]:0;
const clip=(x,lo,hi)=>Math.min(Math.max(x,lo),hi);
const numeric=(u)=>typeof u==='number'?u:typeof u==='boolean'?Number(u):typeof u==='string'&&/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(u.trim())?Number(u):NaN;
const dict=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
const requireThat=(x,msg)=>{if(!x)throw new Error(msg);};
export function rangeFor(k,p={},stage='b5'){
 const spec=data.stages[stage]?.[k];
 requireThat(own(data.stages[stage]??{},k),'Unknown parameter '+k);
 let hard,soft=spec.soft??[spec.minimum,spec.maximum];
 const pos=stageList.indexOf(stage);
 if(pos===0)hard=[spec.minimum,spec.maximum];
 else if(own(data.stages.b1,k))hard=[...data.stages.b1[k].hard];
 else if(pos===5&&!own(data.stages.b4,k))hard=[...spec.hard];
 else hard=[-1,1];
 let [lo,hi]=hard;
 for(let i=1;i<=Math.min(4,pos);i++)for(const [a,b,c]of data.pairs[stageList[i]]){
   if(k!==a&&k!==b)continue;
   const x=get(p,k===a?b:a);
   if(x>0)hi=Math.min(hi,c-x); if(x<0)lo=Math.max(lo,-c-x);
 }
 if(pos===5)for(const [coef,a,limit] of rulesByKey.get(k)??[]){
   let rem=0;for(const [i,c]of Object.entries(coef))if(i!==k)rem+=c*get(p,i);
   const bound=(limit-rem)/a;
   if(a>0)hi=Math.min(hi,bound);else lo=Math.max(lo,bound);
 }
 return {hard:[...hard],soft:[...soft],conditional:[lo,hi]};
}
export function parameterWarnings(p,stage='b5'){
 const out=[];let keys=Object.keys(p??{});
 if(stageList.indexOf(stage)>=2)keys.sort();
 for(const k of keys){
   if(!own(data.stages[stage],k)){out.push(k+': Unregistered');continue;}
   const [lo,hi]=rangeFor(k,p,stage).conditional;
   if(!(p[k]>=lo-1e-9&&p[k]<=hi+1e-9))out.push(k+': Combination range limit ['+lo.toFixed(2)+', '+hi.toFixed(2)+']');
 }
 return out;
}
export function sliders(values={},stage='b5'){
 requireThat(values==null||dict(values),'Sliders must be an object');
 const p={}; const s=data.stages[stage];
 for(const [k,u]of Object.entries(values??{})){
   requireThat(own(s,k),k+': unknown parameter');
   const a=numeric(u),lo=stage==='p22'?s[k].minimum:-1,hi=stage==='p22'?s[k].maximum:1;
   requireThat(Number.isFinite(a)&&a>=lo-1e-10&&a<=hi+1e-10,k+': outside hard ['+lo+','+hi+']');
   p[k]=clip(a,lo,hi);
 }
 if(stage!=='p22'){const warnings=parameterWarnings(p,stage);requireThat(!warnings.length,warnings.join('; '));}
 return p;
}
function selectStage(targets,start){
 let i=5;
 while(i>1){
   const prev=stageList[i-1],curr=stageList[i];
   if(Object.keys(data.stages[curr]).some(k=>!own(data.stages[prev],k)&&get(start,k)!==0))break;
   // B5 implementation delegates whenever no B5 offsets/bases active.
   if(i!==5&&!Object.keys(targets).every(k=>own(data.stages[prev],k)||own(aliasesFor(prev),k)))break;
   i--;
 }
 if(i===1&&Object.keys(targets).length){
   const k=Object.keys(targets).map(n=>own(data.stages.b1,n)?n:aliasesFor('b1')[n]);
   if(k.every(n=>own(data.stages.p22,n))&&!Object.keys(data.stages.b1).some(k=>!own(data.stages.p22,k)&&get(start,k)!==0))i=0;
 }
 return stageList[i];
}
// One-sided Jacobi SVD, minimum-norm least squares with NumPy's specified rcond.
// Works directly on J (no condition-number squaring through J^T J).
function leastSquares(A,b,rcond){
 const m=A.length,n=A[0].length;
 const Q=Array.from({length:n},(_,j)=>Array.from({length:m},(_,i)=>A[i][j]));
 const V=Array.from({length:n},(_,j)=>Array.from({length:n},(_,i)=>i===j?1:0));
 const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
 for(let sweep=0;sweep<60;sweep++){
   let changed=false;
   for(let p=0;p<n;p++)for(let q=p+1;q<n;q++){
     const alpha=dot(Q[p],Q[p]), beta=dot(Q[q],Q[q]), gamma=dot(Q[p],Q[q]);
     if(Math.abs(gamma)<=1e-15*Math.sqrt(alpha*beta)||gamma===0)continue;
     const z=(beta-alpha)/(2*gamma), t=(z>=0?1:-1)/(Math.abs(z)+Math.hypot(1,z));
     const c=1/Math.hypot(1,t),s=c*t; changed=true;
     for(const X of [Q,V])for(let i=0;i<X[p].length;i++){const x=X[p][i],y=X[q][i];X[p][i]=c*x-s*y;X[q][i]=s*x+c*y;}
   }
   if(!changed)break;
 }
 const sv=Q.map(q=>Math.sqrt(dot(q,q))), threshold=Math.max(...sv)*rcond, x=Array(n).fill(0);
 for(let j=0;j<n;j++)if(sv[j]>threshold&&sv[j]>0){const c=dot(Q[j],b)/(sv[j]**2);for(let i=0;i<n;i++)x[i]+=V[j][i]*c;}
 return x;
}
const norm=a=>Math.hypot(...a), diff=(a,b)=>a.map((v,i)=>v-b[i]);
export function solve(targets={},initial={},measure){
 requireThat(dict(targets)&&typeof measure==='function','Targets and measurement callback required');
 const start=sliders(initial);
 const stage=selectStage(targets,start), stageRegistry=data.stages[stage], alias=aliasesFor(stage==='b5'?'b4':stage);
 const init=Object.fromEntries(Object.entries(start).filter(([k])=>own(stageRegistry,k)));
 const keys=[],metrics=[],goals=[];
 for(const [name,val] of Object.entries(targets)){
   const k=own(stageRegistry,name)?name:alias[name];
   requireThat(k&&stageRegistry[k]?.metric,name+': no physical dimension');
   const v=numeric(val);
   requireThat(Number.isFinite(v)&&v>0&&!keys.includes(k),'invalid physical target');
   keys.push(k);metrics.push(stageRegistry[k].metric);goals.push(v);
 }
 const finish=(p)=>({sliders:p,measured:measure(p,stage==='p22'?'b1':stage),stage});
 if(!keys.length)return finish(init);
 const legacy=stage==='p22', b1=stage==='b1';
 const project=x=>{
   const p={...init,...Object.fromEntries(keys.map((k,i)=>[k,x[i]]))};
   if(!legacy)for(let rep=0;rep<3;rep++)for(const k of keys){const [lo,hi]=rangeFor(k,p,stage).conditional;p[k]=clip(p[k],lo,hi);}
   return p;
 };
 const read=x=>{
   const p=project(x), m=measure(p,stage), y=metrics.map(k=>m[k]);
   requireThat(y.every(Number.isFinite),'invalid authored measurement loop');
   return {p,m,y};
 };
 const tol=.0003;let x=keys.map(k=>get(init,k));
 if(keys.length===1){
   let [lo,hi]=rangeFor(keys[0],init,stage).conditional;
   const y0=read([lo]).y[0], y1=read([hi]).y[0];
   requireThat(goals[0]>=Math.min(y0,y1)-tol&&goals[0]<=Math.max(y0,y1)+tol,keys[0]+' outside measured allowable dimensions');
   for(let i=0;i<(legacy?21:25);i++){
     const s=(lo+hi)*.5,{y,p}=read([s]);if(Math.abs(y[0]-goals[0])<=tol)return finish(p);
     if((y[0]<goals[0])===(y0<y1))lo=s;else hi=s;
   }
 }else{
   for(let rep=0;rep<16;rep++){
     const {y,p}=read(x),e=diff(goals,y); x=keys.map(k=>p[k]);
     if(Math.max(...e.map(Math.abs))<=tol)return finish(p);
     const J=Array.from({length:keys.length},()=>Array(keys.length).fill(0));
     for(let i=0;i<keys.length;i++){
       const h=legacy?.018:b1?.02:.022, plus=[...x],minus=[...x]; plus[i]+=h;minus[i]-=h;
       if(legacy){const [lo,hi]=rangeFor(keys[i],init,stage).conditional;plus[i]=clip(plus[i],lo,hi);minus[i]=clip(minus[i],lo,hi);}
       const rp=read(plus),rm=read(minus),denom=legacy?plus[i]-minus[i]:Math.max(rp.p[keys[i]]-rm.p[keys[i]],1e-9);
       for(let j=0;j<keys.length;j++)J[j][i]=(rp.y[j]-rm.y[j])/denom;
     }
     requireThat(J.flat().every(Number.isFinite),'invalid numerical Jacobian');
     const max=legacy?1.3:b1?.8:1, d=leastSquares(J,e,legacy?2e-6:1e-6).map(v=>clip(v,-max,max));
     let changed=false;
     for(const t of legacy?[1,.5,.25,.125,.0625]:[1,.5,.25,.125]){
       let xx=x.map((v,i)=>v+t*d[i]);
       if(legacy)xx=xx.map((v,i)=>clip(v,...rangeFor(keys[i],init,stage).conditional));
       if(norm(diff(read(xx).y,goals))<norm(e)-(legacy?1e-8:0)){x=xx;changed=true;break;}
     }
     if(!changed)break;
   }
 }
 throw new Error('targets not reached in tested conditional domain');
}
const hasSide=p=>sideIds.some(k=>numeric(get(p,k))!==0);
function guard(locked,p){requireThat(!locked||!hasSide(p),'Left-left offset is still not zero. Clear the left-right offset first and lock it back.。');}
// MT19937 integer seeding and 53-bit random() matching CPython random.Random
// for the original Blender panel's nonnegative 31-bit seed domain.
export function pythonRandom(seed){
 requireThat(Number.isInteger(seed)&&seed>=0&&seed<=2147483647,'Random seed outside panel range');
 const mt=new Uint32Array(624);mt[0]=19650218;
 for(let i=1;i<624;i++)mt[i]=(Math.imul(1812433253,mt[i-1]^(mt[i-1]>>>30))+i)>>>0;
 let i=1;
 for(let k=624;k>0;k--){mt[i]=((mt[i]^Math.imul(mt[i-1]^(mt[i-1]>>>30),1664525))+seed)>>>0;i++;if(i>=624){mt[0]=mt[623];i=1;}}
 for(let k=623;k>0;k--){mt[i]=((mt[i]^Math.imul(mt[i-1]^(mt[i-1]>>>30),1566083941))-i)>>>0;i++;if(i>=624){mt[0]=mt[623];i=1;}}
 mt[0]=0x80000000;
 let cursor=624;
 function u32(){
   if(cursor>=624){for(let j=0;j<624;j++){const y=(mt[j]&0x80000000)|(mt[(j+1)%624]&0x7fffffff);mt[j]=(mt[(j+397)%624]^(y>>>1)^((y&1)?0x9908b0df:0))>>>0;}cursor=0;}
   let y=mt[cursor++];y^=y>>>11;y^=(y<<7)&0x9d2c5680;y^=(y<<15)&0xefc60000;y^=y>>>18;return y>>>0;
 }
 return ()=>((u32()>>>5)*67108864+(u32()>>>6))/9007199254740992;
}
export function randomCandidates(seed,keep={},count=9){
 const random=pythonRandom(seed);requireThat(Number.isInteger(count)&&count>=0&&count<=9,'Panel accepts 0–9 attempts');
 return Array.from({length:count},()=>Object.fromEntries(ids.map(k=>[k,sideIds.includes(k)?get(keep,k):-.42+.84*random()])));
}
function panelValues(p){
 requireThat(dict(p),'Preset/sliders object required');
 for(const k of Object.keys(p))requireThat(own(registry,k),'Unknown parameter：'+k);
 const q={};for(const k of ids){const a=Math.fround(numeric(get(p,k)));requireThat(Number.isFinite(a)&&Math.abs(a)<=1,'Parameters for Normalization must be [-1, 1] Internal。');q[k]=a;}
 return sliders(q);
}
const snap=(p,locked)=>freeze({sliders:{...p},symmetry_locked:locked});
export class ParameterState{
 #current;#undo=[];#redo=[];
 constructor({measure=null,apply=null,canonicalId:ident=canonicalId}={}){
   this.measure=measure;this.apply=apply;this.canonicalId=ident;
   this.#current=snap(panelValues({}),true);
 }
 get state(){return this.#current;}
 get canUndo(){return this.#undo.length>0;}
 get canRedo(){return this.#redo.length>0;}
 #prepare(values,locked){
   requireThat(typeof locked==='boolean','Preset symmetry patterns must be real or false。');
   const p=panelValues(values);guard(locked,p);
   return snap(p,locked);
 }
 #check(candidate){if(this.apply){const r=this.apply(candidate.sliders,candidate);requireThat(!r||typeof r.then!=='function','Synchronous transaction callback required');}}
 #record(candidate){
   if(candidate.symmetry_locked===this.state.symmetry_locked&&ids.every(k=>candidate.sliders[k]===this.state.sliders[k]))return this.state;
   this.#check(candidate);this.#undo.push(this.#current);this.#current=candidate;this.#redo=[];return candidate;
 }
 setParams(values,{symmetryLocked=this.state.symmetry_locked}={}){return this.#record(this.#prepare(values,symmetryLocked));}
 set(id,value){return this.setParams({...this.state.sliders,[id]:value});}
 setSymmetry(locked){return this.setParams(this.state.sliders,{symmetryLocked:locked});}
 reset(id){return id===undefined?this.setParams({}):this.set(id,0);}
 undo(){if(!this.canUndo)return this.state;const c=this.#undo.at(-1);this.#check(c);this.#undo.pop();this.#redo.push(this.#current);this.#current=c;return c;}
 redo(){if(!this.canRedo)return this.state;const c=this.#redo.at(-1);this.#check(c);this.#redo.pop();this.#undo.push(this.#current);this.#current=c;return c;}
 loadPreset(payload,{builtin=false}={}){
   requireThat(dict(payload),'Preset object required');
   if(!builtin)requireThat(payload.schema==='human-studio-body-lab-v1'&&payload.canonical_id===this.canonicalId,'Different preset or master fingerprints。');
   const p=builtin&&!own(payload,'sliders')?payload:payload.sliders;
   requireThat(dict(p),'Missing preset sliders');
   const locked=own(payload,'symmetry_locked')?payload.symmetry_locked:!hasSide(p);
   return this.setParams(p,{symmetryLocked:locked});
 }
 loadBuiltin(name){requireThat(own(builtinPresets,name),'Unknown built-in preset');return this.loadPreset(builtinPresets[name],{builtin:true});}
 exportPreset(){const p=this.state.sliders;return {schema:'human-studio-body-lab-v1',canonical_id:this.canonicalId,sliders:{...p},symmetry_locked:this.state.symmetry_locked,measured_si:this.measure?this.measure(p,'b5'):null};}
 solveTargets(targets){const result=solve(targets,this.state.sliders,this.measure);this.setParams(result.sliders);return {...result,sliders:this.state.sliders,measured:this.measure(this.state.sliders,'b5')};}
 rangeFor(k){return rangeFor(k,this.state.sliders);}
 randomize(seed,quality){
   requireThat(typeof quality==='function','Original randomization requires quick geometry quality callback');
   for(const p of randomCandidates(seed,this.state.sliders)){
     let r;try{sliders(p);r=quality(p);}catch{continue;}
     if(r===true||r?.pass===true||r?.passed===true||r?.ok===true)return this.setParams(p);
   }
   throw new Error('The random torrent did not find a quickly tested body. The scene was not changed。');
 }
}

export class ParameterModel {
 constructor({measure=null,apply=null}={}){this.measure=measure;this.apply=apply;this.registry=registry;this.ids=ids;this.paired=paired;this.sideIds=sideIds;this.aliases=aliases;this.canonicalId=canonicalId;}
 sliders(values,stage){return sliders(values,stage);}
 validate(values,stage){return sliders(values,stage);}
 rangeFor(id,p,stage){return rangeFor(id,p,stage);}
 parameterWarnings(p,stage){return parameterWarnings(p,stage);}
 solve(targets,initial={}){return solve(targets,initial,this.measure);}
 state(){return new ParameterState({measure:this.measure,apply:this.apply,canonicalId});}
}
