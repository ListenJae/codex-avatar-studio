// SPDX-FileCopyrightText: 2026 ListenJae
// SPDX-License-Identifier: GPL-3.0-or-later

/**
 * Reduce a single triangle list without inventing vertices. Bring a ready
 * MeshoptSimplifier (meshoptimizer 0.24). All streams are tightly packed.
 * Use the returned map for EVERY attribute, morph and custom lookup table.
 */
function numeric(data) {
  return ArrayBuffer.isView(data) && typeof data.length === "number"
    && typeof data[0] === "number" && data.every(Number.isFinite);
}

export function selectRows(data, width, source) {
  if (!numeric(data) || !Number.isInteger(width) || width < 1 || data.length % width
      || !(source instanceof Uint32Array) || !source.length
      || source.some(i => i >= data.length / width)) throw Error("Invalid row mapping");
  const out = new data.constructor(source.length * width);
  for (let row = 0; row < source.length; ++row) {
    const first = source[row] * width;
    for (let k = 0; k < width; ++k) out[row * width + k] = data[first + k];
  }
  return out;
}

export function reduceTriangles(simplifier, {
  indices, positions, attributes = [], locks = null,
  fraction, maxError, lockBorder = true
}) {
  const count = positions.length / 3;
  if (!(positions instanceof Float32Array) || !Number.isInteger(count) || !numeric(positions)
      || !(indices instanceof Uint32Array) || indices.length % 3 || indices.length < 3
      || indices.some(i => i >= count)) throw Error("Invalid indexed positions");
  if (!Number.isFinite(fraction) || fraction <= 0 || fraction > 1
      || !Number.isFinite(maxError) || maxError <= 0 || maxError > 1
      || typeof lockBorder !== "boolean") throw Error("Invalid reduction budget");
  if (locks !== null && (!(locks instanceof Uint8Array) || locks.length !== count
      || locks.some(q => q > 1))) throw Error("Expected one binary pin per vertex");
  const weights = [];
  for (const { data, width, weight } of attributes) {
    if (!Number.isInteger(width) || width < 1 || width + weights.length > 32
        || !numeric(data) || data.length !== count * width || weight < 0
        || !Number.isFinite(Math.fround(weight)) || typeof weight !== "number") {
      throw Error("Invalid feature channel");
    }
    for (let c = 0; c < width; ++c) weights.push(weight);
  }
  // meshoptimizer needs at least one column when locking without attributes.
  if (!weights.length) weights.push(0);
  const stride = weights.length;
  const features = new Float32Array(count * stride);
  let start = 0;
  for (const { data, width } of attributes) {
    for (let v = 0; v < count; ++v) {
      for (let k = 0; k < width; ++k) features[v * stride + start + k] = data[v * width + k];
    }
    start += width;
  }
  if (!features.every(Number.isFinite)) throw Error("Feature exceeds float32 range");
  const target = 3 * Math.max(1, Math.round(fraction * indices.length / 3));
  const [kept, error] = target === indices.length ? [indices, 0] :
    simplifier.simplifyWithAttributes(indices, positions, 3, features, stride, weights, locks,
                                      target, maxError, lockBorder ? ["LockBorder"] : []);
  if (!kept.length || kept.length % 3 || kept.length > indices.length
      || !Number.isFinite(error)) throw Error("Invalid simplifier result");
  // Ascending source order preserves contiguous authoring segments and material runs.
  const seen = new Uint8Array(count);
  for (const v of kept) {
    if (v >= count) throw Error("Invalid simplified index");
    seen[v] = 1;
  }
  if (locks && indices.some(i => locks[i] && !seen[i])) throw Error("A pinned point was removed");
  const source = new Uint32Array(seen.reduce((a, b) => a + b, 0));
  const dest = new Uint32Array(count);
  for (let i = 0, s = 0; i < count; ++i) if (seen[i]) {
    source[s] = i;
    dest[i] = s++;
  }
  const output = Uint32Array.from(kept, i => dest[i]);
  return { indices: output, source, error };
}

/** Preserve how neighbouring rows move relative to one another during simplification.
 * Feed the same mesh in rest and example poses, in the same coordinate space
 * and vertex order. Each example uses three of the 32 available feature columns.
 */
