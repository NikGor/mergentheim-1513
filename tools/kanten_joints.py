"""Живая кромка фахверка для tools/kanten.py: только NumPy, работает с Soup до фаски.

Дерево растёт на обмазку на переменную величину, край обмазки отходит вместе с ним, поэтому щели нет
и лицо бруса остаётся в своей плоскости. На концах отрезков сдвиг равен нулю: врубки и углы полей
не меняются. Поясу обмазки в UV2 записано расстояние до дерева (x: -1 у кромки, -2 в глубине поля) и метры вдоль
кромки (y), по ним surface.gdshader рисует неровные пятна и отставшую известь.
"""
import math
from collections import defaultdict

import numpy as np

# Дерево растёт на обмазку, край обмазки отходит с ним: пояс начинается ровно у новой кромки.
TIMBER = ("Oak_Old", "Oak_Fresh", "Silver", "Lime")
# Ступени расхода: шаг точек на лице (+Z дома), шаг на прочих стенах (None: только разметка),
# самая короткая кромка, которой даётся волна. Берётся первая ступень, что влезает в бюджет.
TIERS = ((0.3, 0.7, 0.35), (0.3, None, 0.35), (0.5, None, 0.35), (0.8, None, 0.8))
# accept.py ищет торец раскоса в 9 мм от его крайней точки: волна больше этого принимается за торец.
BRACE = 0.007


def hashed(i, seed):
    x = math.sin(i * 127.1 + seed * 311.7) * 43758.5453
    return x - math.floor(x)


def noise(u, seed, cell):
    i = math.floor(u / cell)
    f = u / cell - i
    f = f * f * (3 - 2 * f)
    return hashed(i, seed) * (1 - f) + hashed(i + 1, seed) * f


def key(p):
    return tuple(int(v) for v in np.round(p * 2e4))


def faces(soup):
    P = soup.a["POSITION"]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    size = np.linalg.norm(n, axis=1)
    n /= np.maximum(size, 1e-12)[:, None]
    n[size < 1e-9] = 0
    return n


def panels(P, lime, n):
    """Нормаль крупнейшей грани связного куска обмазки для каждого его треугольника."""
    parent = {}

    def root(k):
        while parent.setdefault(k, k) != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    ids = np.nonzero(lime)[0]
    keys = [[key(P[t, i]) for i in range(3)] for t in ids]
    for a, b, c in keys:
        top = root(a)
        parent[root(b)] = top
        parent[root(c)] = top
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    best = {}
    for t, k in zip(ids, keys):
        r = root(k[0])
        if r not in best or area[t] > area[best[r]]:
            best[r] = t
    out = np.zeros((len(P), 3))
    for t, k in zip(ids, keys):
        out[t] = n[best[root(k[0])]]
    return out


def lime_pieces(soup):
    """Связные куски обмазки: списки номеров треугольников."""
    P = soup.a["POSITION"]
    parent = {}

    def root(k):
        while parent.setdefault(k, k) != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    lime = [t for t in range(len(soup.prim)) if soup.material[soup.prim[t]] == "Lime"]
    for t in lime:
        a, b, c = (key(P[t, i]) for i in range(3))
        top = root(a)
        parent[root(b)] = top
        parent[root(c)] = top
    out = defaultdict(list)
    for t in lime:
        out[root(key(P[t, 0]))].append(t)
    return list(out.values())


def outline(P, front):
    """Вершины выпуклого лица по кругу или None."""
    points, half = {}, set()
    for t in front:
        k = [key(P[t, i]) for i in range(3)]
        for i in range(3):
            points[k[i]] = P[t, i].copy()
            half.add((k[i], k[(i + 1) % 3]))
    follow = dict((a, b) for a, b in half if (b, a) not in half)
    if len(follow) != len(points):
        return None
    loop = [next(iter(follow))]
    while follow[loop[-1]] != loop[0] and len(loop) < len(follow):
        loop.append(follow[loop[-1]])
    return [(k, points[k]) for k in loop] if len(loop) == len(follow) else None


