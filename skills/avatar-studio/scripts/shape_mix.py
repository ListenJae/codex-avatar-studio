# SPDX-FileCopyrightText: 2026 ListenJae
# SPDX-License-Identifier: GPL-3.0-or-later

"""Share expression rules between relative shape keys and an application.

All weights are normalized sliders. No driver namespace or load hooks.
"""
import math


class ShapeMix:
    def __init__(self, *, budgets=(), opposed=(), priority=()):
        """Each input may occur in at most one group. Other inputs pass through."""
        self.spec = {}
        self.lookup = {}
        for kind, groups in (("budgets", budgets), ("opposed", opposed), ("priority", priority)):
            self.spec[kind] = []
            for row in groups:
                if not isinstance(row, (tuple, list)) or len(row) < 2 or (kind == "opposed" and len(row) != 2):
                    raise ValueError(f"Invalid {kind} group")
                group = list(row)
                for key in group:
                    if not isinstance(key, str) or not key or key in self.lookup:
                        raise ValueError("Expected distinct, nonempty input names")
                    self.lookup[key] = kind, group
                self.spec[kind].append(group)

    @staticmethod
    def _fade(key, fade):
        if (not isinstance(fade, (list, tuple)) or key in fade or
                not all(isinstance(k, str) and k for k in fade) or len(set(fade)) != len(fade)):
            raise ValueError("Use distinct fade controls other than the driven input")
        return fade

    def weight(self, key, values, *, fade=()):
        """Mix a single input. Fade uses the sum of the named original sliders."""
        def read(name):
            value = float(values.get(name, 0.))
            if not math.isfinite(value):
                raise ValueError(f"Non-finite value for {name}")
            return max(0., min(1., value))

        u = read(key)
        mode, group = self.lookup.get(key, (None, []))
        if mode == "budgets":
            u /= max(1., sum(map(read, group)))
        elif mode == "opposed":
            u = max(0., u-read(group[1-group.index(key)]))
        elif mode == "priority" and any(map(read, group[:group.index(key)])):
            u = 0.
        return u*max(0., 1.-sum(map(read, self._fade(key, fade))))

    def formula(self, key, *, fade=()):
        """Compile a bounded simple expression. Names are kept out of the expression."""
        inputs = {}

        def term(name):
            alias = inputs.setdefault(name, f"v{len(inputs)}")
            return f"min(1,max(0,{alias}))"

        expr = term(key)
        mode, group = self.lookup.get(key, (None, []))
        if mode == "budgets":
            total = "+".join(map(term, group))
            expr += f"/max(1,{total})"
        elif mode == "opposed":
            other = term(group[1-group.index(key)])
            expr = f"max(0,{expr}-{other})"
        elif mode == "priority" and group.index(key):
            total = "+".join(map(term, group[:group.index(key)]))
            expr = f"({expr} if {total}<=0 else 0)"
        if self._fade(key, fade):
            expr += "*max(0,1-" + "-".join(map(term, fade)) + ")"
        if len(expr) > 254:
            raise ValueError("Split long groups over intermediate controls before binding")
        return expr, inputs

    def bind(self, block, panel, *, key=None, fade=()):
        """Bind one unanimated relative ShapeKey to scalar custom properties on an Object."""
        import bpy

        data = block.id_data
        key = block.name if key is None else key
        if (not isinstance(panel, bpy.types.Object) or not data.use_relative
                or block == data.reference_key or block.mute or block.slider_min > 0.
                or block.slider_max < 1.):
            raise ValueError("Use an Object and an active, non-basis relative key that accepts 0 to 1")
        expr, inputs = self.formula(key, fade=fade)
        for name in inputs:
            if not isinstance(panel.get(name), (int, float)):
                raise ValueError(f"Missing numeric property {name}")
        anim = data.animation_data
        path = block.path_from_id("value")
        if anim and (anim.action or anim.nla_tracks or any(d.data_path == path for d in anim.drivers)):
            raise ValueError(f"Check existing animation before binding {block.name}")
        fc = block.driver_add("value")
        driver = fc.driver
        driver.type = "SCRIPTED"
        try:
            for name, variable in inputs.items():
                slot = driver.variables.new()
                slot.name = variable
                slot.type = "SINGLE_PROP"
                slot.targets[0].id = panel
                slot.targets[0].data_path = '["' + bpy.utils.escape_identifier(name) + '"]'
            driver.expression = expr
            if driver.expression != expr or not driver.is_simple_expression:
                raise ValueError("Unexpected driver compilation")
        except Exception:
            block.driver_remove("value")
            raise
        return fc
