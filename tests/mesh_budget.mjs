import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";
import { duplicatePins, restoreParts, regionPins, foldPins, poseFeatures, reduceTriangles, selectRows } from "../skills/avatar-studio/scripts/mesh_budget.mjs";

// Supply the path to a local meshoptimizer ES module to exercise a real collapse.
const count = 17;
const size = count ** 2;
const positions = new Float32Array(size * 3);
const colors = new Uint8Array(size * 4);
const lip = new Float32Array(size * 3);
const joints = new Uint16Array(size * 4);
const locks = new Uint8Array(size);
const faces = [];
for (let i = 0; i < size; ++i) {
  const u = i % count, v = Math.floor(i / count);
  positions.set([u / count, v / count, Math.sin(v / 20) * .1], 3 * i);
  colors.set([u * 10, v * 12, 127, 255], 4 * i);
  joints.set([u, v, 9, 8], 4 * i);
  if (u >= 6 && u <= 10 && v === 8) {
    locks[i] = 1;
    lip[i * 3 + 1] = .012;
  }
  if (u && v) faces.push(i - count - 1, i - count, i, i, i - 1, i - count - 1);
}
const testRegion = regionPins(positions, [[0,0,0,.07],[0,0,0,.01]]);
assert.equal(testRegion.reduce((a,b)=>a+b),3);
assert.equal(testRegion[0],1);
assert.equal(testRegion[1],1);
assert.equal(testRegion[count],1);
assert.equal(testRegion[count+1],0);
assert.throws(()=>regionPins(positions, [[0,0,0,-1]]), /ball/);
assert.throws(()=>regionPins(positions, [[NaN,1,3,1]]), /ball/);
assert.throws(()=>regionPins(positions.slice(1), []), /region/);
const input = {
  positions, locks, indices: Uint32Array.from(faces), fraction: .5, maxError: .05,
  attributes: [{data: colors, width: 4, weight: .3 / 255}, {data: lip, width: 3, weight: 2}]
};
const fake = {simplifyWithAttributes(ix) { return [ix.slice(0, 3), .01]; }};
assert.throws(() => reduceTriangles(fake, input), /pinned/);
assert.throws(() => reduceTriangles(fake, {...input, locks: locks.slice(1)}), /binary/);
assert.throws(() => reduceTriangles(fake, {...input, fraction: 0}), /budget/);
assert.throws(() => reduceTriangles(fake, {...input, indices: Uint32Array.of(1, 2, 910)}), /positions/);
assert.throws(() => reduceTriangles(fake, {...input, attributes: [{data: colors, width: 3, weight: 1}]}), /feature/);
assert.throws(() => selectRows(joints, 4, Uint32Array.of(300)), /mapping/);
const full = reduceTriangles(null, {...input, fraction: 1});
assert.deepEqual(full.indices, input.indices);
assert.deepEqual(selectRows(lip, 3, full.source), lip);
const changed = positions.map((x,i) => x+lip[i]);
const [flex] = poseFeatures(positions, [changed], 1.5);
assert.equal(flex.width, 3);
assert.ok(flex.weight>0 && flex.data.every((x,i) => Math.abs(x-lip[i])<1.e-6));
assert.throws(() => poseFeatures(positions, [changed.slice(3)]), /pose/);
assert.throws(() => poseFeatures(new Float32Array(3), [new Float32Array(3)]), /bounds/);
input.attributes.push(flex);
assert.equal(foldPins(input.indices,[positions,changed],full).some(x=>x>0),false);
const backwards={...full, indices:full.indices.slice()};
backwards.indices.set([1,0,count],0);
assert.equal(foldPins(input.indices,[positions],backwards,{rings:0}).reduce((x,y)=>x+y),3);
assert.ok(foldPins(input.indices,[positions],backwards).reduce((x,y)=>x+y)>3);
assert.throws(()=>foldPins(input.indices,[],full),/Invalid/);
const report=duplicatePins(input.indices,size,full);
assert.equal(report.repeated,0);
assert.equal(report.locks.some(Boolean),false);
const clash={
  source:Uint32Array.of(8,1,2,3),
  indices:Uint32Array.of(1,0,3, 0,3,1, 3,0,1, 1,0,2)
};
const flagged=duplicatePins(input.indices,size,clash,{rings:0});
assert.equal(flagged.repeated,2);
assert.equal(flagged.reversed,1);
assert.deepEqual([...flagged.locks.keys()].filter(i=>flagged.locks[i]),[1,3,8]);
const maskD=duplicatePins(input.indices,size,clash).locks;
assert.ok(maskD.reduce((x,y)=>x+y)>3);
for(const bad of [Uint32Array.of(3,2,2),Uint32Array.of(0,1,4),Uint32Array.of(0,1)]){
  assert.throws(()=>duplicatePins(input.indices,size,{...clash,indices:bad}));
}
assert.throws(()=>duplicatePins(input.indices,size,{...clash,source:Uint32Array.of(1,1,2,3)}));
assert.throws(()=>duplicatePins(input.indices,size,full,{rings:15}));
console.log("PASS cyclic and reversed duplicate faces");
const run = process.argv[2];
if (run) {
  const {MeshoptSimplifier: optimizer} = await import(pathToFileURL(resolve(run)).href);
  await optimizer.ready;
  const {indices, source} = reduceTriangles(optimizer, input);
  assert(indices.length < input.indices.length && indices.length > 0);
  assert(indices.every(i => i < source.length));
  assert(source.every((v, i) => i === 0 || v > source[i - 1]));
  assert.equal(selectRows(lip, 3, source).filter(x => x !== 0).length, 5);
  const skin = selectRows(joints, 4, source);
  assert(skin instanceof Uint16Array);
  assert(skin.every((v, i) => v === joints[4 * source[i >> 2] + i % 4]));
  for (let i = 0; i < count; ++i) {
    assert(source.includes(i) && source.includes(size - i - 1));
  }
  const geom = reduceTriangles(optimizer, {...input, attributes: []});
  assert(geom.indices.length < input.indices.length);
  console.log("PASS meshoptimizer collapse, border, pinned lip, joint and morph row mapping");
}
console.log("PASS budget, ranges and unchanged mesh");

// Two separate quads with one triangle retained on each. Reinstate the
// first without letting its new budget disturb the second.
const original = Uint32Array.of(0,1,2,2,3,0,4,5,6,6,7,4);
const low = {indices: Uint32Array.of(0,1,2,3,4,5), source: Uint32Array.of(0,1,3,4,6,7), error:.04};
const region = [{first:0,count:4}];
const back = restoreParts(original,8,low,region);
assert.deepEqual([...back.source],[0,1,2,3,4,6,7]);
assert.deepEqual([...back.indices.map(i=>back.source[i])],[4,6,7,0,1,2,2,3,0]);
assert.equal(back.restored,2);
assert.equal(back.error,.04);
assert.deepEqual([...low.indices],[0,1,2,3,4,5]);
assert.deepEqual([...restoreParts(original,8,low,[{first:0,count:8}]).indices],[...original]);
assert.throws(()=>restoreParts(original,8,low,[{first:0,count:3}]),/boundary/);
assert.throws(()=>restoreParts(original,8,{...low,indices:Uint32Array.of(0,2,4)},region),/boundary/);
assert.throws(()=>restoreParts(original,8,low,[{first:1,count:8}]),/range/);
assert.throws(()=>restoreParts(original,8,{...low,source:Uint32Array.of(0,0,1,3,4,5)},region),/restoration/);
assert.throws(()=>restoreParts(original,9,low,[{first:8,count:1}]),/No original/);
console.log("PASS independent layer restoration");
