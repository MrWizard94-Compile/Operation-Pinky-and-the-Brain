import {createHash} from 'node:crypto'
import {readFile,writeFile,mkdir,copyFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'

const hash = (...pieces) => pieces.reduce((h,b)=>h.update(b),createHash('sha256')).digest('hex')
const pin = '9ccf575e0ed438e7eb64a1472135785ac94d5b599f06d36622915e71211ffcd2'
const requireValid = x=>{if(!x) throw Error('G1 evidence refused')}
const bytes = s=>{requireValid(typeof s==='string' && /^(?:[a-f0-9]{2})*$/.test(s));return Buffer.from(s,'hex')}
const hex = b=>b.toString('hex')
const kinds=['','Recall','Neural','Propose','Flip bit','Verify','Search','Select','Enumerate']
const status=['','Produced','Rejected','Skipped','Denied','Unavailable']
export function decode(r,index){
  const b=bytes(r.scope), worker=bytes(r.worker), final=bytes(r.result)
  const n=b[144], key=hash('G1',b)
  requireValid(b[0]===1 && b[2]===b[12] && b[3]===1 && b[140]===1 && n>0 && n<=12 &&
    b.length===169+5*n && hex(bytes(r.before).subarray(140,172))===key)
  const tasks=Array.from({length:n},(_,i)=>{
    const [v,k,a,c,p]=b.subarray(169+i*5)
    requireValid(v===1 && kinds[k] && a<=i && c<=i && p<=3)
    return {id:i+1,kind:kinds[k],type:k,inputs:[a,c].filter(Boolean),priority:p}
  })
  const done=r.stop>=3, pending=r.stop===1 || r.stop===2
  requireValid(Number.isInteger(r.stop) && r.stop>=0 && r.stop<6 &&
    hex(final.subarray(0,4))===(done?'00000100':pending?'01010001':'00000000') &&
    final.subarray(4).equals(worker) && worker.length===(done?109+4*n:0))
  let receipt=null, value=null
  const steps=[]
  if(done){
    const proof=worker.subarray(43), trace=proof.subarray(32,-32)
    receipt=hex(proof.subarray(-32))
    requireValid(hex(proof.subarray(0,32))===key && hash(proof.subarray(0,-32))===receipt &&
      hash(b.subarray(11,140),worker.subarray(0,11))===hex(worker.subarray(11,43)) && trace[0]===0)
    const seen=new Set()
    for(let i=2;i<trace.length;i+=4){
      const [id,k,s,v]=trace.subarray(i,i+4), task=tasks[id-1]
      requireValid(task && task.type===k && !seen.has(id) && task.inputs.every(d=>seen.has(d)) &&
        status[s] && v<=32)
      seen.add(id)
      steps.push({id,status:status[s],value:v===32?null:v})
    }
    value=trace[1]===32?null:trace[1]
    requireValid(value===steps.find(e=>e.id===n).value)
  }
  return {index,seed:r.seed,id:b[2],name:r.name,key,receipt,value,tasks,steps,stop:r.stop,
    state:done?'Committed':pending?'Unresolved':'Empty'}
}

export async function project(cmsp,raw){
  requireValid(hash(raw)===pin)
  const src=JSON.parse(raw)
  requireValid(!src.dev && src.cases.length===48)
  const f=await import(pathToFileURL(resolve(cmsp,'src/foundations/index.ts')).href)
  const slot=(slotId,kind)=>({slotId,contract:slotId,contractVersion:'1.0.0',kind,required:true})
  const manifest=moduleId=>({moduleId,name:moduleId.split('.').at(-1),version:'1.0.0',moduleApi:'>=1.0.0 <2.0.0'})
  const service='opb.trace.read',event='opb.trace.observed',rows=[]
  const modules=[
    {manifest:{...manifest('org.wpai.trace.console'),exposesSlots:[
      {...slot(service,'service'),mutates:false},slot(event,'subscriber')]}},
    {manifest:{...manifest('org.wpai.trace.archive'),connectsTo:[service,event].map(slot=>({slot,contract:slot+'/1'}))},
     implementation:{register(ctx){
       ctx.contribute(service,{id:'projection',payload:i=>{
         requireValid(Number.isInteger(i)&&i>=0&&i<48)
         return decode(src.cases[i],i)
       }})
       ctx.contribute(event,{id:'timeline',payload:record=>{
         requireValid(record.index===rows.length)
         rows.push(structuredClone(record))
       }})
     }}}
  ]
  const session=await f.compose(modules,{profileName:'opb-observation',policy:f.IN_PROCESS_POLICY})
  if(!session.ok||!session.runtimeActive) throw Error(JSON.stringify(session.diagnostics))
  try{
    for(let i=0;i<48;i++){
      const answer=await f.callService(session,service,i)
      requireValid(answer.ok && (await f.publish(session,event,answer.output)).ok)
    }
    requireValid(rows.length===48 && !(await f.callService(session,service,{action:'train'})).ok)
    return JSON.stringify({version:1,source:pin,rows,refusals:src.controls})
  } finally {await session.shutdown()}
}

export async function build(cmsp,out){
  const raw=await readFile(new URL('../../../docs/convergence/results.json',import.meta.url))
  const data=await project(cmsp,raw)
  await mkdir(out,{recursive:true})
  for(const file of ['index.html','view.mjs']) await copyFile(new URL(file,import.meta.url),resolve(out,file))
  await writeFile(resolve(out,'archive.json'),data)
  return hash(data)
}
export async function main(){
  const [cmsp,out]=process.argv.slice(2)
  console.log(await build(cmsp,out))
}

if(import.meta.url===pathToFileURL(process.argv[1]).href) await main();
