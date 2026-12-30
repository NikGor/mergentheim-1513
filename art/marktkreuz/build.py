"""Рыночный Sühnekreuz. Метры, X на восток, Y на север. Облик F."""

import math
from math import cos, sin, exp, pi
import random
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

NAME = "Marktkreuz"
STONE = "MAT_Limestone"
IRON = "MAT_Iron"
TREADS = (0.165, 0.342)
LEAN = (0.0162, 0.0074)
rng = random.Random(1382)


def lean(x, y, z):
    return x + LEAN[0] * (z - 0.56), y + LEAN[1] * (z - 0.56), z


def octagon(x0, x1, y0, y1, c, z):
    return [
        (x0 + c, y0, z),
        (x1 - c, y0, z),
        (x1, y0 + c, z),
        (x1, y1 - c, z),
        (x1 - c, y1, z),
        (x0 + c, y1, z),
        (x0, y1 - c, z),
        (x0, y0 + c, z),
    ]


def split(ring, counts):
    return [
        tuple(Vector(a).lerp(Vector(b), j / n))
        for a, b, n in zip(ring, ring[1:] + ring[:1], counts)
        for j in range(n)
    ]


class Part:
    def __init__(self, lod, part, material=STONE):
        self.lod = lod
        self.part = part
        self.mat = material
        self.points = []
        self.faces = []
        self.tags = []
        self.tone = 1.0
        self.offset = (0.0, 0.0)

    def vertex(self, p):
        self.points.append(tuple(p))
        return len(self.points) - 1

    def face(self, ids, kind="face"):
        self.faces.append(tuple(ids))
        self.tags.append((kind, self.tone, self.offset))

    def loft(self, rings, kinds=None):
        """Замкнутая оболочка. Все ряды идут против часовой при взгляде сверху."""
        rows = [[self.vertex(p) for p in ring] for ring in rings]
        for k, (a, b) in enumerate(zip(rows, rows[1:])):
            assert len(a) == len(b)
            for i in range(len(a)):
                self.face((a[i - 1], a[i], b[i], b[i - 1]), kinds[k] if kinds else "face")
        for r, lower in ((rows[0], True), (rows[-1], False)):
            if lower:
                r = r[::-1]
            if self.lod in (-1, 2) or self.mat == IRON:
                self.face(r, "end")
            else:
                center = sum((Vector(self.points[i]) for i in r), Vector()) / len(r)
                pole = self.vertex(center)
                for j in range(len(r)):
                    self.face((r[j - 1], r[j], pole), "end")

    def build(self):
        lod = self.lod
        name = "COL_" + NAME if lod < 0 else f"SM_{NAME}_{self.part}_LOD{lod}"
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.points, [], self.faces)
        data.update()
        assert not data.validate(verbose=True), name
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
        if lod != 0:
            obj.hide_render = True
            obj.hide_set(True)
        data.calc_loop_triangles()
        print(name, len(data.loop_triangles))
        if lod < 0:
            obj.display_type = "WIRE"
            return
        data.materials.append(bpy.data.materials.get(self.mat) or bpy.data.materials.new(self.mat))
        uv = data.uv_layers.new(name="Metres")
        piece = data.uv_layers.new(name="Piece", do_init=False)
        uv = data.uv_layers[0]
        wear = data.color_attributes.new(name="Wear", type="FLOAT_COLOR", domain="CORNER")
        data.color_attributes.active_color_index = 0
        data.uv_layers.active_index = 0
        uv.active_render = True
        for f, (kind, tone, offset) in zip(data.polygons, self.tags):
            n = f.normal
            axis = max(range(3), key=lambda k: abs(n[k]))
            for i in f.loop_indices:
                p = data.vertices[data.loops[i].vertex_index].co
                u, v = ((p.y, p.z), (p.x, p.z), (p.x, p.y))[axis]
                uv.data[i].uv = (u + offset[0], v + offset[1])
                piece.data[i].uv = (tone, 2.0 + (0.184 + offset[0] + 0.73 * offset[1]) % 1.0)
                wear.data[i].color = self.weather(p, n, kind)
        data.update()

    def weather(self, p, n, kind):
        x, y, z = p
        if self.mat == IRON:
            return (0.676, 0.009, 0.55 if kind == "end" else 0.09, 0.33)
        if kind == "rift":
            return (0.47, 0.42, 0.29, 0.45)
        if kind == "bed":
            return (0.435, 0.54, 0.73, 0.77)
        damp = max(0.0, min(1.0, (0.29 - z + 0.046 * sin(8 * x + 5 * y)) * 4.3))
        rain = max(0.0, min(1.0, 0.51 + 2.55 * y))
        dirt, soot, wet, age = 0.046 + 0.57 * damp, 0.014, 0.028 + 0.57 * damp, 0.319
        if self.part == "Steps":
            if n.z > 0.64:
                age = 0.135
            if kind == "seat":
                age = 0.054
            if kind == "seam":
                soot += 0.26
        elif self.part == "Cross":
            x -= LEAN[0] * (z - 0.56)
            # У намокшего северного плеча вода отрывается у скола, ниже стекает по грани.
            mottled = (
                0.5
                + 0.24 * sin(19 * x + 3 * z)
                + 0.187 * cos(71 * x - 9 * z)
                + 0.08 * sin(92 * x - 26 * z)
            )
            wet += rain * (0.082 + 0.33 * mottled)
            dirt += 0.143 * rain * mottled
            wet += (
                0.26
                * rain
                * exp(-(((x + 0.05 + 0.011 * sin(9 * z)) / 0.027) ** 2))
                * min(1.0, max(0.0, (2.64 - z) * 2))
            )
            if y > 0:
                for head, length in ((-0.077, 0.369), (0.073, 0.263)):
                    q = max(0.0, 1.694 + 0.24 * head - z)
                    if z < 1.713 + 0.24 * head:
                        k = exp(
                            -(
                                ((x - head + 0.012 * q) / (0.009 + 0.011 * (1 - min(1.0, q / length))))
                                ** 2
                            )
                        ) * max(0.0, 1 - q / length)
                        dirt += 1.38 * k
                        soot += 0.031 * k
                        wet += 0.035 * k
            if kind == "scar":
                age = 0.48
        else:
            wet += 0.19 * rain
        return tuple(min(1.0, v) for v in (dirt, soot, wet, age))


