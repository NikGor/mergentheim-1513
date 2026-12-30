"""Blender counterpart of surface.gdshader. Shared node group for opaque surfaces."""
import json
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
PALETTE = json.loads((HERE / "palette.json").read_text())


class Graph:
    def __init__(self, tree):
        self.tree = tree
        tree.nodes.clear()
        self.rows = {}

    def add(self, op, x, *values, **attributes):
        node = self.tree.nodes.new(op)
        node.location = (250*x, self.rows.get(x, 0))
        self.rows[x] = node.location.y - (480 if "TexImage" in op else 305)
        for key, value in attributes.items():
            setattr(node, key, value)
        for target, value in zip(node.inputs, values):
            self.link(target, value)
        return node

    def link(self, target, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, target)
        else:
            target.default_value = value

    def math(self, x, op, a, b, clamp=False):
        return self.add("ShaderNodeMath", x, a, b, operation=op, use_clamp=clamp).outputs[0]

    def linear(self, x, a, k, b, clamp=False):
        return self.add("ShaderNodeMath", x, a, k, b, operation="MULTIPLY_ADD",
                        use_clamp=clamp).outputs[0]

    def mix(self, x, a, b, factor=1, mode="MULTIPLY"):
        return self.add("ShaderNodeMixRGB", x, factor, a, b, blend_type=mode).outputs[0]

    def smooth(self, x, a, low, high):
        return self.add("ShaderNodeMapRange", x, a, low, high, 0, 1,
                        interpolation_type="SMOOTHSTEP").outputs[0]

    def image(self, x, filename, vector, data=True):
        image = bpy.data.images.load(str(HERE / "maps" / filename), check_existing=True)
        image.colorspace_settings.name = "Non-Color" if data else "sRGB"
        image.alpha_mode = "CHANNEL_PACKED"
        return self.add("ShaderNodeTexImage", x, vector, image=image).outputs

    def attribute(self, x, key):
        return self.add("ShaderNodeAttribute", x, attribute_type="OBJECT",
                        attribute_name=key).outputs["Fac"]


