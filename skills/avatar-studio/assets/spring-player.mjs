// SPDX-FileCopyrightText: 2026 ListenJae
// SPDX-License-Identifier: GPL-3.0-or-later

/**
 * Local rotation offsets for a rig authored with spring_nodes.install().
 * Continuous XYZ Euler controls in radians. Advance once per displayed frame.
 * Multiply these offsets AFTER the base FK, never on top of the previous offset.
 * For Three.js use Euler(x,y,z,'ZYX') to match Blender XYZ.
 */
const triple = a => Array.isArray(a) && a.length === 3 && a.every(Number.isFinite);
const named = value => {
  if (!value || typeof value !== 'object' || Array.isArray(value) ||
      !Object.keys(value).length || Object.hasOwn(value, '')) {
    throw new TypeError('Expected nonempty named entries');
  }
  return Object.entries(value);
};

export class SpringBank {
  constructor(spec) {
    this.responses = new Map();
    this.targets = [];
    for (const [name, {hz, damping}] of named(spec.responses)) {
      if (!Number.isFinite(hz) || hz <= 0 || hz > 60 ||
          !Number.isFinite(damping) || damping <= 0 || damping >= 1) {
        throw new RangeError('Invalid frequency or damping ratio on ' + name);
      }
      const w = 2 * Math.PI * hz;
      this.responses.set(name, {
        w2: w * w, gamma: w * damping, wd: w * Math.sqrt(1 - damping * damping)
      });
    }
    for (const [name, {response, strength, matrix, limits}] of named(spec.targets)) {
      if (!this.responses.has(response) || typeof strength !== 'string' || !strength ||
          !Array.isArray(matrix) || matrix.length !== 3 ||
          !matrix.every(row => triple(row) && row.every(x => Math.abs(x) <= 10)) ||
          !triple(limits) || limits.some(x => x < 0 || x > 90)) {
        throw new RangeError('Invalid target ' + name);
      }
      this.targets.push({
        name, band: this.responses.get(response), strength,
        matrix: matrix.map(row => row.slice()), limits: limits.map(x => x * Math.PI / 180)
      });
    }
    this.reset();
  }

  reset() {
    this.previous = null;
    this.active = false;
    for (const b of this.responses.values()) {
      b.lag = [0, 0, 0];
      b.velocity = [0, 0, 0];
    }
  }

  step(angles, dt, strengths = {}) {
    if (!triple(angles) || !Number.isFinite(dt) || dt < 0) {
      throw new RangeError('Expected three radians and nonnegative seconds');
    }
    const weights = this.targets.map(({strength}) => {
      const w = Object.hasOwn(strengths, strength) ? strengths[strength] : 1;
      if (!Number.isFinite(w)) throw new TypeError('Invalid strength ' + strength);
      return Math.max(0, Math.min(1, w));
    });
    if (dt === 0) this.reset();
    this.active = false;
    if (this.previous) {
      const half = this.previous.map((x, i) => (x - angles[i]) * 0.5);
      for (const b of this.responses.values()) {
        const {lag, velocity, w2, gamma, wd} = b;
        const e = Math.exp(-gamma * dt);
        const c = e === 0 ? 0 : Math.cos(wd * dt);
        const s = e === 0 ? 0 : Math.sin(wd * dt) / wd;
        for (let i = 0; i < 3; i++) {
          const x = lag[i] + half[i], v = velocity[i];
          lag[i] = e * (x * (c + gamma * s) + v * s) + half[i];
          velocity[i] = e * (v * (c - gamma * s) - x * s * w2);
          if (Math.abs(lag[i]) > 1e-6 || Math.abs(velocity[i]) > 1e-5) this.active = true;
        }
      }
    }
    this.previous = angles.slice();
    const result = Object.create(null);
    this.targets.forEach(({name, band, matrix, limits}, index) => {
      const [x, y, z] = band.lag;
      result[name] = matrix.map(([a, b, c], i) =>
        weights[index] * Math.max(-limits[i], Math.min(limits[i], a*x + b*y + c*z)));
    });
    return result;
  }
}

/** An optional measured offset, independent of temporal spring motion.
 * Rotate this local delta by the rest quaternion before adding it to the
 * parent-relative rest translation. Inputs are continuous XYZ radians. */
export function clearanceOffset({delta, responses}, angles) {
  if (!triple(delta) || !delta.some(Boolean) || !triple(angles) ||
      !Array.isArray(responses) || !responses.length || responses.length > 3 ||
      !responses.every(row => triple(row) && row.some(Boolean))) {
    throw new RangeError('Invalid offset, projections or turn angles');
  }
  const f = Math.min(1, Math.max(0, ...responses.map(row =>
    row.reduce((t, v, i) => t + v * angles[i], 0))));
  return delta.map(v => v * f);
}

/** Local axis-angle for a clearance rule. XYZ joint inputs use radians at
 * rest-relative FK. Missing joints are neutral. Multiply in the order
 * rest, swing, manual FK, spring. */
export function swingAngle(rule, local={}) {
  const {axis, angle, rows, interval} = rule;
  if (!triple(axis) || Math.abs(Math.hypot(...axis)-1)>1e-5 ||
      !Number.isFinite(angle) || !angle || Math.abs(angle)>Math.PI ||
      !Array.isArray(interval) || interval.length!==2 || !interval.every(Number.isFinite) ||
      !(0<=interval[0] && interval[0]<interval[1]) ||
      !Array.isArray(rows) || !rows.length || rows.length>3)
    throw new RangeError('Invalid swing parameters');
  const [a,b] = interval;
  let bend = 0;
  for (const row of rows) {
    if (!Array.isArray(row) || !row.length || row.length>3)
      throw new RangeError('Invalid swing controls');
    let value = 0;
    for (const [key,channel,weight] of row) {
      const angles = Object.hasOwn(local,key) ? local[key] : [0,0,0];
      const i = ['X','Y','Z'].indexOf(channel);
      if (typeof key!=='string' || !key || !triple(angles) || i<0 ||
          !Number.isFinite(weight) || !weight)
        throw new RangeError('Invalid joint angle');
      value += angles[i]*weight;
    }
    bend = Math.max(bend,value);
  }
  const t = Math.max(0,Math.min(1,(bend-a)/(b-a)));
  return .5*angle*(1-Math.cos(t*Math.PI));
}
