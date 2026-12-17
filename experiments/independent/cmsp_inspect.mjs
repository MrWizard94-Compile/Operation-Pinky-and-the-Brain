// Compose a read-only CMSP service over a trusted local SEF projection.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const slot='pinky.s4.inspect';
const manifest=(moduleId,fields)=>({moduleId,name:moduleId.split('.').at(-1),
  version:'1.0.0',moduleApi:'>=1.0.0 <2.0.0',...fields});

export function packages(record, expected) {
  const {output,receipt}=record;
  if (receipt?.workflow_id!=='wpai.pilot.s4_inspection'||receipt.state!=='SUCCEEDED'||
      receipt.steps?.verify?.state!=='SUCCEEDED'||receipt.measurements?.total_process_launches!==0||
      record.clean!==true||!output||output.digest!==expected||!/^[a-f0-9]{64}$/.test(expected)||
      output.blocks!==10310||output.parameters!==4010590||output.neurons!==1010380||
      output.connections!==3000210||!Number.isSafeInteger(output.epoch)||output.epoch<0||
      !Array.isArray(output.groups)||output.groups.length!==8||
      !output.groups.every(g=>Array.isArray(g)&&g.length===8&&g.every(v=>Number.isInteger(v)&&v>=-2147483648&&v<=2147483647)))
    throw Error('Incompatible SEF projection');
  const {digest,epoch,blocks,parameters,neurons,connections}=output;
  const groups=structuredClone(output.groups);
  const owner={manifest:manifest('org.wpai.s4.inspector',{exposesSlots:[
    {slotId:slot,contract:'pinky.s4.query',contractVersion:'1.0.0',kind:'service',mutates:false,required:true}]})};
  const provider={manifest:manifest('org.wpai.s4.snapshot',{connectsTo:[
    {slot:slot,contract:'pinky.s4.query/1'}]}),implementation:{
    register(ctx) {
      ctx.contribute(slot,{id:'checkpoint',payload:async query=>{
        const keys=Object.keys(query).sort().join(',');
        if(keys==='action'&&query.action==='summary')
          return {digest,epoch,blocks,parameters,neurons,connections};
        if(keys==='action,index'&&query.action==='group'&&Number.isInteger(query.index)&&query.index>=0&&query.index<8){
          const index=query.index, row=groups[index];
          return {index,blocks:Math.floor((blocks+7-index)/8),weights:row.slice(0,4),momentum:row.slice(4),
            visible:row.slice(0,4).map(v=>Math.sign(v)*Math.floor((Math.abs(v)+128)/256)||0)};
        }
        throw Error('Unknown or mutating S4 request');
      }});
    },
  }};
  return [owner,provider];
}

export async function inspect(cmsp, record, expected) {
  const f=await import(pathToFileURL(resolve(cmsp,'src/foundations/index.ts')).href);
  const composition=await f.compose(packages(record,expected),{profileName:'pinky-s4',policy:f.IN_PROCESS_POLICY});
  if(!composition.ok||!composition.runtimeActive)throw Error(JSON.stringify(composition.diagnostics));
  try {
    const get=async query=>{
      const reply=await f.callService(composition,slot,query);
      if(!reply.ok||reply.moduleId!=='org.wpai.s4.snapshot')throw Error('Missing checkpoint provider');
      return reply.output;
    };
    const summary=await get({action:'summary'});
    const groups=[];
    for(let index=0;index<8;index++){
      const result=await get({action:'group',index});
      assert.deepEqual([...result.weights,...result.momentum],record.output.groups[index]);
      groups.push(result);
    }
    assert.equal(groups.reduce((sum,g)=>sum+g.blocks,0),summary.blocks);
    for(const query of [{action:'edit'},{action:'group',index:8},{action:'summary',path:'other'}]){
      assert.equal((await f.callService(composition,slot,query)).ok,false);
    }
    assert.deepEqual(await get({action:'summary'}),summary);
    return {summary,groups,fingerprint:composition.fingerprint,limitsEnforced:composition.limitsEnforced};
  } finally { await composition.shutdown(); }
}

export async function main(){
  const [cmsp,file,expected]=process.argv.slice(2);
  const record=JSON.parse(await readFile(file,'utf8'));
  assert.throws(()=>packages(record,'invalid'),/Incompatible/);
  console.log(JSON.stringify(await inspect(cmsp,record,expected)));
}

if(import.meta.url===pathToFileURL(resolve(process.argv[1]??'')).href) await main();
