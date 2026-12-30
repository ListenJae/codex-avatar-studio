# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Reproducible strand grooming and portable mesh locks from the same drawn guides.

For Blender 4.5. Widths and depths are full diameters in scene units.
"""
from dataclasses import dataclass
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from surfaces import lock_sections, surface


@dataclass
class Guide:
    points: list
    widths: list
    depths: list
    axis: tuple

    def frames(self, steps):
        """Resample by arc length. Interpolate the centre, transport the width axis."""
        if not isinstance(steps, int) or steps < 4:
            raise ValueError("Use at least four samples along the lock")
        lock_sections(self.points, self.widths, self.depths, axis=self.axis, count=4)
        pts = np.asarray(self.points, dtype=np.float64)
        length = np.r_[0., np.linalg.norm(np.diff(pts, axis=0), axis=1).cumsum()]
        x = np.linspace(0., length[-1], steps)
        widths = np.interp(x, length, self.widths)
        depths = np.interp(x, length, self.depths)
        edges = np.diff(pts, axis=0) / np.diff(length)[:, None]
        tangent = np.vstack((edges[0], (edges[1:]+edges[:-1])*.5, edges[-1]))
        i = np.clip(length.searchsorted(x)-1, 0, len(pts)-2)
        h = (length[i+1]-length[i])[:, None]
        t = (x-length[i])[:, None]/h
        center = (pts[i] + (pts[i+1]-pts[i])*(t*t*(3.-2.*t))
                  + h*(t*(t-1)**2*tangent[i]+t*t*(t-1)*tangent[i+1]))
        rings = np.asarray(lock_sections(center, widths, depths, axis=self.axis, count=4))
        return center, (rings[:, 0]-rings[:, 2])*.5, (rings[:, 1]-rings[:, 3])*.5


@dataclass
class Strands:
    points: np.ndarray
    radii: np.ndarray
    tone: np.ndarray
    light: np.ndarray | None = None
    normals: np.ndarray | None = None

    def split_tips(self, guide, offsets, *, start=.63, shares=None, soften=.13):
        """Return a new comb with directed secondary tips.

        Each offset in scene units is (along width, along depth, extension)
        in the end frame of guide. Rows run from negative to positive width.
        Split by the physical width order before the release point, not by ID.
        Shares are relative amounts of hair. Ends retain their original scatter.
        """
        n, steps, _ = self.points.shape
        pulls = np.asarray(offsets, dtype=np.float64)
        if (pulls.ndim != 2 or pulls.shape[1] != 3 or not 2 <= len(pulls) <= n
                or not np.all(np.isfinite(pulls)) or not 0 <= start < 1
                or (1-start)*(steps-1) < 2 or not 0 <= soften <= .5):
            raise ValueError("Use ordered finite offsets, valid softness and two free intervals")
        portions = np.ones(len(pulls)) if shares is None else np.asarray(shares, dtype=float)
        if (portions.shape != (len(pulls),) or not np.all(portions > 0)
                or not np.isfinite(portions.sum())):
            raise ValueError("Set a positive share for each tip")
        center, u, v = guide.frames(steps)
        edge = center[-1] - center[-2]
        z = edge / np.linalg.norm(edge)
        x = u[-1] - np.dot(u[-1], z)*z
        if np.linalg.norm(x) < 1.e-12:
            raise ValueError("Indeterminate end frame")
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
        if np.dot(y, v[-1]) < 0:
            y = -y
        direction = pulls @ np.asarray((x, y, z))
        at = int(start*(steps-1))
        lo = max(0, at-2)
        side = ((self.points[:, lo:at+1] - center[lo:at+1])*u[lo:at+1]).sum(axis=(1, 2))
        order = np.argsort(side, kind="stable")
        cuts = np.rint(n*np.cumsum(portions)/portions.sum()).astype(int)
        starts = np.r_[0, cuts[:-1]]
        sizes = cuts-starts
        if sizes.min() < 1:
            raise ValueError("Too few strands to represent each requested tip")
        # Center each transition on its break. Weights sum to one everywhere.
        shift = np.repeat(direction, sizes, axis=0)
        for i, pos in enumerate(cuts[:-1]):
            width = int(min(sizes[i], sizes[i+1])*soften)
            if width:
                t = (np.arange(2*width)[:, None]+.5)/(2*width)
                shift[pos-width:pos+width] = (direction[i]
                    + t*t*(3.-2.*t)*(direction[i+1]-direction[i]))
        ramp = np.maximum(0., (np.linspace(0., 1., steps)-start)/(1.-start))
        ramp = ramp*ramp*(2.-ramp)
        out = self.points.astype(np.float64)
        out[order] += shift[:, None] * ramp[None, :, None]
        if not np.all(np.isfinite(out)) or np.max(np.abs(out)) > np.finfo(np.float32).max:
            raise ValueError("Check the requested end positions")
        return Strands(out.astype(np.float32), self.radii.copy(), self.tone.copy(),
                       self.light.copy() if self.light is not None else None,
                       self.normals.copy() if self.normals is not None else None)

    def wisps(self, name, guide, *, count, width, material, samples=12, collection=None):
        """Selected outer strands as small, closed-section mesh strokes for glTF."""
        n, steps, _ = self.points.shape
        if (not isinstance(count, int) or not 1 <= count <= n or not 0 < width < np.inf
                or not isinstance(samples, int) or not 3 <= samples <= steps):
            raise ValueError("Check wisp count, full width and sample count")
        center, u, v = guide.frames(steps)
        # Sort the same fibres by how far they leave the main flow.
        delta = self.points-center
        distance = sum(((delta*w).sum(-1)/(w*w).sum(-1))**2 for w in (u, v))
        score = np.mean(distance[:, steps//3:-2], axis=1)
        order = np.linspace(int(.82*(n-count)), n-1-int(.007*(n-count)), count, dtype=int)
        selected = score.argsort()[order]
        verts, faces, uv = [], [], []
        idx = np.linspace(0, steps-1, samples, dtype=int)
        for k, hair in enumerate(selected):
            sizes = self.radii[hair, idx].astype(float)
            sizes *= width/sizes.max()
            line = self.points[hair].copy()
            line[1:-1] = .25*line[:-2] + .5*line[1:-1] + .25*line[2:]
            rows = lock_sections(line[idx], sizes, sizes*.72, axis=guide.axis, count=3)
            start = len(verts)
            verts.extend(p for row in rows for p in row)
            for j in range(samples-1):
                for i in range(3):
                    a = start + j*3 + i
                    b = start + j*3 + (i+1)%3
                    faces.append((a, b, b+3, a+3))
                    l, r = (k+i/3)/count, (k+(i+1)/3)/count
                    s, t = j/(samples-1), (j+1)/(samples-1)
                    uv.extend(((l,s), (r,s), (r,t), (l,t)))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(material)
        layer = mesh.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", np.asarray(uv, dtype=np.float32).ravel())
        for p in mesh.polygons:
            p.use_smooth = True
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        (collection or bpy.context.collection).objects.link(obj)
        return obj

    def curves(self, name, materials=(), *, stride=1, collection=None):
        """Emit native Hair Curves. A stride selects existing hairs, never resamples."""
        if not isinstance(stride, int) or stride < 1:
            raise ValueError("Use a positive integer stride")
        pts, radii = self.points[::stride], self.radii[::stride]
        count, steps, _ = pts.shape
        hair = bpy.data.hair_curves.new(name)
        hair.add_curves([steps]*count)
        hair.set_types(type="CATMULL_ROM")
        attr = hair.attributes.new("radius", "FLOAT", "POINT")
        attr.data.foreach_set("value", np.ascontiguousarray(radii, dtype=np.float32).ravel())
        hair.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(pts, dtype=np.float32).ravel())
        if self.light is not None:
            values = self.light[::stride]
            if values.shape != (count, steps) or not np.all(np.isfinite(values)):
                raise ValueError("One finite light multiplier per curve point is required")
            lighting = hair.attributes.new("flow_light", "FLOAT", "POINT")
            lighting.data.foreach_set("value", np.ascontiguousarray(values, dtype=np.float32).ravel())
        if self.normals is not None:
            normals = self.normals[::stride]
            if (normals.shape != pts.shape or not np.all(np.isfinite(normals))
                    or np.min(np.linalg.norm(normals, axis=-1)) < 1.e-8):
                raise ValueError("Use one nonzero finite normal per curve point")
            guides = hair.attributes.new("flow_normal", "FLOAT_VECTOR", "POINT")
            guides.data.foreach_set("vector", np.ascontiguousarray(normals, dtype=np.float32).ravel())
        for mat in materials:
            hair.materials.append(mat)
        if len(materials) > 1:
            index = np.floor(self.tone[::stride]*len(materials)).astype(np.int32)
            attr = hair.attributes.new("material_index", "INT", "CURVE")
            attr.data.foreach_set("value", index)
        obj = bpy.data.objects.new(name, hair)
        (collection or bpy.context.collection).objects.link(obj)
        hair.update_tag()
        return obj


def _disk(rng, n):
    a = rng.uniform(0, np.pi*2, (n, 1))
    return np.sqrt(rng.random((n, 1))) * np.hstack((np.cos(a), np.sin(a)))


def groom(guide, count, radius, *, seed, steps=24, clumps=12, stray=.025, spread=.065):
    """Grow a clumped bundle. Root positions are distributed over the first section."""
    if (not isinstance(count, int) or not isinstance(clumps, int) or not 1 <= clumps <= count
            or not 0 < radius < np.inf or not 0 <= stray <= 1 or not 0 <= spread < .5):
        raise ValueError("Check hair count, cluster count, radius, flyaway share and tip spread")
    center, u, v = guide.frames(steps)
    rng = np.random.default_rng(seed)
    root = _disk(rng, count)
    hubs = _disk(rng, clumps)
    nearest = np.argmin(((root[:, None]-hubs)**2).sum(-1), axis=1)
    t = np.linspace(0, 1, steps)[None, :, None]
    ease = t*t*(3-2*t)
    fly = (rng.random((count, 1, 1)) < stray)
    # Keep neighbours coherent. Most variation is across groups, with only
    # fine deviations between individual fibres. The root never jitters.
    offset = root[:, None]*(1-.74*ease) + hubs[nearest, None]*(.74*ease)
    phase = rng.uniform(0, 2*np.pi, (clumps, 1, 2))[nearest]
    comb = .125*np.sin(phase+t*np.pi*1.65)*np.sin(t*np.pi)
    noise = np.sin(rng.uniform(0, np.pi*2, (count, 1, 2)) + t*np.pi*3.)
    offset += comb + (.026+fly*.16)*noise*t
    coords = center + u*offset[:, :, :1] + v*offset[:, :, 1:]
    # Break the silhouette towards the tip without a cloud of loose roots.
    tip = _disk(rng, count)
    tangent = center[-1]-center[-2]
    length = np.linalg.norm(np.diff(center, axis=0), axis=1).sum()
    tangent /= np.linalg.norm(tangent)
    shorten = rng.uniform(-.38, 1., (count, 1))
    lateral = u/np.linalg.norm(u, axis=1, keepdims=True)
    normal = v/np.linalg.norm(v, axis=1, keepdims=True)
    tail = (lateral*tip[:, None, :1]+normal*tip[:, None, 1:]) * (1.+fly*3.)
    coords += spread*(max(guide.widths)*tail*t*t - length*shorten[:, None]*tangent*t**3)
    radii = radius * rng.uniform(.73, 1.22, (count, 1)) * (1-.96*t[0, :, 0]**3.6)
    radii *= 1. - fly[:, 0]*.37
    tone = .65*rng.random(count)+.35*rng.random(clumps)[nearest]
    return Strands(coords.astype(np.float32), radii.astype(np.float32), tone)


def surface_groom(rings, count, radius, *, seed, lift, spread, steps=None, clumps=16,
                  turns=(0., 1.), stray=.035, length_jitter=.042, grouping=.42, light=None,
                  normals=None, tone_group=None):
    """Comb strands on an actual lock instead of filling its hidden core.

    rings is a (rows, columns, 3) array from root to tip, no repeated end
    column. Each ring must keep the same order and seam. Angles in turns
    select a region of the surface. lift and spread use scene units.
    Roots begin inside the first ring. Adjacent fibres group and split,
    with a bounded variation of length, tip separation and stand-off.
    Optional light[rows, columns] transfers one nonnegative scalar per shell
    point to the actual strand samples. Use fibre_palette(surface_light=True).
    Optional normals[rows, columns, 3] follows those same samples in object space.
    With both attributes, use comb_palette. tone_group sets how much of each
    strand's hue variation is shared within its clump, independent of shape.
    """
    a = np.asarray(rings, dtype=np.float64)
    if (a.ndim != 3 or a.shape[0] < 4 or a.shape[1] < 4 or a.shape[2] != 3
            or not np.all(np.isfinite(a))):
        raise ValueError("Use four or more finite rings each with at least four 3D points")
    rows, cols = a.shape[:2]
    steps = rows if steps is None else steps
    if (not all(type(v) is int for v in (count, steps, clumps)) or not 1 <= clumps <= count
            or steps < 4 or not 0 < radius < np.inf or not 0 <= lift < np.inf
            or not 0 <= spread < np.inf or not 0 <= grouping <= 1 or not 0 <= length_jitter < .3 or not 0 <= stray <= 1
            or len(turns) != 2 or not np.all(np.isfinite(turns)) or not 0 < turns[1]-turns[0] <= 1):
        raise ValueError("Check count, clumps, steps, radius, lift, spread, turns and variation")
    center = a.mean(axis=1)
    ring_size = np.linalg.norm(a-center[:, None], axis=2)
    if (np.min(ring_size) < 1.e-10 or np.any(np.linalg.norm(a-np.roll(a, 1, axis=1), axis=2) < 1.e-10)
            or np.any(np.linalg.norm(np.diff(center, axis=0), axis=1) < 1.e-10)):
        raise ValueError("Use distinct adjacent stations, an open seam and nonzero tip width")
    rng = np.random.default_rng(seed)
    t = np.linspace(0., 1., steps)[None, :]
    s = np.sin(t*np.pi)
    u = (rng.permutation(count)[:, None]+rng.random((count, 1)))/count
    cluster = (u[:, 0]*clumps).astype(int)

    def shared(low, high):
        return rng.uniform(low, high, (clumps, 1))[cluster]

    def single(low, high):
        return rng.uniform(low, high, (count, 1))

    fly = single(0., 1.) < stray
    phase = shared(0., 2.*np.pi)
    hub = (cluster[:, None]+shared(.24, .76))/clumps
    bend = shared(-.019, .019)*np.sin(phase+4.8*t)+single(-.008, .008)*np.sin(8.3*t+phase)
    path = u+grouping*((hub-u)*(.47*s+.2*t)+s*bend)+single(-.016, .016)*s
    turns_at = turns[0] + path*(turns[1]-turns[0])
    # Vary length along the curved surface. Only positive overrun uses
    # the end tangent, so short strands stay with the lock on tight hooks.
    extent = length_jitter*(shared(-.61, .24)+single(-.54, .45)+.31*fly)
    y = t+extent*t**3
    k = np.minimum(y, 1.)*(rows-1)
    i = np.minimum(k.astype(int), rows-2)
    f = (k-i)[:, :, None]
    h = turns_at*cols
    j = np.floor(h).astype(int)
    g = (h-j)[:, :, None]
    j %= cols
    q = (j+1) % cols
    p0 = a[i, j]*(1.-g)+a[i, q]*g
    p1 = a[i+1, j]*(1.-g)+a[i+1, q]*g
    pt = p0+(p1-p0)*f
    mid = center[i]*(1.-f)+center[i+1]*f
    out = pt-mid
    norm = np.linalg.norm(out, axis=2, keepdims=True)
    if np.min(norm) < 1.e-12:
        raise ValueError("Collapsed section between lock rings")
    out /= norm
    # Lift only after the roots have entered the lock. A few strays trace
    # longer arches, but no independent, detached starting points.
    rise = np.clip(t*8., 0., 1.)
    rise = rise**2*(3.-2.*rise)
    offset = lift*(.76+grouping*(shared(-.72, .77)+.23*np.cos(6.1*t+phase))+single(-.44, .49))
    offset += lift*(.08+fly*.36)*np.sin(9.*t+single(0., 6.28))
    offset *= rise*(.41+.59*s)
    offset += fly*lift*shared(1.35, 3.1)*s**1.6
    offset -= np.minimum(norm[:, :, 0]*.14, 3.*radius)*(1.-rise)
    pt += offset[:, :, None]*out
    # Axial and transverse departures at the very tip. Use the last
    # two full rings for a stable tangent in very fine sections.
    tangent = center[-1]-center[-2]
    tangent /= np.linalg.norm(tangent)
    length = np.linalg.norm(np.diff(center, axis=0), axis=1).sum()
    pt += length*np.maximum(y-1., 0.)[:, :, None]*tangent
    across = np.cross(tangent, out)
    drift = shared(-.7, .7) + single(-.38, .38)
    fan = (out*(shared(-.4, .5)+single(-.38, .42))[:, :, None]+across*drift[:, :, None])
    pt += spread*fan*((1.+1.65*fly)*t**3.3)[:, :, None]
    radius_scale = single(.63, 1.32)*(1.-.4*fly)
    sizes = radius*radius_scale*(.75+.25*rise)*(1.-.962*t**4)
    amount = .4*grouping if tone_group is None else tone_group
    if not 0 <= amount <= 1:
        raise ValueError("tone_group must be between 0 and 1")
    tone = ((1.-amount)*single(0., 1.)+amount*shared(0., 1.))[:, 0]
    sampled = None
    if light is not None:
        field = np.asarray(light, dtype=np.float64)
        if field.shape != (rows, cols) or not np.all(np.isfinite(field)) or field.min() < 0:
            raise ValueError("Match the ring grid with finite nonnegative lighting")
        mix = g[:, :, 0]
        first = field[i, j]*(1.-mix) + field[i, q]*mix
        second = field[i+1, j]*(1.-mix) + field[i+1, q]*mix
        sampled = (first+(second-first)*f[:, :, 0]).astype(np.float32)
    directions = None
    if normals is not None:
        vectors = np.asarray(normals, dtype=np.float64)
        if vectors.shape != a.shape or not np.all(np.isfinite(vectors)):
            raise ValueError("Match the ring grid with finite XYZ direction vectors")
        ln = np.linalg.norm(vectors, axis=2, keepdims=True)
        if not np.isfinite(ln).all() or ln.min() < 1.e-9:
            raise ValueError("Use nonzero finite normals")
        vectors = vectors/ln
        first = vectors[i, j]*(1.-g)+vectors[i, q]*g
        second = vectors[i+1, j]*(1.-g)+vectors[i+1, q]*g
        mixed = first+(second-first)*f
        ln = np.linalg.norm(mixed, axis=2, keepdims=True)
        if ln.min() < 1.e-8:
            raise ValueError("Opposite normals at a sampled point")
        directions = (mixed/ln).astype(np.float32)
    return Strands(pt.astype(np.float32), sizes.astype(np.float32), tone, sampled, directions)


def portable_lock(name, guide, materials=(), *, steps=24, sides=24, seed, scale=1., collection=None):
    """One fluted, UV-mapped mesh with a hidden root and tapered tip. No curve export dependency."""
    if not isinstance(sides, int) or sides < 8 or not 0 < scale < np.inf:
        raise ValueError("Use at least eight sides and a positive scale")
    center, u, v = guide.frames(steps)
    rng = np.random.default_rng(seed)
    t = np.linspace(0., 1., steps)[:, None]
    theta = np.arange(sides)[None, :]*(np.pi*2/sides)
    angle = theta + rng.uniform(-.24, .24, (1, sides))*(np.pi*2/sides)
    angle = angle + np.sin(np.pi*t)*.12 * rng.uniform(-1., 1.)
    radius = scale*(.955+rng.uniform(-.065, .045, (1, sides)))
    rows = (center[:, None] + u[:, None]*(radius*np.cos(angle))[:, :, None]
            + v[:, None]*(radius*np.sin(angle))[:, :, None])
    obj = surface(name, rows, collection=collection)
    for mat in materials:
        obj.data.materials.append(mat)
    if len(materials) > 1:
        tones = np.floor((.28+.44*rng.random(sides)+.18*np.cos(theta[0]))*len(materials))
        for poly in obj.data.polygons:
            poly.material_index = int(tones[poly.index % sides])
    return obj


def strand_grain(*, seed, width=1024, height=512, contrast=.18, sheen=.08):
    """Linear greyscale gain to multiply by a painted lock or vertex colours.

    The first row is at the root. The horizontal direction wraps. Encode an
    actual base-colour texture in sRGB after applying the gain in linear RGB.
    """
    if (any(type(d) is not int or not 32 <= d <= 4096 for d in (width, height))
            or not 0 <= contrast <= 1 or not 0 <= sheen <= 1):
        raise ValueError("Use texture sides from 32 to 4096 and contrast/sheen in [0,1]")
    rng = np.random.default_rng(seed)
    u = (np.arange(width, dtype=np.float32)[None]+.5)/width
    t = (np.arange(height, dtype=np.float32)[:, None]+.5)/height
    flow = u + .006*np.sin(t*4.2+2.*np.sin(u*2.*np.pi))
    flow += .003*np.sin(t*np.pi*2.4+u*6.*np.pi)

    def noise(n, drift):
        samples = rng.normal(size=n).astype(np.float32)
        a = (drift*n) % n
        i = np.floor(a).astype(np.int32)
        f = (a-i).astype(np.float32)
        return samples[i % n]*(1.-f)+samples[(i+1) % n]*f

    wave = noise(13, flow)
    loose = noise(43, flow)
    fine = noise(width//2, flow+.0017*np.sin(7.*t+wave))
    flicker = noise(width//3, flow-.0013*np.sin(10.*t+loose))
    grain = .25*wave+.52*loose+.68*fine+.36*flicker
    arc = t+.045*wave+.027*loose+.015*fine
    shine = np.exp(-((arc-.46)/.066)**2)+.4*np.exp(-((arc-.8)/.052)**2)
    return np.clip(1.+contrast*grain+sheen*shine, .15, 2.2)


def flow_uv(mesh, columns, *, seam=0., repeat=1., name="Flow"):
    """Unwrap a ring grid along the comb direction including its periodic seam.

    No repeated end vertex. Rows are contiguous in the mesh. Root is V=1.
    The final column of side faces uses the next cycle of U. A cap is flat in V.
    """
    if (type(columns) is not int or columns < 3 or len(mesh.vertices) % columns
            or not np.isfinite(seam) or not 0 < repeat < np.inf or name in mesh.uv_layers):
        raise ValueError("Use a complete ring grid, positive repeat and a fresh UV name")
    rows = len(mesh.vertices)//columns
    if rows < 2:
        raise ValueError("Use two or more rings")
    uv = np.empty((len(mesh.loops), 2), dtype=np.float32)
    for face in mesh.polygons:
        pairs = [divmod(k, columns) for k in face.vertices]
        levels = sorted(set(i for i, j in pairs))
        cols = sorted(set(j for i, j in pairs))
        wrap = len(levels) == 2 and cols == [0, columns-1]
        if len(levels) > 1 and (len(levels) != 2 or levels[1]-levels[0] != 1 or
                               len(cols) != 2 or (not wrap and cols[1]-cols[0] != 1)):
            raise ValueError(f"Face {face.index} does not follow the ring grid")
        for loop, (i, j) in zip(face.loop_indices, pairs):
            u = 1. if wrap and j == 0 else j/columns
            uv[loop] = (seam+repeat*u, 1.-i/(rows-1))
    layer = mesh.uv_layers.new(name=name)
    layer.data.foreach_set("uv", uv.ravel())
    mesh.update()
    return layer


def strand_material(name, color, *, seed, size=512, sheen=.22):
    """A packed, periodic root-to-tip colour texture for the portable mesh UVs.

    RGB is scene linear. Keep lighting out of the stripes. Only the soft
    longitudinal colour accents are baked. No external image dependency.
    """
    base = np.asarray(color, dtype=np.float64)
    if (base.shape != (3,) or not np.all((0 <= base) & (base <= 1))
            or not 0 <= sheen <= 1 or not isinstance(size, int) or not 64 <= size <= 2048):
        raise ValueError("Supply linear RGB, sheen 0..1 and a texture size 64..2048")
    rng = np.random.default_rng(seed)
    u = (np.arange(size)[None, :]+.5)/size
    t = (np.arange(size)[:, None]+.5)/size
    flow = u + np.sin(t*np.pi*1.25+np.sin(u*2*np.pi)*2.2)*.01
    flow += .003*np.sin(t*np.pi*2.4+u*6*np.pi)
    def noise(n):
        samples = rng.normal(size=n)
        i = (flow*n) % n
        return np.interp(i, np.arange(n+1), np.r_[samples, samples[0]])
    wave = noise(13)
    small = noise(size//3)
    loose = noise(39)
    lay = t+.037*wave+.014*loose+.009*small
    glint = np.exp(-((lay-.425)/.091)**2) + .43*np.exp(-((lay-.785)/.043)**2)
    value = (.70+.27*np.sin(t*np.pi*.95)+.10*t + .097*wave+.075*loose+.172*small)
    rgb = base*np.maximum(value[:, :, None], .23)
    rgb += (base**.65)*sheen*glint[:, :, None]*np.clip(1+small[:, :, None]*.42,.12,1.9)
    # Byte-backed Blender images store colour channels in the image colour space.
    linear = np.clip(rgb, 0., 1.)
    srgb = np.where(linear <= .0031308, 12.92*linear, 1.055*linear**(1/2.4)-.055)
    rgba = np.ones((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = srgb
    image = bpy.data.images.new(name+" fibres", width=size, height=size, alpha=False)
    image.colorspace_settings.name = "sRGB"
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*base, 1.)
    tree = mat.node_tree
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    principled = tree.nodes.get("Principled BSDF")
    tex.location = principled.location.x-350, principled.location.y
    principled.inputs["Roughness"].default_value = .56
    principled.inputs["Specular IOR Level"].default_value = .2
    tree.links.new(tex.outputs["Color"], principled.inputs["Base Color"])
    return mat


def fibre_palette(name, color, *, sheen=.22, fill=.35, surface_light=False):
    """Five native hair tones. Control the root, soft shine and ends separately."""
    base = np.asarray(color, dtype=float)
    if (base.shape != (3,) or not np.all((0 <= base) & (base <= 1))
            or not 0 <= sheen <= 1 or not 0 <= fill <= 1):
        raise ValueError("Use linear RGB, sheen and fill in the range 0..1")
    mats = []
    for i, gain in enumerate((.62, .84, 1., 1.28, 1.50)):
        mat = bpy.data.materials.new(f"{name} {i}")
        mat.use_nodes = True
        mat.diffuse_color = (*np.minimum(1., base*gain), 1.)
        tree = mat.node_tree
        shader = tree.nodes.get("Principled BSDF")
        shader.inputs["Roughness"].default_value = .54
        shader.inputs["Specular IOR Level"].default_value = .19
        shader.inputs["Emission Strength"].default_value = fill
        hair = tree.nodes.new("ShaderNodeHairInfo")
        hair.location = (-640, 270)
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-395, 270)
        stop = ramp.color_ramp.elements
        stop.remove(stop[1])
        shift = (.0, .035, -.014, .023, -.052)[i]
        for x, scale, accent in ((0.,.66,0.), (.28,.96,0.), (.42+shift,1.,1.), (.555,.95,0.),
                                 (.69,.75,0.), (.77+shift,.93,.45), (1.,.89,0.)):
            item = stop[0] if x == 0 else stop.new(x)
            rgb = gain * (base*scale + base**.65*accent*sheen)
            item.color = (*rgb, 1.)
        ramp.color_ramp.interpolation = "EASE"
        tree.links.new(hair.outputs["Intercept"], ramp.inputs[0])
        source = ramp.outputs[0]
        if surface_light:
            attr = tree.nodes.new("ShaderNodeAttribute")
            attr.attribute_name = "flow_light"
            attr.location = (-390, -80)
            mul = tree.nodes.new("ShaderNodeVectorMath")
            mul.operation = "SCALE"
            mul.location = (-95, 235)
            tree.links.new(source, mul.inputs[0])
            tree.links.new(attr.outputs["Fac"], mul.inputs[3])
            source = mul.outputs[0]
            shader.location.x += 245
            for node in tree.nodes:
                if node.type == "OUTPUT_MATERIAL":
                    node.location.x += 245
        for pin in ("Base Color", "Emission Color"):
            tree.links.new(source, shader.inputs[pin])
        mats.append(mat)
    return mats

def comb_palette(name, stops, *, light, gains=(.68, .87, 1., 1.14, 1.32)):
    """Shade native fibres with the colour ramp and object-space normals of their lock.

    Requires flow_normal and flow_light on points, as returned by surface_groom
    with normals and light. Object rotation follows the scene key. If the shell
    changes shape downstream, the transferred normals still describe the rest comb.
    """
    from toon import ramp
    gains = tuple(gains)
    if not gains or not all(0 < g < np.inf for g in gains):
        raise ValueError("Supply at least one positive finite gain")
    stops = list(stops)
    materials = []
    for index, gain in enumerate(gains):
        palette = [(x, tuple(c*gain for c in rgb)) for x, rgb in stops]
        mat = ramp(f"{name} {index}", palette, light=light)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        normal = next(n for n in nodes if n.type == "NEW_GEOMETRY")
        dot = normal.outputs["Normal"].links[0].to_socket
        nodes.remove(normal)
        src = nodes.new("ShaderNodeAttribute")
        src.attribute_name = "flow_normal"
        src.location = (-1180, 0)
        world = nodes.new("ShaderNodeVectorTransform")
        world.vector_type = "NORMAL"
        world.convert_from, world.convert_to = "OBJECT", "WORLD"
        world.location = (-940, 0)
        links.new(src.outputs["Vector"], world.inputs["Vector"])
        links.new(world.outputs["Vector"], dot)
        emit = next(n for n in nodes if n.type == "EMISSION")
        field = nodes.new("ShaderNodeAttribute")
        field.attribute_name = "flow_light"
        field.location = (-250, -330)
        tint = nodes.new("ShaderNodeVectorMath")
        tint.operation = "SCALE"
        tint.location = (40, 0)
        links.new(emit.inputs["Color"].links[0].from_socket, tint.inputs[0])
        links.new(field.outputs["Fac"], tint.inputs["Scale"])
        links.new(tint.outputs[0], emit.inputs["Color"])
        materials.append(mat)
    return materials
