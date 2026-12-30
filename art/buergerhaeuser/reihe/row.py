"""Двенадцать участков Ochsengasse и въезд во двор бондаря."""

from pathlib import Path
import json, sys
import numpy as np
from shapely import Polygon, box, union_all, get_parts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE.parent / x) for x in ("konstruktor", "teile")] + [str(ROOT / "tools")]
from frame import Mesh, Frame, Plane, X, Y, Z, OAK, LIME, TILE, BOARD, STONE, unit, outline
from houses import Plot, Wall, post, base
import parts
from stadtaufbau.assemble import Model

# id, объект, дверь и окна по X, вынос, уклон, добавка высоты,
# тон бруса, старение извести, труба, части у входа и лавки.
PLAN = [
    (
        "1189_659",
        "Linen",
        2.63,
        [-2.15],
        [-2.65, -0.65, 1.84],
        0.215,
        1.26,
        0.19,
        "silver_grey",
        0.73,
        0,
        "Dutch SillWood Trestle Rain2 Spout",
    ),
    (
        "1434_378",
        "Last",
        -1.32,
        [0.67],
        [-0.78, 0.79],
        0.18,
        1.70,
        -0.16,
        "natural",
        0.42,
        0,
        "Straight SillWood TableStay RoofOne Rings",
    ),
    (
        "1197_427",
        "Rush",
        0.98,
        [-0.86],
        [-0.24],
        0.095,
        1.84,
        -0.36,
        "silver_grey",
        0.82,
        0,
        "Straight SillStone Rings",
    ),
    (
        "1126_439",
        "Flax",
        -2.85,
        [-0.55, 2.38],
        [-2.58, 0.22, 2.08],
        0.124,
        1.39,
        0.31,
        "natural",
        0.19,
        0,
        "Dutch SillWood Rain1 CageWide",
    ),
    (
        "1045_443",
        "Store",
        0.18,
        [-1.61],
        [-1.51, 0.74],
        0.145,
        1.57,
        0.02,
        "ochre",
        0.31,
        1,
        "Straight SillStone Hitch AlarmHook",
    ),
    (
        "964_467",
        "Vine",
        -1.54,
        [0.85],
        [-1.21, 0.69],
        0.238,
        1.64,
        0.25,
        "natural",
        0.64,
        0,
        "Arch SillStone TableLeg Jugs",
    ),
    (
        "952_694",
        "Chest",
        2.31,
        [-1.75],
        [-2.18, -0.34, 1.88],
        0.235,
        1.44,
        0.36,
        "natural",
        0.15,
        1,
        "Arch SillStone TableLeg RoofOne CageNarrow",
    ),
    (
        "866_488",
        "Beam",
        0.0,
        [-2.85, 2.63],
        [],
        0,
        1.23,
        0.089,
        "silver_grey",
        0.87,
        0,
        "Arch SillStone Trestle Hitch",
    ),
    (
        "856_700",
        "Rod",
        -2.27,
        [0.83],
        [-1.61, 0.62, 2.08],
        0.164,
        1.53,
        -0.13,
        "red_brown",
        0.52,
        0,
        "Arch SillStone TableStay RoofThree Shields",
    ),
    (
        "755_710",
        "Stable",
        -4.77,
        [-1.33, 3.8],
        [],
        0,
        1.1,
        0.175,
        "silver_grey",
        0.64,
        0,
        "Straight SillWood Hitch GableHatch",
    ),
    (
        "729_510",
        "Lodge",
        1.94,
        [-1.23],
        [-0.87, 1.44],
        0.208,
        1.52,
        -0.22,
        "natural",
        0.21,
        0,
        "Dutch SillWood Stool Rain4",
    ),
    (
        "1354_395",
        "Corn",
        -2.95,
        [0.68, 3.46],
        [-3.63, -1.69, 1.44, 3.24],
        0.18,
        1.22,
        0.47,
        "black",
        0.51,
        1,
        "Straight SillStone Trestle GableHatch Dormer",
    ),
    (
        "1048_692",
        "Pass",
        2.04,
        [],
        [-1.74, 0.61],
        0.15,
        1.57,
        0.18,
        "ochre",
        0.36,
        0,
        "Straight SillWood Rain3",
    ),
]


def read(path):
    return json.loads(path.read_text())


city = {r["id"]: r for r in read(ROOT / "art/haeuser/stadt.json")["buildings"]}
plans = {
    r["id"]: r
    for key in ["west", "markt"]
    for r in read(ROOT / f"docs/history/maps/grundriss-{key}.json")["buildings"]
}
sills = np.array(read(ROOT / "art/strassen/ochsen.json")[0]["sills"])


def floor(xy):
    return float(sills[np.linalg.norm(sills[:, :2] - xy, axis=1).argmin(), 2])


def crop(q, line):
    pts = []
    for a, b in zip(q, q[1:] + q[:1]):
        d, e = [np.dot(line[:2], p) + line[2] for p in (a, b)]
        if d >= -1e-8:
            pts.append(a)
        if d * e < 0 and min(abs(d), abs(e)) > 1e-8:
            pts.append(a + (b - a) * d / (d - e))
    return pts


class StreetMesh(Mesh):
    clean_cut = True

    def face(self, name, mat, points, grain, edge=None, tone=None):
        # Узкий конец острого запила не должен соединяться с дальней вершиной.
        # Перенос начала веера сохраняет контур, шов UV и направление волокон.
        if len(points) > 3 and mat in (OAK, LIME):
            q = np.asarray(points)

            def score(v):
                t = np.stack([np.broadcast_to(v[0], v[1:-1].shape), v[1:-1], v[2:]], axis=1)
                u = unit(t - np.roll(t, 1, 1))
                return np.linalg.norm(np.cross(u, np.roll(u, 1, 1)), axis=2).min()

            if score(q) < 0.00075:
                shift = max(range(len(q)), key=lambda i: score(np.roll(q, i, axis=0)))
                points = np.roll(q, shift, axis=0)
                if edge is not None:
                    edge = np.roll(edge, shift)
        super().face(name, mat, points, grain, edge, tone)


class PassageJoists(Plane):
    """Каждый уступ на конце поперечины параллелен своему боку."""

    def __init__(self, mesh, slopes):
        super().__init__(mesh, "tie")
        self.slopes = slopes

    def point(self, x, z, depth):
        return np.array([x + depth * self.slopes[1 if x > 0 else -1], depth, z])


class StoreWall(Wall):
    """Два продуха на дворовой стене кладовой. Ротенбург 099, мотив F."""

    def block(self, name, mat, a, b, lo, hi, d, back, **kw):
        if self.lod == 2 or not name.startswith("base") or b - a < 3:
            return super().block(name, mat, a, b, lo, hi, d, back, **kw)
        x = (a + b) / 2
        y = 2.076
        hole = box(x - 0.22, y - 0.22, x + 0.22, y + 0.22)
        self.solid(name, mat, box(a, lo, b, hi).difference(hole), d, back)
        inner = box(x - 0.151, y - 0.151, x + 0.151, y + 0.151)
        self.solid(name + "trim", STONE if self.lod else "Ashlar", hole.difference(inner), -0.031, 0.192)
        start = len(self.mesh.faces)
        self.solid(name + "dark", BOARD, hole, 0.194, 0.215, tone=0.69)
        self.shadows.append(slice(start, len(self.mesh.faces)))
        self.solid(
            name + "course",
            STONE if self.lod else "Ashlar",
            box(a + 0.04, 2.52, b - 0.04, 2.675),
            -0.055,
            0,
        )


