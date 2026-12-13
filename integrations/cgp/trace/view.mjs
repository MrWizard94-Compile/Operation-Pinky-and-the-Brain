const $=id=>document.getElementById(id)
const label=(id,value)=>{$(id).textContent=value}
let row, tick, selected, timer
function pause(){clearInterval(timer);timer=null;label('play','Replay')}
function draw(){
  const events=row.steps.slice(0,tick), tasks=row.tasks
  const depth=[-1], points=[], layers=[]
  for(const task of tasks){
    const d=1+Math.max(-1,...task.inputs.map(x=>depth[x]))
    depth.push(d)
    ;(layers[d]??=[]).push(task.id)
  }
  layers.forEach((ids,d)=>ids.forEach((id,i)=>{
    points[id]=[20+d*148,18+(3-ids.length)*44+i*88]
  }))
  const event=id=>events.find(e=>e.id===id)
  const edges=tasks.map(t=>t.inputs.map(id=>{
    const [x,y]=points[id], [a,b]=points[t.id],mid=(x+116+a)/2
    return '<path fill="none" stroke="'+(event(id)?'#62dfc3':'#576b82')+'" stroke-width="2" marker-end="url(#arr)" d="M'+(x+116)+' '+(y+32)+' C'+mid+' '+(y+32)+' '+mid+' '+(b+32)+' '+(a-4)+' '+(b+32)+'"/>'
  }).join('')).join('')
  const nodes=tasks.map(t=>{
    const [x,y]=points[t.id],e=event(t.id)
    const color=!e?'#405873':e.status==='Produced'?'#5adaba':'#e9ae62'
    return '<g role="button" tabindex="0" data-id="'+t.id+'" transform="translate('+x+' '+y+')"><rect width="116" height="64" rx="9" fill="'+(selected===t.id?'#25405c':'#172536')+'" stroke="'+color+'" stroke-width="'+(selected===t.id?3:1.4)+'"/><text x="10" y="24">'+t.id+' · '+t.kind+'</text><text class="sub" x="10" y="46">'+(e?e.status+(e.value==null?'':' '+e.value):row.steps.length?'Pending':'No evidence')+'</text></g>'
  }).join('')
  $('canvas').innerHTML='<svg viewBox="0 0 '+(layers.length*148+8)+' 276" aria-label="Directed task dependencies"><defs><marker id="arr" markerWidth="5" markerHeight="6" refX="4" refY="3" orient="auto"><path d="M0 0L5 3L0 6Z" fill="#94afcc"/></marker></defs>'+edges+nodes+'</svg>'
  const choose=id=>{selected=+id;draw()}
  document.querySelectorAll('g[data-id]').forEach(g=>{
    g.onclick=()=>choose(g.dataset.id)
    g.onkeydown=e=>{if(e.key==='Enter')g.onclick()}
  })
  const body=document.querySelector('tbody')
  body.replaceChildren()
  for(const [i,e] of events.entries()){
    const tr=body.insertRow()
    tr.onclick=()=>choose(e.id)
    if(e.id===selected)tr.className='active'
    for(const val of [i+1,'#'+e.id,tasks[e.id-1].kind,e.status,e.value??'—'])tr.insertCell().textContent=val
  }
  const t=tasks[selected-1],e=event(t.id)
  label('detail','Agent #'+t.id+' · '+t.kind+' · Priority '+t.priority+' • Inputs '+(t.inputs.join(', ')||'from request')+' • '+(e?e.status+' · '+(e.value??'No value'):row.steps.length?'Not yet shown':'No recorded result'))
  label('notice',!row.steps.length?'No committed trace':tick===row.steps.length?(row.value===null?'No feasible mask':'Mask '+row.value):'')
  $('cursor').value=tick
  label('tick',tick+' / '+row.steps.length)
  $('prev').disabled=!tick
  $('next').disabled=tick===row.steps.length
  $('play').disabled=$('cursor').disabled=!row.steps.length
}
function seek(n){tick=n;selected=row.steps[n-1]?.id??1;draw()}
async function open(){
  const raw=await (await fetch('archive.json',{cache:'no-store'})).arrayBuffer()
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),n=>n.toString(16).padStart(2,'0')).join('')
  if(digest!=='9c738648d485d00b44e211b912c4d6140d165fe20fe9017496459bebdf3b8f07')throw Error()
  const data=JSON.parse(new TextDecoder().decode(raw))
  if(data.version!==1)throw Error()
  for(const r of data.rows)$('pick').add(new Option((r.index+1)+' · '+r.name+' · '+r.state,r.index))
  for(const [k,v] of Object.entries(data.refusals)){
    const item=document.createElement('div')
    item.textContent=k+' — Refused ('+v+')'
    $('refused').append(item)
  }
  $('pick').onchange=()=>{
    pause()
    row=data.rows[+$('pick').value]
    label('state',row.state)
    label('boundary',['Before intent','Intent saved','Before commit','Committed before acknowledgement','Acknowledged before retirement','Retired'][row.stop])
    label('title',row.name.toUpperCase()+' / Run '+row.id+' · Seed '+row.seed)
    label('key',row.key);label('seal',row.receipt??'No committed receipt')
    $('cursor').max=row.steps.length
    seek(row.steps.length)
  }
  $('cursor').oninput=()=>{pause();seek(+$('cursor').value)}
  $('prev').onclick=()=>{pause();seek(tick-1)}
  $('next').onclick=()=>{pause();seek(tick+1)}
  $('play').onclick=()=>{
    if(timer){pause();return}
    if(tick===row.steps.length)seek(0)
    label('play','Pause')
    timer=setInterval(()=>{seek(tick+1);if(tick===row.steps.length)pause()},400)
  }
  $('pick').disabled=false
  $('pick').value='9'
  $('pick').onchange()
  $('ui').hidden=false
}
open().catch(()=>label('failure','Refused — missing, altered or unsupported G1 archive.'))
