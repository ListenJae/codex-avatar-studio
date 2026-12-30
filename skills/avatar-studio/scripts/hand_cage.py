# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Build an editable five-digit hand in Blender from measured joint landmarks.

Inputs are in the local frame described in references/hands.md. No template
mesh or character measurements are loaded. The output is a starting cage.
"""
from dataclasses import dataclass
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree


FINGERS = ("Index", "Middle", "Ring", "Little")
DIGITS = (*FINGERS, "Thumb")


@dataclass
class Digit:
    points: tuple
    width: float
    depth: float
    dorsal: tuple = (0., 1., 0.)


def measurements(path, scale=.001):
    """Read an edited copy of assets/hand-study.json, converting millimetres to metres by default."""
    if not 0 < scale < math.inf:
        raise ValueError("Use a positive finite unit conversion")
    raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    data = {}
    for name, row in raw["digits"].items():
        ps = tuple(tuple(c*scale for c in p) for p in row["points"])
        data[name] = Digit(ps, row["width"]*scale, row["depth"]*scale, row.get("dorsal", (0, 1, 0)))
    options = dict(wrist=tuple(c*scale for c in raw["wrist"]), cuff=raw.get("cuff", 0.)*scale)
    if "thumb_socket" in raw:
        options["thumb_socket"] = tuple(c*scale for c in raw["thumb_socket"])
    sizes = {k: [tuple(x*scale for x in pair) for pair in row["diameters"]]
             for k, row in raw["digits"].items() if "diameters" in row}
    if sizes:
        options["diameters"] = sizes
    return data, options


def _vector(x):
    v = Vector(x)
    if len(v) != 3 or not all(map(math.isfinite, v)):
        raise ValueError("Use finite three-dimensional coordinates")
    return v


def _check(digits, side):
    if side not in ("L", "R") or set(digits) != set(DIGITS):
        raise ValueError(f"Use L or R and exactly {DIGITS}")
    data = {}
    for name, d in digits.items():
        ps = tuple(map(_vector, d.points))
        normal = _vector(d.dorsal)
        if not all(math.isfinite(n) and n > 0 for n in (d.width, d.depth)):
            raise ValueError(f"{name}: width and depth must be positive")
        if len(ps) != 4 or ps[0].z <= 0:
            raise ValueError(f"{name}: use four joints starting above the wrist")
        segments = [b-a for a, b in zip(ps, ps[1:])]
        if any(v.length < 1e-6 for v in segments) or any(
            u.normalized().dot(v.normalized()) < 0 for u, v in zip(segments, segments[1:])
        ):
            raise ValueError(f"{name}: use a relaxed rest shape, with three distinct segments")
        if normal.normalized().cross(segments[0].normalized()).length < .05:
            raise ValueError(f"{name}: specify a dorsal direction across the first segment")
        data[name] = Digit(ps, d.width, d.depth, normal.normalized())
    if any(data[a].points[0].x >= data[b].points[0].x for a, b in zip(FINGERS, FINGERS[1:])):
        raise ValueError("The index to little knuckles must run in increasing local X, for either side")
    return data


def _mirror(p, side):
    x, y, z = p
    return Vector((x if side == "L" else -x, y, z))


def landmarks(digits, side="L", matrix=None):
    """Return the hand_review.py points. Supply the object's world matrix after placing."""
    digits = _check(digits, side)
    points = {"wrist": (0, 0, 0), **{n.lower(): digits[n].points[0] for n in ("Index", "Middle", "Little")}}
    pts = {name: _mirror(p, side) for name, p in points.items()}
    return {k: list(v if matrix is None else matrix @ v) for k, v in pts.items()}


def _sample(ps, t):
    # Piecewise Hermite interpolant through the measured joints.
    i = min(2, int(t))
    s = t - i
    a, b = ps[i:i+2]
    u = (b - a if i == 0 else (b - ps[i-1]) * .5)
    v = (b - a if i == 2 else (ps[i+2] - a) * .5)
    pos = a.lerp(b, s*s*(3-2*s)) + u*(s*(s-1)**2) + v*(s*s*(s-1))
    tangent = (b-a)*(6*s*(1-s)) + u*((s-1)*(3*s-1)) + v*(s*(3*s-2))
    return pos, tangent.normalized()


