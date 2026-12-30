"""Дворовой выезд. Метры плана (X, Z, h) → локальные метры Blender, фасад на восток."""

from form import *

sys.path[:0] = [str(i.ROOT / "tools"), str(i.ROOT / "art/stadtmodell")]
from stadtaufbau.geometry import Model

ROW = json.loads((HERE.parent / "city.json").read_text())["items"][1]
OX, OZ, OH = ROW["origin"]
LABEL = ROW["asset"]
STONE = "Limestone"
OAK = "Oak_Old"
FRESH = "Oak_Fresh"
BOARD = "Board"
METAL = "Iron"
EARTH = "Earth"
X = np.array([1.0, 0.0, 0.0])
Z = np.array([0.0, 1.0, 0.0])
RANDOM = random.Random(1513)
DUST = (0.0, 0.0, 0.0, 0.0)
rand = RANDOM.uniform


def grade(x):
    return GROUND + 0.0089 * np.maximum(0.0, x - 29.75)


def local(p):
    # При переводе в правую систему меняется обход.
    return (p[:, ::-1, [1, 0, 2]] - [OZ, OX, 0]) * [-1, -1, 1]


def norm(d):
    return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1.0e-10)


def exposure(part, t, n):
    """Доступ косого дождя к грани. У стены и под стрехой дольше держится бурое ядро."""
    up = n[:, 2, None]
    h = t[:, :, 2]
    if part == "Trough":
        # Верх сохнет на солнце, внутри и у мокрых подкладок дуб остаётся бурым.
        rain = 0.79 + 0.15 * n[:, 1, None] - 0.28 * np.clip((0.42 - h) / 0.31, 0, 1)
    elif part == "Gallery":
        depth = (t[:, :, :2] - plan(0, 0)) @ i.V
        outward = (n[:, :2] @ i.V)[:, None]
        open_air = np.clip((depth - 0.35) / 1.24, 0, 1)
        wind = np.clip(0.52 + 0.4 * outward, 0, 1)
        rain = open_air * (wind + 0.28 * np.clip(depth - 1.65, 0, 1))
    elif part in ("Shed", "Tether") or (part == "Yard" and t[:, :, 1].mean() < 35):
        wind = np.sign(t[:, :, 1] - RIDGE) * n[:, 1, None]
        rain = (0.47 + 0.38 * wind) * np.clip((3.35 - h) / 1.1, 0.27, 1)
    else:
        rain = 0.72 + 0.17 * n[:, 0, None]
    return np.clip(0.18 + 0.85 * rain + 0.47 * up, 0.07, 1.0)


def strip(a, b):
    return np.array([[j, k, l] for j, k, l in ((a[0], a[1], b[1]), (a[0], b[1], b[0]))])


