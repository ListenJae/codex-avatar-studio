// SPDX-FileCopyrightText: 2026 ListenJae
// SPDX-License-Identifier: GPL-3.0-or-later

function span(total, first, count) {
  if (!Number.isSafeInteger(total) || !Number.isSafeInteger(first) ||
      !Number.isSafeInteger(count) || first<0 || count<1 || first+count>total)
    throw new Error("Invalid vertex span");
}

/** Evaluate an ordinary or skinned mesh in world space, optionally in a vertex range.
 * Apply pose and update scene.matrixWorld on the whole hierarchy before calling.
 * No GPU-only displacements or vertex shader effects are available to this probe.
 */
export function worldPositions(mesh, {toBlender=false,first=0,count}={}) {
  if (!mesh.isMesh || mesh.isInstancedMesh || mesh.isBatchedMesh || !mesh.getVertexPosition)
    throw new Error("Expected ordinary Mesh or SkinnedMesh with CPU-readable attributes");
  const total=mesh.geometry.attributes.position.count;
  const n=count===undefined ? total-first : count;
  span(total,first,n);
  const out=new Float32Array(3*n);
  if (mesh.isSkinnedMesh) mesh.skeleton.update();
  const p=mesh.position.clone();
  for (let i=0;i<n;i++) {
    mesh.getVertexPosition(first+i,p).applyMatrix4(mesh.matrixWorld);
    const {x,y,z}=p;
    out[3*i]=x;
    out[3*i+1]=toBlender?-z:y;
    out[3*i+2]=toBlender?y:z;
  }
  if (!out.every(Number.isFinite)) throw new Error("Invalid vertex in "+mesh.name);
  return out;
}

/** Snapshot evaluated Three.js triangle positions, including morphs, skin and transforms.
 * The caller applies the pose and updates the entire scene's world matrices first.
 * Entries can be whole meshes or {mesh, first, count} for disjoint, contiguous
 * vertex ranges. A triangle straddling a range is an error, never silently cut.
 * Returns a binary PLY in Blender axes, at the original world scale.
 */
export function posedPly(meshes, {toBlender=true}={}) {
  let vertices=0, faces=0;
  const parts=[];
  for (const entry of meshes) {
    const whole=entry?.isMesh;
    const mesh=whole ? entry : entry?.mesh;
    if (!mesh) throw new Error("Expected a mesh or vertex span");
    const g=mesh.geometry;
    if (!mesh.isMesh || mesh.isInstancedMesh || mesh.isBatchedMesh || !mesh.getVertexPosition)
      throw new Error("Expected ordinary Mesh or SkinnedMesh with CPU-readable attributes");
    const n=g.attributes.position.count;
    const size=g.index?.count??n;
    if (!Number.isSafeInteger(n) || !Number.isSafeInteger(size) || n<3 || size<3 || size%3 ||
        g.drawRange.start || g.drawRange.count<size)
      throw new Error("Expected complete triangles without a draw range");
    const start=whole ? 0 : entry.first, length=whole ? n : entry.count;
    span(n,start,length);
    let selected=null;
    if (!whole) {
      selected=[];
      for (let i=0;i<size;i+=3) {
        let inSpan=0;
        for (let k=i;k<i+3;k++) {
          const id=g.index?g.index.getX(k):k;
          if (!Number.isInteger(id) || id<0 || id>=n) throw new Error("Invalid index");
          if (id>=start && id<start+length) {
            selected.push(id-start);
            inSpan++;
          }
        }
        if (inSpan!==0 && inSpan!==3) throw new Error("Triangle crosses vertex span");
      }
      if (!selected.length) throw new Error("Empty span");
    }
    const used=selected?.length??size;
    parts.push({mesh,n:length,size:used,first:vertices,start,selected});
    vertices+=length; faces+=used/3;
  }
  if (!faces || vertices>0xffffffff) throw new Error("Empty surface or index overflow");
  const header=new TextEncoder().encode([
    "ply","format binary_little_endian 1.0","element vertex "+vertices,
    "property float x","property float y","property float z","element face "+faces,
    "property list uchar uint vertex_indices","end_header",""
  ].join("\n"));
  const buffer=new Uint8Array(header.length+12*vertices+13*faces);
  buffer.set(header);
  const view=new DataView(buffer.buffer);
  let pos=header.length, idx=pos+12*vertices;
  for (const {mesh,n,size,first,start,selected} of parts) {
    const indices=mesh.geometry.index, xyz=worldPositions(mesh,{toBlender,first:start,count:n});
    for (const v of xyz) {
      view.setFloat32(pos,v,true);
      pos+=4;
    }
    for (let i=0;i<size;i++) {
      if (i%3===0) view.setUint8(idx++,3);
      const id=selected?selected[i]:indices?indices.getX(i):i;
      if (!Number.isInteger(id) || id<0 || id>=n) throw new Error("Invalid index");
      view.setUint32(idx,first+id,true);
      idx+=4;
    }
  }
  return buffer;
}