def _weights(name, t):
    # Ease across short transition zones. No influence from adjacent digits.
    before = ("Hand", name+".01", name+".02")
    after = (name+".01", name+".02", name+".03")
    i = min(2, round(t))
    x = max(0., min(1., .5 + (t-i)/.85))
    b = x*x*(3-2*x)
    return {k: w for k, w in ((before[i], 1-b), (after[i], b)) if w > 1e-6}


def _rect(row, col, width=3, height=3, wrap=None):
    """Perimeter of a quad patch, traversed in positive winding."""
    keys = ([(row, col+x) for x in range(width)] +
            [(row+y, col+width) for y in range(height)] +
            [(row+height, col+width-x) for x in range(width)] +
            [(row+height-y, col) for y in range(height)])
    return [(y, x % wrap if wrap else x) for y, x in keys]


class _Cage:
    def __init__(self):
        self.points, self.weights, self.faces, self.materials = [], [], [], []

    def vertex(self, co, weights=None):
        self.points.append(Vector(co))
        self.weights.append(weights or {"Hand": 1.})
        return len(self.points)-1

    def face(self, vertices, slot=0):
        self.faces.append(vertices)
        self.materials.append(slot)

    def connect(self, a, b, slot=0, skip=()):
        for i in range(len(a)):
            if i not in skip:
                j = (i + 1) % len(a)
                self.face([a[i], a[j], b[j], b[i]], slot)

    def finish(self, name, side, materials, levels):
        # Interior vertices of the thumb window and nail beds were construction guides.
        used = sorted({i for face in self.faces for i in face})
        ids = {old: i for i, old in enumerate(used)}
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([_mirror(self.points[i], side) for i in used], [],
                         [[ids[v] for v in (f if side == "L" else f[::-1])] for f in self.faces])
        if mesh.validate():
            raise RuntimeError("Invalid cage. Check the measured landmarks.")
        for mat in materials:
            mesh.materials.append(mat)
        for poly, slot in zip(mesh.polygons, self.materials):
            poly.material_index = slot
            poly.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        groups = {}
        for i in used:
            for bone, weight in self.weights[i].items():
                if bone not in groups:
                    groups[bone] = obj.vertex_groups.new(name=bone+"."+side)
                groups[bone].add([ids[i]], weight, "REPLACE")
        if levels:
            sub = obj.modifiers.new("Hand surface", "SUBSURF")
            sub.levels = min(levels, 2)
            sub.render_levels = levels
        mesh.update()
        return obj