def block(a, b, w, h, flat=False):
    a, b = np.array(a), np.array(b)
    d = norm(b - a)
    s = norm(np.cross(d, UP)) if abs(d[2]) < 0.99999 else X
    t = UP if flat else np.cross(s, d)
    return np.array(
        [p + s * j * w / 2 + t * k * h / 2 for p in (a, b) for j, k in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    )[FACES]


class Mesh:
    def __init__(self, lod):
        self.lod = lod
        self.buf = defaultdict(list)

    def put(self, part, mat, t, axis=X, tone=1.0, wear=DUST, uv=None, piece=None):
        t = np.asarray(t, dtype=float)
        normals = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        ok = np.linalg.norm(normals, axis=1) > 1.0e-8
        n = norm(normals)
        if uv is None:
            grain = norm(np.array(axis))
            across = np.cross(n, grain)
            end = np.linalg.norm(across, axis=1) < 0.25
            ref = UP if abs(grain[2]) < 0.9 else X
            across[end] = np.cross(n[end], ref)
            v = norm(across)
            u = np.cross(v, n)
            uv = np.stack([(a[:, None] * t).sum(2) for a in (u, v)], 2)
            offset = rand(0.002, 0.998)
            piece = np.empty_like(uv)
            piece[:, :, 0] = np.clip(tone, 0.69, 1.23)
            piece[:, :, 1] = offset + 2
            if mat in (BOARD, OAK, FRESH):
                piece[end, :, 1] += 2
            if mat in (OAK, FRESH) and part in ("Gallery", "Shed", "Tether", "Yard", "Trough"):
                # V₂ 6/8 отмечает открытый дуб. У готовой утвари разметка своя.
                piece[:, :, 1] += 4
                wear = np.broadcast_to(wear, (*t.shape[:2], 4)).copy()
                wear[:, :, 3] = exposure(part, t, n) * (0.32 if mat == FRESH else 1.0)
                if part == "Trough":
                    wear[:, :, 3] *= np.where(wear[:, :, 2] > 0.8, 0.23, 1.0)
                wet = np.clip((grade(t[:, :, 0]) + 0.62 - t[:, :, 2]) * 0.96, 0, 0.7)
                wear[:, :, 2] = np.maximum(wear[:, :, 2], wet)
        if piece is None:
            piece = np.zeros_like(uv)
        if self.lod == 1:
            mat = {FRESH: OAK, STONE: EARTH, METAL: OAK}.get(mat, mat)
        if self.lod == 2 and mat not in ("Shingle", BOARD, EARTH):
            mat = OAK
        data = dict(
            xyz=local(t),
            Metres=uv[:, ::-1],
            Piece=piece[:, ::-1],
            Wear=np.broadcast_to(wear, (*t.shape[:2], 4))[:, ::-1],
            mat=np.full(len(t), mat),
            part=np.full(len(t), part),
        )
        for k, a in data.items():
            self.buf[k].append(a[ok])

    def beam(self, part, mat, a, b, w, h, tone=1.0, wear=DUST, flat=False):
        self.put(part, mat, block(a, b, w, h, flat), np.subtract(b, a), tone, wear)

    def library(self, name, x, z, y, angle, scale=1.0):
        # Повторно используем готовый инвентарь с его разметкой и ориентацией волокон.
        model = Model(CITY / (name + ".glb"))
        node = next(k for k in model.nodes if k.endswith("LOD" + str(self.lod)))
        c, s = m.cos(angle), m.sin(angle)
        for b in model.batches(node):
            f = model.array(b["indices"]).reshape(-1, 3)[:, ::-1]

            def attr(key):
                k = b["attributes"][key]
                a = model.array(k)
                if model.data["accessors"][k].get("normalized"):
                    a = a.astype(float) / np.iinfo(a.dtype).max
                return a[f].astype(float)

            t = attr("POSITION")[:, :, [0, 2, 1]] * scale
            t[:, :, :2] = t[:, :, :2] @ np.array([[c, s], [-s, c]]) + [x, z]
            t[:, :, 2] += y
            if name == "gear_wagon":
                t[:, :, 2] += grade(t[:, :, 0]) - grade(x)
            uv = attr("TEXCOORD_0")
            uv[:, :, 1] = 1 - uv[:, :, 1]
            piece = None
            if "TEXCOORD_1" in b["attributes"]:
                piece = attr("TEXCOORD_1")
                piece[:, :, 1] = 1 - piece[:, :, 1]
            mat = model.data["materials"][b["material"]]["name"][4:]
            self.put(
                "Gear" if name == "gear_wagon" else "Garden", mat, t, wear=attr("COLOR_0"), uv=uv, piece=piece
            )

    def save(self):
        data = {k: np.concatenate(v) for k, v in self.buf.items()}
        # Два прясла ограды имеют одну угловую стойку. После булевых выборок
        # концы тонких треугольников иногда совпадают при записи в float32.
        p = data["xyz"].astype(np.float32)
        _, idx = np.unique(p.reshape(-1, 3), axis=0, return_inverse=True)
        f = np.sort(idx.reshape(-1, 3), axis=1)
        _, first = np.unique(f, axis=0, return_index=True)
        keep = np.sort(first[np.diff(f[first], axis=1).min(1) > 0])
        data = {k: v[keep] for k, v in data.items()}
        for k in ("xyz", "Metres", "Piece", "Wear"):
            assert np.isfinite(data[k]).all(), k
        print(
            "LOD",
            self.lod,
            len(data["xyz"]),
            np.unique(data["mat"]),
            np.unique(data["part"], return_counts=True),
        )
        np.savez(W / (LABEL + ("_" + str(self.lod) if self.lod else "") + ".npz"), **data)
