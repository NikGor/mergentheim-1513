"""Shared Cycles materials. All length scales here and in the generator are metres."""

from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent


class Graph:
    def __init__(self, tree):
        self.tree = tree
        tree.nodes.clear()
        self.cols = {}

    def node(self, kind, col, **attrs):
        n = self.tree.nodes.new("ShaderNode" + kind)
        n.location = (245 * col, self.cols.get(col, 720))
        self.cols[col] = n.location[1] - (440 if kind in ("TexNoise", "TexImage") else 275)
        for k, v in attrs.items():
            setattr(n, k, v)
        return n

    def wire(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        else:
            socket.default_value = value

    def scaled(self, coord, factor, col=0):
        v = self.node("VectorMath", col, operation="MULTIPLY")
        self.wire(v.inputs[0], coord)
        self.wire(v.inputs[1], factor)
        return v.outputs[0]

    def math(self, op, left, right, col=3):
        v = self.node("Math", col, operation=op)
        self.wire(v.inputs[0], left)
        self.wire(v.inputs[1], right)
        return v.outputs[0]

    def noise(self, coord, scale, detail, col=1, distortion=0.0):
        n = self.node("TexNoise", col)
        self.wire(n.inputs["Vector"], coord)
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = 0.64
        n.inputs["Distortion"].default_value = distortion
        return n.outputs[0]

    def ramp(self, fac, lo, hi, col=2, a=0.2, b=0.8):
        n = self.node("ValToRGB", col)
        for item, x, c in zip(n.color_ramp.elements, (a, b), (lo, hi)):
            item.position, item.color = x, (*c, 1)
        self.wire(n.inputs[0], fac)
        return n.outputs[0]

    def mix(self, a, b, amount=1.0, op="MULTIPLY", col=3):
        n = self.node("MixRGB", col, blend_type=op)
        for socket, val in zip(n.inputs, (amount, a, b)):
            self.wire(socket, val)
        return n.outputs[0]

    def bump(self, fac, distance, strength, col=4, normal=None):
        n = self.node("Bump", col)
        n.inputs["Distance"].default_value = distance
        n.inputs["Strength"].default_value = strength
        self.wire(n.inputs["Height"], fac)
        if normal is not None:
            self.wire(n.inputs["Normal"], normal)
        return n.outputs[0]


def surface(name, base, rough=0.78, texture=None, size=1, relief=0.002, metal=0, fine=90):
    m = bpy.data.materials.new("MAT_" + name)
    m.use_nodes = True
    m.diffuse_color = (*base, 1)
    g = Graph(m.node_tree)
    shader = g.node("BsdfPrincipled", 13)
    g.wire(g.node("OutputMaterial", 14).inputs[0], shader.outputs[0])
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["IOR"].default_value = 1.48
    pos = g.node("NewGeometry", -1).outputs["Position"]
    tint = g.node("VertexColor", 3, layer_name="Tint").outputs[0]
    coarse = g.noise(pos, size, 4)
    micro = g.noise(pos, fine, 3)
    if texture:
        img = bpy.data.images.load(
            str(HERE / "textures" / ("T_" + texture + "_BaseColor.png")), check_existing=True
        )
        im = g.node("TexImage", 1, image=img, extension="MIRROR")
        g.wire(im.inputs[0], g.node("TexCoord", 0).outputs["UV"])
        color = im.outputs[0]
        normal = g.bump(color, relief, 0.79, 3)
        normal = g.bump(micro, relief * 0.18, 0.58, 4, normal)
        normal = g.bump(coarse, relief * 2.7, 0.45, 5, normal)
        if texture == "Silver":
            color = g.mix(color, (0.37, 0.405, 0.441, 1), col=2)
        elif texture == "Oak":
            color = g.mix(color, (0.29, 0.377, 0.497, 1), col=2)
        elif texture == "Lane":
            color = g.mix(color, (0.421, 0.465, 0.504, 1), col=2)
        else:
            color = g.mix(color, (0.529, 0.528, 0.51, 1), col=2)
        contrast = 0.56 if texture != "Lime" else 0.615
    else:
        normal = g.bump(micro, relief, 0.7, 3)
        normal = g.bump(coarse, relief * 2.5, 0.75, 4, normal)
        contrast = 0.37 if not metal else 0.6
        color = (*base, 1)
    grain = g.ramp(coarse, (contrast,) * 3, (1.18,) * 3, 2, 0.28, 0.7)
    color = g.mix(color, grain, col=4)
    if texture in ("Lime", "Oak", "Silver"):
        # Rain courses following gravity, with local lime loss along damp grain.
        stretch = g.node("VectorMath", -1, operation="MULTIPLY")
        g.wire(stretch.inputs[0], pos)
        stretch.inputs[1].default_value = (2.65, 2.65, 0.427)
        stain = g.noise(stretch.outputs[0], 3.7, 5, 0, 0.12)
        if texture in ("Oak", "Silver"):
            bleached = g.ramp(stain, (0.58, 0.521, 0.471), (1.32, 1.51, 1.596), 5, 0.36, 0.698)
            color = g.mix(color, bleached, col=5)
            cut = g.node("Attribute", 0, attribute_name="Endgrain").outputs["Fac"]
            rings = g.node("TexWave", 1, wave_type="RINGS", rings_direction="Z")
            g.wire(rings.inputs["Vector"], g.node("TexCoord", 0).outputs["UV"])
            rings.inputs["Scale"].default_value = 81
            rings.inputs["Distortion"].default_value = 5.2
            rings.inputs["Detail"].default_value = 3
            rings.inputs["Detail Scale"].default_value = 0.32
            ring_color = g.ramp(
                rings.outputs["Fac"], (0.44, 0.444, 0.458), (0.991, 0.951, 0.934), 4, 0, 0.33
            )
            color = g.mix(color, ring_color, cut, col=5)
            weight = g.node("Math", 3, operation="MULTIPLY")
            g.wire(weight.inputs[0], cut)
            g.wire(weight.inputs[1], rings.outputs["Fac"])
            normal = g.bump(weight.outputs[0], 0.00031, 0.39, 5, normal)
            # Lengthwise checks in the exposed fibres. Reuse Grain, which
            # follows the axis of each piece, including oblique braces.
            uv = g.node("TexCoord", -1).outputs["UV"]
            axial = g.scaled(uv, (6.6, 151, 1))
            checks = g.noise(axial, 1.0, 3.8, 1, 0.11)
            split = g.ramp(checks, (0.141, 0.118, 0.093), (1, 1, 1), 3, 0.314, 0.391)
            color = g.mix(color, split, g.math("SUBTRACT", 1, cut), col=6)
            normal = g.bump(split, 0.0024, 0.69, 7, normal)
            ridge = g.noise(g.scaled(uv, (21, 410, 1)), 1, 2.1, 1)
            normal = g.bump(ridge, 0.00062, 0.47, 8, normal)
        else:
            ghost = g.ramp(stain, (0.487, 0.464, 0.409), (1, 1, 1), 5, 0.202, 0.505)
            color = g.mix(color, ghost, col=5)
            # The underlying ochre clay shows where the lime skin pulls back
            # from an arris. A second noise scale breaks up the worn edge.
            patch = g.noise(pos, 5.9, 6, 1, 0.32)
            age = g.mix(tint, patch, 0.483, "MIX", 4)
            loss = g.ramp(age, (0.546, 0.444, 0.347), (1, 1, 1), 5, 0.502, 0.572)
            color = g.mix(color, loss, col=6)
            normal = g.bump(loss, 0.0059, 0.82, 6, normal)
            normal = g.bump(g.noise(pos, 29, 5, 2, 0.22), 0.0032, 0.64, 7, normal)
            # Trowel strokes, worn grains at the edge of a lime wash.
            flow = g.noise(g.scaled(pos, (1.0, 0.9, 2.21)), 12.57, 5, 1, 0.22)
            normal = g.bump(flow, 0.0084, 0.63, 8, normal)
            pale = g.ramp(flow, (0.785, 0.769, 0.736), (1.095, 1.101, 1.09), 4, 0.327, 0.628)
            color = g.mix(color, pale, col=7)
    if name not in ("Puddle", "Forged"):
        spatter = g.noise(pos, 14, 3, 0)
        z = g.node("SeparateXYZ", 0)
        g.wire(z.inputs[0], pos)
        height = g.node("Math", 1, operation="MULTIPLY_ADD")
        g.wire(height.inputs[0], spatter)
        height.inputs[1].default_value = 0.47
        g.wire(height.inputs[2], z.outputs["Z"])
        if name != "Lane":
            splashes = g.ramp(height.outputs[0], (0.28, 0.225, 0.155), (1, 1, 1), 3, 0.25, 0.95)
            color = g.mix(color, splashes, col=5)
        elif texture == "Lane":
            rough = 0.442
    roughness = g.ramp(micro, (max(rough - 0.18, 0.04),) * 3, (min(0.97, rough + 0.18),) * 3, 6)
    if name == "Rubble":
        bedding = g.noise(g.scaled(pos, (0.83, 0.83, 4.62)), 11.3, 5, 2, 0.135)
        planes = g.ramp(bedding, (0.418, 0.447, 0.474), (1.286, 1.224, 1.193), 3, 0.341, 0.63)
        chips = g.ramp(micro, (0.136,) * 3, (1,) * 3, 4, 0.226, 0.322)
        color = g.mix(g.mix(color, planes, col=6), chips, col=7)
        normal = g.bump(planes, 0.00195, 0.74, 7, normal)
        normal = g.bump(chips, 0.0032, 0.8, 8, normal)
    if name == "Forged":
        patina = g.ramp(coarse, (0.311, 0.295, 0.281), (1.14, 1.35, 1.56), 3, 0.334, 0.622)
        oxide = g.ramp(micro, (2.154, 0.845, 0.46), (1, 1, 1), 3, 0.24, 0.419)
        color = g.mix(g.mix(color, patina, col=5), oxide, col=6)
        worn = g.ramp(g.math("MULTIPLY", tint, 0.279), (0.85,) * 3, (0.53,) * 3, 5, 0.27, 0.89)
        roughness = g.mix(roughness, worn, col=7)
        normal = g.bump(oxide, 0.00092, 0.57, 7, normal)
    if name == "Linen":
        shader.inputs["Sheen Weight"].default_value = 0.25
        normal = g.bump(g.noise(pos, 569, 1.2, 3), 0.0005, 0.65, 7, normal)
    if name == "Fired_clay":
        chalk = g.ramp(micro, (0.696, 0.659, 0.575), (1.13, 1.17, 1.191), 4, 0.32, 0.57)
        color = g.mix(color, chalk, col=6)
        normal = g.bump(g.noise(pos, 17, 5, 3), 0.0058, 0.71, 7, normal)
    if name in ("Rubble", "Lane"):
        # Blotchy evaporation. Dampness follows the actual height of the rut.
        shape = g.math("MULTIPLY", g.noise(pos, 2.84, 5, 1), 0.052)
        grad = g.math("ADD", z.outputs[2], shape, 4)
        wet = g.math("MULTIPLY_ADD", grad, 17.4, 5)
        wet.node.inputs[2].default_value = 0.36 if name == "Lane" else -0.29
        gloss = g.ramp(wet, (0.165,) * 3, (0.791,) * 3, 7, 0.276, 0.767)
        roughness = g.mix(gloss, roughness, 0.253, "MIX", 8)
        shade = g.ramp(wet, (0.445, 0.403, 0.364), (1.038, 1, 0.965), 7, 0.14, 0.612)
        color = g.mix(color, shade, col=8)
        if name == "Lane":
            sand = g.noise(pos, 182, 2, 1)
            grit = g.ramp(sand, (0.254, 0.23, 0.217), (1.341, 1.394, 1.38), 5, 0.304, 0.697)
            color = g.mix(color, grit, col=9)
            normal = g.bump(grit, 0.0024, 0.82, 8, normal)
            normal = g.bump(g.noise(pos, 14, 4, 1), 0.013, 0.81, 9, normal)
    if name == "Puddle":
        shader.inputs["IOR"].default_value = 1.333
        roughness = g.ramp(coarse, (0.049,) * 3, (0.176,) * 3, 5, 0.35, 0.68)
        ripple = g.noise(g.scaled(pos, (0.42, 1.72, 1)), 8, 3, 1)
        normal = g.bump(ripple, 0.00084, 0.66, 6)
    if name == "Herbs":
        shader.inputs["Subsurface Weight"].default_value = 0.092
        shader.inputs["Subsurface Scale"].default_value = 0.0005
        shader.inputs["Sheen Weight"].default_value = 0.059
    if name == "Lane":
        # The compacted strip ends outside the wheel ruts. Flatten its wet
        # response at a distance for the wider inspection shots.
        radius = g.node("VectorMath", 1, operation="LENGTH")
        g.wire(radius.inputs[0], pos)
        far = g.ramp(g.math("MULTIPLY", radius.outputs["Value"], 0.042), (0,) * 3, (1,) * 3, 6, 0.73, 0.965)
        color = g.mix(color, (0.212, 0.187, 0.153, 1), far, "MIX", 10)
        roughness = g.mix(roughness, (0.93,) * 4, far, "MIX", 11)
    g.wire(shader.inputs["Roughness"], roughness)
    base_tinted = g.mix(color, tint, col=11)
    if name == "Lane":
        base_tinted = g.mix(base_tinted, (0.234, 0.214, 0.181, 1), far, "MIX", 12)
    g.wire(shader.inputs["Base Color"], base_tinted)
    g.wire(shader.inputs["Normal"], normal)
    return m


def palette():
    return {
        "silver": surface("Exposed_oak", (0.084, 0.062, 0.047), 0.712, "Silver", 3.31, 0.0034, fine=162),
        "oak": surface("Hewn_oak", (0.133, 0.078, 0.043), 0.66, "Oak", 2.4, 0.0035, fine=195),
        "lime": surface("Lime_on_clay", (0.68, 0.57, 0.45), 0.86, "Lime", 3.65, 0.008, fine=115),
        "rock": surface("Rubble", (0.416, 0.401, 0.352), 0.77, size=9, relief=0.006, fine=67),
        "tile": surface("Fired_clay", (0.263, 0.093, 0.052), 0.8, size=4.8, relief=0.003, fine=112),
        "iron": surface(
            "Forged", (0.062, 0.056, 0.051), 0.48, size=25, relief=0.0016, metal=0.72, fine=204
        ),
        "lane": surface("Lane", (0.2, 0.14, 0.088), 0.54, "Lane", 1.5, 0.018, fine=85),
        "water": surface("Puddle", (0.036, 0.024, 0.014), 0.113, size=6, relief=0.00025, fine=52),
        "linen": surface("Linen", (0.69, 0.66, 0.58), 0.88, size=12.4, relief=0.00049, fine=287),
        "leaf": surface("Herbs", (0.105, 0.231, 0.034), 0.62, size=21, relief=0.0003, fine=80),
    }


def daylight(scene):
    world = bpy.data.worlds.new("July | clearing sky")
    scene.world, world.use_nodes = world, True
    g = Graph(world.node_tree)
    coords = g.node("TexCoord", -2).outputs["Normal"]
    sep = g.node("SeparateXYZ", -1)
    g.wire(sep.inputs[0], coords)
    altitude = g.node("Math", -1, operation="ABSOLUTE")
    g.wire(altitude.inputs[0], sep.outputs[2])
    # Project onto a high cloud layer. The pattern foreshortens at the horizon
    # and is shared by the illumination, sky and reflections in standing water.
    height = altitude.outputs[0]
    sky = g.ramp(height, (1.974, 2.273, 2.6), (0.128, 0.33, 0.688), 1, 0.012, 0.674)
    path = g.math("DIVIDE", 1, g.math("ADD", height, 0.099, 0), 1)
    uv = g.scaled(coords, path, 2)
    clouds = g.noise(uv, 0.974, 7, 3, 0.233)
    detail = g.noise(uv, 4.23, 5, 3, 0.092)
    mask = g.mix(clouds, detail, 0.225, "MIX", 4)
    cover = g.ramp(mask, (0,) * 3, (0.987,) * 3, 5, 0.438, 0.573)
    light = g.ramp(detail, (0.75, 0.946, 1.26), (3.277, 3.376, 3.392), 5, 0.363, 0.623)
    blend = g.mix(sky, light, cover, "MIX", 6)
    haze = g.ramp(height, (0.979,) * 3, (0,) * 3, 3, 0.018, 0.251)
    color = g.mix(blend, (2.214, 2.493, 2.77, 1), haze, "MIX", 7)
    bg = g.node("Background", 8)
    bg.inputs[1].default_value = 0.735
    g.wire(bg.inputs[0], color)
    g.wire(g.node("OutputWorld", 9).inputs[0], bg.outputs[0])