def vine(mesh, wall):
    """Узкая лесенка 103 на отдельной дворовой стене, лоза F."""
    if mesh.lod == 2:
        return
    rng = np.random.default_rng(103)
    x = 1.48
    for j in [-1, 1]:
        t = x + j * 0.162
        wall.block(
            f"stick{j}",
            BOARD,
            t - 0.022,
            t + 0.022,
            0.08,
            3.54 + 0.05 * j,
            -0.109,
            -0.073,
            grain=(0, 1),
            bevel=0.004,
        )
    for i, z in enumerate(np.linspace(0.25, 3.31, 13)):
        wall.block(f"rung{i}", BOARD, x - 0.214, x + 0.206, z, z + 0.034, -0.14, -0.109, bevel=0.003)

    def rod(a, b, width):
        along = unit(b - a)
        n = unit(np.cross(along, wall.depth))
        p = Plane(mesh, "vine", a, along, n)
        p.block(
            "stem", BOARD, -0.005, np.linalg.norm(b - a) + 0.005, -width, width, -width, width, tone=0.76
        )

    nodes = [
        wall.point(x + 0.077 * np.sin(z * 6), z, -0.176 + 0.019 * np.cos(5 * z))
        for z in np.linspace(-0.11, 3.32, 21)
    ]
    for i, (a, b) in enumerate(zip(nodes, nodes[1:])):
        rod(a, b, 0.021 - i * 0.00081)
        if mesh.lod or i < 4:
            continue
        side = (-1) ** i
        length = rng.uniform(0.19, 0.42)
        delta = side * wall.u * length + Z * rng.uniform(0.07, 0.31) - wall.depth * rng.uniform(0.05, 0.18)
        rod(a, a + delta, 0.005)
        for j in range(5):
            angle = side * rng.uniform(0.35, 2.19)
            u = unit(wall.u * np.sin(angle) + Z * np.cos(angle) - wall.depth * rng.uniform(0.04, 0.65))
            right = unit(np.cross(u, -wall.depth))
            w = right * (238 / 1024)
            h = u * (227 / 1024)
            p = a + delta * j / 5 - w * 0.5
            mesh.face("card", "Foliage", [p, p + w, p + w + h, p + h], w)


