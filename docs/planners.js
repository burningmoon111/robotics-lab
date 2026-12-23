"use strict";
const W=48,H=30, id=(x,y)=>y*W+x, X=p=>p%W, Y=p=>Math.floor(p/W);
const dist=(p,q)=>Math.hypot(X(p)-X(q),Y(p)-Y(q));
const names=['A*','Dijkstra','RRT'];
function world(n) {
 const walls=new Set();
 function block(a,b,w,h){for(let y=b;y<b+h;y++)for(let x=a;x<a+w;x++)walls.add(id(x,y))}
 const layouts=[
 [[3,4,8,3],[3,11,8,3],[3,18,8,3],[3,25,8,2],[14,3,3,11],[14,17,3,10],[20,5,7,3],[20,12,7,3],[20,19,7,3],[20,26,7,2],[30,3,3,8],[30,14,3,13],[36,3,8,3],[36,10,8,3],[36,17,8,3],[36,24,8,3]],
 [[10,0,3,22],[22,8,3,22],[34,0,3,22]],
 [[9,7,20,3],[26,10,3,10],[9,20,20,3],[36,0,3,11],[36,19,3,11]]];
 if(n<3) layouts[n].forEach(b=>block(...b));
 if(n===3)for(let y=3;y<27;y+=6)for(let x=5;x<43;x+=7)if(Math.random()<.85)block(x,y,3+Math.floor(Math.random()*3),2+Math.floor(Math.random()*3));
 return {walls,start:n===0?id(5,23):id(3,15),goal:n===0?id(41,8):id(44,15)};
}
// Visit all intersected cells, including corner contacts.
function clear(a,b,walls){
 let x=X(a),y=Y(a),u=X(b)-x,v=Y(b)-y,s=Math.sign(u),t=Math.sign(v);
 u=Math.abs(u);v=Math.abs(v);
 for(let i=0,j=0;i<u||j<v;){
  const d=(2*i+1)*v-(2*j+1)*u;
  if(d===0&&(walls.has(id(x+s,y))||walls.has(id(x,y+t))))return false;
  if(d<=0){x+=s;i++} if(d>=0){y+=t;j++}
  if(walls.has(id(x,y)))return false;
 }
 return true;
}
function solve(scene,alg,{budget=1200,bias=10,seed=7}={}){
 const {start,goal,walls}=scene, t0=performance.now(),parent=new Map([[start,null]]),events=[];
 let count=0,found=false;
 if(alg===2){
  let state=seed>>>0;
  const rand=()=>{state=(Math.imul(1664525,state)+1013904223)>>>0;return state/4294967296};
  const free=Array.from({length:W*H},(_,i)=>i).filter(p=>!walls.has(p));
  while(count<budget){
   count++;
   let target=rand()*100<bias?goal:free[Math.floor(rand()*free.length)],a,min=Infinity;
   for(const p of parent.keys()){
    let r=(X(p)-X(target))**2+(Y(p)-Y(target))**2;
    if(r<min){min=r;a=p}
   }
   if(!min)continue;
   const scale=Math.min(1,5/Math.sqrt(min));
   let b=id(Math.round(X(a)+(X(target)-X(a))*scale),Math.round(Y(a)+(Y(target)-Y(a))*scale));
   if(parent.has(b)||!clear(a,b,walls))continue;
   parent.set(b,a);events.push([a,b,count]);
   if(b!==goal&&dist(b,goal)<=5&&clear(b,goal,walls)){parent.set(goal,b);events.push([b,goal,count])}
   if(parent.has(goal)){found=true;break}
  }
 }else{
  const h=p=>{let a=Math.abs(X(p)-X(goal)),b=Math.abs(Y(p)-Y(goal));return alg?0:Math.max(a,b)+(Math.SQRT2-1)*Math.min(a,b)};
  const cost=new Map([[start,0]]),open=new Set([start]);
  while(open.size){
   let a,min=Infinity;
   for(const p of open){
    let f=cost.get(p)+h(p);
    if(f<min-1e-9||(Math.abs(f-min)<1e-9&&h(p)<h(a))){min=f;a=p}
   }
   open.delete(a);count++;events.push([parent.get(a),a]);
   if(a===goal){found=true;break}
   for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++){
    let x=X(a)+i,y=Y(a)+j;
    if(x<0||x>=W||y<0||y>=H||(!i&&!j))continue;
    let b=id(x,y),g=cost.get(a)+(i&&j?Math.SQRT2:1);
    if(g+1e-9<(cost.get(b)??Infinity)&&clear(a,b,walls)){
     parent.set(b,a);cost.set(b,g);open.add(b);
    }
   }
  }
 }
 let path=[],length=0;
 if(found)for(let p=goal;p!==null;p=parent.get(p)){
  if(path.length)length+=dist(p,path[path.length-1]);path.push(p)
 }
 return {alg,events,path:path.reverse(),length,count,found,ms:performance.now()-t0};
}
if(typeof module!=='undefined')module.exports={solve,world,clear,id};