def square(x, y, z):
    return [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]


def steps(lod):
    m = Part(lod, "Steps")
    # Заглублённое основание. Две ступени с крупными постелями вразбежку.
    m.tone = 0.76
    if lod == 2:
        # Издали два уступа с общей стенкой. Освобождаем ряды для граней плеч.
        m.loft(
            [square(1.042, 1.008, z) for z in (-1.52, TREADS[0])]
            + [square(0.731, 0.706, z) for z in TREADS]
        )
        m.build()
        return
    m.loft([square(0.925, 0.877, z) for z in (-1.52, -0.04)])
    for k, (rx, ry, z0, top) in enumerate(
        [(1.042, 1.008, -0.064, TREADS[0]), (0.731, 0.706, 0.157, TREADS[1])]
    ):
        xs = [-rx, -0.411, 0.289, rx] if k == 0 else [-rx, -0.207, 0.206, rx]
        ys = [-ry, 0.079 if k else -0.088, ry]
        # Под швами остаётся тёмная постель.
        m.loft([square(rx - 0.029, ry - 0.029, z) for z in (z0 + 0.008, top - 0.036)], ["bed"])
        for j, (a, b) in enumerate(zip(xs, xs[1:])):
            for h, (c, d) in enumerate(zip(ys, ys[1:])):
                m.tone = rng.uniform(0.882, 1.135)
                m.offset = (rng.uniform(-1, 1), rng.uniform(-1, 1))
                rings = []
                width = rng.uniform(0.024, 0.043)
                if lod:
                    profile = [(z0, 0.004), (top - 0.007, 0.008), (top, 0.021)]
                else:
                    profile = [
                        (z0, 0.01),
                        (z0 + 0.039, 0.001),
                        (top - 0.038, 0.002),
                        (top - 0.012, 0.012),
                        (top - 0.003, 0.029),
                        (top, 0.057),
                    ]
                for z, wear in profile:

                    def side(a, extent):
                        return wear if abs(a) == extent else 0.002 + 0.17 * wear

                    left, right = a + side(a, rx), b - side(b, rx)
                    near, far = c + side(c, ry), d - side(d, ry)
                    line = octagon(left, right, near, far, width, z)
                    # Внешний угол сбит, внутренний шов сохраняет прямую постель.
                    for q, (x, y) in enumerate([(a, c), (b, c), (b, d), (a, d)]):
                        if abs(x) == rx and abs(y) == ry:
                            continue
                        for idx in (2 * q - 1, 2 * q):
                            u, v, _ = line[idx]
                            line[idx] = (
                                u if abs(x - u) < width else u + math.copysign(width * 0.77, x - u),
                                v if abs(y - v) < width else v + math.copysign(width * 0.77, y - v),
                                z,
                            )
                    if not lod:
                        line = split(line, [3, 1, 3, 1, 3, 1, 3, 1])
                    ring = []
                    for x, y, z in line:
                        # На проходе к югу носок плиты сильнее стёрт, соседние края целее.
                        atstep = exp(-(((x - 0.065) / 0.318) ** 2)) * max(0.0, -y / ry)
                        lip = max(0.0, min(1.0, (z - top + 0.089) / 0.078))
                        sag = (
                            0.017 * atstep + 0.007 * exp(-(((y + 0.22) / 0.354) ** 2)) * (x / rx) ** 4
                        ) * lip
                        dz = (
                            0.0024 * sin(x * 11 + 2.7 * y)
                            + 0.0023 * cos(18 * y + x * 2.7)
                            + 0.0035 * sin(j * 2.92 + 2 * h + 0.51)
                        )
                        bite = exp(-(((x + 0.48) / 0.12) ** 2)) * max(0.0, y / ry) ** 9
                        dz -= bite * 0.017 * lip
                        dx = 0.0048 * sin(9.14 * y + 1.6 * x) * min(1.0, (x / rx) ** 4)
                        dy = 0.0067 * cos(10.47 * x - 2 * y) * min(1.0, (y / ry) ** 4)
                        ring.append((x + dx, y + dy, z + dz - sag))
                    rings.append(ring)
                m.loft(rings, ["face"] * (len(profile) - 2) + ["seat"])
    m.build()