def weather_group():
    tree = bpy.data.node_groups.new("SurfaceWear", "ShaderNodeTree")
    for direction, names in (("INPUT", ("Base", "Roughness", "Vary", "Lime", "Tile", "Timber")),
                             ("OUTPUT", ("Albedo", "Roughness", "Depth"))):
        for name in names:
            tree.interface.new_socket(name=name, in_out=direction,
                socket_type="NodeSocketColor" if name in ("Base", "Albedo") else "NodeSocketFloat")
    g = Graph(tree)
    inp = g.add("NodeGroupInput", 4).outputs
    out = g.add("NodeGroupOutput", 21).inputs
    geo = g.add("ShaderNodeNewGeometry", -3).outputs
    x, y, z = g.add("ShaderNodeSeparateXYZ", -2, geo["Position"]).outputs
    z = g.math(-1, "SUBTRACT", z, g.attribute(-2, "floor_y"))
    low = g.linear(0, z, -1.35, 1, True)
    north = g.add("ShaderNodeSeparateXYZ", -1, geo["Normal"]).outputs[1]
    wall = g.add("ShaderNodeCombineXYZ", 1, g.linear(0, y, .63, x),
                 g.linear(0, y, .86, z), 0).outputs[0]
    uv = g.add("ShaderNodeVectorMath", 2, wall, (.5, .5, 1), operation="MULTIPLY").outputs[0]
    weather = g.image(3, "wear.png", uv)
    r, green, b = g.add("ShaderNodeSeparateXYZ", 4, weather[0]).outputs
    wear = g.add("ShaderNodeVertexColor", 3, layer_name="Wear").outputs
    dirt, soot, wet = g.add("ShaderNodeSeparateXYZ", 4, wear[0]).outputs
    edge = dirt
    dirt = g.math(6, "MULTIPLY", dirt, g.linear(5, r, 1.45, .25))
    dirt = g.math(7, "MULTIPLY", dirt, g.linear(5, low, .72, .64), True)
    soot = g.math(6, "MULTIPLY", soot, g.linear(5, b, .13, .935), True)
    wet = g.math(6, "MULTIPLY", wet, g.linear(5, green, 1.48, .21))
    wet = g.math(7, "MULTIPLY", wet, g.linear(5, g.math(4, "MAXIMUM", north, 0), .42, 1), True)
    age = g.math(6, "MULTIPLY", wear["Alpha"], g.linear(5, b, .70, .65), True)
    wear_sum = g.linear(9, r, .20, g.linear(8, wet, .38, age))
    loss = g.linear(8, age, .19, g.linear(7, b, .13, g.linear(6, r, .19, edge)))
    chip = g.math(12, "MULTIPLY", inp["Lime"], g.math(11, "MAXIMUM",
        g.smooth(10, wear_sum, .87, 1.08), g.smooth(10, loss, .49, .86)))

    # Both maps use the same metre-space wall coordinates as the Godot shader.
    # The vertical component changes sign on export to glTF.
    warp = g.add("ShaderNodeCombineXYZ", 5, g.math(5,"MULTIPLY",b,.005),
                 g.math(5,"MULTIPLY",green,-.005),0).outputs[0]
    track = g.add("ShaderNodeVectorMath", 5, wall, (.127,.237,1),operation="MULTIPLY").outputs[0]
    track = g.add("ShaderNodeVectorMath", 6, track, warp, operation="ADD").outputs[0]
    _, flow, broad = g.add("ShaderNodeSeparateXYZ",8,g.image(7,"wear.png",track)[0]).outputs
    rain = g.smooth(10, g.linear(9,flow,.78,g.math(8,"MULTIPLY",green,.22)),.36,.88)
    washout = g.linear(11,rain,.22,g.linear(10,b,.17,g.linear(9,broad,.095,-.1325)))
    glaze = g.add("ShaderNodeCombineXYZ", 13, *(g.linear(12,washout,t,1.045)
                    for t in (-.95,-1.,-1.09))).outputs[0]
    reach = g.linear(6,z,-2.1,1.071,True)
    spray = g.smooth(9,g.linear(8,reach,.19,g.linear(7,b,.12,r)),.64,.86)
    dirt_at_base = g.math(10,"MULTIPLY",dirt,g.linear(8,low,.42,.48))
    dust = g.linear(11,g.math(10,"MULTIPLY",reach,spray),.36,dirt_at_base)
    dirt = g.math(14,"ADD",dirt,g.math(13,"MULTIPLY",inp["Lime"],g.math(12,"SUBTRACT",dust,dirt)))

    tone = g.math(6, "MULTIPLY", g.attribute(5, "house_tone"), inp["Vary"])
    hue = g.add("ShaderNodeCombineXYZ", 8, *(g.linear(7, tone, t, 1)
                                            for t in (.21, .10, -.07))).outputs[0]
    col = g.mix(9, inp["Base"], hue)
    streak = g.add("ShaderNodeCombineXYZ", 9, *(g.linear(8,green,t,1.-.48*t)
                    for t in (.25,.36,.48))).outputs[0]
    col = g.mix(10,col,streak,inp["Timber"])
    col = g.mix(11,col,g.linear(10,b,.29,.855),inp["Tile"])
    # Old clay turns brown, old wood and lime turn cool.
    aged = g.mix(11, (.46, .53, .63, 1), (.66, .60, .57, 1), inp["Tile"], "MIX")
    col = g.mix(12, col, aged, age)
    wash = g.math(10, "MULTIPLY", inp["Lime"], g.linear(9, age, -3.1, 1, True))
    col = g.mix(13, col, (.79, .72, .54, 1), g.math(11, "MULTIPLY", wash, .52), "MIX")
    col = g.mix(14,col,glaze,inp["Lime"])
    deposit = g.linear(10, b, .23, g.linear(9, green, .40, g.math(8, "MULTIPLY", age, .82)))
    veil = g.math(12, "MULTIPLY", inp["Tile"], g.linear(11, deposit, 2.1, -.685*2.1, True))
    dust = g.mix(13, col, (.66, .82, .80, 1))
    dust = g.mix(14, dust, (.010, .010, .005, 1), mode="ADD")
    col = g.mix(15, col, dust, veil, "MIX")
    col = g.mix(16, col, (.72, .51, .31, 1), chip)
    col = g.mix(17, col, (.094, .054, .026, 1), g.math(16, "MULTIPLY", dirt, .78), "MIX")
    col = g.mix(18, col, (.38, .47, .41, 1), wet)
    g.link(out["Albedo"], g.mix(19, col, (.1, .1, .1, 1), soot))
    rough = inp["Roughness"]
    for i, (q, f) in enumerate(((age, .09), (soot, .07), (wet, -.29), (dirt, -.07))):
        rough = g.linear(9+i, q, f, rough)
    g.link(out["Roughness"], g.math(14, "MINIMUM", .98, g.math(13, "MAXIMUM", .09, rough)))
    g.link(out["Depth"], g.linear(14, chip, .30, g.linear(13, age, .18, .82)))
    return tree


