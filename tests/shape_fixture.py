"""Check mixing at rest, at conflicting inputs, and after reopening with autoexec disabled."""
import bpy
from shape_mix import ShapeMix


def test(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for args in (dict(priority=["hello"]), dict(opposed=[["x"]]),
                 dict(budgets=[["x", "y"]], priority=[["x", "w"]])):
        try:
            ShapeMix(**args)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid group")
    vowels = list("aeiou")
    moods = list("hfjkl")
    plan = ShapeMix(budgets=[vowels, moods], opposed=[["L", "R"]],
                    priority=[["star", "flower", "moon"]])
    panel = bpy.data.objects.new("Keys", None)
    bpy.context.collection.objects.link(panel)
    bpy.ops.mesh.primitive_plane_add()
    mesh = bpy.context.object
    mesh.shape_key_add(name="Basis")
    keys = [*vowels, *moods, "L", "R", "star", "moon", "flower", 'mark"tip']
    specs = {}
    for k in keys:
        panel[k] = 0.
    for k in keys:
        block = mesh.shape_key_add(name=k)
        block.data[0].co.z += .04
        fade = vowels if k in moods else ()
        plan.bind(block, panel, fade=fade)
        specs[k] = (k, fade)
    smile = mesh.shape_key_add(name="eyes")
    plan.bind(smile, panel, key="h")
    specs["eyes"] = ("h", ())
    try:
        plan.bind(smile, panel, key="h")
    except ValueError:
        pass
    else:
        raise AssertionError("Replaced existing channel")
    name = mesh.name
    dst = str(root / "mix.blend")
    bpy.ops.wm.save_as_mainfile(filepath=dst)
    bpy.ops.wm.open_mainfile(filepath=dst, load_ui=False, use_scripts=False)
    panel = bpy.data.objects["Keys"]
    for controls in ({}, {"a": .3, "h": .7, "j": .7, "L": .8, "R": .25, "star": .2,
                           "flower": 1., "moon": .4, 'mark"tip': .75},
                     {"o": .8, "i": .7, "h": .6, "L": -1., "R": 2., "moon": .5}, {}):
        for k in keys:
            panel[k] = controls.get(k, 0.)
        panel.update_tag()
        bpy.context.view_layer.update()
        shapes = bpy.data.objects[name].data.shape_keys
        assert all(f.is_valid and f.driver.is_valid and f.driver.is_simple_expression
                   for f in shapes.animation_data.drivers)
        for key, (k, fade) in specs.items():
            expected = plan.weight(k, controls, fade=fade)
            assert abs(shapes.key_blocks[key].value-expected) < 1.e-6, (k, expected)
    print("Per-region expression mixing passed")
