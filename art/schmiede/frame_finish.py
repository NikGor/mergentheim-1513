"""Деревянные фасады по осям стоек и окон из сцен *_Frame. Локально +Y во двор."""

import numpy as np
from section import Plane, Frame, X, Y, OAK, STONE, box, Polygon
from section import wall, window, peg
from house import cover


def bounds(parts, name):
    v = np.array(parts[name][2])
    return np.array([v.min(0), v.max(0)])


def braces(f, name, a, b, low, high, hand):
    l, r = (a, b) if hand > 0 else (b, a)
    f.brace("tenon_" + name, box(a, low, b, high), (l, low), (r, high), 0.139)


def storey(p, r, axes, lights, parts, street):
    # Две наружные обвязки оставляют общий запил под стойками.
    lo, hi = bounds(parts, "Post0_0")[:, 2] if parts else (3.5, 5.72)
    frame = Frame(wall(p), box(-r, 3.32, r, 5.90))
    frame.beam("plate_0", -r, r, 3.32, lo)
    frame.beam("plate_1", -r, r, hi, 5.90)
    for i, x in enumerate(axes):
        frame.beam(
            "post_" + str(i),
            x - 0.09 - (0.02 if i == len(axes) - 1 else 0),
            x + 0.09 + (0.02 if i == 0 else 0),
            lo,
            hi,
            True,
        )
        for z in [lo + 0.068, hi - 0.068]:
            peg(p, x, z)
    for i, (l, h) in enumerate(zip(axes, axes[1:])):
        a, b = l + 0.09 + (0.02 if i == 0 else 0), h - 0.09 - (0.02 if i == len(axes) - 2 else 0)
        if i in lights:
            bottom, sill = bounds(parts, "Window0_1_0")[:, 2] if parts else (4.175, 4.31)
            head, top = bounds(parts, "Window0_1_1")[:, 2] if parts else (5.236, 5.371)
            frame.beam("rail_sill" + str(i), a, b, bottom, sill)
            frame.beam("rail_head" + str(i), a, b, head, top)
            frame.beam("light" + str(i), a, b, sill, head, mat=None)
            angles = lights[i]
            window(p, "sash" + str(i), a, b, sill, head, angles, 2, street or i % 2 == 1)
        elif i in (0, len(axes) - 2) or (i % 3 == 0 and b - a > 0.8):
            braces(frame, str(i), a, b, lo, hi, 1 if l < 0 else -1)
        else:
            frame.beam("rail_" + str(i), a, b, 4.36, 4.495)
            if street and b - a > 0.93:
                braces(frame, str(i), a, b, lo, 4.36, 1 if l < 0 else -1)
    frame.close()
    p.block("plate", OAK, -r, r, 5.9, 6.1, -0.01, 0.19)
    p.block("lowbeam", OAK, -r, r, 2.89, 3.1, -0.01, 0.19)
    # Торцы опираются на обвязку, короткие вкладыши между ними.
    if p.lod == 2:
        p.block("tie", OAK, -r, r, 3.10, 3.32, 0, None)
        return
    left = -r
    for i, x in enumerate(axes):
        if x - 0.09 - left > 0.001:
            p.block("infill" + str(i), OAK, left, x - 0.09, 3.1, 3.32, -0.008, 0.19)
        p.block("end" + str(i), OAK, x - 0.09, x + 0.09, 3.1, 3.32, -0.065, 0.19, end=True)
        left = x + 0.09


def gable(p, r, peak, half, studs=False):
    w = half if half else 0.0
    z = peak - (peak - 6.1) * w / r
    outline = [(-r, 6.1), (r, 6.1), (w, z)] + ([(-w, z)] if half else [])
    frame = Frame(wall(p), Polygon(outline))
    if half:
        # Затяжка над этажом, затяжка у основания вальмы, ригель
        # разделяет вдвое высоту плетня, два лаза для просушки ободьев.
        bottom, top = 6.27, z - 0.157
        frame.beam("tie", -r, r, 6.10, bottom)
        frame.beam("collar", -r, r, top, z)
        pitch = r / 4
        for i in range(-3, 4):
            x = i * pitch
            frame.beam("stud_" + str(i), x - 0.074, x + 0.074, bottom, top, True)
        for i in range(-3, 3):
            a, b = i * pitch + 0.074, (i + 1) * pitch - 0.074
            key = "loft_" + str(i)
            level = 7.33
            frame.beam("rail_" + key, a, b, level, level + 0.142)
            if i in (-1, 0):
                frame.beam("sill_" + key, a, b, 6.51, 6.63)
                frame.beam("light_" + key, a, b, 6.63, level, mat=None)
                window(p, key, a, b, 6.63, level, None, 1, False)
            elif i in (-2, 1):
                braces(frame, key, a, b, bottom, level, 1 if i < 0 else -1)
        frame.close()
        return
    frame.beam("post_king", -0.078, 0.078, 6.1, z, True)
    level = round(6.1 + (z - 6.1) * (0.87 if half else 0.56), 4)
    for sign in (-1, 1):
        a, b = sorted((sign * 0.078, sign * r))
        frame.beam("rail_" + str(sign), a, b, level - 0.14, level)
        if r >= 3.7 or studs:
            # Над задней затяжкой длинный плетень тоже требует стоек.
            key = "stud_rear" + str(sign)
            frame.beam(key, sign * 1.72 - 0.072, sign * 1.72 + 0.072, 6.1, level - 0.14, True)
            l, h = sorted((sign * 0.078, sign * 1.648))
            braces(frame, str(sign), l, h, 6.1, level - 0.14, -sign)
        else:
            braces(frame, str(sign), a, b, 6.1, level - 0.14, -sign)
        if not half and r < 3.7 and not studs:
            edge = (peak - level) / (peak - 6.1) * r
            frame.brace(
                "tenon_high" + str(sign),
                box(a, level, b, z),
                (sign * (edge - 0.17), level),
                (sign * 0.078, level + 0.76 * (peak - level)),
                0.114,
            )
    frame.close()


