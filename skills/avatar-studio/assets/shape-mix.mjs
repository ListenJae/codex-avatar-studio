// SPDX-FileCopyrightText: 2026 ListenJae
// SPDX-License-Identifier: GPL-3.0-or-later

/** Compile the JSON spec of ShapeMix. Apply once to fresh inputs for each frame.
 * The return value for a frame is a weight function; its optional second
 * argument fades only the receiving region, e.g. the mouth under speech.
 */
export function shapeMix({budgets=[], opposed=[], priority=[]}={}) {
  const used=new Set();
  const groups=[];
  for (const [mode,rows] of [["budgets",budgets],["opposed",opposed],["priority",priority]]) {
    for (const row of rows) {
      if (!Array.isArray(row) || row.length<2 || (mode==="opposed" && row.length!==2))
        throw new Error("Invalid "+mode+" group");
      for (const key of row) {
        if (typeof key!=="string" || !key || used.has(key)) throw new Error("Invalid or repeated input");
        used.add(key);
      }
      groups.push([mode,row.slice()]);
    }
  }
  return function frame(values) {
    const raw=Object.create(null);
    for (const [key,value] of Object.entries(values)) {
      if (!Number.isFinite(value)) throw new Error("Non-finite value for "+key);
      raw[key]=Math.min(1,Math.max(0,value));
    }
    const mixed=Object.assign(Object.create(null),raw);
    for (const [mode,group] of groups) {
      if (mode==="budgets") {
        const total=group.reduce((sum,k)=>sum+(raw[k]??0),0);
        if (total>1) for (const k of group) mixed[k]=(raw[k]??0)/total;
      } else if (mode==="opposed") {
        const [a,b]=group, delta=(raw[a]??0)-(raw[b]??0);
        mixed[a]=Math.max(0,delta);
        mixed[b]=Math.max(0,-delta);
      } else {
        let taken=false;
        for (const k of group) {
          if (taken) mixed[k]=0;
          else if (raw[k]>0) taken=true;
        }
      }
    }
    return function weight(key,fade=[]) {
      if (!Array.isArray(fade) || fade.includes(key) || new Set(fade).size!==fade.length ||
          fade.some(k=>typeof k!=="string" || !k)) throw new Error("Invalid fade controls");
      return (mixed[key]??0)*Math.max(0,1-fade.reduce((sum,k)=>sum+(raw[k]??0),0));
    };
  };
}