def inset(soup):
    """У полей с крутым откосом (дом «Вол») пояса нет: лицо отходит от бруса на 3 см, откос ложится поясом.

    Двигаются только вершины самого поля: лицо в своей плоскости, край откоса вперёд. Треугольников не прибавляется.
    Вернуть число полей и долю пояса, спрятанную под брусом, для каждой вершины его края (отрицательную).
    """
    P = soup.a["POSITION"]
    lime = np.array([soup.material[i] == "Lime" for i in soup.prim])
    n = faces(soup)
    face = panels(P, lime, n)
    along = np.abs((n * face).sum(1))
    uv, normal, tangent = soup.a.get("TEXCOORD_0"), soup.a.get("NORMAL"), soup.a.get("TANGENT")
    done, hidden = 0, {}
    for tris in lime_pieces(soup):
        m = face[tris[0]]
        front = [t for t in tris if along[t] > 0.9995]
        side = [t for t in tris if along[t] <= 0.9995]
        if abs(m[1]) >= 0.3 or not side or any(along[t] > 0.9 for t in side):
            continue
        loop = outline(P, front)
        if not loop:
            continue
        keys = {k for k, _ in loop}
        ref = loop[0][1]
        behind = [(ref - P[t, i]) @ m for t in side for i in range(3) if key(P[t, i]) not in keys]
        # Только неглубокий откос поля: окна и ниши в обмазке сюда не попадают.
        if not behind or min(behind) < 0.003 or max(behind) > 0.03:
            continue
        points = [p for _, p in loop]
        edges = [points[(i + 1) % len(points)] - p for i, p in enumerate(points)]
        area = sum(np.linalg.norm(np.cross(P[t, 1] - P[t, 0], P[t, 2] - P[t, 0])) for t in front) / 2
        depth = min(0.03, 0.6 * area / sum(np.linalg.norm(e) for e in edges))
        if depth < 0.022:
            continue
        inward = [np.cross(m, e / np.linalg.norm(e)) for e in edges]
        moved = {}
        for i, (k, p) in enumerate(loop):
            a, b = inward[i - 1], inward[i]
            turn = np.cross(edges[i - 1], edges[i]) @ m
            if turn < -1e-6 or 1 + a @ b < 0.03:
                moved = None
                break
            moved[k] = p + (a + b) * depth / (1 + a @ b)
        # Ни одна сторона не должна вывернуться: у раскоса углы острые.
        if not moved or any((moved[loop[(i + 1) % len(loop)][0]] - moved[k]) @ edges[i] <= 0 for i, (k, _) in enumerate(loop)):
            continue
        done += 1
        # Откос мельчает до 6 мм: иначе поле у бруса проваливается ступенью глубже 15 мм.
        # Край под брусом расходится на 5 мм, иначе под острым углом снизу виден просвет.
        centre = np.mean(points, axis=0)
        for t in side:
            for i in range(3):
                k = key(P[t, i])
                if k not in keys:
                    away = P[t, i] - centre
                    away = away - m * (away @ m)
                    moved[k] = P[t, i] + m * max(0.0, (ref - P[t, i]) @ m - 0.006) + away * 0.005 / np.linalg.norm(away)
                    # Кайма считается от прежнего края лица: дальше него поле закрыто брусом.
                    flat = moved[k] - m * ((moved[k] - ref) @ m)
                    gap = min(np.linalg.norm(flat - a - e * min(1.0, max(0.0, (flat - a) @ e / (e @ e))))
                              for a, e in zip(points, edges))
                    hidden[key(moved[k])] = -min(0.45, gap / depth)
        # Одна развёртка на лицо и откос: кирпич под побелкой не тянется и не рвётся.
        if uv is not None:
            A = np.array([np.append(P[t, i], 1.0) for t in front for i in range(3)])
            B = np.array([uv[t, i] for t in front for i in range(3)])
            mean = A.mean(0)
            mean[3] = 0
            solve = np.linalg.lstsq(A - mean, B, rcond=1e-8)[0]
        for t in tris:
            for i in range(3):
                k = key(P[t, i])
                if k in moved:
                    P[t, i] = moved[k]
                if uv is not None and (k in moved or t in side):
                    flat = P[t, i] - m * ((P[t, i] - ref) @ m)
                    uv[t, i] = (np.append(flat, 1.0) - mean) @ solve
        for t in side:
            new = np.cross(P[t, 1] - P[t, 0], P[t, 2] - P[t, 0])
            size = np.linalg.norm(new)
            if size < 1e-9:
                continue
            new /= size
            if normal is not None:
                normal[t] = new
            if tangent is not None:
                v = tangent[front[0], 0, :3] - new * (tangent[front[0], 0, :3] @ new)
                if np.linalg.norm(v) > 1e-4:
                    tangent[t, :, :3] = v / np.linalg.norm(v)
                    tangent[t, :, 3] = tangent[front[0], 0, 3]
    return done, hidden


