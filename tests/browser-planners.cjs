const {world,solve,id,clear}=require('../docs/planners.js');
const assert=require('node:assert/strict');
for(const n of [0,1,2,4]){
 const scene=world(n),a=solve(scene,0),b=solve(scene,1);
 assert(a.found&&b.found&&Math.abs(a.length-b.length)<1e-8);
 for(let seed=0;seed<30;seed++){
  const r=solve(scene,2,{seed});
  for(const {path,found} of [a,b,r]){
   if(!found)continue;
   assert.equal(path[0],scene.start);assert.equal(path.at(-1),scene.goal);
   for(let i=1;i<path.length;i++)assert(clear(path[i-1],path[i],scene.walls));
  }
 }
}
const scene=world(1);
assert(!solve(scene,2,{bias:100}).found);
assert(solve(scene,2,{bias:10}).found);
assert(!clear(0,id(1,1),new Set([1])));
for(let i=0;i<48;i++)scene.walls.add(id(i,15-1));
for(let y=0;y<30;y++)scene.walls.add(id(7,y));
for(let i=0;i<3;i++)assert(!solve(scene,i).found);
console.log('All planner checks passed')
