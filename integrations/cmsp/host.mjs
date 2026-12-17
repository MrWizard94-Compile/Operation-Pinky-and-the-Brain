// Real pinned CMSP Foundations composition, with an explicitly trusted local provider.
// No arbitrary executable, path, network destination, or command supplied by a client.
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { pathToFileURL } from 'node:url';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';

const exec = promisify(execFile);
const root = dirname(fileURLToPath(import.meta.url));
const SLOT = 'pinky.graph.control';
const CASES = ['or','signed-regression'];
const MAX_WEIGHT = 1000000000;
const moduleManifest = (moduleId,extra={}) => ({
  moduleId,name:moduleId.split('.').at(-1),version:'1.0.0',
  moduleApi:'>=1.0.0 <2.0.0',...extra,
});
const own = (obj, keys) => obj && typeof obj === 'object' && !Array.isArray(obj) &&
  Object.keys(obj).sort().join(',')===keys.slice().sort().join(',');

export function makePackages(bridge) {
  let state;
  let tail=Promise.resolve(), pending=0;
  // Order reads and writes through the same queue. A refusal must not poison later calls.
  const serial=async work=>{
    if(pending>=16) throw Error('Graph queue full');
    pending++;
    const task=tail.then(work);
    tail=task.catch(()=>{});
    try { return await task; } finally { pending--; }
  };
  const invoke = async (caseName,epoch,cap,weights) => {
    const next = await bridge({case:caseName,epoch,cap,weights});
    if (next.case!==caseName || next.epoch<epoch || next.epoch>cap ||
        !Array.isArray(next.nodes) || !Array.isArray(next.edges) ||
        !Array.isArray(next.weights)) throw Error('Invalid native response');
    state=next; // publish only after a complete native response
    return structuredClone(state);
  };
  const owner={manifest:moduleManifest('org.wpai.pinky.control',{
    exposesSlots:[{slotId:SLOT,contract:'pinky.graph.command',contractVersion:'1.0.0',
      kind:'service',mutates:true,required:true}],
  })};
  const provider={manifest:moduleManifest('org.wpai.pinky.aether',{
    connectsTo:[{slot:SLOT,contract:'pinky.graph.command/1'}],
  }),implementation:{
    register(ctx) {
      ctx.contribute(SLOT,{id:'native-graph',payload:req => serial(async()=>{
        if (!state) throw Error('Native provider not initialized');
        if (own(req,['action']) && req.action==='state') return structuredClone(state);
        if (own(req,['action','case']) && req.action==='select' && CASES.includes(req.case))
          return invoke(req.case,0,0,null);
        if (own(req,['action']) && req.action==='reset') return invoke(state.case,0,0,null);
        if (own(req,['action']) && req.action==='step') {
          const cap=Math.min(state.cap,state.epoch+1);
          return invoke(state.case,state.epoch,cap,state.weights);
        }
        if (own(req,['action','index','value']) && req.action==='edit') {
          if (!Number.isSafeInteger(req.index) || !Number.isSafeInteger(req.value) ||
              Math.abs(req.value)>MAX_WEIGHT || state.nodes[req.index]?.op!=='parameter')
            throw Error('Only bounded parameter nodes may be edited');
          const weights=state.weights.slice();
          weights[req.index]=req.value;
          return invoke(state.case,0,0,weights);
        }
        throw Error('Unknown or malformed graph action');
      })});
    },
    async initialize() { await invoke('signed-regression',0,0,null); },
    async shutdown() { await tail; state=undefined; },
  }};
  return [owner,provider];
}

export async function launch({cgp,cmsp=cgp,cli,python='python3',port=0}) {
  if(cgp !== undefined && resolve(cgp) !== resolve(cmsp))
    throw new Error('Conflicting platform roots');
  const foundations=await import(pathToFileURL(resolve(cmsp,'src/foundations/index.ts')).href);
  const bridge=async request=>{
    const {stdout,stderr}=await exec(python,[resolve(root,'native_view_bridge.py'),'--cli',
      resolve(cli),'--request',JSON.stringify(request)],{timeout:45000,maxBuffer:65536,windowsHide:true});
    if(stderr) throw Error('Native bridge returned diagnostics');
    return JSON.parse(stdout);
  };
  const composition=await foundations.compose(makePackages(bridge),{
    profileName:'pinky-native-lab',policy:foundations.IN_PROCESS_POLICY,
  });
  if(!composition.ok || !composition.runtimeActive) throw Error(JSON.stringify(composition.diagnostics));
  const html=await readFile(resolve(root,'index.html'));
  const script=await readFile(resolve(root,'view.mjs'));
  const server=createServer(async (req,res)=>{
    const send=(code,value)=>{res.writeHead(code,{'Content-Type':'application/json',
      'Cache-Control':'no-store'});res.end(JSON.stringify(value));};
    try{
      const address=server.address();
      const origin='http://127.0.0.1:'+address.port;
      if(req.headers.host!==('127.0.0.1:'+address.port)){send(403,{error:'host'});return;}
      if(req.method==='GET' && req.url==='/'){
        res.writeHead(200,{'Content-Type':'text/html; charset=utf-8',
          'Content-Security-Policy':"default-src 'self'; style-src 'unsafe-inline'; connect-src 'self'"});res.end(html);return;
      }
      if(req.method==='GET' && req.url==='/view.mjs'){
        res.writeHead(200,{'Content-Type':'text/javascript; charset=utf-8'});res.end(script);return;
      }
      if(req.method!=='POST'||req.url!=='/api'||req.headers.origin!==origin||
          req.headers['content-type']!=='application/json'){send(403,{error:'request refused'});return;}
      let total=0; const chunks=[];
      for await(const c of req){total+=c.length;if(total>4096){send(413,{error:'request too large'});return;}chunks.push(c);}
      const result=await foundations.callService(composition,SLOT,JSON.parse(Buffer.concat(chunks)));
      if(!result.ok){send(400,{error:result.message??result.reason??'CMSP rejected'});return;}
      send(200,{state:result.output,provider:result.moduleId,fingerprint:composition.fingerprint});
    }catch(err){send(400,{error:String(err.message??err)});}
  });
  await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(port,'127.0.0.1',resolve);});
  return {url:'http://127.0.0.1:'+server.address().port,composition,
    async close(){await new Promise(resolve=>server.close(resolve));return composition.shutdown();}};
}

export async function main(){
  const [cmsp,cli]=process.argv.slice(2);
  if(!cmsp||!cli)throw Error('Usage: node host.mjs <pinned-cmsp-root> <aether-cli>');
  const lab=await launch({cmsp,cli});
  console.log(lab.url);
  process.once('SIGINT',async()=>{await lab.close();process.exit(0);});
}

if(import.meta.url===pathToFileURL(resolve(process.argv[1]??'')).href) await main();
