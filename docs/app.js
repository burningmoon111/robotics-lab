"use strict";
const $=id=>document.getElementById(id),cv=$('map'),ctx=cv.getContext('2d');
const icons={
help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2l-2 2v1m0 3h.01',
github:'M8 21v-3c-4 1-4-2-6-2m14 5v-4q0-1-1-2c5-.5 7-3 6-8l-2-2V2l-4 2H9L5 2v3L3 7c-1 5 1 7 6 8l-1 2v2',
map:'M3 6l6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15m6-12v15',
down:'M6 9l6 6 6-6',pen:'M4 16L16 4l4 4L8 20l-5 1zM13 7l4 4',
erase:'M4 16L15 5l6 6-9 9H8zM8 12l6 6m-2 2h9',
start:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
flag:'M5 22V3h14l-3 5 3 5H5',trash:'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
tune:'M3 7h5m4 0h9M3 17h10m4 0h4M8 5h4v4H8zM13 15h4v4h-4z',
reset:'M3 10a9 9 0 1 1 1 7M3 4v6h6',play:'M6 4l14 8-14 8z',pause:'M7 5h3v14H7zM14 5h3v14h-3z',step:'M4 5l10 7-10 7zM19 5v14',bars:'M4 20V9h3v11zM11 20V4h3v16zM18 20V12h3v8z'};
const icon=k=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="'+(['play','pause'].includes(k)?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+icons[k]+'"/></svg>';
document.querySelectorAll('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon)));
let scene=world(0),alg=0,mode='draw',results=[],current=null,pos=0,running=false,raf,last,drag=null,prev=null;
const speeds=[.25,.5,1,2,4,8],point=p=>[X(p)*25+12.5,Y(p)*25+12.5];
function segment(a,b,color,width){
 ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(...point(a));ctx.lineTo(...point(b));ctx.stroke()
}
function dot(x,y,r,fill){ctx.fillStyle=fill;ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fill()}
function draw(){
 $('kind').textContent=alg===2?'采样次数':'扩展格数';
 $('seen').textContent=!current?'—':pos>=current.events.length?current.count:alg===2?(current.events[Math.floor(pos)-1]?.[2]||0):Math.floor(pos);
 $('length').textContent=current?.found&&pos>=end()?current.length.toFixed(2):'—';
 const g=ctx;g.clearRect(0,0,1200,750);g.lineCap='round';
 g.fillStyle='#1b2835';
 for(let x=0;x<1200;x+=25)g.fillRect(x,0,1,750);
 for(let y=0;y<750;y+=25)g.fillRect(0,y,1200,1);
 for(let p=0;p<W*H;p++){
  let x=X(p)*25,y=Y(p)*25;
  if(scene.walls.has(p)){
   g.fillStyle='#27374a';g.fillRect(x+1,y+1,24,24);
   g.fillStyle='#475d74';g.fillRect(x+1,y+1,24,21);
   g.fillStyle='#63788d';g.fillRect(x+1,y+1,24,1)
  }else if(!(X(p)%4||Y(p)%4)){g.fillStyle='#43505f';g.fillRect(x-1,y-1,3,3)}
 }
 if(current){
  let {events,path}=current;
  if($('explore').checked){
   for(let i=0;i<Math.min(events.length,Math.floor(pos));i++){
    const [a,p]=events[i],[x,y]=point(p);
    if(alg===2){segment(a,p,'#329f99',2.3);dot(x,y,3.7,'#57c7be')}
    else{g.fillStyle=i>pos-8?'#287e79':'#174344';g.fillRect(x-11.5,y-11.5,23,23);dot(x,y,1.65,'#41978b')}
   }
  }
  const n=Math.min(path.length,Math.floor(pos)-events.length);
  g.shadowColor='#b5ff70';g.shadowBlur=10;
  for(let i=1;i<n;i++)segment(path[i-1],path[i],'#bdff70',6);
  g.shadowBlur=0;
  for(let i=1;i<n-1;i++){
   if((path[i]-path[i-1])!==(path[i+1]-path[i])){
    dot(...point(path[i]),6,'#bdf779');dot(...point(path[i]),2.8,'#20362b')
   }
  }
  if(n>0&&n<path.length)dot(...point(path[n-1]),8,'white')
 }
 for(let p of [scene.start,scene.goal]){
  let [x,y]=point(p),a=p===scene.start,color=a?'#5dbaff':'#ffa05a';
  dot(x,y,27,color+'35');dot(x,y,18,color);dot(x,y,14,'#102032');
  if(a)dot(x,y,7,color);
  else{g.fillStyle=color;g.fillRect(x-5,y-8,2.5,17);g.beginPath();g.moveTo(x-4,y-8);g.lineTo(x+9,y-3);g.lineTo(x-4,y+2);g.fill()}
 }
}
function config(){
 const desc=['结合已走距离和到终点的估计距离，优先探索更有希望的方向。','从起点向外逐层扩展，优先处理累计距离最短的格子。','向随机位置生长搜索树，找到第一条可行路径就停止。'];
 $('desc').textContent=desc[alg];$('rrt').hidden=alg!==2;
 for(let b of document.querySelectorAll('[data-alg]')){b.classList.toggle('sel',+b.dataset.alg===alg);b.setAttribute('aria-pressed',+b.dataset.alg===alg)}
 $('rate').textContent=speeds[$('speed').value]+'×';$('percent').textContent=$('bias').value+'%';
}
function compute(i){
 const opts={bias:+$('bias').value};
 for(const k of ['seed','budget']){let el=$(k);opts[k]=Math.max(+el.min,Math.min(+el.max,Math.round(+el.value)));el.value=opts[k]}
 return solve(scene,i,opts)
}
function table(){
 $('rows').innerHTML=names.map((s,i)=>{
 const r=results[i];return '<tr><td>'+s+'</td><td>'+(r?(r.found?'已找到':i===2?'预算耗尽':'无路可达'):'待运行')+'</td><td>'+(r?.found?r.length.toFixed(2):'—')+'</td><td>'+(r?r.count+(i===2?' 次':' 格'):'—')+'</td><td>'+(r?r.ms<.1?'&lt; 0.10 ms':r.ms.toFixed(2)+' ms':'—')+'</td><td><button data-replay="'+i+'">'+(r?'回放':'运行')+'</button></td></tr>'
 }).join('');
 const [a,b]=results;
 $('summary').textContent=a?.found&&b?.found?'A* 比 Dijkstra 少扩展 '+(b.count-a.count)+' 格':'同一张地图 · 同一起终点'
}
const end=()=>current?current.events.length+current.path.length:0;
function refresh(){
 let done=current&&pos>=end();
 $('status').textContent=!current?'等待运行':names[alg]+'  /  '+(done?current.found?'已到达 · '+current.length.toFixed(2)+' 格':alg===2?'预算耗尽':'无路可达':running?'搜索中':'已暂停');
 $('status').classList.toggle('fail',!!done&&!current.found);
 $('play').innerHTML=running?icon('pause')+'暂停':icon('play')+(current&&!done?'继续运行':'运行算法');
 draw()
}
function halt(){running=false;cancelAnimationFrame(raf)}
function reset(){halt();current=null;pos=0;results=[];table();refresh()}
function tick(now){
 const speed=speeds[$('speed').value],dt=Math.min(70,now-last);last=now;
 const len=current.events.length;
 pos=Math.min(end(),pos+dt*speed*(pos<len?Math.max(1,len)/2300:Math.max(1,current.path.length)/850));
 if(pos>=end()){halt();results[alg]=current;table();refresh();return}
 draw();raf=requestAnimationFrame(tick)
}
function run(step=false,replay=false){
 if(running&&!step&&!replay){halt();refresh();return}
 halt();
 if(!current||pos>=end()||replay){current=replay&&results[alg]||compute(alg);pos=0}
 if(step||!end()){pos=Math.min(end(),Math.floor(pos)+1);if(pos>=end()){results[alg]=current;table()}}
 else{running=true;last=performance.now();raf=requestAnimationFrame(tick)}
 refresh()
}
function select(i){halt();alg=i;config();current=results[i]||null;pos=end();refresh()}
$('play').onclick=()=>run();$('step').onclick=()=>run(true);
$('compare').onclick=()=>{halt();results=names.map((_,i)=>compute(i));select(alg);table();$('results').scrollIntoView({behavior:'smooth',block:'nearest'})};
$('rows').onclick=e=>{if(e.target.dataset.replay!==undefined){select(+e.target.dataset.replay);run(false,true);cv.scrollIntoView({block:'nearest'})}};
document.querySelectorAll('[data-alg]').forEach(b=>b.onclick=()=>select(+b.dataset.alg));
function tool(m){mode=m;document.querySelectorAll('[data-mode]').forEach(b=>{b.classList.toggle('sel',b.dataset.mode===m);b.setAttribute('aria-pressed',b.dataset.mode===m)})}
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>tool(b.dataset.mode));
$('preset').onchange=()=>{scene=world($('preset').selectedIndex);reset()};
$('clear').onclick=()=>{scene.walls.clear();reset()};
$('reset').onclick=()=>{for(const k of ['bias','seed','budget','speed'])$(k).value=$(k).defaultValue;$('explore').checked=true;tool('draw');config();$('preset').onchange()};
$('speed').oninput=config;$('explore').onchange=draw;
for(const k of ['bias','budget','seed'])$(k).oninput=()=>{results[2]=null;if(alg===2)select(2);table();config()};
function cell(e){
 const b=cv.getBoundingClientRect();
 return id(Math.min(W-1,Math.max(0,Math.floor((e.clientX-b.left)/b.width*W))),Math.min(H-1,Math.max(0,Math.floor((e.clientY-b.top)/b.height*H))))
}
function edit(e){
 if(!drag)return;
 const p=cell(e);
 if(drag==='start'||drag==='goal'){
  if(!scene.walls.has(p)&&p!==scene[drag==='start'?'goal':'start'])scene[drag]=p
 }else{
  let a=prev??p,dx=X(p)-X(a),dy=Y(p)-Y(a),n=Math.max(1,Math.abs(dx),Math.abs(dy));
  for(let t=0;t<=n;t++){
   let q=id(X(a)+Math.round(dx*t/n),Y(a)+Math.round(dy*t/n));
   if(q!==scene.start&&q!==scene.goal)scene.walls[drag==='erase'?'delete':'add'](q)
  }
 }
 prev=p;draw()
}
cv.onpointerdown=e=>{
 if(!e.isPrimary)return;cv.setPointerCapture(e.pointerId);
 let p=cell(e);drag=p===scene.start?'start':p===scene.goal?'goal':e.button===2?'erase':mode;prev=null;reset();edit(e)
};
cv.onpointermove=e=>{if(e.isPrimary)edit(e)};
cv.onlostpointercapture=cv.onpointercancel=cv.onpointerup=()=>{drag=null;prev=null};cv.oncontextmenu=e=>e.preventDefault();
$('help').onclick=()=>$('guide').showModal();
document.onkeydown=e=>{if($('guide').open||e.target!==document.body)return;if(['Space','ArrowRight'].includes(e.code)){e.preventDefault();run(e.code==='ArrowRight')}};
config();tool('draw');results=names.map((_,i)=>compute(i));select(0);table();
