import assert from "node:assert/strict";
import {shapeMix} from "../skills/avatar-studio/assets/shape-mix.mjs";

const speech=["a","e","i","o","u"];
const mix=shapeMix({budgets:[speech,["h","f","j","k","l"]],
  opposed:[["L","R"]],priority:[["star","flower","moon"]]});
const close=(v,t)=>assert.ok(Math.abs(v-t)<1e-9, v+" vs "+t);
let w=mix({a:.3,h:.7,j:.7,L:.8,R:.25,star:.2,flower:1,moon:.4,'mark"tip':.75});
close(w("a"),.3);
close(w("h"),.5);
close(w("h",speech),.35);
close(w("L"),.55);
close(w("R"),0);
close(w("star"),.2);
close(w("moon"),0);
close(w('mark"tip'),.75);
w=mix({o:.8,i:.7,h:.6,L:-1,R:2,moon:.5});
close(w("o"),.8/1.5);
close(w("h",speech),0);
close(w("R"),1);
close(w("moon"),.5);
close(mix({})("h"),0);
assert.throws(()=>mix({o:NaN}));
assert.throws(()=>w("L",["L"]));
assert.throws(()=>shapeMix({opposed:[["L","R","T"]]}));
assert.throws(()=>shapeMix({priority:[["s","k"]],budgets:[["n","s"]]}));
console.log("Expression arbitration passed");
