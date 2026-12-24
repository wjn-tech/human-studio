// Optional browser worker for expensive full-quality corner normal updates and dimension solving.
// Every result is fresh, canonical hashes preserved, every request id echoed. Host should discard stale revisions.
import {createBrowserBodyRuntime} from './body-runtime.mjs';
let runtime=null;
function transferBuffers(result){const set=new Set();const visit=x=>{if(ArrayBuffer.isView(x))set.add(x.buffer);else if(x&&typeof x==='object')Object.values(x).forEach(visit);};visit(result);return [...set];}
self.onmessage=async ({data})=>{
 const {id,op,p={},options={}}=data??{};
 try{
  if(op==='init'){runtime=await createBrowserBodyRuntime(new URL('../',import.meta.url),options);self.postMessage({id,ok:true,result:{ids:runtime.ids,topology:runtime.canonical().topology}});return;}
  if(!runtime)throw Error('Runtime not initialized');
  let result;if(op==='evaluate')result=runtime.evaluate(p,options);else if(op==='solve')result=runtime.solve(data.targets,p);else if(op==='measure')result=runtime.measure(p);else throw Error('Unknown worker action');
  self.postMessage({id,ok:true,result},transferBuffers(result));
 }catch(e){self.postMessage({id,ok:false,error:String(e.message)});}
};