def upper(m, s, parts):
    smith = s["trade"] == "smithy"
    w, d = s["width"] / 2, s["depth"]
    m.part = "Storey"
    src = [bounds(parts, f"Post0_{i}")[:, 0].mean() for i in range(7)]
    if smith:
        poles = [-w + 0.09, -4.58, *src, 4.58, w - 0.09]
        front = {1: (176, 158), 3: (151, 179), 6: (168, 149), 8: (0, 0)}
        rear = {3: None, 6: (153, 161), 8: None}
    else:
        poles = [-w + 0.09, *src[1:-1], w - 0.09]
        front = {1: (172, 158), 4: (159, 177)}
        rear = {1: None, 4: None}
    q = Plane(m, "front")
    storey(q, w, poles, front, parts, True)
    back = Plane(m, "rear", (0, d, 0), -X)
    storey(back, w, poles, rear, parts, False)
    r = d / 2 if smith else w
    # В плане у кузницы конёк идёт над длинной стороной. Полувальма
    # колёсника срезает стропило на 1,65 м, как на Rafter00 из остова.
    lx, ly = bounds(parts, "Rafter00_1")[:, [0, 2]].T
    slope = (ly[1] - ly[0]) / (lx[1] - lx[0])
    peak = 6.1 + r * slope
    for sign in (-1, 1):
        p = Plane(m, "yard" + str(sign), (sign * w, d / 2, 0), sign * Y)
        a = d / 2
        n = 6 if smith else 7
        axes = np.linspace(-a + 0.09, a - 0.09, n)
        storey(p, a, axes, {1: None} if sign > 0 else {n - 3: None}, parts, False)
        if smith:
            gable(p, r, peak, 0)
            p.block("masonry", STONE, -a + 0.36, a - 0.36, -1.55, 2.89, 0, 0.32)
        else:
            p.block("foot", STONE, -a + 0.2, a - 0.2, -1.55, 0.29, -0.04, 0.2)
            f = Frame(wall(p), box(-a + 0.2, 0.29, a - 0.2, 2.89))
            f.beam("plate_ground", -a + 0.2, a - 0.2, 0.29, 0.47)
            for i, x in enumerate(axes[1:-1]):
                f.beam("post_" + str(i), x - 0.09, x + 0.09, 0.47, 2.89, True)
            for i, (l, h) in enumerate(zip(axes, axes[1:])):
                b, c = max(l + 0.09, -a + 0.2), min(h - 0.09, a - 0.2)
                if i in (0, n - 2):
                    braces(f, str(i), b, c, 0.47, 2.89, 1 if not i else -1)
                else:
                    f.beam("rail_" + str(i), b, c, 1.27, 1.41)
            f.close()
    m.part = "Roof"
    if not smith:
        gable(q, r, peak, lx[0])
        gable(back, r, peak, 0)
    start = len(m.faces)
    if smith:
        cover(m, r, 2 * w, 6.1, peak, 0, eaves_mm=(0.315 * 1000, 220))
        rot = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]])
        delta = np.array([w, d / 2, 0])
    else:
        cover(m, r, d, 6.1, peak, 0, hip=lx[0] * slope / 1.53, eaves_mm=(180, 165))
        rot = np.diag([-1, -1, 1])
        delta = np.array([0, d, 0])
    for i in range(start, len(m.faces)):
        part, mat, v, g, *t = m.faces[i]
        t[-1] = t[-1] @ rot + delta
        m.faces[i] = (part, mat, v @ rot + delta, g @ rot, *t)
    return poles, peak
