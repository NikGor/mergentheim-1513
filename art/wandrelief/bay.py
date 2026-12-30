"""D37. Правый пролёт Ochsengasse 13 по осям distance.front и отметкам версии III.
Из корня проекта запустить в окружении с Shapely. Создаёт отдельный стенд в кеше.
Положительный q направлен к улице. Ноль на каждом этаже свой, на лице стойки.
"""

import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from pathlib import Path
from math import cos, sin, pi
import numpy as np

sys.path.insert(0, str(Path("art/buergerhaeuser/konstruktor").resolve()))
if "--bake-bay" in sys.argv:
    import bpy
    import export

    src = Path(sys.argv[-1])
    for name in ["A", "B", "Zero"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        for lod in (0, 1):
            m = export.mesh(np.load(src / f"{name}{lod}.npz"), f"SM_{name}_Bay_LOD{lod}")
            export.masonry(m)
            ob = bpy.data.objects.new(m.name, m)
            bpy.context.scene.collection.objects.link(ob)
        bpy.ops.export_scene.gltf(
            filepath=str(src / f"{name}.glb"),
            export_format="GLB",
            export_materials="VIEWPORT",
            export_vertex_color="ACTIVE",
            export_all_vertex_colors=False,
            export_tangents=True,
            export_yup=True,
            export_animations=False,
        )
    sys.exit(0)

sys.path.append(str(Path(".agents/skills/fachwerk-construction/scripts").resolve()))
from wandprofil import level
from frame import Frame, Mesh, Plane, Polygon, box, OAK, BOARD, STONE, LIME, IRON, X, outline
from joinery import shutter


class Bay(Plane):
    def __init__(self, mesh, name, origin, profile):
        super().__init__(mesh, name, origin)
        self.rim, self.core, self.brace, self.rail, self.band = profile

    def solid(self, name, mat, shape, d, back, grain=(1, 0), bevel=0, **kw):
        # Frame.close вызывает этот метод для контура каждой детали. Для проёмов
        # и кладки board задаёт глубину явно и помечает имя знаком !.
        rim, core, brace, rail = self.rim, self.core, self.brace, self.rail
        if mat == LIME:
            # Кромка и середина каждого поля заданы отдельно, включая треугольники.
            start = len(self.mesh.faces)
            super().solid(name, mat, shape, rim, 0.175, grain, 0)
            first = outline(shape)
            small = shape.buffer(-self.band, join_style=2, mitre_limit=12)
            if small.is_empty or len(outline(small)) != len(first):
                return
            inner = outline(small)
            inner = np.roll(inner, -np.linalg.norm(inner - first[0], axis=1).argmin(), axis=0)
            del self.mesh.faces[start : start + len(first) - 2]
            rings = [[self.point(x, z, depth) for x, z in layer] for layer, depth in [(first, rim), (inner, core)]]
            self.mesh.face(self.name + "/" + name, mat, rings[1], X)
            for i in range(len(first)):
                j = (i + 1) % len(first)
                self.mesh.face(
                    self.name + "/" + name, mat, [rings[0][i], rings[0][j], rings[1][j], rings[1][i]], X
                )
            return
        if not name.startswith("!"):
            q = brace if name.startswith(("arm", "leg", "low", "high")) else rail if name == "rail" else 0.0
            d = -q
        super().solid(name, mat, shape, d, back, grain, 0, **kw)

    def board(self, n, a, b, l, h, q, r=-0.185, mat=OAK, vertical=False, **kw):
        self.block("!" + n, mat, a, b, l, h, -q, -r, grain=(0, 1) if vertical else (1, 0), **kw)


def build(lod, variant, out):
    if variant == "Zero":
        jet, rim, core, brace, rail, top, plinth, foot, door, case, sill, pane, head, tip = (
            0, 0.004, 0.004, 0, 0, 0, 0.048, 0.052, 0.107, 0, 0.080, 0.110, 0, 0.048
        )
    else:
        def offset_m(role):
            return level(role, variant)

        jet = 0.070 if variant == "A" else 0.155
        rim, core, rail, top = -offset_m("edge"), -offset_m("core"), offset_m("rail"), offset_m("plate")
        brace = offset_m("tenon" if variant == "A" else "lap")
        plinth, foot, door, case = offset_m("plinth"), offset_m("foot"), -offset_m("gate"), offset_m("jamb")
        sill, pane, head, tip = offset_m("sill"), -offset_m("pane"), offset_m("frame"), offset_m("tip")

    m = Mesh(lod, "O13_trial")
    profile = rim, core, brace, rail, 0.048 if variant == "Zero" else offset_m("band")
    p = Bay(m, "down", (0, -0.035, 0), profile)
    threshold = 0.155 if variant == "Zero" else offset_m("threshold")
    p.board("threshold", 0.81, 2.43, -0.26, 0.156, threshold, -0.22, STONE)
    p.board("step", 0.719, 2.52, -0.18, 0.076, 0.577, threshold, STONE)
    for i, (l, r) in enumerate([(-0.05, 0.81), (2.43, 3.78)]):
        p.board("wall" + str(i), l, r, -1.5, 0.205, foot, -0.265, STONE)
        p.board("wallupper" + str(i), l, r, 0.205, 0.356, plinth, -0.265, STONE)
        # Скосы отводят воду от обвязки.
        poly = Polygon([(-foot, 0.205), (-plinth, 0.205), (-plinth, 0.222)])
        Plane(m, "run", (l, -0.035, 0), [0, 1, 0]).solid(str(i), STONE, poly, l - r, 0)
        Plane(m, "run", (l, -0.035, 0), [0, 1, 0]).solid(
            str(i) + "cap", STONE, Polygon([(-plinth, 0.355), (-top, 0.355), (-top, 0.368)]), l - r, 0
        )
        p.board("sill" + str(i), l, r, 0.356, 0.534, top)
    p.board("head", -0.05, 3.78, 2.59, 2.7765, top)
    for i, (x, y) in enumerate([(-0.05, 0.16), (0.644, 0.81), (2.43, 2.596), (3.58, 3.78)]):
        p.board("post" + str(i), x, y, 0.534, 2.59, case if i in (1, 2) else 0, vertical=True)
    for i, (l, r, s) in enumerate([(0.16, 0.644, 1), (2.596, 3.58, -1)]):
        f = Frame(p, box(l, 0.534, r, 2.59))
        f.beam("rail", l, r, 1.28, 1.39)
        x = l if s == 1 else r
        for key, z, t, y, b in [("low", 0.534, 1.28, 1.145, 0.534), ("high", 1.39, 2.59, 1.65, 2.59)]:
            f.brace(key, box(l, z, r, t), (x, y), (x + s * min(0.55, (r - l) * 0.68), b), 0.116)
        f.close()
    p.board("lintel", 0.81, 2.43, 2.365, 2.59, case)
    for j, (x, sg) in enumerate([(0.81, 1), (2.43, -1)]):
        p.solid(
            "!cheek" + str(j),
            OAK,
            Polygon([(x, 2.365), (x + sg * 0.27, 2.365), (x, 2.095)]),
            0.012,
            0.079,
            (sg, 1),
        )
    if not lod:
        for j, (x, h, q) in enumerate(
            [(0.724, 2.472, case), (2.513, 2.472, case), (3.656, 1.33, 0), (0.72, 0.415, top), (3.679, 0.431, top)]
        ):
            p.solid(
                "!peg" + str(j),
                "Oak_Fresh",
                Polygon([(x + 0.014 * cos(pi * i / 3), h + 0.014 * sin(pi * i / 3)) for i in range(6)]),
                -q - 0.007,
                -q + 0.003,
                end=True,
            )
    # Упор и притвор двух створок.
    stop = -door + 0.032 if variant == "Zero" else offset_m("stop")
    for i, x in enumerate([0.81, 2.405]):
        p.board("stop" + str(i), x, x + 0.025, 0.156, 2.365, stop, -door, vertical=True)
    p.board("stopH", 0.835, 2.405, 2.34, 2.365, stop, -door)
    for i in range(2):
        a = 0.81 + 0.81 * i
        p.board("leaf" + str(i), a, a + 0.81, 0.156, 2.365, -door - 0.021, -door - 0.051, BOARD, True, tone=0.74)
        count = 5 if not lod else 1
        for j in range(count):
            p.board(
                f"d{i}{j}",
                a + 0.81 * j / count + 0.002,
                a + 0.81 * (j + 1) / count - 0.002,
                0.164,
                2.359,
                -door,
                -door - 0.021,
                BOARD,
                True,
                tone=1.19 if i and j == 3 else 0.76 + 0.063 * ((i * 3 + j * 2) % 6),
            )
        if not lod:
            for j, h in enumerate([0.465, 2.015]):
                x = a + (0.029 if not i else 0.21)
                p.board(f"h{i}{j}", x, x + 0.571, h - 0.027, h + 0.027, -door + 0.012, -door, IRON)
                x = a + (0.03 if not i else 0.78)
                p.board(
                    f"eye{i}{j}", x - 0.015, x + 0.015, h - 0.048, h + 0.048, -door + 0.027, -door + 0.009, IRON
                )
    if not lod:
        p.board("meeting", 1.597, 1.635, 0.171, 2.333, -door + 0.013, -door, BOARD, True, tone=0.79)
        for i in range(2):
            for j, h in enumerate([0.465, 2.015]):
                for k in range(3):
                    x = 0.901 + 0.218 * k
                    if i:
                        x = 3.24 - x
                    p.solid(
                        f"!rivet{i}{j}{k}",
                        IRON,
                        Polygon([(x + 0.011 * cos(pi * f / 3), h + 0.011 * sin(pi * f / 3)) for f in range(6)]),
                        door - 0.019,
                        door - 0.012,
                        end=True,
                    )
        p.board("latch", 1.427, 1.52, 1.08, 1.356, -door + 0.022, -door, IRON, True)
        for i in range(12):
            pts = [
                (1.476 + r * cos(2 * pi * j / 12), 1.21 + r * sin(2 * pi * j / 12))
                for j, r in [(i, 0.061), (i, 0.078), (i + 1, 0.078), (i + 1, 0.061)]
            ]
            p.solid("!ring", IRON, Polygon(pts), door - 0.048, door - 0.033)
        p.board("ringpost", 1.462, 1.49, 1.276, 1.308, -door + 0.062, -door + 0.018, IRON)
    # Отдельные торцы и подогнанные вкладыши между ними.
    u = Bay(m, "up", (0, -0.035 - jet, 0), profile)
    block = 0.008 if variant == "Zero" else offset_m("block")
    edge = -0.05
    for i, x in enumerate([0.055, 0.751, 1.48, 2.215, 2.951, 3.68]):
        a, b = x - 0.084, x + 0.084
        if a - edge > 0.001:
            u.board("in" + str(i), edge, a, 2.7765, 2.977, -max(0.024, jet - block))
        u.board("joist" + str(i), a, b, 2.7765, 2.977, tip, -0.63, end=True)
        edge = b
    u.board("end", edge, 3.78, 2.7765, 2.977, -max(0.024, jet - block))
    u.board("base", -0.05, 3.78, 2.977, 3.1655, top, -0.20)
    u.board("top", -0.05, 3.78, 5.311, 5.501, top)
    u.board("cap", -0.05, 3.78, 5.501, 5.74, 0.186 - jet)
    for x in [-0.05, 3.58]:
        u.board("post" + str(x), x, 0.157 if x < 0 else 3.78, 3.1655, 5.311, 0, vertical=True)
    f = Frame(u, box(0.157, 3.1655, 3.58, 5.311))
    f.beam("rail", 0.157, 3.58, 3.968, 4.09)
    a, b = 1.1555, 2.5815
    f.add("opening", box(a, 4.09, b, 5.311), mat=None)
    for j, (x, s) in enumerate([(0.157, 1), (3.58, -1)]):
        f.brace(f"leg{j}", box(0.157, 3.1655, 3.58, 3.968), (x, 3.81), (x + s * 0.502, 3.1655), 0.146)
        f.brace(
            f"arm{j}",
            box(0.157 if not j else b, 4.09, a if not j else 3.58, 5.311),
            (x, 4.282),
            (x + s * 0.575, 5.311),
            0.141,
        )
    f.close()
    u.board("over", a, b, 5.075, 5.311, head)
    # Единый брус на ригеле. Рама стоит на ровной части, нос скошен к улице.
    stool = Polygon([
        (0.185, 4.090), (0.185, 4.135), (-head, 4.135),
        (-sill, 4.125), (-sill, 4.097), (-sill + 0.032, 4.070),
        (-rail, 4.070), (-rail, 4.090),
    ])
    Plane(m, "up", (a, -0.035 - jet, 0), [0, 1, 0]).solid(
        "windowstool", OAK, stool, a - b, 0, end=True
    )
    for j, x in enumerate([a, b - 0.054]):
        u.board("case" + str(j), x, x + 0.054, 4.135, 5.075, head, vertical=True)
    u.board("rod", 2.175, 2.20, 4.135, 4.76, -0.095, -pane, BOARD, True)
    u.board("glass", a + 0.054, b - 0.054, 4.135, 5.075, -pane, -pane - 0.017, "Dark")
    u.board("middle", 1.845, 1.892, 4.135, 5.075, -0.045, -pane, BOARD, True)
    u.board("bar", a + 0.054, b - 0.054, 4.760, 4.8, -0.055, -pane, BOARD)
    wing = Plane(m, "leaf", (0, -0.035 - jet - head, 0))
    for j, (x, s) in enumerate([(a, 1), (b, -1)]):
        shutter(wing, str(j), x, 4.145, 5.067, 0.704, s, 0.35 if j == 0 else 163)
    m.save(out / f"{variant}{lod}.npz")


if __name__ == "__main__":
    root = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "hohenlohe1380/work/wandrelief"
    root.mkdir(exist_ok=True, parents=True)
    target = Path(tempfile.mkdtemp(dir=root, prefix="bay."))
    print("Стенд", target, flush=True)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    with tempfile.TemporaryDirectory(dir=target) as scratch:
        out = Path(scratch)
        for key in ["A", "B", "Zero"]:
            for lod in (0, 1):
                build(lod, key, out)
        subprocess.run(
            [
                "tools/heavy.sh",
                "blender",
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "-t",
                "4",
                "--python-exit-code",
                "1",
                "-P",
                __file__,
                "--",
                "--bake-bay",
                str(out),
            ],
            check=True,
        )
        for name in ["A", "B", "Zero"]:
            subprocess.run(
                [
                    sys.executable,
                    "tools/kanten.py",
                    str(out / (name + ".glb")),
                    str(target / (name + ".glb")),
                    "--year",
                    "1455",
                    "--budget",
                    "3700",
                ],
                check=True,
            )