def socket(lod):
    p = Part(lod, "Socket")
    p.tone = 1.062
    p.offset = (0.51, 0.7)
    profile = [
        (0.326, 0.296),
        (0.352, 0.31),
        (0.486, 0.305),
        (0.514, 0.299),
        (0.549, 0.267),
        (0.576, 0.249),
        (0.618, 0.233),
        (0.627, 0.219),
    ]
    if lod == 1:
        profile = [profile[i] for i in [0, 2, 4, 7]]
    if lod == 2:
        profile = [profile[i] for i in [0, 7]]
    rings = []
    for z, r in profile:
        line = octagon(-r, r, -r, r, r * 0.504, z)
        if lod == 0:
            line = split(line, [2] * 8)
        rings.append(
            [
                (
                    x + 0.004 * sin(15 * y + 2 * z),
                    y + 0.005 * cos(18 * x + z),
                    z + 0.003 * sin(17 * x + 2 * y),
                )
                for x, y, z in line
            ]
        )
    p.loft(rings)
    p.build()


# Высота, два края, полутолщина, величина стёса в плане. Сломана северо-западная кромка.
HEAD = [
    (2.172, 0.191, 0.188, 0.166, 0.071),
    (2.223, 0.192, 0.192, 0.166, 0.064),
    (2.259, 0.216, 0.213, 0.164, 0.045),
    (2.276, 0.274, 0.251, 0.161, 0.032),
    (2.290, 0.675, 0.667, 0.165, 0.029),
    (2.310, 0.713, 0.696, 0.176, 0.039),
    (2.345, 0.732, 0.719, 0.177, 0.043),
    (2.455, 0.735, 0.724, 0.179, 0.043),
    (2.551, 0.732, 0.726, 0.178, 0.044),
    (2.589, 0.723, 0.723, 0.179, 0.041),
    (2.625, 0.689, 0.72, 0.177, 0.038),
    (2.651, 0.63, 0.717, 0.172, 0.037),
    (2.68, 0.608, 0.702, 0.164, 0.034),
    (2.694, 0.577, 0.676, 0.143, 0.029),
    (2.706, 0.243, 0.249, 0.14, 0.026),
    (2.723, 0.201, 0.198, 0.151, 0.039),
    (2.76, 0.188, 0.189, 0.161, 0.055),
    (2.864, 0.187, 0.191, 0.166, 0.057),
    (3.104, 0.186, 0.187, 0.159, 0.063),
    (3.164, 0.181, 0.18, 0.156, 0.06),
    (3.189, 0.161, 0.162, 0.137, 0.054),
    (3.199, 0.136, 0.147, 0.117, 0.052),
]


