/** Exercise buffer preservation, timing, local node motion and two weights per sample. */
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {withPoseClips} from '../skills/avatar-studio/scripts/pose-clips.mjs';

const floats = [0,0,0, 1,0,0, 0,1,0, 0,0,0, 0,0,.5, 0,0,0, 0,0,0, 0,0,0, 0,0,.5];
const raw = Buffer.alloc(floats.length*4);
floats.forEach((x,i)=>raw.writeFloatLE(x,4*i));
const doc = {
  asset:{version:"2.0"},scene:0,scenes:[{nodes:[0]}],
  nodes:[{name:"Turn",children:[1]},{name:"Expression",mesh:0}],
  meshes:[{primitives:[{attributes:{POSITION:0},targets:[{POSITION:1},{POSITION:2}]}]}],
  buffers:[{byteLength:raw.length}],
  bufferViews:[0,1,2].map(i=>({buffer:0,byteOffset:i*36,byteLength:36,target:34962})),
  accessors:[0,1,2].map(i=>({bufferView:i,componentType:5126,count:3,type:"VEC3",
    min:[0,0,0],max:i?[0,0,.5]:[1,1,0]}))
};
function file(data=doc){
  const s=Buffer.from(JSON.stringify(data));
  const str=Buffer.concat([s,Buffer.alloc((4-s.length%4)%4,32)]);
  const header=Buffer.alloc(20),body=Buffer.alloc(8);
  [0x46546c67,2,str.length+raw.length+28,str.length,0x4e4f534a].forEach((x,i)=>header.writeUInt32LE(x,i*4));
  body.writeUInt32LE(raw.length,0);body.writeUInt32LE(0x004e4942,4);
  return Buffer.concat([header,str,body,raw]);
}
const q={node:0,path:'rotation',samples:[[0,0,0,1],[0,0,-.6,-.8],[0,0,0,1]]};
const weights={node:1,path:'weights',samples:[[0,0],[.7,.2],[0,0]]};
const action={name:'Nod',fps:30,tracks:[q,weights]};
const second={name:'Raise',fps:24,tracks:[{node:0,path:'translation',samples:[[0,0,0],[0,.2,0]]}]};
const original=file(), before=Buffer.from(original);
const result=withPoseClips(original,[action,second]);
assert.deepEqual(original,before);
assert.equal(result.length,result.readUInt32LE(8));
const n=result.readUInt32LE(12);
const info=JSON.parse(result.toString('utf8',20,20+n));
assert.equal(result.readUInt32LE(20+n),info.buffers[0].byteLength);
assert.deepEqual(result.subarray(28+n,28+n+raw.length),raw);
for (const k of ['nodes','meshes','scenes'])assert.deepEqual(info[k],doc[k]);
const [clip,other]=info.animations;
assert.equal(other.name,'Raise');
assert.equal(clip.samplers.length,2);
assert.equal(clip.samplers[0].input,clip.samplers[1].input);
function read(index){
  const a=info.accessors[index];
  const v=info.bufferViews[a.bufferView];
  const k=28+n+v.byteOffset;
  return Array.from({length:v.byteLength/4},(_,i)=>result.readFloatLE(k+4*i));
}
assert.deepEqual(read(clip.samplers[0].input),[0,Math.fround(1/30),Math.fround(2/30)]);
assert.equal(info.accessors[clip.samplers[1].output].count,6);
assert.deepEqual(read(clip.samplers[1].output),weights.samples.flat().map(Math.fround));
assert.ok(read(clip.samplers[0].output)[7]>.79);
assert.equal(q.samples[1][3],-.8);
for(const bad of [[], [action,action], [{...action,fps:0}], [{...action,tracks:[q,q]}],
  ...[{node:9},{path:"angles"},{path:["scale"]},{samples:[[0,0,0,1],[0,0,0,0]]},
      {samples:[[0,0,0,1],[0,0,0,NaN]]},{samples:[[0],[1]]},{path:'weights'}]
    .map(mod=>[{...action,tracks:[{...q,...mod}]}])]){
  assert.throws(()=>withPoseClips(original,bad));
}
assert.throws(()=>withPoseClips(original,[{...action,tracks:[q,second.tracks[0]]}]));
assert.throws(()=>withPoseClips(result,[action]));
assert.throws(()=>withPoseClips(file({...doc,images:[{uri:'outside.png'}]}),[action]));
assert.throws(()=>withPoseClips(file({...doc,nodes:[{matrix:Array(16).fill(0)}]}),[action]));
assert.throws(()=>withPoseClips(original.subarray(0,-1),[action]));
if(process.argv[2]){
  const validator=await import(pathToFileURL(resolve(process.argv[2])).href);
  const {issues}=await (validator.validateBytes??validator.default.validateBytes)(new Uint8Array(result));
  assert.equal(issues.numErrors+issues.numWarnings,0,JSON.stringify(issues.messages));
  console.log("Validated two embedded clips");
}
console.log("Pose clip tests passed");