def _palm(cage, data, wrist, cuff, web, cup, cap, socket):
    fingers = [data[key] for key in FINGERS]
    base = [d.points[0] for d in fingers]
    scale = base[1].z
    # A shared row of vertices forms each web. No hidden interpenetrating tubes.
    limits = [base[0].x - fingers[0].width*.56]
    limits.extend((p.x+q.x)*.5 for p, q in zip(base, base[1:]))
    limits.append(base[-1].x + fingers[-1].width*.56)
    def metacarpal(x, factor):
        # Only the shared web blends adjacent roots. Already at the next
        # free ring each digit moves independently.
        keys = [key+".01" for i, key in enumerate(FINGERS) if i*3 <= x <= (i+1)*3]
        return {"Hand": 1-factor, **{key: factor/len(keys) for key in keys}}

    grid = {}
    for x in range(13):
        k = min(x//3, 3)
        s = (x-3*k)/3
        q = max(0., min(3., x/3-.5))
        a = min(2, int(q))
        w = q-a
        mid = base[a].lerp(base[a+1], w)
        depth = fingers[a].depth*(1-w) + fingers[a+1].depth*w
        px = (1-s)*limits[k] + s*limits[k+1]
        for y in range(4):
            if x % 3 and y in (1, 2):
                continue
            u = y/1.5 - 1
            z = mid.z + depth*(web + (.1 if y == 0 else -.025) - (.12 if x%3 == 0 else 0))
            radial = .53 if x % 3 else (.41 if x in (0, 12) else .455)
            py = mid.y + depth * (u*radial + (.05 if y == 3 and x%3 else 0))
            grid[y, x] = cage.vertex((px, py, z), metacarpal(x, .66 if x%3 else .52))
    boundary = _rect(0, 0, 12, 3)
    top = [grid[p] for p in boundary]
    palm = []
    ww, wd = wrist
    # Wrist to knuckles. Soft widening, thenar and hypothenar pads and a hollow
    # in the palm. Keep three rows free at the radial edge for thumb opposition.
    start = -cuff/scale
    levels = (start, start+.026) + ((0.,) if start < -.05 else ()) + (.11, .24, .42, .6, .78, .90)
    for row in levels:
        ring = []
        for v, (y, x) in zip(top, boundary):
            b = cage.points[v]
            t = row
            if socket is not None and row > 0 and x < 5:
                # Map only the radial side. Absolute heights control the socket
                # even when the thumb MCP lies low on a long palm.
                low, high = socket
                if high >= b.z:
                    raise ValueError("Keep the thumb window below the index knuckle row")
                if row <= .24:
                    z = low*row/.24
                elif row < .78:
                    z = low+(high-low)*(row-.24)/.54
                else:
                    z = high+(b.z-high)*(row-.78)/.22
                f = min(1., (5-x)/4.)
                t += f*f*(3.-2.*f)*(z/b.z-row)
            u = x/6-1
            h = y/1.5-1
            rim = math.sin(u*1.08)
            if y in (1, 2):
                rim = math.copysign(.992, u)
            across = rim * ww * .5
            through = (h if y in (1, 2) else h*math.sqrt(1-rim*rim)) * wd * .5
            if t <= 0:
                p = (across*(1-.28*t), through*(1-.20*t), t*scale)
            else:
                v1 = t*t*(3-2*t)
                bulge = math.sin(math.pi*t)
                roll = math.sin(math.pi*t*.92)
                x0 = (1-v1)*across + v1*b.x + .082*ww*bulge*u
                x0 -= .035*ww*bulge*(1-u)
                y0 = (1-v1)*through + v1*b.y + .054*wd*roll*h
                y0 += cup*wd*bulge*(1-u*u)
                if h > 0:
                    y0 += wd*h*bulge*(.079+.025*math.cos(math.pi*(x-1.5)/1.5)*t)
                if h < 0:
                    pad = math.exp(-((u+.61)/.51)**2 - ((t-.4)/.35)**2)
                    heel = math.exp(-((u-.73)/.33)**2 - ((t-.42)/.39)**2)
                    y0 += wd*h*(.296*pad + .141*heel)
                y0 -= .17*wd*bulge*max(0., -u)**2
                p = (x0, y0, b.z*t)
            ring.append(cage.vertex(p, metacarpal(x, .18) if row == .90 else None))
        palm.append(ring)
    palm.append(top)
    start = len(palm)-6
    for i, (a, b) in enumerate(zip(palm, palm[1:])):
        cage.connect(a, b, skip=(28, 29, 0) if start <= i < start+3 else ())
    if cap:
        cage.face(palm[0][::-1])
    digit_roots = {key: [grid[p] for p in _rect(0, i*3)] for i, key in enumerate(FINGERS)}
    digit_roots["Thumb"] = [palm[r][j] for r, j in _rect(start, 28, wrap=30)]
    return digit_roots


# Positions in phalanx units, half-width and half-depth in local diameters.
_PROFILE = (
    (.34, .508, .510), (.61, .474, .479), (.86, .449, .453),
    (1., .466, .471), (1.14, .448, .451), (1.54, .420, .435),
    (1.86, .395, .407), (2., .409, .417), (2.15, .380, .392),
    (2.35, .370, .380), (2.63, .353, .362), (2.83, .315, .312),
    (2.945, .233, .224), (2.99, .116, .109),
)


def _nail(cage, name, rows, normals, depth):
    # Replace a patch of the dorsal surface. Support loops give a curved,
    # flush edge on the same skin mesh with identical distal weights.
    keys = _rect(8, 6)
    outer = [rows[i][j] for i, j in keys]
    center = sum((cage.points[k] for k in outer), Vector()) / len(outer)
    wt = {name+".03": 1.}
    for scale, lift, slot in ((.91, .012, 0), (.86, .021, 2), (.76, .029, 1)):
        patch = {}
        for i in range(8, 12):
            for j in range(6, 10):
                if scale > .76 and (i, j) not in keys:
                    continue
                p = cage.points[rows[i][j]]
                corner = i in (8, 11) and j in (6, 9)
                k = scale * (.795 if corner else 1)
                n = normals[i]
                offset = (center-p) * (1-k)
                offset -= n * offset.dot(n) * .62
                patch[i, j] = cage.vertex(p+offset+n*(lift*depth), wt)
        inner = [patch[key] for key in keys]
        cage.connect(outer, inner, slot=slot)
        outer = inner
    for i in range(8, 11):
        for j in range(6, 9):
            cage.face([patch[p] for p in _rect(i, j, 1, 1)], 1)


def _profile(d, sizes):
    if sizes is None:
        return _PROFILE
    if len(sizes) != 3 or any(len(pair) != 2 or any(not 0 < x < math.inf for x in pair)
                              for pair in sizes):
        raise ValueError("Supply positive width and depth pairs at the two joints and tip pad")
    # Retain authored knuckle transitions, shrinking past the broad pad into
    # a rounded tip. A diameter at the very last vertex would flatten the end.
    knots = [(0., 1., 1.)]
    for (w, h), idx in zip(sizes, (3, 7, 10)):
        t, x, y = _PROFILE[idx]
        knots.append((t, w/(2*x*d.width), h/(2*y*d.depth)))
    rows = []
    for t, w, h in _PROFILE:
        k = min(2, int(t))
        a, b = knots[k:k+2]
        s = min(1., (t-a[0])/(b[0]-a[0]))
        s = s*s*(3.-2.*s)
        rows.append((t, w*(a[1]+s*(b[1]-a[1])), h*(a[2]+s*(b[2]-a[2]))))
    return rows


def _digit(cage, name, d, root, nails, sizes):
    thumb = name == "Thumb"
    v = d.dorsal
    rows, normals = [], []
    for idx, (t, width, depth) in enumerate(_profile(d, sizes)):
        if thumb and idx < 2:
            continue
        pos, tangent = _sample(d.points, t)
        u = v.cross(tangent).normalized()
        v = tangent.cross(u).normalized()
        normals.append(v)
        ring = []
        for i in range(12):
            a = math.radians(-135+30*i)
            c, s = math.cos(a), math.sin(a)
            flat = 1 - (.09 if s > 0 and idx >= 8 else 0) * s*s
            pad = (.058 if idx in (1, 5, 9, 10) else 0) * min(0., s)**2
            q = pos + u*(d.width*width*c) + v*(d.depth*depth*(s*flat-pad))
            ring.append(cage.vertex(q, _weights(name, t)))
        if not rows:
            if thumb:
                def cost(k):
                    return sum((cage.points[root[(k+j)%12]] - cage.points[r]).length_squared
                               for j, r in enumerate(ring))
                k = min(range(12), key=cost)
                root = root[k:]+root[:k]
                # Bridge a broad oval socket to the free thumb at the MCP.
                # Ease the thenar eminence out of the palm instead of burying
                # a cylindrical thumb section in the hand.
                outer = root
                for f in (.34, .67):
                    row = []
                    for j, (src, dst) in enumerate(zip(outer, ring)):
                        p, q = cage.points[src], cage.points[dst]
                        delta = q-pos
                        pad = max(0., -delta.z/d.depth)
                        pt = p.lerp(q, f) + delta*((.14+.60*pad)*math.sin(math.pi*f))
                        row.append(cage.vertex(pt, {"Hand": 1.-f, "Thumb.01": f}))
                    cage.connect(root, row)
                    root = row
                    rows.append(row)
                    normals.insert(0, v)
            cage.connect(root, ring)
        else:
            skip = (6, 7, 8) if nails and 9 <= idx <= 11 else ()
            cage.connect(rows[-1], ring, skip=skip)
        rows.append(ring)
    cage.face(rows[-1])
    if nails:
        _nail(cage, name, rows, normals, sizes[-1][1]/.724 if sizes is not None else d.depth)


def build_hand(name, digits, *, wrist, side="L", cuff=0., web=.27, cup=.055,
               materials=(), nails=True, levels=2, cap=True, thumb_socket=None, diameters=None):
    """Return a skinned, closed cage. There is no armature until it is bound.

    wrist = (width, depth), cuff = extension below wrist in input units.
    web is measured in adjacent knuckle depths and cup in wrist depths.
    Optional thumb_socket gives lower and upper Z from wrist. Optional
    diameters maps digit names to width/depth pairs at both joints and pad.
    Materials in order: skin, nail, nail rim. With no materials, use clay.
    """
    data = _check(digits, side)
    if (len(wrist) != 2 or not all(0 < n < math.inf for n in wrist)
            or not 0 <= cuff < math.inf or not 0 <= web <= .5 or not -.2 <= cup <= .3
            or not isinstance(levels, int) or not 0 <= levels <= 4):
        raise ValueError("Check the wrist dimensions, cuff, web, cup and subdivision level")
    if materials and len(materials) != (3 if nails else 1):
        raise ValueError("Provide skin, nail, rim materials or only skin with nails=False")
    if thumb_socket is not None and (len(thumb_socket) != 2 or
                                      not 0 < thumb_socket[0] < thumb_socket[1] < math.inf):
        raise ValueError("Use increasing thumb socket heights above the wrist")
    if diameters is None:
        diameters = {}
    if not isinstance(diameters, dict) or set(diameters)-set(DIGITS):
        raise ValueError("Check the digit names in diameters")
    cage = _Cage()
    roots = _palm(cage, data, wrist, cuff, web, cup, cap, thumb_socket)
    for key in DIGITS:
        _digit(cage, key, data[key], roots[key], nails, diameters.get(key))
    if not materials:
        materials = (None,) * (3 if nails else 1)
    return cage.finish(name, side, materials, levels)


@dataclass
class Section:
    """One vertex expressed in the unmirrored palm and nearest phalanx frame."""
    index: int
    point: Vector
    palm: float
    digit: str | None
    station: float = 0.
    center: Vector | None = None
    chord: Vector | None = None
    lateral: Vector | None = None
    normal: Vector | None = None

    def offset(self, width=1., depth=1., lift=0., straighten=0.):
        """Move across and along the nail normal in input units, preserving axial position.

        width and depth are multipliers. lift is signed towards the nail.
        straighten=1 moves the center to the straight chord between joint stations.
        Returns a new, unmirrored point. Does not change the mesh.
        """
        if not self.digit or not all(map(math.isfinite, (width, depth, lift, straighten))) \
                or min(width, depth) <= 0 or not 0 <= straighten <= 1:
            raise ValueError("Offset needs a digit, finite values, positive scales and straighten in [0,1]")
        delta = self.point - self.center
        return (self.point + self.lateral*((width-1)*delta.dot(self.lateral))
                + self.normal*((depth-1)*delta.dot(self.normal)+lift)
                + (self.chord-self.center)*straighten)


def sections(obj, digits, side="L", *, steps=100):
    """Inspect build_hand before binding or renaming groups, in original local coordinates.

    The dominant digit group selects its own spline even if another finger is
    close. station runs from 0 (root) through 1, 2 (joints) to 3 (tip).
    Weights at the webs include the palm. Blend edits there using palm.
    """
    data = _check(digits, side)
    if obj.type != "MESH" or type(steps) is not int or not 4 <= steps <= 1000:
        raise ValueError("Use the original hand and 4..1000 samples per segment")
    palm = "Hand."+side
    names = {f"{d}.{k:02d}.{side}": d for d in DIGITS for k in (1, 2, 3)}
    groups = {g.index: g.name for g in obj.vertex_groups}
    if not set(groups.values()) >= {*names, palm}:
        raise ValueError("Check the side and retain the original group names")
    cache = {}
    for key, d in data.items():
        curve = [_sample(d.points, i/steps) for i in range(3*steps+1)]
        kd = KDTree(len(curve))
        for i, (p, tangent) in enumerate(curve):
            kd.insert(p, i)
        kd.balance()
        cache[key] = (curve, kd)
    for v in obj.data.vertices:
        weights = {groups[g.group]: g.weight for g in v.groups if g.weight > 0}
        pt = _mirror(v.co, side)
        key = max(((w, names[n]) for n, w in weights.items() if n in names), default=(0, None))[1]
        row = Section(v.index, pt, weights.get(palm, 0.), key)
        if key:
            d = data[key]
            curve, kd = cache[key]
            _, i, _ = kd.find(pt)
            pos, tangent = curve[i]
            row.station = i/steps
            row.center = pos.copy()
            joint = min(2, int(row.station))
            row.chord = d.points[joint].lerp(d.points[joint+1], row.station-joint)
            row.lateral = d.dorsal.cross(tangent)
            if row.lateral.length < 1e-5:
                raise ValueError(f"{key}: specify a dorsal direction across the digit")
            row.lateral.normalize()
            row.normal = tangent.cross(row.lateral).normalized()
        yield row


def reshape(obj, digits, edit, side="L", **options):
    """Call edit(section) for each point. Accept a new palm-space point or None.

    Stage and validate all edits before writing. Use only on the original cage.
    """
    if obj.type != "MESH" or obj.data.users != 1 or obj.data.shape_keys or obj.mode != "OBJECT":
        raise ValueError("Use the unshared hand cage in object mode before shape keys")
    pending = []
    for row in sections(obj, digits, side, **options):
        pt = edit(row)
        if pt is not None:
            pending.append((row.index, _mirror(_vector(pt), side)))
    for i, pt in pending:
        obj.data.vertices[i].co = pt
    obj.data.update()


def bind_preview(obj, digits, side="L"):
    """Attach a separate, local study rig. Do this before integrating into a body."""
    data = _check(digits, side)
    if bpy.context.mode != "OBJECT" or obj.parent or obj.find_armature() or "Hand."+side not in obj.vertex_groups:
        raise ValueError("Use object mode and an unparented, unbound hand with the same side")
    bpy.context.view_layer.update()
    arm = bpy.data.armatures.new(obj.name+" rig")
    rig = bpy.data.objects.new(arm.name, arm)
    bpy.context.collection.objects.link(rig)
    rig.matrix_world = obj.matrix_world.copy()
    current = bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active = rig
    try:
        bpy.ops.object.mode_set(mode="EDIT")
        palm = arm.edit_bones.new("Hand."+side)
        palm.head = (0, 0, 0)
        palm.tail = _mirror(data["Middle"].points[0], side)
        palm.align_roll(Vector((0, 1, 0)))
        for name, d in data.items():
            parent = palm
            for k, (a, b) in enumerate(zip(d.points, d.points[1:]), 1):
                bone = arm.edit_bones.new(f"{name}.{k:02d}.{side}")
                bone.head, bone.tail = _mirror(a, side), _mirror(b, side)
                bone.align_roll(_mirror(d.dorsal, side))
                bone.parent = parent
                bone.use_connect = k > 1
                parent = bone
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.context.view_layer.objects.active = current
    mod = obj.modifiers.new("Hand deformation", "ARMATURE")
    mod.object = rig
    obj.modifiers.move(len(obj.modifiers)-1, 0)
    obj.parent = rig
    obj.matrix_basis.identity()
    bpy.context.view_layer.update()
    return rig


def pose_preview(rig, side, bends, *, spread=None, twist=None):
    """Replace the preview pose. Angles are degrees relative to rest.

    bends maps digit names to three flexions. spread and twist apply at
    the first joint. Omitted values reset. The thumb has its own roll.
    """
    spread, twist = spread or {}, twist or {}
    if side not in ("L", "R") or (set(bends) | set(spread) | set(twist)) - set(DIGITS):
        raise ValueError("Check the side and digit names")
    sign = 1 if side == "L" else -1
    rotations = []
    for name in DIGITS:
        bend = bends.get(name, (0., 0., 0.))
        yaw, roll = spread.get(name, 0.), twist.get(name, 0.)
        if len(bend) != 3 or not all(math.isfinite(v) for v in (*bend, yaw, roll)):
            raise ValueError("Use three finite angles per digit and one per spread or twist")
        for i, angle in enumerate(bend):
            bone = rig.pose.bones[f"{name}.{i+1:02d}.{side}"]
            angles = (-angle, 0 if i else sign*roll, 0 if i else sign*yaw)
            rotations.append((bone, tuple(math.radians(a) for a in angles)))
    for bone, rotation in rotations:
        bone.rotation_mode = "XYZ"
        bone.rotation_euler = rotation
    bpy.context.view_layer.update()