def shaft(lod):
    m = Part(lod, "Cross")
    m.tone = 1.122
    m.offset = (0.255, -0.725)
    counts = ([5, 2, 3, 2, 11, 2, 3, 2], [2, 1, 1, 1, 4, 1, 1, 1], [1] * 8)[lod]
    levels = [
        [
            0.604,
            0.642,
            0.79,
            0.991,
            1.16,
            1.343,
            1.425,
            1.501,
            1.553,
            1.602,
            1.643,
            1.686,
            1.69,
            1.694,
            1.748,
            1.844,
            1.958,
            2.075,
        ],
        [0.604, 0.811, 1.173, 1.409, 1.628, 1.686, 1.69, 1.694, 1.766, 2.065],
        [0.604],
    ][lod]
    rows = []
    for h in levels:
        r = 0.212 - 0.0126 * (h - 0.601)
        rows.append((h, r + 0.002, r - 0.002, 0.178 - 0.007 * (h - 0.6), r * 0.425))
    rows += [
        HEAD[i]
        for i in (
            range(len(HEAD)),
            [0, 2, 4, 6, 8, 11, 13, 14, 16, 19, 21],
            [1, 3, 4, 6, 11, 13, 15, 20],
        )[lod]
    ]
    rings = []
    tags = []
    for h, west, east, d, c in rows:
        corners = octagon(-west, east, -d, d, c, h)
        if 2.45 < h < 2.7:
            # Остался острый обломок с тыльной стороны плеча.
            f = min(1.0, (h - 2.45) * 5)
            corners[5] = (-west + c + f * (0.078 + 0.026 * sin(218 * h)), d, h)
            corners[6] = (-west, d - c - 0.106 * f, h)
        ring = []
        for i, (x, y, z) in enumerate(split(corners, counts)):
            north = max(0.0, min(1.0, y / 0.145))
            # Рваный шов, утопленный по фактической грани восьмерика под скобой.
            crack = 1.69 - 0.817 * x + 0.012 * sin(81 * x) + 0.009 * cos(103 * x + 21 * y)
            influence = max(0.0, 1.0 - abs(h - 1.69) / 0.39)
            z += north * (crack - 1.69) * influence
            if abs(h - 1.69) < 0.005:
                amount = north * min(1.0, max(0.0, (0.192 - abs(x)) / 0.06))
                if abs(h - 1.69) < 0.001:
                    y -= 0.006 * amount
                else:
                    z -= (h - 1.69) * (0.965 - 0.53 * amount)
            if h > 2.15:
                z -= 0.013 * exp(-(((x - 0.441) / 0.07) ** 2)) * north if 2.67 < h < 2.71 else 0
                z -= 0.012 * exp(-(((x + 0.086) / 0.032) ** 2)) * north if h > 3.125 else 0
                z += 0.0053 * sin(7 * x + 1.3 * h) + 0.0031 * cos(19 * x + 15 * y) - 0.007 * x
                if x < -0.47 and y > 0.07:
                    z += 0.0045 * cos(57 * y + 29 * x)
            dx = 0.0034 * sin(11 * y + 3.46 * z) + 0.0021 * sin(47 * z + 5 * x + 13 * y)
            dy = 0.0025 * sin(22 * x - 4.1 * z) + 0.0017 * cos(19 * z + 11 * x)
            if not lod and (h > 2.22 or h < 1.415):
                dx += 0.0018 * sin(17 * i + 11 * z)
                dy += 0.002 * cos(51 * x + 24 * z)
                if h > 2.22:
                    dy -= north * 0.006 * exp(-(((x + 0.417) / 0.11) ** 2) - ((z - 2.625) / 0.056) ** 2)
                    dx += 0.0024 * sin(64 * x - 28 * y + 15 * z)
            ring.append(lean(x + dx, y + dy, z))
        rings.append(ring)
        if len(rings) > 1:
            tags.append("rift" if h in (1.69, 1.694) else "face")
    m.loft(rings, tags)
    # На неповреждённых гранях ступень глубины и затемнение не нужны.
    for i, tag in enumerate(m.tags):
        if tag[0] == "rift" and min(m.points[j][1] for j in m.faces[i]) < 0.08:
            m.tags[i] = ("face", *tag[1:])
    m.build()
    return BVHTree.FromPolygons(m.points, m.faces)


