import assert from 'node:assert/strict';
import {makePackages} from './host.mjs';

const [,provider]=makePackages(async request=>{
  await Promise.resolve();
  return {...request,epoch:request.cap,cap:64,nodes:[],edges:[],weights:[]};
});
let call;
const mod=provider.implementation;
mod.register({contribute:(_,service)=>{call=service.payload;}});
await mod.initialize();
const batch=Array.from({length:16},()=>call({action:'step'}));
await assert.rejects(call({action:'step'}), /queue full/);
assert.deepEqual((await Promise.all(batch)).map(s=>s.epoch),Array.from({length:16},(_,i)=>i+1));
await assert.rejects(call({action:'invalid'}));
assert.equal((await call({action:'state'})).epoch,16);
await mod.shutdown();
console.log('PASS serialized CMSP actions, overload refusal and recovery');
