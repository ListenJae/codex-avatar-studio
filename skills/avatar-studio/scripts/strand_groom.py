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


def fibre_palette(name, color, *, sheen=.22, fill=.35):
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
        for pin in ("Base Color", "Emission Color"):
            tree.links.new(ramp.outputs[0], shader.inputs[pin])
        mats.append(mat)
    return mats