def rim(soup, n, hidden):
    """Пояс обмазки: UV2.x -1 у дерева, -2 в глубине поля, UV2.y метры вдоль кромки; вернуть кромки у дерева."""
    P = soup.a["POSITION"]
    lime = np.array([soup.material[i] == "Lime" for i in soup.prim])
    axis = np.where(np.abs(n[:, 0]) > np.abs(n[:, 2]), 0, 2)
    # Плоскость поля берётся у самой крупной грани его куска: стены бывают скошены на несколько градусов.
    face = panels(P, lime, n)
    along = np.abs((n * face).sum(1))
    upright = np.abs(face[:, 1]) < 0.3
    flat = lime & upright & (along > 0.9995)
    band = lime & upright & (along > 0.9) & ~flat
    # Стены бывают чуть скошены, поэтому сдвиг идёт по плоскости своего поля, а не по осям.
    plane = {key(P[t, i]): n[t] for t in np.nonzero(flat)[0] for i in range(3)}
    inner = set(plane)
    marked = set()
    segments = []
    u = soup.a["TEXCOORD_1"]
    for t in np.nonzero(band)[0]:
        deep = [key(P[t, i]) in inner for i in range(3)]
        if not any(deep):
            continue
        # Кромка треугольника: ребро между двумя вершинами одного рода.
        same = [i for i in range(3) if deep[i] == (sum(deep) >= 2)]
        if len(same) != 2:
            same = max(((0, 1), (1, 2), (2, 0)), key=lambda e: np.linalg.norm(P[t, e[1]] - P[t, e[0]]))
        line = P[t, same[1]] - P[t, same[0]]
        line /= max(np.linalg.norm(line), 1e-12)
        if line[np.argmax(np.abs(line))] < 0:
            line = -line
        # Своё зерно на каждую прямую, чтобы соседние стойки не рвались одинаково.
        outer = P[t, deep.index(False) if False in deep else 0]
        cell = np.round((outer - line * (outer @ line)) * 50)
        start = 18.0 + 13.0 * hashed(float(cell @ (31, 17, 1)), 5.0)
        for i in range(3):
            # UV2.y не меньше 2: шейдер читает там номера брусьев только в пределах ниже нуля.
            u[t, i] = (-2.0 if deep[i] else -1.0 - hidden.get(key(P[t, i]), 0.0), start + P[t, i] @ line)
            if deep[i]:
                marked.add(key(P[t, i]))
        if sum(deep) != 1:
            continue
        a, b = [P[t, i] for i in range(3) if not deep[i]]
        c = P[t, deep.index(True)]
        d = b - a
        length = np.linalg.norm(d)
        if length < 0.35:
            continue
        d /= length
        m = c - a
        face = plane[key(c)]
        m -= face * (m @ face)
        m -= d * (m @ d)
        if np.linalg.norm(m) < 1e-4:
            continue
        street = axis[t] == 2 and n[t, 2] > 0
        segments.append((a.copy(), d, length, m / np.linalg.norm(m), int(axis[t]), bool(street)))
    for t in np.nonzero(flat)[0]:
        for i in range(3):
            if key(P[t, i]) in marked:
                u[t, i] = (-2.0, u[t, i, 1])
    return segments


def offsets(segments, amount, step, back):
    """Точки на кромке и их сдвиг в плоскости стены, в сторону обмазки."""
    out = []
    for a, d, length, m, axis, street in segments:
        count = max(2, int(math.ceil(length / (step if street else back))))
        rows = []
        limit = min(amount, BRACE) if 0.2 <= abs(d[1]) < 0.98 else amount
        # Одно зерно на прямую: соседние поля одного бруса продолжают одну линию.
        line = (a @ m) * 53.0 + axis * 7.0
        for k in range(count + 1):
            u = length * k / count
            p = a + d * u
            world = p @ np.abs(d)
            taper = min(1.0, min(u, length - u) / 0.2)
            taper = taper * taper * (3 - 2 * taper)
            f = 0.75 * noise(world, line, 0.55) + 0.25 * noise(world, line + 19.0, 0.21)
            rows.append((u, limit * min(1.0, max(0.0, f * 1.5 - 0.2)) * taper))
        out.append((a, d, length, m, axis, rows))
    return out


