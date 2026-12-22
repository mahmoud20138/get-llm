'use strict';
const $ = id => document.getElementById(id);
const canvas = $('space'), ctx = canvas.getContext('2d');
const colors = ['#ffb376','#b99aff','#57e4c0','#939db8'];
let data, selected=0, yaw=0, pitch=0, zoom=1, drag, hits=[], key, changed;
const current = () => data.tasks[selected];
function comparison(){
  const matrix=$('matrix'), verified=data.tasks.some(t=>t.models.length);
  matrix.replaceChildren();
  $('comparison').hidden=!data.tasks.some(t=>t.tiers);
  $('overview').textContent=data.name+' · Tasks and models';
  $('coverage').textContent=verified?'★ Best fit · Catalog alternatives are marked unverified.':
    'No verified matches. All options below are unverified. Local hardware fit is unknown.';
  data.tasks.forEach((task,i)=>{
    const button=document.createElement('button');
    button.textContent=task.title+' ↘';
    button.onclick=()=>{select(i);document.querySelector('main').scrollIntoView()};
    matrix.append(button);
    for(const [label,group] of Object.entries(task.tiers||{})){
      const cell=document.createElement('div'), heading=document.createElement('strong');
      heading.textContent=label;cell.append(heading);
      if(!group.verified.length&&!group.alternatives.length)cell.append('No match');
      for(const item of [...group.verified,...group.alternatives]){
        const row=document.createElement('div'), info=document.createElement('span');
        row.textContent=(item.rank===1?'★ ':'')+item.model;
        info.textContent=' · '+item.effort+(item.verified===false&&verified?' · unverified':'');
        row.append(info);cell.append(row);
      }
      matrix.append(cell);
    }
  });
}
const storage = {
  get(k) { try {return JSON.parse(localStorage.getItem(k)) || {}} catch {return {}} },
  set(k,v) { try {localStorage.setItem(k,JSON.stringify(v));return true} catch {return false} }
};
const pageSize = () => Math.max(2,Math.min(7,Math.floor((canvas.clientHeight-174)/96)));
function draw(){
  if (!data) return;
  const w=canvas.clientWidth,h=canvas.clientHeight,px=Math.min(2,window.devicePixelRatio||1);
  canvas.width=w*px;canvas.height=h*px;ctx.setTransform(px,0,0,px,0,0);
  const small=w<530, mid=h*.51, count=pageSize(), start=Math.floor(selected/count)*count;
  const tasks=data.tasks.slice(start,start+count);
  hits=[];
  function project(x,y,z){
    const X=x*Math.cos(yaw)-z*Math.sin(yaw), Z=x*Math.sin(yaw)+z*Math.cos(yaw);
    const Y=y*Math.cos(pitch)-Z*Math.sin(pitch);
    const depth=Z*Math.cos(pitch)+y*Math.sin(pitch);
    const scale=zoom*1.6/(1.6+depth);
    return {x:w*(.5+X*scale),y:mid+Y*(h-170)*scale,k:scale,z:depth};
  }
  function dot(x,y,r,c){
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=c;ctx.fill();
  }
  // A projected dotted ground plane and a stable star field provide depth cues.
  for(let i=1;i<340;i++) dot(w*(i*.618%1),h*(i*i*.13481%1),i%9===0?1.15:.65,'#afb9ff32');
  for(let z=0;z<20;z++){
    const f=1/(1+z*.1);
    for(let x=-48;x<=48;x++){
      dot(w/2+(x+.5)*29*f,mid+h*.46*f,1.25*f,'#8c87ed4a');
    }
  }
  const nodes=[], edges=[];
  function node(x,y,z,type,label,sub,i,lit){
    const n={...project(x,y,z),type,label,sub,i,lit};
    nodes.push(n);return n;
  }
  const root=node(-.345,0,0,0,data.name,'PROJECT',-1,true);
  tasks.forEach((t,j)=>{
    const i=start+j, y=(j-(tasks.length-1)/2)*Math.min(.29,.78/Math.max(1,tasks.length-1));
    const best=t.models[0], lit=selected===i;
    const task=node(-.015,y,.09*Math.sin(j*2),1,t.title,t.id,i,lit);
    const end=node(.33,y,-.085*Math.cos(j*1.9),best?2:3,best?.name || 'No verified fit',best?.effort || '',i,lit);
    edges.push([root,task],[task,end]);
  });
  for(const [a,b] of edges){
    const m=(a.x+b.x)/2;
    const grad=ctx.createLinearGradient(a.x,a.y,b.x,b.y);
    grad.addColorStop(0,colors[a.type]);grad.addColorStop(1,colors[b.type]);
    ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.bezierCurveTo(m,a.y,m,b.y,b.x,b.y);
    ctx.strokeStyle=grad;ctx.lineWidth=b.lit?2.8:1.6;ctx.globalAlpha=b.lit?.95:.42;
    ctx.setLineDash(b.type===3?[6,6]:[]);ctx.stroke();ctx.setLineDash([]);
    ctx.globalAlpha=1;
  }
  for(const n of nodes.sort((a,b)=>b.z-a.z)){
    const {x,y,k,type,label,lit}=n, c=colors[type];
    const r=[29,18,16,13][type]*Math.min(1.4,k)*(small?.62:1)*(lit?1:.85);
    const aura=ctx.createRadialGradient(x,y,0,x,y,r*3.5);
    aura.addColorStop(0,c+(lit?'66':'35'));aura.addColorStop(1,c+'00');dot(x,y,r*3.5,aura);
    const orb=ctx.createRadialGradient(x-r*.35,y-r*.42,0,x,y,r*1.15);
    orb.addColorStop(0,'#f8fbff');orb.addColorStop(.36,c);orb.addColorStop(1,['#934227','#5934ab','#136d65','#3c445d'][type]);
    dot(x,y,r,orb);
    if(lit||type===0){
      ctx.beginPath();ctx.arc(x,y,r+6,0,Math.PI*2);ctx.strokeStyle=c+'9a';ctx.lineWidth=1.5;ctx.stroke();
      if(!type){ctx.beginPath();ctx.ellipse(x,y,r*1.65,r*.48,-.38,0,Math.PI*2);ctx.strokeStyle=c;ctx.stroke()}
    }
    ctx.textAlign='center';ctx.font=(lit?'600 ':'500 ')+(small?11:14)+'px "Segoe UI",sans-serif';
    const width=w*.295, txt=type===1&&small?n.sub:label;
    let shown=txt;
    while(shown.length>1&&ctx.measureText(shown).width>width-10)shown=shown.slice(0,-1);
    if(shown!==txt)shown+='…';
    const yy=y+r+23;
    ctx.lineWidth=5;ctx.lineJoin='round';ctx.strokeStyle='#101324';ctx.strokeText(shown,x,yy);
    ctx.fillStyle=lit?'#ffffff':'#c9cee6';ctx.fillText(shown,x,yy);
    if(type===2&&!small){
      ctx.font='600 11px monospace';ctx.fillStyle=c;ctx.fillText(n.sub.toUpperCase(),x,yy+17);
    }
    hits.push({...n,r,width});
  }
  $('summary').textContent=data.tasks.length+' tasks  ·  '+data.tasks.filter(t=>t.models.length).length+
    ' matched'+(count<data.tasks.length?'  ·  Showing '+(start+1)+'–'+(start+tasks.length):'')+'  ·  '+data.date;
}
function reset(){yaw=pitch=0;zoom=1;draw()}
function scale(f){zoom=Math.max(.55,Math.min(2.5,zoom*f));draw()}
$('plus').onclick=()=>scale(1.15);$('minus').onclick=()=>scale(1/1.15);$('reset').onclick=reset;
canvas.onwheel=e=>{e.preventDefault();scale(e.deltaY>0?.92:1.08)};
canvas.onkeydown=e=>{
  if(!e.key.startsWith('Arrow'))return;
  e.preventDefault();
  yaw+=e.key==='ArrowLeft'?-.12:e.key==='ArrowRight'?.12:0;
  pitch=Math.max(-1,Math.min(1,pitch+(e.key==='ArrowUp'?-.1:e.key==='ArrowDown'?.1:0)));
  draw();
};
canvas.onpointerdown=e=>{
  canvas.setPointerCapture(e.pointerId);
  drag={x:e.clientX,y:e.clientY,yaw,pitch,moved:false};
};
canvas.onpointermove=e=>{
  if(!drag)return;
  const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(Math.hypot(dx,dy)<4&&!drag.moved)return;
  drag.moved=true;yaw=drag.yaw+dx*.007;pitch=Math.max(-1,Math.min(1,drag.pitch+dy*.008));draw();
};
canvas.onpointercancel=()=>{drag=null};
canvas.onpointerup=e=>{
  if(drag&&!drag.moved){
    const n=[...hits].reverse().find(n=>Math.hypot(e.offsetX-n.x,e.offsetY-n.y)<n.r+11||
      (Math.abs(e.offsetX-n.x)<n.width/2 && Math.abs(e.offsetY-n.y-n.r-23)<13));
    if(n){if(n.i<0)reset();else select(n.i)}
  }
  drag=null;
};
new ResizeObserver(draw).observe(canvas);

