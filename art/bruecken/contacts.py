"""Пересечения тел сохранённой сцены. Касание без перекрытия считается контактом."""
from functools import cached_property
import json
from pathlib import Path
import numpy as np

EPS = 1e-5   # м, выше погрешности координат Blender


def directions(rows):
    norms = np.linalg.norm(rows, axis=1)
    valid = norms > 1e-10
    return rows[valid] / norms[valid, None]


class Cell:
    def __init__(self, points, faces):
        self.p = points
        self.low = points.min(0)
        self.high = points.max(0)
        self.faces = faces

    @cached_property
    def edges(self):
        edges = {tuple(sorted((i, j))) for face in self.faces
                 for i, j in zip(face, face[1:] + face[:1])}
        v = self.p[np.array(list(edges))]
        return directions(v[:, 1] - v[:, 0])

    @cached_property
    def normals(self):
        # У многогранника под скошенным углом первые три точки грани могут лежать на прямой.
        faces = [self.p[face] - self.p[face[0]] for face in self.faces]
        normals = directions(np.array([np.cross(f, np.roll(f, 1, axis=0)).sum(0) for f in faces]))
        assert len(normals)==len(self.faces)
        # По каждую сторону плоскости грани не должно быть одновременно ненулевого объёма.
        projections = self.p @ normals.T
        offsets = np.array([projections[f[0], i] for i,f in enumerate(self.faces)])
        assert (np.minimum(projections.max(0)-offsets, offsets-projections.min(0)) < EPS).all()
        return normals


class Solid(Cell):
    def __init__(self, name, data):
        super().__init__(np.array(data['v']), data['f'])
        self.name = name
        self.role = data['role']
        self.tri = np.array(data['tri'])

    @cached_property
    def cells(self):
        # Единственный вогнутый профиль у щёк и заполнения над дугой.
        if 'Haunch' not in self.name and not self.name.startswith(('Sister','Heel')):
            return [self]
        n = len(self.p) // 2
        faces = [[0, 1, 2], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]]
        caps = self.tri[self.tri.max(1) < n]
        assert len(caps) == n - 2
        return [Cell(self.p[np.r_[t, t+n]], faces) for t in caps]


def scenes(path):
    raw = json.loads(Path(path).read_text())
    return {scene[:2]: {n: Solid(n, data) for n, data in items.items()} for scene, items in raw.items()}


def depth(a, b):
    """Перекрытие выпуклых тел по теореме о разделяющей оси, 0 при зазоре или касании."""
    if np.min(np.minimum(a.high, b.high) - np.maximum(a.low, b.low)) <= EPS:
        return 0.
    axes = np.vstack([a.normals, b.normals])
    least = np.inf
    for step in (0, 1):
        if step:
            axes = directions(np.cross(a.edges[:, None], b.edges).reshape(-1, 3))
            if not len(axes):
                continue
        pa, pb = a.p @ axes.T, b.p @ axes.T
        d = min((pa.max(0) - pb.min(0)).min(), (pb.max(0) - pa.min(0)).min())
        if d <= EPS:
            return 0.
        least = min(least, d)
    return least


def intersections(items):
    """Перебор пар в сцене с отсевом по параллельным осям габаритам, затем точная проверка."""
    solids = list(items.values())
    low = np.array([s.low for s in solids])
    high = np.array([s.high for s in solids])
    hits = {}
    for i, a in enumerate(solids):
        mask = np.minimum(high[:i], a.high) - np.maximum(low[:i], a.low)
        for j in np.flatnonzero(mask.min(1) > EPS):
            b = solids[j]
            d = max(depth(u, v) for u in a.cells for v in b.cells)
            if d > EPS:
                hits[tuple(sorted([a.name, b.name]))] = d
    return hits


def first_hit(items, start, end):
    """Первое препятствие на отрезке к детали. Касание в самой цели не преграждает вид."""
    origin = np.array(start)
    ray = np.array(end) - origin
    low, high = np.minimum(origin, end), np.maximum(origin, end)
    candidates = [s for s in items.values() if (s.low <= high).all() and (s.high >= low).all()]
    if not candidates:
        return None
    abc = np.concatenate([s.p[s.tri] for s in candidates])
    a, b, c = abc.transpose((1, 0, 2))
    edge, side = b-a, c-a
    cross = np.cross(ray, side)
    def dot(i, j):
        return np.einsum('ij,ij->i', i, j)
    det = dot(edge, cross)
    inv = np.divide(1., det, out=np.zeros_like(det), where=abs(det)>1e-10)
    r = origin - a
    q = np.cross(r, edge)
    u, v, t = dot(cross, r)*inv, (q @ ray)*inv, dot(q, side)*inv
    valid = (u >= -EPS) & (v >= -EPS) & (u+v <= 1+EPS) & (t > EPS) & (t < 1-EPS)
    if not valid.any():
        return None
    index = np.argmin(np.where(valid, t, np.inf))
    sizes = np.cumsum([len(s.tri) for s in candidates])
    return candidates[np.searchsorted(sizes, index+1)].name


if __name__ == '__main__':
    import sys
    for key, items in scenes(sys.argv[1]).items():
        if key in ['01', '02', '03', '04', '08', '09', '10']:
            hits = intersections(items)
            print(key, len(hits))
            for pair, amount in sorted(hits.items()):
                print(*pair, f'{1000*amount:.2f} mm')
