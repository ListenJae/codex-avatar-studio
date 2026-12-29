import assert from "node:assert/strict";
import {posedPly} from "../skills/avatar-studio/scripts/three_surface.mjs";

const p={
  clone(){return Object.create(this);},
  applyMatrix4(m){this.y+=m.offset;return this;}
};
let updates=0;
const mesh={
  position:p, matrixWorld:{offset:3}, isMesh:true, isSkinnedMesh:true,
  skeleton:{update(){updates++;}},
  geometry:{attributes:{position:{count:3}},drawRange:{start:0,count:Infinity}},
  getVertexPosition(i,out){out.x=i;out.y=i*2;out.z=i*4;return out;}
};
const indexed={...mesh,geometry:{...mesh.geometry,index:{count:3,getX:i=>2-i}}};
const data=posedPly([mesh,indexed]);
assert.equal(updates,2);
const view=new DataView(data.buffer);
const start=data.length-98;
assert.match(new TextDecoder().decode(data.slice(0,start)),/element vertex 6\b[\s\S]+element face 2\b/);
assert.deepEqual([0,1,2].map(i=>view.getFloat32(start+12+i*4,true)),[1,-4,5]);
const tail=start+72;
assert.equal(view.getUint8(tail),3);
assert.deepEqual([0,1,2].map(i=>view.getUint32(tail+14+4*i,true)),[5,4,3]);
assert.throws(()=>posedPly([]),/Empty/);
assert.throws(()=>posedPly([{...mesh,isInstancedMesh:true}]),/Mesh/);
const strip={...mesh,geometry:{...mesh.geometry,attributes:{position:{count:6}}}};
const paired={...strip,geometry:{...strip.geometry,index:{count:6,getX:k=>[5,4,3,2,1,0][k]}}};
for (const batch of [strip,paired]) {
  const segment=posedPly([{mesh:batch,first:3,count:3}]);
  const dv=new DataView(segment.buffer),offset=segment.length-49;
  assert.deepEqual([0,1,2].map(i=>dv.getFloat32(offset+i*4,true)),[3,-12,9]);
  assert.equal(dv.getUint32(offset+37,true),batch===paired?2:0);
  assert.throws(()=>posedPly([{mesh:batch,first:2,count:3}]),/crosses/);
  assert.throws(()=>posedPly([{mesh:batch,first:3,count:4}]),/Invalid vertex span/);
  assert.throws(()=>posedPly([{mesh:batch,first:-1,count:3}]),/Invalid vertex span/);
}
indexed.geometry.index.getX=()=>3;
assert.throws(()=>posedPly([indexed]),/index/);
assert.throws(()=>posedPly([{...mesh,getVertexPosition(i,q){q.x=NaN;return q;}}]),/vertex/);
console.log("Three.js position capture checks passed");