class House(Plot):
    def __init__(self, index):
        self.i = index
        (
            key,
            label,
            self.entry_x,
            self.lower,
            self.upper,
            jet,
            pitch,
            self.raise_by,
            paint,
            self.age,
            self.stack,
            items,
        ) = PLAN[index]
        key = "house_-" + key
        old = city[key]
        plan = plans[key]
        assert old["years"] == plan["years"]
        row = {
            k: old[k]
            for k in (
                "id",
                "plot",
                "street",
                "seed",
                "means",
                "base",
                "years",
                "frame_type",
                "trade",
                "door",
                "width",
                "depth",
            )
        }
        row.update(
            asset=label,
            source=f"art/buergerhaeuser/reihe/{label}.blend",
            kind="house",
            status="trial",
            freeze=True,
            anchors=[],
        )
        self.drive = plan.get("passage")
        vertices = np.array(plan["outline"])
        if self.drive:
            vertices = vertices[[1, 0, 3, 2]]
            row["depth"] = round(float(np.linalg.norm(vertices[1] - vertices[2])), 3)
        super().__init__(row, vertices)
        if self.drive:
            # F. Шире только первые 2,1 м до бокового раскрытия. Сохраняем
            # ось ворот, дворовый проём и все четыре угла исходного участка.
            cut = np.array(self.drive["cut"])
            across = unit(cut[0] - cut[1])
            cut[[0, 11]] += 0.155 * across
            cut[[1, 2]] -= 0.315 * across
            self.drive = dict(self.drive, cut=cut.round(7).tolist(), approach=0.1, entry_width=3.27)
            row["passage"] = self.drive
        self.single = old["floors"] == 1
        self.early = old["frame_type"] == "continuous"
        self.rope = old["base"] == "timber" or self.early
        self.eaves = old["front"] == "eaves"
        self.hip = old["form"] == "half_hip" and label != "Rod"
        self.jet, self.pitch = jet, pitch
        self.items = items.split()
        self.sill = floor(self.origin)
        self.topwall = 2.77 if self.single else 5.86
        self.corners2 = self.xy.copy()
        self.corners2[:2] = [[-self.r - self.k[-1] * jet, -jet], [self.r - self.k[1] * jet, -jet]]
        self.equations = []
        for j in [0, 2] if self.eaves else [1, 3]:
            e = self.corners2[(j + 1) % 4] - self.corners2[j]
            n = unit(np.array([-e[1], e[0]])) * pitch
            self.equations.append(np.r_[n, self.topwall - n @ self.corners2[j]])
        if self.hip:
            self.equations.append(
                np.array(
                    [0.0, 1.16, self.topwall + self.r * pitch * (0.64 + 0.05 * (index % 3)) + 1.16 * jet]
                )
            )
        self.fittings = []
        self.gaps = []
        self.label = label
        self.roofmat = "Shingle" if old["roof"] == "shingle" else TILE
        row.update(
            front=old["front"],
            form="gable" if label == "Rod" else old["form"],
            floors=old["floors"],
            roof=old["roof"],
            oak_finish=paint,
            lime_age=self.age,
            smoke="chimney" if self.stack else "vent",
            offset=self.entry_x,
            upper=self.upper,
            lower=self.lower,
            jetty=jet,
            pitch=pitch,
            eave=self.topwall + self.raise_by,
            parts=self.fittings,
        )
        threshold = self.origin + self.axes[:, 0] * self.entry_x
        row["door"] = dict(
            row["door"],
            path=[threshold.round(4).tolist(), (threshold - 1.6 * self.axes[:, 1]).round(4).tolist()],
        )
        self.world = dict(
            asset=label,
            origin=[*self.origin, self.sill],
            front=(-self.axes[:, 1]).tolist(),
            oak_finish=paint,
            width=2 * self.r,
            depth=self.xy[2:, 1].mean(),
            eave=row["eave"],
            height=self.height(),
            door=self.entry_x,
            jet=jet,
        )
        row["screens"] = self.gaps
        # Одно ограждение на узкий разрыв. Расстояние отсчитывается вдоль обоих боков.
        near = {
            0: [(1, "1264_634")],
            1: [(-1, "1264_634"), (1, "1414_614")],
            2: [(-1, "1270_410")],
            3: [(-1, "1197_427")],
            4: [(-1, "1126_439")],
            5: [(-1, "1045_443")],
            8: [(1, "952_694")],
            9: [(1, "856_700")],
            11: [(1, "1270_410")],
        }
        for side, other in near.get(index, []):
            q = np.array(plans["house_-" + other]["outline"])
            a, b = vertices[[1, 2] if side == 1 else [0, 3]]
            c, d = q[[0, 3] if side == 1 else [1, 2]]
            pair = (np.array([a + 0.74 * unit(b - a), c + 0.74 * unit(d - c)]) - self.origin) @ self.axes
            assert np.linalg.norm(pair[1] - pair[0]) < 1.38, (label, pair)
            self.gaps.append(pair.round(5).tolist())

    def next_to_cooper(self, out):
        if self.i not in (0, 12):
            return
        item = next(r for r in read(out / "stage.json") if r["asset"] == "Ochsengasse45")
        normal = np.array(item["front"])
        side = -1 if self.i == 0 else 1
        edge = np.array(item["origin"][:2]) - side * normal[::-1] * [1, -1] * item["width"] * 0.5
        a = np.array([side * self.r + self.k[side] * 0.58, 0.58])
        b = (edge - 0.99 * normal - self.origin) @ self.axes
        assert np.linalg.norm(b - a) < 1.02
        self.gaps.append(np.array([a, b]).round(5).tolist())

    def screens(self, mesh):
        for j, pair in enumerate(self.gaps):
            a, b = sorted(np.array(pair), key=lambda p: p[0])
            p = Plane(mesh, f"screen{j}", np.r_[a, 0], np.r_[unit(b - a), 0])
            length = np.linalg.norm(b - a)
            high = 2.31 + 0.14 * (self.i % 3)
            if mesh.lod:
                p.block(
                    "fence",
                    BOARD if mesh.lod == 1 else OAK,
                    -0.018,
                    length + 0.018,
                    -0.22,
                    high,
                    0,
                    None,
                    grain=(0, 1),
                    tone=0.71,
                )
                continue
            for n, x in enumerate(np.linspace(-0.018, length + 0.018, round(length / 0.164) + 1)[:-1]):
                p.block(
                    str(n),
                    BOARD,
                    x,
                    x + (length + 0.036) / round(length / 0.164),
                    -0.24,
                    high + 0.022 * np.cos(n),
                    0,
                    0.049,
                    grain=(0, 1),
                    tone=0.71,
                    bevel=0.004,
                )
            for i, z in enumerate([0.32, 1.94]):
                p.block(f"lath{i}", BOARD, 0, length, z, z + 0.104, 0.049, 0.112)

    def face(self, mesh, rear, upper):
        wall, a, b = super().face(mesh, rear, upper)
        if self.label == "Corn" and rear and not upper:
            p = StoreWall(mesh, wall.name, wall.o, wall.u, wall.v)
            p.bind(a, b, [self.side_normal(i) for i in [1, -1]])
            p.shadows = self.shadows
            return p, a, b
        return wall, a, b

    def height(self):
        return max(self.elevation(q) for _, qs in self.slopes() for q in qs) + self.raise_by

    def elevation(self, q):
        return min(e[:2] @ q + e[2] for e in self.equations)

    def slopes(self):
        border = list(outline(Polygon(self.corners2).buffer(0.194, join_style=2)))
        for i, e in enumerate(self.equations):
            q = border
            for j, f in enumerate(self.equations):
                if i != j:
                    q = crop(q, f - e)
            yield e, q

    def attach(self, name, x, z, y=0):
        self.fittings.append(dict(name=name, at=[round(float(t), 4) for t in (x, y, z)]))

    def add_parts(self):
        x = self.lower[0] if self.lower else self.entry_x
        for name in self.items:
            if name in ("Arch", "Straight", "Dutch"):
                self.attach(name, self.entry_x, 0.155)
            elif name.startswith("Sill"):
                self.attach(name, self.entry_x, 0, 0.135 if self.label == "Store" else 0)
            elif name.startswith("Table"):
                self.attach(name, x, 0)
            elif name.startswith("Roof"):
                self.attach(name, x, 1.56)
            elif name == "Jugs":
                self.attach(name, x, 0.958, -0.29)
            elif name.startswith("Cage"):
                self.attach(
                    name, self.upper[0], 4.07 + self.raise_by * (4.07 - 3.04) / 2.82, -self.jet - 0.034
                )
            elif name.startswith("Rain"):
                self.attach(name, self.upper[-1] - 0.31, 3.03, -self.jet)
            elif name in ("Stool", "Trestle"):
                self.attach(name, x, 0)
            elif name == "Rings":
                self.attach(name, *((-1.93, 1.42) if self.i == 1 else (0.86, 2.38)))
            elif name == "Shields":
                self.attach(name, 2.67, 1.51)
            elif name == "AlarmHook":
                self.attach(name, self.r - 0.11, 2.05)
            elif name == "Hitch":
                self.attach(name, self.r - 0.42, 1.17)
            elif name == "Spout":
                self.attach(name, self.r + 0.18, self.topwall + self.raise_by - 1.08, -self.jet)
            elif name in ("GableHatch", "Dormer"):
                self.attach(
                    name,
                    0.9 if name == "GableHatch" else -3.2,
                    self.topwall + self.raise_by + 0.21,
                    -self.jet + 0.12,
                )

    def openings(self, mesh, upper):
        p, a, b = self.face(mesh, False, upper)
        far = mesh.lod == 2
        lo, hi = (3.04, 5.66) if upper else (0.155, 2.77)
        beamlo = lo + 0.18 if upper else 0.49
        beamhi = hi - 0.20
        wood = upper or self.rope
        f = Frame(p, box(a, lo, b, hi))
        opens = []
        if not upper:
            opens.append((self.entry_x - 0.47, self.entry_x + 0.47, lo, 2.305, "door"))
        for j, x in enumerate(self.upper if upper else self.lower):
            width = 1.07 if upper else 1.26
            sill = 4.07 if upper else 1.10
            if upper and j == 0 and self.i in (0, 3, 8, 11):
                width = 1.39
            if not upper and not j:
                if "TableLeg" in self.items:
                    width, sill = 1.606, 0.958
                if "TableStay" in self.items:
                    width, sill = 1.499, 1.15
                if "RoofThree" in self.items:
                    width = 2.74
            opens.append(
                (
                    x - width / 2,
                    x + width / 2,
                    sill,
                    5.176 if upper else 2.33 if sill >= 1.1 else 2.267,
                    "window",
                )
            )
        opens.sort()
        if not upper:
            x = self.entry_x
            for j, (u, v, t) in enumerate(
                [(a, x - 0.47, 0.31), (x - 0.47, x + 0.47, 0.155), (x + 0.47, b, 0.31)]
            ):
                base(p, u, v, t)
                if t > 0.155:
                    f.beam("base" + str(j), u, v, lo, t, mat=None)
        if wood:
            f.beam("cap", a, b, beamhi, hi)
            if upper:
                f.beam("foot", a, b, lo, beamlo)
            else:
                for j, (l, r) in enumerate([(a, self.entry_x - 0.47), (self.entry_x + 0.47, b)]):
                    f.beam(f"baseRail{j}", l, r, 0.31, beamlo)
            if self.single:
                f.beam("pL", a, a + 0.2, beamlo, beamhi, True)
                f.beam("pR", b - 0.2, b, beamlo, beamhi, True)
            else:
                post(f, "pL", a, beamlo, beamhi, 0.2)
                post(f, "pR", b - 0.2, beamlo, beamhi, 0.2)
        else:
            f.beam("cap", a, b, beamhi, hi)
        for j, (l, r, z, t, what) in enumerate(opens):
            f.beam(f"void{j}", l, r, z, t, mat=None)
            if wood:
                f.beam(f"head{j}", l, r, t, beamhi)
                if z > beamlo:
                    f.beam(f"sill{j}", l, r, z - 0.143, z)
                    if upper and self.row["frame_type"] == "close_stud" and j == 0 and not far:
                        cell = box(l, beamlo, r, z - 0.143)
                        f.brace("up", cell, (l + 0.1, beamlo), (r - 0.1, z - 0.143), 0.117)
                        f.brace("down", cell, (r - 0.1, beamlo), (l + 0.1, z - 0.143), 0.117)
                        f.cross("up", "down")
            if what == "door":
                if far:
                    p.block(
                        "door", OAK, l - 0.006, r + 0.006, z - 0.006, t + 0.006, 0.00054, None, grain=(0, 1)
                    )
                continue
            if not upper and "Table" in "".join(self.items):
                # Ставни прилавка открываются вверх и вниз.
                self.casement(p, l, r, z, t, j, False)
            else:
                self.casement(p, l, r, z, t, j, True)
        if wood:
            gaps = zip([a + 0.2] + [q[1] for q in opens], [q[0] for q in opens] + [b - 0.2])
            for j, (l, r) in enumerate(gaps):
                assert r > l, (self.label, l, r)
                w = r - l
                if w < 0.39:
                    f.beam(f"stile{j}", l, r, beamlo, beamhi, True)
                    continue
                if j:
                    f.beam(f"postL{j}", l, l + 0.155, beamlo, beamhi, True)
                    l += 0.155
                if j < len(opens):
                    f.beam(f"postR{j}", r - 0.155, r, beamlo, beamhi, True)
                    r -= 0.155
                if not upper and self.label == "Linen" and r - l > 2.65:
                    mid = l + 0.51 * (r - l)
                    f.beam("central", mid - 0.09, mid + 0.09, beamlo, beamhi, True)
                    for n, (x, y) in enumerate([(l, mid - 0.09), (mid + 0.09, r)]):
                        if n:
                            x, y = y, x
                        sign = np.sign(y - x)
                        name = f"knee{n}"
                        f.brace(
                            name,
                            box(x, beamlo, y, beamhi),
                            (x + 0.138 * sign, beamlo),
                            (y - 0.127 * sign, beamhi),
                            0.144,
                        )
                        if not far:
                            f.beam("rig" + str(n), min(x, y), max(x, y), 1.04, 1.182)
                            f.cross(name, "rig" + str(n))
                    continue
                if r - l > 0.39:
                    cell = box(l, beamlo, r, beamhi)
                    if (j + self.i) % 2:
                        l, r = r, l
                    f.brace(f"arm{j}", cell, (l, beamlo + 0.17), (r, beamhi - 0.10), 0.142)
                    if self.row["frame_type"] == "close_stud" and abs(r - l) > 0.88 and not far:
                        f.brace(f"counter{j}", cell, (l, beamhi - 0.1), (r, beamlo + 0.22), 0.134)
                        f.cross(f"arm{j}", f"counter{j}")
            f.close()
        else:
            holes = union_all([g for g, _, _ in f.pieces.values()])
            if self.label in ("Chest", "Rod") and not far:
                # Кладка доходит под камни Arch (радиусы 458 и 620 мм).
                # На дуге между ней и косяком не видна подкладка двери.
                x = self.entry_x
                top = lo + 1.68
                xs = np.linspace(-0.47, 0.47, 15)
                arc = [(x + dx, top + np.sqrt(0.54**2 - dx**2)) for dx in xs]
                corners = Polygon([*arc, (x + 0.47, top + 0.6), (x - 0.47, top + 0.6)])
                holes = holes.difference(corners)
            wall = f.shape.difference(holes)
            if far:
                # На дальнем плане отдельные захватки известковой обмазки по простенкам.
                xs = np.linspace(a, b, int(np.ceil((b - a) / 3.2)) + 1)
                for n, (x, y) in enumerate(zip(xs, xs[1:])):
                    section = wall.intersection(box(x - 0.003, lo, y + 0.003, beamhi))
                    p.solid(f"bay{n}", LIME, section, 0.001 * (n % 2), None)
            else:
                p.solid("masonry", STONE, wall, 0, 0.38)
            p.block("tie", OAK, a, b, beamhi, hi, 0, None if far else 0.38)
            if not far:
                for j, (l, r, z, t, what) in enumerate(opens):
                    if what == "window":
                        p.block(
                            f"lintel{j}", OAK, l - 0.105, r + 0.105, t, t + 0.135, -0.026, 0, bevel=0.004
                        )

    def casement(self, p, l, r, z, t, j, shutters):
        key = f"window{j}"
        if p.lod == 2:
            p.block(
                key, OAK, l - 0.006, r + 0.006, z - 0.006, t + 0.006, 0.00057, None, grain=(0, 1), tone=0.69
            )
            return
        self.recess(p, key, l, r, z, t)
        glazed = z > 3 and self.row["means"] == 2 and (j != 2 or self.i == 11)
        cloth = shutters and not glazed and self.i in (0, 1, 3, 5, 9, 10, 12) and (j + int(z > 3)) % 2 == 1
        closed = shutters and (
            (self.i, j, z > 3)
            in {
                (0, 1, True),
                (1, 0, True),
                (2, 0, True),
                (3, 2, True),
                (4, 1, False),
                (6, 2, True),
                (7, 0, False),
                (8, 1, True),
                (9, 2, False),
                (10, 1, True),
                (11, 3, True),
            }
        )
        cage = z > 3 and j == 0 and any(item.startswith("Cage") for item in self.items)
        if not p.lod and glazed and not closed:
            for n, (x, y) in enumerate(zip((l, (l + r) / 2), ((l + r) / 2, r))):
                p.block(key + f"glass{n}", "Glass", x, y, z, t, 0.142 + 0.009 * n, None)
        elif not p.lod and cloth and not closed:
            # Промасленное полотно F. Узкая складка на натянутой кромке
            # и профиль по хордам.
            for n in range(10):
                coords = []
                for u, v in [(n, z), (n + 1, z), (n + 1, t), (n, t)]:
                    coords.append(p.point(l + (r - l) * u / 10, v, 0.151 + 0.017 * np.sin(1.7 * u)))
                p.mesh.face(key + f"cloth{n}", "Sackcloth", coords, Z)

        p.block(key + "sill", BOARD, l - 0.063, r + 0.063, z - 0.061, z, -0.11, 0, bevel=0.006)
        count = 3 if r - l > 2 else 2 if r - l > 1.17 or self.i % 2 else 1
        for n, x in enumerate(np.linspace(l + 0.035, r - 0.035, count + 1)):
            p.block(
                key + str(n), BOARD, x - 0.035, x + 0.035, z, t, 0.044, 0.193, grain=(0, 1), bevel=0.005
            )
        p.block(key + "rail", BOARD, l, r, t - 0.35, t - 0.28, 0.038, 0.158, bevel=0.003)
        if not p.lod and not (glazed or cloth or closed or cage):
            for n, x in enumerate(np.linspace(l + 0.13, r - 0.13, 5 + count)):
                if abs(x - (l + r) * 0.5) < 0.055 and count == 2:
                    continue
                p.block(key + "rod" + str(n), OAK, x - 0.013, x + 0.013, z, t, 0.099, 0.125, grain=(0, 1))
            for n, h in enumerate(np.linspace(z + 0.22, t - 0.55, 2)):
                p.block(key + "cross" + str(n), OAK, l, r, h, h + 0.026, 0.072, 0.098)
        if self.drive:
            for n, x in enumerate((l, r)):
                p.block(
                    key + f"stop{n}",
                    BOARD,
                    x - 0.032,
                    x + 0.032,
                    z,
                    t,
                    -0.053,
                    0.042,
                    grain=(0, 1),
                    bevel=0.004,
                )
        if shutters and not cage:
            from joinery import shutter

            for n, (x, side) in enumerate([(l, 1), (r, -1)]):
                angle = [12, 87, 115, 159, 68, 34, 142, 4][(self.i * 3 + j * 2 + n + int(z > 3)) % 8]
                if self.drive and z > 3:
                    angle = 83 if n else 63
                if z < 3 and abs(x - self.entry_x) < 1.17:
                    angle = min(angle, 84)
                if z > 3 and len(self.upper) > 2:
                    angle = min(angle, 103)
                if self.label == "Store" and z < 3:
                    angle = 22 if n else 0
                if closed:
                    angle = 0
                elif glazed:
                    angle = max(91, angle)
                shutter(p, key + str(n), x, z + 0.016, t - 0.012, (r - l) * 0.5 - 0.007, side, angle)

    def far_side(self, mesh, s):
        front, rear = self.xy[[1, 2] if s > 0 else [0, 3]]
        u = unit(rear - front)
        length = np.linalg.norm(rear - front)
        p = Wall(mesh, f"side{s}", np.r_[front, 0], s * np.r_[u, 0])
        for j, (start, z, t) in enumerate([(0, 0.305, 2.788), (-self.jet / u[1], 2.766, 5.86)]):
            a, b = sorted((start * s, length * s))
            p.bind(a, b, [Y, np.cross(Z, self.back_u)][::s])
            if not j:
                base(p, a, b, 0.31)
            f = Frame(p, box(a, z, b, t))
            f.beam("toe", a, b, z, z + 0.185 if not j else 3.218)
            low = z + 0.185 if not j else 3.218
            f.beam("tie", a, b, t - 0.20, t)
            n = max(2, int(np.ceil((length + self.jet) / 4)))
            pts = np.linspace(a + 0.10, b - 0.1, n + 1)
            for i, x in enumerate(pts):
                f.beam(f"mast{i}", x - 0.1, x + 0.1, low, t - 0.2, True)
            f.brace(
                "long", box(a + 0.2, low, pts[1] - 0.1, t - 0.2), (a + 0.37, low), (pts[1] - 0.31, t - 0.2)
            )
            f.close()

    def long_side(self, mesh, s):
        # Ранний непрерывный остов и низ одноэтажных домов.
        front, rear = self.xy[[1, 2] if s > 0 else [0, 3]]
        u = unit(rear - front)
        length = np.linalg.norm(rear - front)
        p = Wall(mesh, f"side{s}", np.r_[front, 0], s * np.r_[u, 0])
        a, b = sorted((0, length * s))
        p.bind(a, b, [Y, np.cross(Z, self.back_u)][::s])
        if not self.rope:
            base(p, a, b, 2.77)
            return
        base(p, a, b, 0.31)
        f = Frame(p, box(a, 0.31, b, self.topwall))
        top = self.topwall - 0.20
        f.beam("toe", a, b, 0.31, 0.49)
        f.beam("tie", a, b, top, self.topwall)
        n = max(3, round(length / 3))
        pts = np.linspace(a + 0.10, b - 0.1, n + 1)
        for i, x in enumerate(pts):
            if i in (0, n) and not mesh.lod == 2:
                # Угол собирает одна стойка с косыми торцами, опорная на всю высоту.
                if self.single:
                    f.beam(f"mast{i}", x - 0.10, x + 0.1, 0.49, top, True)
                else:
                    post(f, f"mast{i}", x - 0.1, 0.49, top, 0.2)
                    for j, (lo, hi) in enumerate([(2.565, 3.22), (5.46, 5.66)]):
                        p.block(f"rim{i}{j}", OAK, x - 0.1, x + 0.1, lo, hi, 0, 0.2, grain=(0, 1))
            else:
                post(f, f"mast{i}", x - 0.1, 0.49, top, 0.20, 0.007 * (-1) ** i if not mesh.lod else 0)
        for j, (x, y) in enumerate(zip(pts, pts[1:])):
            if j % 2:
                x, y = y, x
            d = np.sign(y - x)
            if j != 1 or not mesh.lod:
                f.brace(
                    f"long{j}",
                    box(x + d * 0.12, 0.49, y - d * 0.12, top),
                    (x + d * 0.37, 0.49),
                    (y - d * 0.38, top),
                    0.174,
                )
        if self.early:
            f.beam("rail", a + 0.2, b - 0.2, 2.77, 3.04)
            for i in range(1, n):
                f.cross(f"mast{i}", "rail")
            for j in range(n):
                if f"long{j}" in f.pieces:
                    f.cross(f"long{j}", "rail")
            if s == 1:
                # На торце небольшой выпуск, начало боковой рамы под ним.
                for side in (-1, 1):
                    edge = self.r * side - self.jet * self.k[side]
                    p2 = Plane(mesh, "return", right=X, up=Y)
                    sec = Polygon(
                        [
                            (edge, -self.jet),
                            (edge - side * 0.2, -self.jet),
                            (self.r * side - side * 0.2, 0),
                            (self.r * side, 0),
                        ]
                    )
                    p2.solid(str(side), OAK, sec, -5.86, -3.04, end=True)
        f.close()

    def endwall(self, mesh, j):
        # Щипец строится в плоскости своего ребра, высоту задают плоскости кровли.
        a, b = self.corners2[[j, (j + 1) % 4]]
        u = unit(b - a)
        width = np.linalg.norm(b - a)
        p = Wall(mesh, f"gable{j}", np.r_[a, 0], np.r_[u, 0])
        prev, nxt = self.corners2[(j - 1) % 4], self.corners2[(j + 2) % 4]
        p.bind(
            0,
            width,
            [np.r_[unit((a - prev)[::-1]) * [-1, 1], 0], np.r_[unit((nxt - b)[::-1]) * [-1, 1], 0]],
        )
        p.slopes = p.ends
        z = self.topwall
        q = [np.array(x) for x in [(0, z), (width, z), (width, z + 17), (0, z + 17)]]
        for eq in self.equations:
            q = crop(q, np.r_[eq[:2] @ u, -1, eq[:2] @ a + eq[2]])
        shape = Polygon(q).simplify(0.000001)
        peak = shape.bounds[3]
        center = sum(pt[0] for pt in q if pt[1] > peak - 0.001) / sum(pt[1] > peak - 0.001 for pt in q)
        f = Frame(p, shape)
        # Пояс под скатами. Отдельная деталь на каждую наклонную кромку.
        inner = shape
        for i, e in enumerate(self.equations):
            line = np.r_[e[:2] @ u, -1, e[:2] @ a + e[2]]
            line[2] -= 0.148 * np.linalg.norm(line[:2])
            clipped = Polygon(crop(list(outline(inner)), line))
            cut = inner.difference(clipped)
            if cut.area > 1e-5:
                f.add(f"rafter{i}", cut, (1, line[0]))
            inner = clipped
        center = float(np.clip(center, inner.bounds[0] + 0.74, inner.bounds[2] - 0.74))
        roof = inner.bounds[3]
        assert roof - z > 1.46, (self.label, roof, z)
        vent = not self.stack and j in (0, 1)
        cap = min(z + 1.85, roof - 0.58)
        f.add("collar", inner.intersection(box(0, cap, width, cap + 0.14)))
        if roof - cap > 0.72:
            f.add("stem", inner.intersection(box(center - 0.077, cap + 0.14, center + 0.077, roof)), (0, 1))
        offset = (self.i % 3 - 1) * min(0.37, width * 0.044)
        x = center + offset if j == 0 else center - offset
        half = 0.36 + 0.045 * (self.i % 4) + (0.029 if self.i == 5 else 0)
        double = j == 0 and self.label == "Rod"
        if double:
            x, half = center, 0.765
        l, r = x - half, x + half
        bottom = z + 0.19
        t = cap - (0.285 if vent else 0)
        if double:
            f.beam("split", x - 0.075, x + 0.075, bottom, t, True)
            leaves = [(l, x - 0.075), (x + 0.075, r)]
        else:
            leaves = [(l, r)]
        for n, (left, right) in enumerate(leaves):
            f.beam(f"hatch{n}", left, right, bottom, t, mat=None)
        for i, y in enumerate((l - 0.148, r)):
            f.beam(f"jamb{i}", y, y + 0.148, z, cap, True)
        f.beam("seat", l, r, z, bottom)
        if vent:
            f.beam("lintel", l, r, t, t + 0.081)
            f.beam("smoke", l, r, t + 0.081, cap, mat=None)
            self.vent = (p.point(x, cap, 0), p.u, p.depth)
            start = len(mesh.faces)
            p.block(
                "dark",
                OAK,
                l - 0.006,
                r + 0.006,
                t + 0.075,
                cap + 0.006,
                0.00056 if mesh.lod == 2 else 0.143,
                None,
                tone=0.69,
            )
            self.shadows.append(slice(start, len(mesh.faces)))
        for leaf, (l, r) in enumerate(leaves):
            # Имена деталей задают фазу волокон, сохраняем у одинарных люков.
            suffix = f"{leaf}_" if double else ""
            if mesh.lod == 2:
                p.block(
                    f"hatch{suffix}",
                    OAK,
                    l - 0.005,
                    r + 0.005,
                    bottom - 0.005,
                    t + 0.005,
                    0.00055,
                    None,
                    grain=(0, 1),
                )
            else:
                p.block(
                    f"hatch{suffix}",
                    BOARD,
                    l - 0.004,
                    r + 0.004,
                    bottom - 0.004,
                    t + 0.004,
                    0.08,
                    0.134,
                    grain=(0, 1),
                    tone=0.71,
                )
                if mesh.lod == 0:
                    for n, (x0, x1) in enumerate(zip(np.linspace(l, r, 6), np.linspace(l, r, 6)[1:])):
                        p.block(
                            f"board{suffix}{n}",
                            BOARD,
                            x0 + 0.002,
                            x1 - 0.002,
                            bottom + 0.006,
                            t - 0.006,
                            0.015,
                            0.08,
                            grain=(0, 1),
                            bevel=0.004,
                        )
                    for n, height in enumerate((bottom + 0.09, t - 0.14)):
                        p.block(
                            f"bar{suffix}{n}",
                            OAK,
                            l + 0.02,
                            r - 0.02,
                            height,
                            height + 0.062,
                            -0.023,
                            0.015,
                        )
        l, r = leaves[0][0], leaves[-1][1]
        for side in (-1, 1):
            start = l - 0.148 if side < 0 else r + 0.148
            region = inner.intersection(box(start, z, start + side * width, cap))
            if region.area < 0.4:
                continue
            end = region.bounds[0 if side < 0 else 2]
            if double:
                f.brace(f"leg{side}", region, (start + side * 0.21, z), (start + side * 1.46, cap), 0.158)
            elif mesh.lod < 2 or self.i % 2 or region.bounds[2] - region.bounds[0] > 3.58:
                f.brace(
                    f"leg{side}", region, (start + side * 0.04, cap - 0.14), (end - side * 0.29, z), 0.147
                )
            if mesh.lod == 2 and region.bounds[2] - region.bounds[0] > 3.44:
                x = (region.bounds[0] + region.bounds[2]) * 0.5
                key = f"upright{side}"
                f.add(key, region.intersection(box(x - 0.075, z, x + 0.075, cap)), (0, 1))
                if f"leg{side}" in f.pieces:
                    f.cross(f"leg{side}", key)
            if mesh.lod != 2 and region.area > 2.65:
                name = f"rail{side}"
                f.add(name, region.intersection(box(0, z + 0.78, width, z + 0.91)))
                if f"leg{side}" in f.pieces:
                    f.cross(f"leg{side}", name)
        if (mesh.lod != 2 or roof - cap > (3.25 if self.single else 3.9)) and roof - cap > 1.74:
            count = max(1, int((roof - cap) / (3.91 if mesh.lod == 2 else 1.62)))
            for n in range(count):
                y = cap + (n + 1) * (roof - cap) / (count + 1)
                name = f"upper{n}"
                f.add(name, inner.intersection(box(0, y, width, y + 0.139)))
                f.cross("stem", name)
                if width > 7.5 and n == 0 and mesh.lod < 2:
                    for side in (-1, 1):
                        cell = inner.intersection(
                            box(center + side * 0.077, cap + 0.14, center + side * width, y)
                        )
                        if cell.area > 1.3:
                            f.brace(
                                f"strut{side}",
                                cell,
                                (center + side * 0.095, cap + 0.23),
                                (center + side * 1.08, y),
                                0.135,
                            )
        # Две наклонные линии пересекаются после округления до 10 нм.
        # Возвращаем тонкий остаток вдоль стропила тому же брусу.
        for bit in get_parts(f.shape.difference(union_all([g for g, _, _ in f.pieces.values()]))):
            if bit.area < 0.0001:
                key = max(f.pieces, key=lambda n: bit.boundary.intersection(f.pieces[n][0].boundary).length)
                part, grain, mat = f.pieces[key]
                f.pieces[key] = (part.union(bit), grain, mat)
        f.close()
        if mesh.lod == 2 and self.label == "Vine":
            # Запас у конькового стыка двух стропил за вершиной стойки.
            p.solid(
                "ridgeJoint",
                OAK,
                inner.buffer(0.096)
                .intersection(box(center - 0.125, roof - 0.18, center + 0.123, roof + 0.078))
                .convex_hull,
                0.011,
                None,
            )

    def cover(self, mesh):
        for i, (eq, q) in enumerate(self.slopes()):
            normal = unit(np.r_[-eq[:2], 1])
            u = unit(np.cross(Z, normal))
            v = unit(np.cross(normal, u))
            pts = np.array([np.r_[xy, xy @ eq[:2] + eq[2]] for xy in q])
            p = Plane(mesh, f"roof{i}", pts[0], u, v)
            outline2 = Polygon([[(pt - pts[0]) @ u, (pt - pts[0]) @ v] for pt in pts])
            p.solid("tile", self.roofmat, outline2, -0.083, 0.014)
            if mesh.lod == 2:
                continue
            for n, (a, b) in enumerate(zip(pts, np.roll(pts, -1, axis=0))):
                length = np.linalg.norm(b - a)
                along = unit(b - a)
                if min(a[2], b[2]) > self.topwall + 0.01:
                    if i == 0 or i == 1 and len(self.equations) == 3 and abs(along[2]) > 0.25:
                        # Сечение конька в плоскости поперёк линии скатов.
                        section = Plane(
                            mesh,
                            f"ridge{i}",
                            a,
                            unit(np.cross(along, Z)),
                            unit(np.cross(unit(np.cross(along, Z)), along)),
                        )
                        section.solid(
                            str(n),
                            self.roofmat,
                            Polygon(
                                [
                                    (-0.146, -0.094),
                                    (0.146, -0.094),
                                    (0.093, 0.099),
                                    (0, 0.164),
                                    (-0.093, 0.099),
                                ]
                            ),
                            -0.014,
                            length + 0.014,
                        )
                elif abs(a[2] - b[2]) > 0.12:
                    edge = Plane(mesh, f"verge{i}", a, along, normal)
                    edge.block(str(n), BOARD, 0, length, -0.123, 0.086, -0.041, 0.041, bevel=0.006)
                elif mesh.lod == 0:
                    count = round(length / 0.186)
                    for m in range(count):
                        at = a + (b - a) * ((m + 0.5) / count)
                        half = along * (length / count * 0.488)
                        lip = at + normal * 0.092
                        up = unit(np.cross(normal, along))
                        mesh.face(
                            f"tip{i}-{m}",
                            self.roofmat,
                            [
                                lip - half + up * 0.079,
                                lip - half,
                                lip - up * 0.026,
                                lip + half,
                                lip + half + up * 0.079,
                            ],
                            along,
                        )
                    for m in range(1, round(length / 0.77)):
                        tail = Plane(
                            mesh,
                            f"tail{i}",
                            a + along * length * m / round(length / 0.77),
                            along,
                            unit(np.cross(normal, along)),
                        )
                        tail.block(str(m), OAK, -0.052, 0.052, 0.022, 0.47, 0.008, 0.125, grain=(0, 1))
        if self.stack:
            self.chimney(mesh)

    def chimney(self, mesh):
        eq = self.equations[0]
        if self.eaves:
            q = np.array([-1.61, self.xy[2:, 1].mean() * 0.42])
        else:
            y = self.xy[2, 1] * (0.34 + 0.055 * (self.i % 3))
            q = np.array([self.m * y + 0.57, y])
        top = eq[:2] @ q + eq[2] + [1.52, 1.63, 1.41][(self.i // 2) % 3]
        p = Plane(mesh, "stack", right=X, up=Y)
        half = 0.235 + 0.012 * (self.i % 3)
        opening = box(*np.r_[q - 0.116, q + 0.116])
        shell = box(*np.r_[q - half, q + half]).difference(opening)
        self.stack_start = len(mesh.faces)
        p.solid("stack", LIME, shell, -top, -top + 2.35)
        self.stack_end = len(mesh.faces)
        self.chimney_top = top

    def colour(self, mat, points, wear):
        lime = mat == LIME
        wear[lime, :, 3] = self.age * 0.8 + 0.17 * wear[lime, :, 3]
        if self.stack:
            sl = slice(self.stack_start, self.stack_end)
            wear[sl, :, 1] = 0.78 * np.exp(-4.3 * (self.chimney_top + self.raise_by - points[sl, :, 2]))
        else:
            v, u, n = self.vent
            h = points[:, :, 2] - v[2] - self.raise_by
            sep = points - v
            wear[:, :, 1] = np.where(
                (abs(sep @ n) < 0.35) & (h > -0.22), np.exp(-(((sep @ u) / 0.68) ** 2) - abs(h) * 1.6), 0
            )
        for sl in self.shadows:
            wear[sl, :, 1] = 0.96

    def supports(self):
        # По оси прогона на косой стороне, полностью в границах участка.
        for y in (3.66, 8.85):
            front, rear = y - 0.19, y + 0.19
            a, b = self.r + self.k[1] * front, self.r + self.k[1] * rear
            yield y, Polygon([(a, front), (a - 0.32, front), (b - 0.32, rear), (b, rear)])

    def arcade(self, mesh, deck, runner):
        # Размеры F. Верх опор и запилы берутся с одной плоскости прогона.
        far = mesh.lod == 2
        k = self.k[1]
        plane = Plane(mesh, "arcade", (self.r, 0, 0), (k, 1, 0))
        plane.depth = -X
        if not mesh.lod:
            self.knees = []
        for i, (y, foot) in enumerate(self.supports()):
            deck.solid(f"foot{i}", OAK if far else STONE, foot, -0.32, 0.25)
            plane.block(
                f"post{i}",
                OAK,
                y - 0.13,
                y + 0.13,
                0.32,
                2.77 if far else 2.67,
                0.03,
                0.29,
                grain=(0, 1),
                bevel=0.007,
            )
            if far:
                continue
            for sign in (-1, 1):
                edge = y + sign * 0.13
                cell = box(edge, 0.32, y + sign * 1.33, 2.67)
                frame = Frame(plane, cell)
                grain = (0.79 * sign, 0.99)
                name = f"knee{i}_{sign}"
                brace = frame.brace(name, cell, (edge, 1.68), (edge + grain[0], 2.67), 0.185)
                plane.solid(name, OAK, brace, 0.064, 0.256, grain=grain, bevel=0.005)
                if not mesh.lod:
                    self.knees.append(brace)
        if far:
            return
        deck.solid("runner", OAK, runner, -2.96, -2.67, grain=(k, 1))
        # Наружная рейка закрывает торцы и зазор до настила.
        plane.block("edge", BOARD, -self.jet, self.xy[2, 1] - 0.006, 2.96, 3.015, 0.006, 0.086)
        # Уступ на конце поперечины опирается на верх прогона. У её плеча
        # тот же уклон, что у внутренней грани прогона, в обеих щеках.
        p = PassageJoists(mesh, self.k)
        r = self.r
        profile = Polygon(
            [
                (-r, 2.77),
                (r - 0.32, 2.77),
                (r - 0.32, 2.96),
                (r - 0.086, 2.96),
                (r - 0.086, 3.015),
                (-r, 3.015),
            ]
        )
        for i, y in enumerate(np.linspace(-self.jet + 0.026, 15.87, 19)):
            p.solid(f"joist{i}", OAK, profile, y - 0.026, y + 0.163, bevel=0.004)

    def passage(self, mesh):
        # Участок 129. Вырез плана отсекает три простенка, сохраняя
        # боковой поворот к дверям бондаря. Створки за пределами свеса.
        shell = Polygon(self.xy)
        piers = list(
            get_parts(shell.difference(Polygon((np.array(self.drive["cut"]) - self.origin) @ self.axes)))
        )
        assert len(piers) == 3
        mesh.part = "Drive"
        far = mesh.lod == 2
        deck = Plane(mesh, "deck", right=X, up=Y)
        strip = Polygon(
            [(self.r + self.k[1] * y + dx, y) for dx, y in [(-0.32, -1), (1, -1), (1, 20), (-0.32, 20)]]
        )
        runner = Polygon(self.corners2).intersection(strip)
        opening = box(self.entry_x - 0.47, -0.02, self.entry_x + 0.47, 0.34)
        for i, pier in enumerate(piers):
            wall = pier.difference(opening)
            if not far and wall.intersection(runner).area > 0.01:
                deck.solid(f"pier{i}", STONE, wall, -2.67, 1.56)
                start = len(mesh.faces)
                deck.solid(f"seat{i}", STONE, wall.difference(strip), -2.77, -2.67)
                # У верхнего ряда камня и его основания общая грань.
                mesh.faces[start:] = [f for f in mesh.faces[start:] if not np.allclose(f[2][:, 2], 2.67)]
            else:
                deck.solid(f"pier{i}", OAK if far else STONE, wall, -2.77, 1.56)
            if pier.intersection(opening).area > 0.001:
                plate = pier.intersection(opening)
                deck.solid("top", OAK, plate, -2.77, -2.305)
                deck.solid("step", OAK if far else STONE, plate, -0.155, 1.56)
                if far:
                    Plane(mesh, "door").block(
                        "gate", OAK, self.entry_x - 0.47, self.entry_x + 0.47, 0.155, 2.305, 0.003, None
                    )
        deck.solid(
            "ceiling", OAK if far else BOARD, Polygon(self.corners2), -3.04, -2.77 if far else -3.015
        )
        self.arcade(mesh, deck, runner)
        self.collider = [(pier, -1.56, 2.68) for pier in piers] + [(shell, 2.67, 5.75)]
        self.collider.extend((foot, -1.56, 2.68) for _, foot in self.supports())
        mesh.part = "Upper"
        self.openings(mesh, True)
        for j in (1, 2, 3):
            a, b = self.corners2[[j, (j + 1) % 4]]
            w = np.linalg.norm(b - a)
            p = Wall(mesh, f"arcade{j}", np.r_[a, 0], np.r_[unit(b - a), 0])
            c, d = self.corners2[(j - 1) % 4], self.corners2[(j + 2) % 4]
            p.bind(0, w, [np.r_[unit((a - c)[::-1]) * [-1, 1], 0], np.r_[unit((d - b)[::-1]) * [-1, 1], 0]])
            f = Frame(p, box(0, 3.04, w, 5.86))
            f.beam("toe", 0, w, 3.04, 3.22)
            f.beam("head", 0, w, 5.46, 5.66)
            f.beam("plate", 0, w, 5.66, 5.86)
            axes = np.linspace(0.1, w - 0.1, round(w / 3.2) + 1)
            for i, x in enumerate(axes):
                post(f, f"mast{i}", x - 0.1, 3.22, 5.46, 0.2)
            for i, (l, r) in enumerate(zip(axes, axes[1:])):
                if j == 2 and i == 0:
                    f.beam("shut", l + 0.49, l + 1.57, 4.14, 5.46, True, OAK if far else BOARD)
                    for n, t in enumerate([l + 0.33, l + 1.57]):
                        f.beam(f"jamb{n}", t, t + 0.16, 3.22, 5.46, True)
                    f.beam("sill", l + 0.49, l + 1.57, 3.98, 4.14)
                elif not far or i in (0, len(axes) - 2):
                    if i % 2:
                        l, r = r, l
                    sign = np.sign(r - l)
                    f.brace(
                        f"brace{i}",
                        box(l + 0.1 * sign, 3.22, r - 0.1 * sign, 5.46),
                        (l + sign * 0.25, 3.22),
                        (r - sign * 0.48, 5.46),
                    )
            f.close()
        p, a, b = self.face(mesh, False, True)
        p.block("plate", OAK, a, b, 5.66, 5.86, 0, None if far else 0.2)
        if not far:
            self.corners(mesh)

    def save_col(self, out):
        col = Mesh(0, "collision")
        xy = Plane(col, "col", right=X, up=Y)
        for i, (q, lo, hi) in enumerate(self.collider):
            xy.solid(str(i), OAK, q, -hi, -lo)
        # Отдельная косая коллизия сохраняет пространство под запилами.
        plane = Plane(col, "knee", (self.r, 0, 0), (self.k[1], 1, 0))
        plane.depth = -X
        for i, shape in enumerate(self.knees):
            plane.solid(str(i), OAK, shape, 0.064, 0.256)
        pts = np.array([face[2] for face in col.faces], dtype="f")
        np.save(out / (self.label + ".col.npy"), pts)

    def shell(self, mesh):
        if self.drive:
            self.rope = False
            self.passage(mesh)
        else:
            mesh.part = "Shop"
            self.openings(mesh, False)
            if not self.single:
                mesh.part = "Upper"
                self.openings(mesh, True)
                self.jetty(mesh)
            mesh.part = "Back"
            if self.single:
                p, a, b = self.face(mesh, True, False)
                base(p, a, b, 2.779 if mesh.lod == 2 else 2.77)
            else:
                self.yard(mesh)
            if self.label == "Vine":
                mesh.part = "Trellis"
                vine(mesh, self.face(mesh, True, False)[0])
            for side in [-1, 1]:
                mesh.part = "Left" if side < 0 else "Right"
                if mesh.lod == 2 and not self.early and not self.single:
                    self.far_side(mesh, side)
                elif self.single or self.early:
                    self.long_side(mesh, side)
                else:
                    self.side(mesh, side)
            if not self.single:
                if mesh.lod < 2:
                    self.corners(mesh)
                for rear in [False, True]:
                    p, a, b = self.face(mesh, rear, True)
                    p.block(
                        "plate",
                        OAK,
                        a,
                        b,
                        5.653 if mesh.lod == 2 else 5.66,
                        5.866 if mesh.lod == 2 else 5.86,
                        0.0006 if mesh.lod == 2 else 0,
                        None if mesh.lod == 2 else 0.2,
                    )
        if mesh.lod == 0 and self.label in ("Flax", "Chest"):
            # Узкая шпонка у внутреннего ребра задней угловой стойки.
            p, a, b = self.face(mesh, True, True)
            x = a + 0.2 if self.label == "Chest" else b - 0.2
            p.block("key", BOARD, x - 0.045, x + 0.045, 3.215, 5.465, 0.191, 0.221, grain=(0, 1))
        mesh.part = "Gable"
        for j in [1, 3] if self.eaves else [0, 2]:
            self.endwall(mesh, j)
        mesh.part = "Roof"
        self.cover(mesh)

    def assemble(self, out, kit, level):
        mesh = StreetMesh(level, self.row["id"])
        mesh.omit_hidden = True
        self.shadows = []
        self.shell(mesh)
        mesh.part = "Screen"
        self.screens(mesh)
        for entry in mesh.faces:
            pts = entry[2]
            # На всём поле с раскосом одна линейная шкала, в том числе в T-узлах.
            if entry[0] in ("Roof", "Gable"):
                pts[:, 2] += self.raise_by
            elif entry[0] not in ("Screen", "Trellis"):
                ref = 0.49 if self.single or self.early else 3.04
                pts[:, 2] += self.raise_by * np.clip((pts[:, 2] - ref) / (self.topwall - ref), 0, 1)
        path = out / f"{self.label}{level}.npz"
        mesh.save(path, self.colour)
        data = dict(np.load(path))
        leaves = data["mat"] == "Foliage"
        if leaves.any():
            # Ячейка 9 местного атласа, 238 × 227 пикселей. Один метр = 1024 px.
            uv = np.array([[265, 275], [503, 275], [503, 502], [265, 502]]) / 1024
            data["Metres"][leaves] = np.tile(
                uv[[0, 1, 2, 0, 2, 3]].reshape(2, 3, 2), (leaves.sum() // 2, 1, 1)
            )
        chunks = [data]
        for placement in self.fittings:
            name = placement["name"]
            mask = kit["part"] == name
            if not mask.any():
                assert level > 0, name
                continue
            piece = {k: v[mask] for k, v in kit.items()}
            piece["xyz"] = ((piece["xyz"] * [-1, -1, 1]) + placement["at"]).astype("f")
            piece["Piece"][:, :, 0] = np.minimum(piece["Piece"][:, :, 0], 1.23)
            if name in ("Straight", "Dutch", "Arch") and (self.single or self.early):
                z = piece["xyz"][:, :, 2]
                z += self.raise_by * np.clip((z - 0.49) / (self.topwall - 0.49), 0, 1)
            if name in ("TableLeg", "Stool", "Trestle"):
                xyz = piece["xyz"]
                feet = xyz[:, :, 2] < 0.01
                for x, y in np.unique(xyz[feet, :2], axis=0):
                    z = self.ground.height(self.origin + self.axes @ [x, y]) - self.sill
                    xyz[:, :, 2][feet & (xyz[:, :, 0] == x) & (xyz[:, :, 1] == y)] += z
                if level == 0:
                    placement["floor"] = round(float(xyz[:, :, 2].min()), 4)
            # После подгонки ног и двери сохраняем направление текстуры и метрический масштаб.
            if name in ("TableLeg", "Stool", "Trestle", "Straight", "Dutch", "Arch"):
                q = piece["xyz"].astype(float)
                v = piece["Metres"].astype(float)
                a = unit(q[:, 1] - q[:, 0])
                b = unit(np.cross(np.cross(a, q[:, 2] - q[:, 0]), a))
                u = unit(v[:, 1] - v[:, 0])
                w = u[:, ::-1] * [-1, 1]
                w *= np.sign(((v[:, 2] - v[:, 0]) * w).sum(1))[:, None]
                piece["Metres"] = (
                    v[:, :1] + (q - q[:, :1]) @ np.stack([a, b], 2) @ np.stack([u, w], 1)
                ).astype("f")
            piece["part"] = np.full(len(piece["part"]), "Details")
            if level < 2:
                piece["mat"] = np.where(np.isin(piece["mat"], [OAK, "Oak_Fresh"]), BOARD, piece["mat"])
            if self.label == "Vine":
                piece["mat"] = np.where(piece["mat"] == "Ashlar", STONE, piece["mat"])
            if level == 1:
                piece["mat"] = np.array(
                    [{"Iron": OAK, "Ashlar": STONE, "Oak_Fresh": BOARD}.get(x, x) for x in piece["mat"]]
                )
            chunks.append(piece)
        combined = {k: np.concatenate([chunk[k] for chunk in chunks]) for k in data}
        print(self.label, level, len(combined["mat"]), np.unique(combined["mat"]))
        np.savez(path, **combined)


def make(out, ids):
    if not (out / "kit0.npz").exists():
        parts.generate(out)
    kits = [dict(np.load(out / f"kit{i}.npz")) for i in range(3)]
    houses = [House(i) for i in ids]
    ground = Model(out / "Ochsengasse.glb").floor("COL_Ochsengasse")
    for h in houses:
        h.ground = ground
        h.next_to_cooper(out)
        h.add_parts()
        np.save(out / (h.label + ".npy"), h.xy)
        for level in range(3):
            h.assemble(out, kits[level], level)
        if h.drive:
            h.save_col(out)
        (out / (h.label + ".json")).write_text(json.dumps(h.row, indent=2))
        (out / (h.label + ".pose")).write_text(json.dumps(h.world))


if __name__ == "__main__":
    make(Path(sys.argv[1]), [int(i) for i in sys.argv[2:]])
