"""Round trip a posed surface with a mirrored axis and a transformed object."""
import struct

import bpy
import numpy as np
from triangle_fit import split_quads
from surface_fit import Sample, ContactSweep
from pose_weights import fit


def attachments():
    # Two separate crossing areas on the same object pair. The first is a
    # permanent mounting. Rotate a second part through the same surface.
    import bpy
    import pose_sweep
    from mesh_audit import Attachment, Surface
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    def add(name, pts):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(pts, [], [(0,1,2), (3,4,5)])
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        return obj
    first = add("Sleeve", [(-1,-1,0),(1,-1,0),(0,1,0), (3,-1,0),(5,-1,0),(4,1,0)])
    second = add("Cord", [(0,-.4,-1),(0,-.4,1),(0,.6,1), (4,-.4,-1),(4,-.4,1),(4,.6,1)])
    bpy.context.view_layer.update()
    spec = dict(a="Cord", b="Sleeve", center=[0,0,0], radius=1.6)
    plan = dict(pairs=[["Sleeve","Cord"]], cases=[{"name":"pose","rotate":{"Cord":[0,0,5]}}],
                attachments=[spec])
    rows = pose_sweep.run(scene, plan)["samples"]
    r = rows[0]["contacts"][0]
    assert r["pairs"] == 2 and r["outside_attachment"] == 1 and pose_sweep.outside(rows[0])
    assert r["outside_examples"] == [[1,1]]
    plan["attachments"].append(dict(spec,center=[4,0,0]))
    rows = pose_sweep.run(scene, plan)["samples"]
    assert all(r["contacts"][0]["pairs"] == 2 and not pose_sweep.outside(r) for r in rows)
    rest = {"Sleeve": Sample.evaluated([first]), "Cord": Sample.evaluated([second])}
    pair = [("Sleeve", "Cord")]
    sweep = ContactSweep(rest, pair, attachments=[spec])
    hit, = sweep.test("rest", rest)
    assert hit["pairs"] == 2 and hit["outside_attachment"] == 1
    assert hit["outside_examples"] == [[1, 1]]
    # The mount remains a mount after a rigid transform. A different set of
    # faces entering its original coordinates must remain visible in the report.
    moved = {key: Sample(v.v-[4, 0, 0], v.f) for key, v in rest.items()}
    shifted, = sweep.test("translate", moved, moving=list(moved))
    assert shifted == hit
    assert all(len(patches) == 2 for patches in sweep.protect().values())
    both = ContactSweep(rest, pair, attachments=plan["attachments"])
    row, = both.test("both", moved)
    assert row["pairs"] == 2 and not row["outside_attachment"]
    for bad in (dict(spec, radius=20), dict(spec, radius=.1), dict(spec, b="Missing")):
        try:
            ContactSweep(rest, pair, attachments=[bad])
        except ValueError:
            continue
        raise AssertionError(bad)
    a, b = Surface(first), Surface(second)
    marker = Attachment(a, b, (0,0,0), 1.6)
    b.faces = list(reversed(b.faces))
    try:
        a.contacts(b, attachments=[marker])
    except ValueError:
        pass
    else:
        raise AssertionError("Changed face order accepted")
    for bad in (dict(spec, b="Cord"), dict(spec, radius=12), dict(spec, radius=.05),
                dict(spec, center=[0, 0, False]), dict(spec, b="Missing")):
        try:
            pose_sweep.run(scene, dict(plan,attachments=[bad]))
        except ValueError:
            continue
        raise AssertionError(bad)


