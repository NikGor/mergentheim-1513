"""Двор 1501 года. Сборка игровых уровней после выборок в Gallery1501."""

from surface import *
from ground import ground, garden, collision
from equipment import furnishings


def boards(mesh, points, axis):
    # Нога снимает стружку с середины наружной кромки, плечи в гнёздах остаются.
    p = np.asarray(points)
    rim = [0, 0.18, 0.29, 0.43, 0.57, 0.72, 0.83, 1.0]
    wear = rand(0.008, 0.015)
    patches = []
    for a, b in zip(rim, rim[1:]):
        pair = []
        for r in (a, b):
            end = p[:4] + (p[4:] - p[:4]) * r
            fall = m.sin(r * m.pi) ** 3
            end[2:, 2] -= fall * wear
            end[2:, 0:2] -= i.V * fall * 0.009
            pair.extend(end)
        t = np.array(pair)[FACES]
        t = np.concatenate([t[:2] if a == 0 else t[:0], t[2:4] if b == 1 else t[:0], t[4:]])
        patches.append(t)
    t = np.concatenate(patches)
    r = (t - p[0]) @ axis / (axis @ axis)
    wear = np.zeros((*r.shape, 4))
    wear[:, :, 0] = 0.08 + 0.31 * np.sin(m.pi * r) ** 4
    wear[:, :, 2:] = [0.045, 0.29]
    mesh.put("Gallery", BOARD, t, axis, rand(0.88, 1.057), wear)


def walk(mesh):
    with np.load(W / "cuts.npz") as cuts:
        for j, (stage, name, p) in enumerate(records):
            p = np.array(p)
            a = p[4] - p[0]
            t = cuts["arr_" + str(j)] if mesh.lod == 0 else p[FACES]
            if mesh.lod == 2 and name not in ("Foot", "Pier", "Runner", "Plate", "Handrail", "String"):
                continue
            if mesh.lod and name in (
                "Cover",
                "Joist",
                "Deck",
                "Knee",
                "Housing",
                "Rafter",
                "Brace",
                "Flashing",
            ):
                continue
            if name == "Tread" and not mesh.lod:
                boards(mesh, p, a)
                continue
            if name == "Foot":
                t[:, :, 2] = np.where(t[:, :, 2] < 0.1, -1.55, t[:, :, 2])
            mat = (
                STONE
                if name in ("Foot", "Shoe")
                else (BOARD if name in ("Deck", "Parapet", "Side", "Tread", "Cover", "Flashing") else OAK)
            )
            tone = rand(0.98, 1.16)
            if (
                name == "Parapet"
                and 4.2 < p[:, 2].mean() < 4.38
                and -1.86 < (p[:, :2].mean(0) - plan(0, 1.45)) @ i.U < 0.415
            ):
                mat, tone = FRESH, 1.21
            h = t[:, :, 2]
            wear = np.zeros((*h.shape, 4))
            wear[:, :, 3] = 0.026 if mat == FRESH else 0.173
            wear[:, :, 2] = 0.44 * np.clip(0.94 - h, 0, 1)
            wear[:, :, 0] = 0.49 * np.clip(0.77 - h, 0, 1)
            if name in ("Handrail", "Rail", "Deck"):
                wear[:, :, 0] = 0.156
            if name == "Cover":
                wear[:, :, 2] = 0.12
            mesh.put("Gallery", mat, t, a, tone, wear)

    def bar(name, mat, a, b, *rest):
        mesh.beam(name, mat, pt(*a), pt(*b), *rest)

    if mesh.lod:
        bar("Gallery", BOARD, (-4.64, 0.961, 6.372), (4.64, 0.961, 6.372), 1.914, 0.087)
        # Поворот у конька вокруг продольной оси.
        roof = mesh.buf["xyz"][-1]
        xy = np.stack([OX - roof[:, :, 1], OZ - roof[:, :, 0]], 2)
        roof[:, :, 2] -= 0.3526 * ((xy - plan(0, 0.961)) @ i.V)
        bar("Gallery", BOARD, (-4.58, 0.78, 3.588), (4.58, 0.78, 3.588), 1.56, 0.184)
        if mesh.lod == 2:
            for u in (-4.414, -1.83, 0.41, 1.907, 3.47, 4.413):
                bar("Gallery", OAK, (u, 1.45, 3.67), (u, 1.45, 5.89), 0.14, 0.14)
            for x, y in [(-4.419, 1.907), (3.47, 4.413)]:
                bar("Gallery", BOARD, (x, 1.45, 4.19), (y, 1.45, 4.19), 0.064, 0.93)
            bar("Gallery", BOARD, (2.69, LIP, 3.61), (2.69, LIP + RUN, 0.161), 1.36, 0.134)
        return
    for u in (-i.R + 0.10, -0.975, 1.69, i.R - 0.10):
        # След прежде снятого гнезда под связью и плечо текущей врубки.
        bar("Mortise", OAK, (u, -0.024, 3.288), (u, 0.241, 3.288), 0.151, 0.136, 0.845, (0.18, 0, 0.06, 0.65))
        bar("Mortise", OAK, (u, 0.001, 3.214), (u, 0.001, 3.117), 0.134, 0.034, 0.69, (0.53, 0.32, 0.11, 0.95))
        for dx in (-0.046, 0.046):
            bar("Mortise", OAK, (u + dx, 0.228, 3.294), (u + dx, 0.26, 3.294), 0.023, 0.024, 1.2)
    for u in [-4.418, -1.832, 0.41, 1.907, 3.47, 4.413]:
        for height in (3.817, 4.187, 4.489, 5.586):
            bar("Mortise", OAK, (u, 1.513, height), (u, 1.536, height), 0.027, 0.026, 0.81)
    for u in (i.GATE - 1.687, i.GATE + 1.663):
        bar(
            "Guard",
            STONE,
            (u, 0.203, GROUND - 0.05),
            (u, 0.203, 0.522),
            0.266,
            0.256,
            0.86,
            (0.47, 0, 0.28, 0.8),
        )
        bar("Guard", STONE, (u, 0.203, 0.522), (u, 0.203, 0.603), 0.214, 0.205, 1.08, (0.11, 0, 0.06, 0.7))