def build():
    """Create in a clean file. Existing edited materials must not be overwritten."""
    if set(PALETTE["materials"]).intersection(bpy.data.materials.keys()):
        raise ValueError("Load the material library in an empty scene")
    shared = weather_group()
    result = {}
    for name, (key, tint, metal, vary) in PALETTE["materials"].items():
        mat = bpy.data.materials.new(name)
        mat.use_fake_user = True
        if key in ("foliage", "water", "sign"):
            mat.diffuse_color = (*tint, 1)
            result[name[4:]] = mat
            continue
        mat.use_nodes = True
        g = Graph(mat.node_tree)
        uv = g.add("ShaderNodeTexCoord", -2).outputs["UV"]
        u, v = PALETTE["maps"][key][2:]
        scaled = g.add("ShaderNodeVectorMath", -1, uv, (1/u, 1/v, 1), operation="MULTIPLY")
        pigment = g.image(0, key+"_color.png", scaled.outputs[0], False)
        normal = g.image(0, key+"_normal.png", scaled.outputs[0])
        base, rough = pigment["Color"], pigment["Alpha"]
        if key == "silver":
            base = g.mix(1,base,(.092,.070,.055,1),.312,"MIX")
        if key == "iron":
            # Matte forge scale. Rust spots and the rubbed ring are Godot only.
            rough = g.math(1,"ADD",rough,.22,True)
        base = g.mix(1,base,(*tint, 1))
        weather = g.add("ShaderNodeGroup", 2, base, rough, vary, float(key == "lime"),
                        float(key == "tile"), float(key in ("oak","silver","board")),
                        node_tree=shared).outputs
        depth = weather["Depth"]
        if key == "silver":
            depth = g.math(2,"MULTIPLY",depth,.53)
        bump = g.add("ShaderNodeNormalMap", 3, depth, normal["Color"])
        bsdf = g.add("ShaderNodeBsdfPrincipled", 4)
        g.link(bsdf.inputs["Base Color"], weather["Albedo"])
        g.link(bsdf.inputs["Metallic"], metal)
        g.link(bsdf.inputs["Roughness"], weather["Roughness"])
        g.link(bsdf.inputs["Normal"], bump.outputs[0])
        if key in ("oak","silver","board"):
            g.link(bsdf.inputs["Specular IOR Level"],.36)
        elif key in ("tile","iron"):
            # Godot SPECULAR .18 and .2 as Principled levels (.5 is F0 .04).
            g.link(bsdf.inputs["Specular IOR Level"],.07 if key == "tile" else .08)
        g.add("ShaderNodeOutputMaterial", 6, bsdf.outputs[0])
        result[name[4:]] = mat
    return result
