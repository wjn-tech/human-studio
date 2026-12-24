// Promise interface; no stale output is committed automatically. Revision identifies latest requested pose.
export function createWorkerClient(){
 const worker=new Worker(new URL('./body-worker.mjs',import.meta.url),{type:'module'}),pending=new Map();let id=0,latest=0;
 worker.addEventListener('message',({data})=>{const p=pending.get(data.id);if(!p)return;pending.delete(data.id);data.ok?p.resolve({result:data.result,revision:data.id,current:data.id===latest}):p.reject(Error(data.error));});
 worker.addEventListener('error',e=>{for(const p of pending.values())p.reject(Error(e.message||'worker failed'));pending.clear();});
 function request(op,args={}){const n=++id;latest=n;return new Promise((resolve,reject)=>{pending.set(n,{resolve,reject});worker.postMessage({...args,op,id:n});});}
 return {init:()=>request('init'),evaluate:(p,options)=>request('evaluate',{p,options}),solve:(targets,p)=>request('solve',{targets,p}),measure:p=>request('measure',{p}),close(){worker.terminate();for(const p of pending.values())p.reject(Error('worker closed'));pending.clear();}};
}