export function poseFeatures(rest, poses, importance=1) {
  if (!(rest instanceof Float32Array) || !numeric(rest) || rest.length%3 ||
      !Array.isArray(poses) || poses.length===0 || poses.length>10 ||
      !Number.isFinite(importance) || importance<=0) throw Error("Invalid pose inputs");
  const low=[Infinity,Infinity,Infinity], high=low.map(v=>-v);
  rest.forEach((x,i)=>{
    low[i%3]=Math.min(low[i%3],x);
    high[i%3]=Math.max(high[i%3],x);
  });
  const span=Math.max(...high.map((x,k)=>x-low[k]));
  if (span<=0) throw Error("Empty rest bounds");
  const weight=importance/(span*Math.sqrt(poses.length));
  return poses.map(rows=>{
    if (!(rows instanceof Float32Array) || rows.length!==rest.length || !numeric(rows))
      throw Error("Inconsistent pose");
    const data=rows.map((x,i)=>x-rest[i]);
    return {data,width:3,weight};
  });
}

/** Flag original rows around reduced faces with a large normal departure.
 * For smooth, consistently oriented input. Pass the original triangle list
 * and posed XYZ snapshots including the rest pose. Re-run reduction from the
 * source with these extra pins. This does not replace a collision query.
 */
export function foldPins(indices, poses, reduced, {cosine=.2, rings=1}={}) {
  const {indices:kept,source}=reduced;
  const n=poses[0]?.length/3;
  if (!Number.isFinite(cosine) || cosine<0 || cosine>1 || !Number.isInteger(rings) ||
      rings<0 || rings>8 || !Number.isInteger(n) || !n ||
      !(indices instanceof Uint32Array) || !indices.length || indices.length%3 ||
      !(kept instanceof Uint32Array) || !kept.length || kept.length%3 ||
      !(source instanceof Uint32Array) || indices.some(x=>x>=n) ||
      source.some(x=>x>=n) || kept.some(x=>x>=source.length)) throw Error("Invalid fold input");
  const mask=new Uint8Array(n);
  for (const points of poses) {
    if (!(points instanceof Float32Array) || points.length!==n*3 || !numeric(points))
      throw Error("Inconsistent pose");
    const sums=new Float64Array(3*n);
    let x,y,z;
    function cross(a,b,c) {
      const u=points[b]-points[a], v=points[b+1]-points[a+1], w=points[b+2]-points[a+2];
      const i=points[c]-points[a], j=points[c+1]-points[a+1], k=points[c+2]-points[a+2];
      x=v*k-w*j; y=w*i-u*k; z=u*j-v*i;
    }
    for (let t=0;t<indices.length;t+=3) {
      cross(3*indices[t],3*indices[t+1],3*indices[t+2]);
      for (let j=0;j<3;j++) {
        const k=3*indices[t+j];
        sums[k]+=x; sums[k+1]+=y; sums[k+2]+=z;
      }
    }
    for (let t=0;t<kept.length;t+=3) {
      const a=3*source[kept[t]], b=3*source[kept[t+1]], c=3*source[kept[t+2]];
      cross(a,b,c);
      const i=sums[a]+sums[b]+sums[c], j=sums[a+1]+sums[b+1]+sums[c+1],
            k=sums[a+2]+sums[b+2]+sums[c+2];
      if (i*x+j*y+k*z<=cosine*Math.hypot(i,j,k)*Math.hypot(x,y,z))
        mask[a/3]=mask[b/3]=mask[c/3]=1;
    }
  }
  return expandPins(indices,mask,rings);
}

function expandPins(indices,mask,rings) {
  for (let r=0;r<rings;r++) {
    const before=mask.slice();
    for (let t=0;t<indices.length;t+=3) {
      const a=indices[t], b=indices[t+1], c=indices[t+2];
      if (before[a] || before[b] || before[c]) mask[a]=mask[b]=mask[c]=1;
    }
  }
  return mask;
}

/**
 * Put selected disjoint pieces back at source resolution without changing
 * triangles in other pieces. Pinning more vertices and rerunning a global
 * collapse can otherwise break a previously verified layer. A range is in
 * original vertex rows. A triangle spanning the boundary is an error: this
 * is for separate islands, never a local patch of connected skin.
 */