def test(root):
    attachments()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_plane_add(size=2, location=(2., 1., 4.))
    plane = bpy.context.object
    plane.shape_key_add(name="Basis")
    rise = plane.shape_key_add(name="rise")
    for v in rise.data:
        v.co.z += 1.
    rise.value = .5
    bpy.context.view_layer.update()
    at = Sample.evaluated([plane])
    dest = root/"part.ply"
    header = (b"ply\nformat binary_little_endian 1.0\nelement vertex 4\nproperty float x\n"
              b"property float y\nproperty float z\nelement face 2\n"
              b"property list uchar uint vertex_indices\nend_header\n")
    data = struct.pack("<12f", 1, 0, 4.25, 3, 0, 4.25, 3, 2, 4.25, 1, 2, 4.25)
    indices = struct.pack("<B3IB3I", 3, 0, 1, 3, 3, 1, 2, 3)
    dest.write_bytes(header+data+indices)
    stage = Sample.ply(dest)
    result = at.compare(stage)
    assert all(r["samples"] == 6 and abs(r["p95"]-.25) < 1e-6 for r in result.values())
    for wrong in (indices[:-1], b"\x04"+indices[1:], indices[:-4]+struct.pack("<I", 4)):
        dest.write_bytes(header+data+wrong)
        try:
            Sample.ply(dest)
        except ValueError:
            pass
        else:
            raise AssertionError("Malformed geometry")
    smaller = Sample(stage.v, stage.f[:1])
    assert smaller.distances(stage)["maximum"] < 1e-5
    assert stage.distances(smaller, centroids=False)["maximum"] > 1.
    # A shared edge by itself need not be reported as an intersection.
    shared = stage.v.copy()
    shared[2, 2] += .5
    weld = Sample(shared[stage.f].reshape(-1, 3), np.arange(6).reshape(-1, 3))
    issues = weld.topology()
    assert issues["pairs"] == issues["coincident_corner_pairs"], issues
    assert issues["raw_edges"]["boundary"] == 6 and issues["coincident_edges"]["boundary"] == 4
    assert not issues["other_examples"]
    # A coincident corner can also be part of a real crossing. Keep that pair.
    crossing = Sample([[-1,0,0],[1,1,0],[1,-1,0],[0,0,-1],[0,0,1],[-1,0,0]], [[0,1,2],[3,4,5]])
    incident = crossing.topology()
    assert incident["pairs"] == incident["coincident_corner_pairs"] == 1, incident
    real = Sample([[-1,0,0],[1,1,0],[1,-1,0],[0,0,-1],[0,0,1],[2,0,0]], [[0,1,2],[3,4,5]])
    issue = real.topology()
    assert issue["pairs"] == 1 and issue["other_examples"] == [[0, 1]]
    assert not issue["coincident_corner_pairs"]
    balls = real.protect(issue["other_examples"], margin=.25)
    assert len(balls) == 2
    for (x, y, z, r), triangle in zip(balls, real.v[real.f]):
        assert abs(np.linalg.norm(triangle-[x,y,z], axis=1).max()+.25-r) < 1e-6
    assert real.protect([]) == []
    for wrong in ([2], [-1], [0.5]):
        try:
            real.protect(wrong)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid triangle")
    # A split present at rest and at the current pose is kept separate, but a
    # finger arriving at exactly the same XYZ as another one is still contact.
    one = {"fingers": crossing}
    internal = [("fingers", "fingers")]
    sweep = ContactSweep(one, internal)
    row, = sweep.test("rest", one)
    assert (row["pairs"], row["shared_corners"]) == (1, 1)
    assert not sweep.protect() and len(sweep.protect(include_corners=True)["fingers"]) == 2
    sweep = ContactSweep({"fingers": real}, internal)
    row, = sweep.test("touch", one, moving=["fingers"])
    assert row["shared_corners"] == 0 and row["examples"] == [[0, 1]]
    first = Sample(real.v[:3], [[0, 1, 2]])
    second = Sample(real.v[3:], [[0, 1, 2]])
    base = {"arm": first, "cloth": Sample(second.v + [0, 0, 3], second.f)}
    pairs = [("arm", "cloth")]
    sweep = ContactSweep(base, pairs)
    assert not sweep.test("neutral", base)[0]["pairs"]
    row, = sweep.test("raised", dict(base, cloth=second), moving=["cloth"], examples=0)
    assert row["pairs"] == 1 and not row["examples"]
    patches = sweep.protect(margin=.2)
    assert set(patches) == base.keys() and patches["cloth"][0][2] == 3
    for label, parts, moving in [
            ("raised", base, []), ("still", base, ["arm"]), ("absent", base, ["sleeve"]),
            ("swap", dict(base, arm=Sample(first.v, first.f[:, ::-1])), []),
            ("omit", {"arm": first}, [])]:
        try:
            sweep.test(label, parts, moving=moving)
        except ValueError:
            pass
        else:
            raise AssertionError(label)
    assert list(sweep.frames) == ["neutral", "raised"]
    # The first diagonal of a neutral square fails in a bent web. Both the
    # index list and the face-corner permutation must follow the other one.
    square = np.array([[0., 0., 0.], [1., 0., 0.], [1., 1., 0.], [0., 1., 0.]])
    bent = square.copy()
    bent[1] = (.47, .58, .006)
    points = np.array([[1, 2, 3, 0]])
    ix, uv, score = split_quads(points, [square, bent])
    assert score[0] > 0 and set(ix[0]).intersection(ix[1]) == {1, 3}
    assert np.array_equal(points.ravel()[uv], ix)
    # Opposite bow tie folds both ways. Never quietly mark it safe.
    assert split_quads(points, [square[[0, 2, 1, 3]]])[2].max() < 0
    # Fit a fixed joint subset to training poses, evaluate two different poses.
    rng = np.random.default_rng(246)
    bind = rng.uniform(-.1, .1, (7, 11, 3))
    for m in range(1, 5):
        t = np.tile(np.eye(4), (len(bind), m, 1, 1))
        t[:, :, :3, 3] = rng.uniform(-.3, .3, (len(bind), m, 3))
        t[0, :, :3, 3] = 0.
        truth = rng.uniform(.0, 1., (11, m))
        truth[:m] = np.eye(m)
        truth /= truth.sum(axis=1, keepdims=True)
        prior = np.full_like(truth, 1./m)
        after = bind + np.einsum("pki,nk->pni", t[:, :, :3, 3], truth)
        weights = fit(bind[:5], after[:5], t[:5], prior, stiffness=.00001, batch=3)
        test = bind[5:] + np.einsum("pki,nk->pni", t[5:, :, :3, 3], weights)
        assert np.allclose(after[5:], test, atol=1.e-6)
        assert np.allclose(weights.sum(axis=1), 1.) and weights.min() >= 0.
        same = fit(bind[:1], bind[:1], t[:1], prior, stiffness=.01)
        assert np.allclose(same, prior)
    before = np.zeros((2, 2, 3))
    goal = before.copy()
    goal[:, :, 0] = [-2., 3.]
    t = np.tile(np.eye(4), (2, 2, 1, 1))
    t[:, 0, 0, 3] = -1.
    t[:, 1, 0, 3] = 1.
    w = np.full((2, 2), .5)
    assert np.allclose(fit(before, goal, t, w, stiffness=.05), np.eye(2))
    for matrix, start, stiff in [(t[:, :1], w, .1), (t, w*.1, .2), (t, w, 0.)]:
        try:
            fit(before, goal, matrix, start, stiffness=stiff)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid weight fit")
    print("Native and exchange surface checks passed")
