import {strict as assert} from 'node:assert';
import {SpringBank, clearanceOffset, swingAngle} from '../skills/avatar-studio/assets/spring-player.mjs';

const responses = {fast:{hz:2.65,damping:.46}, slow:{hz:1.45,damping:.52}};
const base = {strength:'level',response:'fast',limits:[90,90,90],matrix:[[1,0,0],[0,1,0],[0,0,1]]};
const targets = {
  comb:base,
  fabric:{...base,response:'slow',limits:[1,5,10],matrix:[[0,0,5],[0,-.7,.02],[0,.5,.3]]}
};
const spec = {responses,targets};
const m = new SpringBank(spec);
const zero = [0,0,0], x = [.23,.12,-.55];
const near = (a,b) => assert.ok(Math.abs(a-b) < 1e-12, a+' != '+b);
const dt = 1/30;
assert.deepEqual(m.step(zero,dt).comb, zero);
assert.ok(!m.active);
// For a single step the two half-impulses evolve independently in closed form.
function response(t,{hz,damping}) {
  const w=2*Math.PI*hz, k=w*damping, wd=w*Math.sqrt(1-damping*damping);
  return Math.exp(-k*t)*(Math.cos(wd*t)+k*Math.sin(wd*t)/wd);
}
let time=0;
for(let i=0;i<125;i++){
  time+=i%2 ? dt/3 : dt;
  const {comb,fabric} = m.step(x,i%2 ? dt/3 : dt,{level:.5});
  function reference(r) {
    return x.map(value=>-.25*value*(response(time,r)+response(time-dt,r)));
  }
  const fast=reference(responses.fast),slow=reference(responses.slow);
  comb.forEach((v,j)=>near(v,fast[j]));
  near(fabric[0], Math.max(-Math.PI/360,Math.min(Math.PI/360,5*slow[2])));
  near(fabric[1], Math.max(-Math.PI/72,Math.min(Math.PI/72,-.7*slow[1]+.02*slow[2])));
  if(!i)assert.ok(m.active);
}
assert.ok(!m.active);
assert.deepEqual(m.step(zero,0).comb,zero);
assert.ok(m.step(x,dt,{level:0}).comb.every(v=>v===0));
m.reset();
assert.ok(!m.active);
assert.throws(()=>m.step(x,-1));
assert.throws(()=>m.step([0,NaN,0],.01));
assert.throws(()=>m.step(x,dt,{level:Infinity}));
assert.throws(()=>new SpringBank({targets,responses:{...responses,fast:{hz:1,damping:1}}}));
assert.throws(()=>new SpringBank({responses,targets:{a:{...base,response:'bogus'}}}));
assert.throws(()=>new SpringBank({responses,targets:{a:{...base,matrix:[[1,1],[1,0,1],[1,0,0]]}}}));
console.log('Spring player passed');
const lift = {delta:[0,.005,.004], responses:[[2.,-1.,0.],[-.2,.7,0.]]};
assert.deepEqual(clearanceOffset(lift, [0,0,0]), [0,0,0]);
near(clearanceOffset(lift, [.2,.1,.6])[1], .0015);
near(clearanceOffset(lift, [-.2,.1,0])[2], .00044);
assert.deepEqual(clearanceOffset(lift, [1.,0.,0.]), lift.delta);
assert.throws(() => clearanceOffset(lift, [NaN,0,0]));
console.log("PASS pose offsets");

const rad = n => n*Math.PI/180;
const gate = {axis:[1,0,0],angle:rad(48),interval:[rad(40),rad(90)],
  rows:[[['Knee','X',-1],['Leg','X',-.8]],[['Other','X',-1]]]};
near(swingAngle(gate),0);
near(swingAngle(gate,{Knee:[rad(-73),0,0],Leg:[rad(10),0,0]}),rad(24));
near(swingAngle(gate,{Other:[rad(-98),0,0]}),rad(48));
assert.throws(()=>swingAngle({...gate,axis:[.5,0,0]}),/Invalid/);
assert.throws(()=>swingAngle(gate,{Leg:[0,0,NaN]}),/Invalid/);