def splits(soup, lines):
    """Для каждого ребра дерева вдоль кромки: куда вставить точки и на сколько их сдвинуть."""
    P = soup.a["POSITION"]
    timber = [t for t in range(len(soup.prim)) if soup.material[soup.prim[t]] in TIMBER]
    edges = {}
    users = defaultdict(list)
    for t in timber:
        for i in range(3):
            p, q = P[t, i], P[t, (i + 1) % 3]
            a, b = key(p), key(q)
            if a != b:
                edges.setdefault((min(a, b), max(a, b)), (p, q) if a < b else (q, p))
                users[(min(a, b), max(a, b))].append(t)
    out = {}
    if not edges:
        return out
    names = list(edges)
    wood = np.array([any(soup.material[soup.prim[t]] != "Lime" for t in users[k]) for k in names])
    E = np.array([edges[k] for k in names])
    length = np.linalg.norm(E[:, 1] - E[:, 0], axis=1)
    D = (E[:, 1] - E[:, 0]) / np.maximum(length, 1e-12)[:, None]
    for a, d, size, m, axis, rows in lines:
        # Ребро параллельно кромке, лежит на ней и не дальше 12 мм по глубине стены.
        rel = E[:, 0] - a
        depth = np.abs(rel[:, axis]) < 0.012
        rel[:, axis] = 0
        flat = D.copy()
        flat[:, axis] = 0
        side = rel - np.outer(rel @ d, d)
        off = np.linalg.norm(side, axis=1)
        hit = depth & (np.abs(flat @ d) > 0.9995) & (off < 0.005)
        # Кромка обмазки уходит только вместе с деревом на том же ребре, иначе остаётся щель.
        spans = []
        for j in np.nonzero(hit & wood & (off < 0.0015))[0]:
            spans.append(sorted(((E[j, 0] - a) @ d, (E[j, 1] - a) @ d)))
        kept = []
        for k, (u, shift) in enumerate(rows):
            low, high = rows[max(k - 1, 0)][0], rows[min(k + 1, len(rows) - 1)][0]
            covered = any(s0 <= low + 0.002 and s1 >= high - 0.002 for s0, s1 in spans)
            kept.append((u, shift if covered else 0.0))
        rows = kept
        for j in np.nonzero(hit)[0]:
            p, q = E[j]
            start = (p - a) @ d
            sign = 1.0 if D[j] @ d > 0 else -1.0
            for u, shift in rows:
                s = (u - start) * sign / length[j]
                if 0.002 < s < 0.998:
                    found = out.setdefault(names[j], {})
                    k = int(round(s * 4000))
                    if k not in found or shift > np.linalg.norm(found[k][1]):
                        found[k] = (s, m * shift)
    return out


def rebuild(soup, cuts):
    P = soup.a["POSITION"]
    moved = {}
    for (a, b), found in cuts.items():
        for s, delta in found.values():
            moved[(a, b, round(s, 3))] = delta
    pieces = {k: [] for k in soup.a}
    prims = []
    start = 0
    total = len(soup.prim)
    for t in range(total + 1):
        ring = []
        sides = 0
        if t < total and soup.material[soup.prim[t]] in TIMBER:
            for i in range(3):
                j = (i + 1) % 3
                a, b = key(P[t, i]), key(P[t, j])
                w = np.zeros(3)
                w[i] = 1
                ring.append((w, None, i))
                found = cuts.get((min(a, b), max(a, b)))
                if not found:
                    continue
                sides += 1
                for s, delta in sorted(found.values(), key=lambda x: x[0], reverse=a > b):
                    u = s if a < b else 1 - s
                    w = np.zeros(3)
                    w[i], w[j] = 1 - u, u
                    ring.append((w, delta, None))
        if t < total and not sides:
            continue
        for k in pieces:
            pieces[k].append(soup.a[k][start:t])
        prims.extend(soup.prim[start:t].tolist())
        start = t + 1
        if t == total:
            break
        if sides == 1:
            # Веер из угла напротив разрезанной стороны: без новой вершины внутри.
            first = next(n for n in range(len(ring)) if ring[n][2] is None)
            while ring[first - 1][2] is None:
                first -= 1
            left = ring[first - 1][2]
            apex = next(n for n in range(len(ring)) if ring[n][2] == (left + 2) % 3)
            order = ring[apex + 1:] + ring[:apex]
            tris = [(ring[apex], order[n], order[n + 1]) for n in range(len(order) - 1)]
        else:
            centre = (np.full(3, 1 / 3), None, None)
            tris = [(centre, ring[n], ring[(n + 1) % len(ring)]) for n in range(len(ring))]
        for tri in tris:
            W = np.array([c[0] for c in tri])
            for k in pieces:
                values = W @ soup.a[k][t]
                if k in ("NORMAL", "TANGENT"):
                    values = soup.a[k][t].copy()
                if k == "POSITION":
                    for n, c in enumerate(tri):
                        if c[1] is not None:
                            values[n] = values[n] + c[1]
                pieces[k].append(values[None])
            prims.append(soup.prim[t])
    soup.a = {k: np.concatenate(v) for k, v in pieces.items()}
    soup.prim = np.array(prims)


def overhang(year):
    """Наибольший заход по году сруба: дом 1505 года ровнее дома 1450-го."""
    if not year:
        return 0.012
    return 0.008 + 0.004 * min(1.0, max(0.0, (1505 - year) / 55))


def apply(soup, amount, tier=TIERS[0]):
    """amount: наибольший заход дерева на обмазку, м. Ноль оставляет только разметку пояса."""
    if "TEXCOORD_1" not in soup.a:
        return {}
    widened, hidden = inset(soup)
    segments = rim(soup, faces(soup), hidden)
    report = dict(rim_segments=len(segments), inset_panels=widened, before=len(soup.prim))
    if amount > 0:
        step, back, shortest = tier
        chosen = [s for s in segments if s[2] >= shortest and (s[5] or back)]
        cuts = splits(soup, offsets(chosen, amount, step, back))
        report["edges_split"] = len(cuts)
        rebuild(soup, cuts)
    report["after"] = len(soup.prim)
    return report
