const variant=new URL(location.href).searchParams.get('variant')??'baseline';
const {createViewport}=await import('/'+variant+'/R1_Batch5/editor/viewport.mjs');
const {createBrowserBodyRuntime}=await import('/baseline/R1_Batch3/runtime/body-runtime.mjs');
const {loadBrowserComponentCatalog}=await import('/baseline/R1_Batch4/assembly/component-catalog.mjs');
const digest=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),x=>x.toString(16).padStart(2,'0')).join('');
const stats=a=>{const z=[...a].sort((a,b)=>a-b);return {n:z.length,median:z[Math.floor(z.length*.5)],p95:z[Math.min(z.length-1,Math.floor(z.length*.95))],max:z.at(-1)};};
try{
 const [catalog,model]=await Promise.all([loadBrowserComponentCatalog('/baseline/R1_input/HumanStudio_R1/assets/bundle/'),createBrowserBodyRuntime('/baseline/R1_Batch3/')]);
 const vp=await createViewport({container:document.querySelector('#view'),model,headSource:catalog.mesh('head.canonical.v2'),nailSources:catalog.meshes('body.nails.v14'),bodyTextures:catalog.describe('body.textures.p23m'),assetRoot:'/baseline/R1_input/HumanStudio_R1/assets/bundle/'});
 const gl=vp.canvas.getContext('webgl2');
 const poses=[{}, {height:.35,waist:-.2,shoulder_width:.3}, {thumb_length:.27,thumb_length_l:.1,toe_length:.3}, {neck_length:.3,glute_projection:.22,pelvis_width:.26}, {height:-.3,waist:.4,forearm_length:-.2}, {}].map(p=>({final:model.evaluate(p,{normals:true,nails:true}),pending:model.evaluate(p,{nails:true})}));
 function draw(){vp.renderNow();gl.finish();return gl.getError();}
 async function pixels(){draw();const b=new Uint8Array(gl.drawingBufferWidth*gl.drawingBufferHeight*4);gl.readPixels(0,0,gl.drawingBufferWidth,gl.drawingBufferHeight,gl.RGBA,gl.UNSIGNED_BYTE,b);return digest(b);}
 const hashes={};
 let rev=1;
 // Interleave preview/final on exactly the same B3 inputs across variants.
 for(let i=0;i<poses.length;i++){
   vp.update(poses[i].pending,{preview:true,revision:rev++});hashes['preview'+i]=await pixels();
   vp.update(poses[i].final,{revision:rev++});hashes['final'+i]=await pixels();
 }
 await vp.setMode('wire');hashes.wire=await pixels();
 await vp.setMode('gray');
 vp.setView('back');hashes.back=await pixels();
 vp.setView('left');hashes.side=await pixels();vp.setView('front');
 // Skin exact hash (P23M's real maps); no preview material intervention.
 await vp.setMode('realistic');hashes.skin=await pixels();await vp.setMode('gray');
 const errors=[];
 const timing={};
 for(const kind of ['preview','final','previewThenFinal']){
   const updateMs=[],renderFinishMs=[],cycleMs=[];
   function one(i,measure){
     const p=poses[i%poses.length],t=performance.now();
     if(kind!=='final')vp.update(p.pending,{preview:true,revision:rev++});
     const mid=performance.now();
     if(kind==='previewThenFinal')vp.update(p.final,{revision:rev++});
     if(kind==='final')vp.update(p.final,{revision:rev++});
     const u=performance.now();const err=draw();const f=performance.now();
     if(err!==0)errors.push(err);
     if(measure){updateMs.push(u-t);renderFinishMs.push(f-u);cycleMs.push(f-t);}
   }
   for(let i=0;i<6;i++)one(i,false);
   // GPU command completion via finish. Actual wall time on reported adapter;
   // excludes B3 pose generation, screenshot readbacks, event loop scheduling.
   for(let i=0;i<24;i++)one(i,true);
   timing[kind]={updateMs:stats(updateMs),renderFinishMs:stats(renderFinishMs),cycleMs:stats(cycleMs),samples:{updateMs,renderFinishMs,cycleMs}};
 }
 const debug=gl.getExtension('WEBGL_debug_renderer_info'),renderer=debug?gl.getParameter(debug.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);
 const report={status:errors.length?'FAIL':'PASS',variant,renderer,webGL2:gl instanceof WebGL2RenderingContext,size:[gl.drawingBufferWidth,gl.drawingBufferHeight],hashes,timing,errors,stats:vp.stats(),scope:'Measured viewport.update JS CPU and renderer.render plus WebGL gl.finish wall time; baseline B3 poses precomputed for both; real textures and no external requests. Not hardware GPU or FPS claim.'};
 window.viewportBench=report;window.__viewport=vp;
}catch(e){window.viewportBench={status:'FAIL',variant,error:e.message,stack:e.stack};}