function update(){
  const status=$('status').value;
  $('copy').textContent=status==='Not started'?'Copy start prompt':status==='Done'?'Copy review prompt':'Copy resume prompt';
  $('feedback').textContent=data.demo?'Demo only · fictional models':'Paste the prompt into your AI agent.';
  $('warning').textContent=changed?'Project changed since your last save. Check the note before continuing.':'';
  $('fallback').hidden=true;
}
function save(){
  const ok=storage.set(key,{note:$('note').value,status:$('status').value,revision:data.revision});
  $('saved').textContent=ok?'Saved in this browser':'Storage unavailable';
  changed=false;update();
}
function select(i){
  selected=i;
  const t=current(),best=t.models[0];
  key='get-llm:'+data.key+':'+t.title+':'+data.tasks.slice(0,i).filter(x=>x.title===t.title).length;
  const saved=storage.get(key);
  storage.set('get-llm:last:'+data.key,{title:t.title,id:t.id});
  $('tasks').value=i;
  $('title').textContent=t.title;
  $('meta').textContent=[t.family,t.risk+' risk','Complexity '+t.complexity+'/8'].join('  ·  ');
  $('links').textContent=t.depends_on.length?'Depends on '+t.depends_on.join(', '):'';
  $('model').textContent=best?.name||t.reason||'No verified fit';
  $('match').textContent=best?(data.demo?'Sample model':'Best model'):'Unranked';
  $('effort').textContent=best?'Thinking level · '+best.effort:
     t.blocked?'Resolve this before starting.':'No model met all checks. You can still copy the task context.';
  $('pick').classList.toggle('empty',!best);
  $('alternatives').hidden=!best&&!t.tiers;
  $('ranked').replaceChildren();
  const tiers=t.tiers||{'Demo':{verified:t.models.map(m=>({...m,model:m.name})),alternatives:[]}};
  for(const [tier,group] of Object.entries(tiers)){
    const head=document.createElement('h4');head.textContent=tier;$('ranked').append(head);
    for(const row of [...group.verified,...group.alternatives]){
      const line=document.createElement('div');
      line.textContent=row.model+' · '+row.effort+(row.verified===false?' · Unverified':'');
      $('ranked').append(line);
    }
    if(!group.verified.length&&!group.alternatives.length)$('ranked').append('No verified fit');
  }
  $('note').value=saved.note||'';
  $('status').value=saved.status||'Not started';
  $('saved').textContent=saved.revision?'Saved in this browser':'Local to this browser';
  changed=!!saved.revision&&saved.revision!==data.revision;
  update();draw();
}
$('tasks').onchange=e=>select(+e.target.value);
$('back').onclick=()=>select((selected+data.tasks.length-1)%data.tasks.length);
$('next').onclick=()=>select((selected+1)%data.tasks.length);
$('status').onchange=save;
$('note').oninput=()=>{
  if($('note').value&&$('status').value==='Not started')$('status').value='In progress';
  save();
};
$('clear').onclick=()=>{$('note').value='';save()};
$('copy').onclick=async()=>{
  const t=current(), best=t.models[0], mode=$('status').value;
  const action=t.blocked?'Clarify':mode==='Done'?'Review':mode==='Not started'?'Start':'Resume';
  const text=[
    data.demo?'Fictional demo. Do not execute.':'',
    action+' this task in '+data.name+': '+t.title,
    best?'Suggested model: '+best.name+' · thinking level: '+best.effort:'No verified recommendation: '+t.reason,
    t.depends_on.length?'Prerequisites: '+t.depends_on.map(id=>data.tasks.find(x=>x.id===id)?.title||id).join('; '):'',
    t.acceptance?'Acceptance criteria: '+t.acceptance.replace(/^Acceptance:\s*/i,''):'',
    $('note').value?'Progress note: '+$('note').value:'',
    t.risk==='high'?'Require independent review.':'',
    t.blocked?'Resolve the missing decision before making changes.':'Check the current project state before acting. Preserve completed work and verify the result.'
  ].filter(Boolean).join('\n');
  try{await navigator.clipboard.writeText(text);$('feedback').textContent='Copied. Paste into your agent.'}
  catch{$('fallback').hidden=false;$('fallback').value=text;$('fallback').select();$('feedback').textContent='Select and copy this prompt.'}
};
async function load(){
  $('reload').disabled=true;
  $('summary').textContent='Reading tasks…';
  try{
    const res=await fetch('/project',{headers:{'X-Get-LLM':'graph'}});
    if(!res.ok)throw Error('Unable to read this project. Check its path and reload.');
    const next=await res.json();
    if(!next.tasks.length)throw Error('No tasks found. Supply a goal.');
    data=next;
    comparison();
    $('mode').textContent=data.demo?'Fictional demo':'Local';
    $('mode').classList.toggle('demo',data.demo);
    $('name').textContent=data.name;
    document.title=data.name+' · Fit';
    $('tasks').replaceChildren(...data.tasks.map((t,i)=>new Option(t.id+'   '+t.title,i)));
    const last=storage.get('get-llm:last:'+data.key);
    document.querySelector('aside').hidden=false;
    const prior=data.tasks.findIndex(t=>t.title===last.title&&t.id===last.id);
    select(prior>=0?prior:Math.max(0,data.tasks.findIndex(t=>t.title===last.title)));
  }catch(e){
    data=null;canvas.width=canvas.width;document.querySelector('aside').hidden=true;$('comparison').hidden=true;
    $('name').textContent='Graph unavailable';$('summary').textContent=e.message;
  }finally{$('reload').disabled=false}
}
$('reload').onclick=load;load();
