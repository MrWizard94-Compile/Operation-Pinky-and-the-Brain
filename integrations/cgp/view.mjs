const $=id=>document.getElementById(id);
let state, busy=false, running=false, loopActive=false;
const status=text=>$('status').textContent=text;
const svgNS='http://www.w3.org/2000/svg';
const svgElement=(name,attrs,text)=>{const el=document.createElementNS(svgNS,name);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);if(text!==undefined)el.textContent=text;return el;};
function draw(){
  const old=$('parameter').value;
  $('graph').value=state.case;
  $('epoch').textContent=state.epoch;
  $('loss').textContent=(Number(state.lossNumerator)/(2*state.predictions.length*state.scale**2)).toPrecision(6);
  $('predictions').textContent=state.predictions.map(v=>(v/state.scale).toFixed(5)).join(', ');
  $('nodes').replaceChildren();$('parameter').replaceChildren();
  for(const n of state.nodes){
    const tr=document.createElement('tr');tr.dataset.index=n.index;
    for(const v of [n.name,n.op,n.value,n.adjoint,n.parameter??'—']){
      const td=document.createElement('td');td.textContent=v;tr.append(td);
    }
    $('nodes').append(tr);
    if(n.op==='parameter'){const opt=document.createElement('option');opt.value=n.index;opt.textContent=n.name;$('parameter').append(opt);}
  }
  if([...$('parameter').options].some(x=>x.value===old))$('parameter').value=old;
  $('value').value=state.weights[Number($('parameter').value)];
  const svg=$('diagram');svg.replaceChildren();
  const depth=state.nodes.map(()=>0);
  for(const e of state.edges)depth[e.to]=Math.max(depth[e.to],depth[e.from]+1);
  const max=Math.max(...depth), groups=Array.from({length:max+1},(_,i)=>state.nodes.filter(n=>depth[n.index]===i));
  const width=760,height=Math.max(170,...groups.map(g=>g.length*43+48));
  svg.setAttribute('viewBox',`0 0 ${width} ${height}`);
  const pos=new Map();
  groups.forEach((g,i)=>g.forEach((n,j)=>pos.set(n.index,[45+(width-90)*(max?i/max:.5),height*(j+1)/(g.length+1)])));
  for(const e of state.edges){const [x,y]=pos.get(e.from),[a,b]=pos.get(e.to);svg.append(svgElement('line',{x1:x,y1:y,x2:a,y2:b,stroke:'#7790b0','stroke-width':1.4,'data-edge':`${e.from}:${e.to}:${e.port}`}));}
  for(const n of state.nodes){const [x,y]=pos.get(n.index);svg.append(svgElement('circle',{cx:x,cy:y,r:14,fill:n.op==='parameter'?'#b88b51':n.op==='input'?'#4d99c9':'#668b78','data-node':n.index}));svg.append(svgElement('text',{x,y:y-20,'text-anchor':'middle',fill:'#e6edf8','font-size':12},n.name));}
}
function controls(){
  for(const id of ['step','run','reset','graph','edit','parameter','value'])$(id).disabled=busy||loopActive||!state;
  $('pause').disabled=!running;
  if(state && (state.epoch>=state.cap||state.passed))for(const id of ['step','run'])$(id).disabled=true;
}
async function command(action){
  busy=true;controls();
  try{
    const response=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(action)});
    const result=await response.json();if(!response.ok)throw Error(result.error);
    state=result.state;$('provider').textContent=`Provider ${result.provider} · composition ${result.fingerprint}`;
    draw();status('Native state verified');
    return true;
  }catch(err){status(err.message);return false;}
  finally{busy=false;controls();}
}
$('step').onclick=()=>command({action:'step'});
$('reset').onclick=()=>command({action:'reset'});
$('graph').onchange=()=>command({action:'select',case:$('graph').value});
$('parameter').onchange=()=>{$('value').value=state.weights[Number($('parameter').value)];};
$('edit').onclick=()=>{const value=$('value').value;if(!/^-?\d+$/.test(value)){status('Enter a scaled integer');return;}return command({action:'edit',index:Number($('parameter').value),value:Number(value)});};
$('pause').onclick=()=>{running=false;controls();status('Paused after current step');};
$('run').onclick=async()=>{running=true;loopActive=true;controls();try{while(running&&!state.passed&&state.epoch<state.cap){if(!await command({action:'step'}))break;await new Promise(r=>setTimeout(r,150));}}finally{running=false;loopActive=false;controls();}};
controls();await command({action:'state'});