def shelter(mesh):
    for (_, name, g, c), vs in parts.items():
        if not g or name not in (
            "Post",
            "Prop",
            "Collar",
            "Pitch",
            "Tie",
            "Plate",
            "Ridge",
            "Tether",
            "Manger",
            "Hayrack",
            "Fence",
            "Diagonal",
            "Wicket",
            "Bench",
            "Privy",
            "Cap",
            "Billet",
            "Leg",
            "Seat",
        ):
            continue
        if _ or mesh.lod and name in ("Fence", "Wicket", "Diagonal", "Hayrack", "Billet"):
            continue
        if mesh.lod == 2 and name not in ("Post", "Plate", "Cap"):
            continue
        for t in vs:
            t = t.copy()
            x, z, y = t.reshape(-1, 3).mean(0)
            if name == "Post" and mesh.lod and y < 1.0:
                continue
            if name == "Pitch" and mesh.lod and abs((x - 30.5) % 3) > 0.1:
                continue
            if name == "Post" and y > 1.3:
                t[:, :, 2] = np.where(t[:, :, 2] < 0.2, -1.54, t[:, :, 2])
            mat = BOARD if name in ("Wicket", "Fence", "Bench", "Cap", "Manger", "Privy", "Seat") else OAK
            grain = t[2, 0] - t[0, 0]
            if name in ("Wicket", "Fence", "Privy", "Leg") and np.ptp(t[:, :, 2]) > 0.37:
                grain = UP
            if name == "Seat":
                grain = np.r_[i.V, 0.0]
            if name in (
                "Tether",
                "Manger",
                "Bench",
                "Privy",
                "Cap",
                "Billet",
                "Leg",
                "Seat",
                "Hayrack",
                "Post",
                "Wicket",
                "Fence",
                "Diagonal",
            ) and not (name == "Post" and y > 1.3):
                t[:, :, 2] += grade(t[:, :, 0]) - GROUND
            wet = np.clip(0.683 - t[:, :, 2], 0, 1)
            wear = np.stack((wet * 0.52, 0 * wet, wet * 0.68, 0 * wet + 0.44), 2)
            mesh.put("Shed" if z < 35 else "Yard", mat, t, grain, g * 1.67 + rand(-0.067, 0.07), wear)
    if mesh.lod:
        for a, b in FENCE:
            if mesh.lod == 2:
                side = strip([(*a, 0.094), (*b, 0.094)], [(*a, 1.68), (*b, 1.68)])
                mesh.put("Yard", BOARD, np.concatenate([side, side[:, ::-1] + [0.008, 0.008, 0]]), UP, 0.85)
            else:
                mesh.beam("Yard", BOARD, (*a, 0.91), (*b, 0.91), 0.072, 1.562, 0.85)
    for s in (-1, 1):
        a, b = 30.193, 45.807
        high = PEAK + 0.112
        low = high - 3.136 * SLOPE
        beam = block(
            (a, RIDGE + s * 1.568, high - 1.568 * SLOPE),
            (b, RIDGE + s * 1.568, high - 1.568 * SLOPE),
            3.136,
            0.068,
        )
        beam[:, :, 2] -= (s * (beam[:, :, 1] - RIDGE) - 1.568) * SLOPE
        wear = np.zeros((*beam.shape[:2], 4))
        wear[:, :, 2] = np.clip((high - beam[:, :, 2]) * 0.133, 0, 1)
        wear[:, :, 3] = 0.388
        mesh.put("Shed", "Shingle", beam, X * s, 0.92, wear)
        if mesh.lod:
            continue
        # Независимые неровные края первых двух рядов, остальные идут общим покрытием.
        for j in range(94):
            x = a + j * (b - a) / 94
            e = rand(0.004, 0.064)
            mesh.beam(
                "Shed",
                BOARD,
                (x + 0.081, RIDGE + s * 2.99, high - 2.99 * SLOPE + 0.034),
                (x + 0.081, RIDGE + s * (3.136 + e), low - e * SLOPE + 0.036),
                0.162,
                0.018,
                rand(0.72, 1.05),
                (0.08, 0, 0.26, 0.4),
            )
        for z in np.arange(0.212, 3.131, 0.323):
            mesh.beam(
                "Shed",
                OAK,
                (a + 0.066, RIDGE + s * z, high - z * SLOPE - 0.043),
                (b - 0.066, RIDGE + s * z, high - z * SLOPE - 0.043),
                0.069,
                0.046,
                0.83,
            )


if __name__ == "__main__":
    gallery()
    shed()
    yard()
    tracks = {d: np.array(list(poses(d, *MOVES[d]))) for d in CENTRES}
    for l in range(3):
        mesh = Mesh(l)
        walk(mesh)
        shelter(mesh)
        ground(mesh, tracks)
        furnishings(mesh)
        garden(mesh)
        mesh.save()
    collision()