def skin(surface, x, z):
    # Обе пятки скобы садятся на действительную грань восьмерика.
    u, v, h = lean(x, 0, z)
    point, n, idx, d = surface.ray_cast((u, 1, h), (0, -1, 0))
    assert point is not None, (x, z)
    return point


def cramp(lod, surface):
    if lod == 2:
        return
    m = Part(lod, "Cramp", IRON)
    m.tone = 1.19
    m.offset = (0.265, -1.96)
    # Одна кованая полоса. Оба загнутых конца уходят в гнёзда по сторонам трещины.
    a, b = [skin(surface, x, 1.694 + 0.24 * x) for x in (-0.077, 0.073)]
    u = (b - a).normalized()
    v = Vector((0.0, 1.0, 0.0))
    w = u.cross(v).normalized()
    path = []
    bend = 0.009

    def elbow(p, sign):
        base = p + u * (bend * sign) - v * 0.008
        curve = [(p + u * (sign * 0.004) - v * 0.039, v - u * (sign * 0.14), 0.004, 0.003)]
        for i in range(3 if lod else 5):
            angle = (pi / 2) * i / (2 if lod else 4)
            axis = v * cos(angle) + u * (sign * sin(angle))
            center = base + bend * (v * sin(angle) - u * (sign * cos(angle)))
            curve.append((center, axis, 0.0076, 0.0042))
        return curve

    path.extend(elbow(a, 1))
    # Середина перекинута через трещину, низ полосы врублен в целый камень.
    for t, height in [(0.23, 0.0065), (0.56, 0.0055), (0.84, 0.0068)]:
        path.append((a.lerp(b, t) + v * (0.001 + 0.0012 * sin(pi * t)), u, height, 0.0035))
    path.extend((p, -axis, h, t) for p, axis, h, t in reversed(elbow(b, -1)))
    profile = (
        [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        if lod
        else [(-1, -1), (0.67, -1), (1, -0.77), (1, 0.77), (0.67, 1), (-1, 1)]
    )
    rings = []
    for p, axis, h, t in path:
        outward = w.cross(axis).normalized()
        rings.append([p + e * t * outward + f * h * w for e, f in profile])
    m.loft(rings)
    m.build()


def collision():
    col = Part(-1, "Hull")
    # Полосы подъёма на двух кромках. Середина каждой проступи и сиденье горизонтальны.
    # От ступеней до головы одна оболочка без перекрывающихся внутренних крышек.
    rows = [
        octagon(-r, r, -r + 0.034, r - 0.034, 0.049, z)
        for r, z in [(1.168, -0.091), (1.167, -0.019), (0.93, 0.161), (0.83, 0.161), (0.603, 0.34)]
    ]
    rows.extend(
        octagon(-r, r, -r, r, 0.125, z) for r, z in [(0.288, 0.34), (0.286, 0.488), (0.219, 0.612)]
    )
    rows.extend(
        [lean(*p) for p in octagon(-r, r, -d, d, 0.079, z)]
        for r, d, z in [(0.209, 0.177, 0.612), (0.187, 0.166, 2.23), (0.186, 0.15, 3.187)]
    )
    col.loft(rows)
    col.loft([[lean(*p) for p in square(0.715, 0.168, z)] for z in [2.293, 2.678]])
    col.build()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = NAME
    scene.unit_settings.system = "METRIC"
    for lod in range(3):
        rng.seed(1382)
        steps(lod)
        socket(lod)
        surface = shaft(lod)
        cramp(lod, surface)
    collision()
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1], compress=True)


if __name__ == "__main__":
    main()
