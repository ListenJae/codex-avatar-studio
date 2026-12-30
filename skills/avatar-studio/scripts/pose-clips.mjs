// SPDX-FileCopyrightText: 2026 ListenJae
// SPDX-License-Identifier: GPL-3.0-or-later

/** Add local TRS and morph samples to a self-contained, unanimated GLB 2.0.
 * Node.js. One embedded BIN buffer, no vendor chunks. The source buffer is left intact.
 * Each clip has {name,fps,tracks:[{node,path,samples:[[...],...]}]}; rotations are XYZW.
 */
import {Buffer} from "node:buffer";

const fail = message => { throw new Error(message); };
const width = {rotation:4, translation:3, scale:3};
function dimensions(doc, index, path) {
  if (!Number.isSafeInteger(index) || !doc.nodes[index]) fail("Unknown node");
  const node = doc.nodes[index];
  if (node.matrix) fail("Decompose matrix nodes into local TRS before animating");
  if (typeof path !== "string") fail("Use a single animation path");
  if (Object.hasOwn(width, path)) return width[path];
  if (path !== "weights") fail("Unknown animation path");
  const mesh = doc.meshes?.[node.mesh];
  const count = mesh?.primitives[0]?.targets?.length;
  if (!count || mesh.primitives.some(p=>p.targets?.length !== count)) fail("Expected uniform morph counts");
  return count;
}

function decode(source) {
  const b = Buffer.from(source);
  if (b.length < 28 || b.toString('ascii',0,4) !== 'glTF' || b.readUInt32LE(4) !== 2 ||
      b.readUInt32LE(8) !== b.length || b.readUInt32LE(16) !== 0x4e4f534a) fail("Expected GLB 2.0");
  const end = 20 + b.readUInt32LE(12);
  if (end+8 > b.length || end%4 || b.readUInt32LE(end+4) !== 0x004e4942 ||
      b.readUInt32LE(end)+end+8 !== b.length || b.length%4) fail("Expected only JSON and BIN");
  const doc = JSON.parse(b.toString('utf8',20,end));
  const bin = b.subarray(end+8);
  const n = doc.buffers?.[0]?.byteLength;
  if (doc.asset?.version !== "2.0" || doc.buffers?.length !== 1 || doc.buffers[0].uri !== undefined ||
      !Number.isSafeInteger(n) || n < 1 || n > bin.length || bin.length - n > 3 ||
      doc.images?.some(im=>im.uri !== undefined) || doc.animations?.length)
    fail("Expected a self-contained GLB without animation");
  if (!Array.isArray(doc.nodes) || !Array.isArray(doc.bufferViews) || !Array.isArray(doc.accessors))
    fail("Expected nodes, views and accessors");
  return {doc, bin};
}

export function withPoseClips(source, clips) {
  if (!Array.isArray(clips) || !clips.length) fail("Supply at least one clip");
  const {doc,bin} = decode(source);
  const chunks = [bin], names = new Set();
  let offset = bin.length;

  function floats(values, type, count, bounds={}) {
    const block = Buffer.alloc(values.length * 4);
    for (let i=0; i<values.length; i++) {
      const x = values[i];
      if (!Number.isFinite(x) || !Number.isFinite(Math.fround(x))) fail("Expected finite FLOAT values");
      block.writeFloatLE(x, i*4);
    }
    const bufferView = doc.bufferViews.push({buffer:0,byteOffset:offset,byteLength:block.length})-1;
    chunks.push(block);
    offset += block.length;
    return doc.accessors.push({bufferView,componentType:5126,count,type,...bounds})-1;
  }

  doc.animations = clips.map(({name,fps,tracks})=>{
    if (typeof name !== "string" || !name.trim() || names.has(name)) fail("Use unique clip names");
    names.add(name);
    if (!Number.isFinite(fps) || fps <= 0 || !Array.isArray(tracks) || !tracks.length)
      fail("Expected a positive rate and tracks");
    if (!Array.isArray(tracks[0]?.samples)) fail("Expected rows of samples");
    const frames = tracks[0].samples.length;
    if (frames < 2) fail("Expected at least two samples");
    const times = Array.from({length:frames}, (_,i)=>Math.fround(i/fps));
    if (times.some((v,i)=>i && v <= times[i-1])) fail("Non-increasing time");
    const input = floats(times,"SCALAR",frames,{min:[0],max:[times.at(-1)]});
    const seen = new Set(), samplers = [], channels = [];
    for (const {node,path,samples} of tracks) {
      const key = node+"/"+path;
      if (seen.has(key) || !Array.isArray(samples) || samples.length !== frames)
        fail("Duplicate target or inconsistent samples at "+key);
      seen.add(key);
      const arity = dimensions(doc,node,path);
      let previous;
      const values = [];
      for (const row of samples) {
        if (!Array.isArray(row) || row.length !== arity || !row.every(Number.isFinite))
          fail("Incorrect row at "+key);
        let data = row;
        if (path === "rotation") {
          const length = Math.hypot(...row);
          if (Math.abs(length-1) > 1e-3) fail("Expected a unit quaternion");
          const flip = previous && row.reduce((a,x,i)=>a+x*previous[i],0)<0;
          data = row.map(x=>x*(flip?-1:1)/length);
          previous = data;
        }
        for (const x of data) values.push(x);
      }
      const output = path === "weights"
        ? floats(values,"SCALAR",values.length)
        : floats(values,"VEC"+arity,frames);
      const sampler = samplers.push({input,output,interpolation:"LINEAR"})-1;
      channels.push({sampler,target:{node,path}});
    }
    return {name,channels,samplers};
  });
  doc.buffers[0].byteLength = offset;
  const meta = Buffer.from(JSON.stringify(doc),"utf8");
  const header = (...fields)=>{
    const out = Buffer.alloc(4*fields.length);
    fields.forEach((value,i)=>out.writeUInt32LE(value,4*i));
    return out;
  };
  const text = Buffer.concat([meta,Buffer.alloc((4-meta.length%4)%4,32)]);
  return Buffer.concat([header(0x46546c67,2,28+text.length+offset,text.length,0x4e4f534a),
    text,header(offset,0x004e4942),...chunks]);
}
