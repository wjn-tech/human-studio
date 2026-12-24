// Licensed upstream MIT helper, pinned original at reference/upstream_humanoit/morph.js.
// Its Float32 accumulation is intentionally limited to optional previews; exact HS stages own constraints and f64 corrections.
import {morph} from '../reference/upstream_humanoit/morph.js';
export function safeSparsePreview(rest,starts,channels,vectors,knobs,destination){
 if(!ArrayBuffer.isView(rest)||rest.length%3||starts.length!==rest.length/3+1||starts[0]!==0||starts.at(-1)!==channels.length||vectors.length!==channels.length*3||!Array.from(rest).every(Number.isFinite)||!Array.from(knobs).every(Number.isFinite)||!Array.from(vectors).every(Number.isFinite))throw Error('Invalid sparse preview data');
 for(let i=0;i<starts.length-1;i++)if(starts[i+1]<starts[i])throw Error('Nonmonotonic CSR');
 for(let i=0;i<channels.length;i++)if(channels[i]>=knobs.length)throw Error('CSR channel out of range');
 if(destination&&(destination.length!==rest.length||destination.buffer===rest.buffer||destination.buffer===vectors.buffer||destination.buffer===knobs.buffer))throw Error('Aliased or wrong destination rejected');
 return morph(rest,starts,channels,vectors,knobs,destination);
}