export function restoreParts(indices, count, reduced, ranges) {
  const {indices: lower, source, error} = reduced;
  if (!Number.isSafeInteger(count) || count < 1 || count > 0xffffffff ||
      !(indices instanceof Uint32Array) || !indices.length || indices.length % 3 ||
      !(lower instanceof Uint32Array) || !lower.length || lower.length % 3 ||
      !(source instanceof Uint32Array) || !source.length ||
      indices.some(i => i >= count) || lower.some(i => i >= source.length) ||
      source.some((i,k) => i >= count || (k && i <= source[k-1])) ||
      !Number.isFinite(error) || !Array.isArray(ranges) || !ranges.length)
    throw Error("Invalid part restoration");
  const full = new Uint8Array(count);
  for (const r of ranges) {
    if (!Number.isInteger(r?.first) || !Number.isInteger(r.count) ||
        r.first < 0 || r.count < 1 || r.first + r.count > count)
      throw Error("Invalid original row range");
    full.fill(1, r.first, r.first + r.count);
  }
  const used = new Uint8Array(count);
  const combined = new Uint32Array(lower.length + indices.length);
  let end = 0, restored = 0;
  function append(list, map, keep) {
    for (let i = 0; i < list.length; i += 3) {
      const a = map ? map[list[i]] : list[i];
      const b = map ? map[list[i+1]] : list[i+1];
      const c = map ? map[list[i+2]] : list[i+2];
      if (full[a] !== full[b] || full[a] !== full[c])
        throw Error("A triangle crosses the requested part boundary");
      if (full[a] !== keep) continue;
      combined[end++] = a;
      combined[end++] = b;
      combined[end++] = c;
      used[a] = used[b] = used[c] = 1;
      restored += keep;
    }
  }
  append(lower, source, 0);
  append(indices, null, 1);
  if (!restored) throw Error("No original faces in the requested part");
  const rows = new Uint32Array(used.reduce((n,x) => n+x, 0));
  const dest = new Uint32Array(count);
  for (let i=0, n=0; i<count; i++) if (used[i]) {
    dest[i] = n;
    rows[n++] = i;
  }
  for (let i=0; i<end; i++) combined[i] = dest[combined[i]];
  return {indices: combined.slice(0,end), source: rows, restored,
          error: end === 3*restored ? 0 : error};
}

/** Protect original vertices in rest-space balls, e.g. around a crossing found
 * after a trial collapse. Positions and balls must share axes, units and origin.
 * Combine with existing pins before reducing the ORIGINAL triangle list.
 */
export function regionPins(positions, balls) {
  if (!(positions instanceof Float32Array) || !numeric(positions) || positions.length%3 ||
      !Array.isArray(balls)) throw Error("Invalid protection region");
  const mask=new Uint8Array(positions.length/3);
  for (const row of balls) {
    if (!Array.isArray(row) || row.length!==4 || !row.every(Number.isFinite) ||
        row[3]<0) throw Error("Invalid protection ball");
    const [x,y,z,r]=row;
    const r2=r*r;
    for (let v=0;v<mask.length;v++) {
      const a=positions[3*v]-x;
      if (mask[v] || Math.abs(a)>r) continue;
      const b=positions[3*v+1]-y;
      if (Math.abs(b)>r) continue;
      const c=positions[3*v+2]-z;
      if (a*a+b*b+c*c<=r2*(1+1e-12)) mask[v]=1;
    }
  }
  return mask;
}

/**
 * Find repeated triples in the reduced index list, including opposite winding.
 * Count repeats relative to the first occurrence. Mark the source rows to keep.
 * Never silently remove a face: an entire shell might have collapsed.
 */
export function duplicatePins(indices, count, reduced, {rings=1}={}) {
  const {indices:kept,source}=reduced;
  if (!Number.isSafeInteger(count) || count<3 || count>0xffffffff ||
      !Number.isInteger(rings) || rings<0 || rings>8 ||
      !(indices instanceof Uint32Array) || !indices.length || indices.length%3 ||
      !(kept instanceof Uint32Array) || !kept.length || kept.length%3 ||
      !(source instanceof Uint32Array) || !source.length || source.length>count ||
      indices.some(x=>x>=count) || source.some(x=>x>=count) ||
      kept.some(x=>x>=source.length) || new Set(source).size!==source.length)
    throw Error("Invalid duplicate check input");
  const locks=new Uint8Array(count);
  const seen=new Map();
  let repeated=0,reversed=0;
  for (let t=0;t<kept.length;t+=3) {
    let a=source[kept[t]],b=source[kept[t+1]],c=source[kept[t+2]];
    if (a===b || a===c || b===c) throw Error("Degenerate triangle indices");
    if (b<a && b<c) [a,b,c]=[b,c,a];
    else if (c<a && c<b) [a,b,c]=[c,a,b];
    const forward=b<c;
    const key=forward ? a+","+b+","+c : a+","+c+","+b;
    if (seen.has(key)) {
      repeated++;
      if (forward!==seen.get(key)) reversed++;
      locks[a]=locks[b]=locks[c]=1;
    } else seen.set(key,forward);
  }
  if (repeated) expandPins(indices,locks,rings);
  return {repeated,reversed,locks};
}
