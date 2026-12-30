"""Два участка прогулки. У Rush верх держат сквозные стойки, Linen собран по этажам."""

import json
from math import hypot
import numpy as np
from section import (
    ROOT,
    Plane,
    Frame,
    OAK,
    IRON,
    TILE,
    box,
    Polygon,
    wall,
    base,
    door,
    peg,
    window,
    d,
)
from house import deck, pair


def plan(spec):
    outlines = json.loads((ROOT / "docs/history/maps/grundriss-west.json").read_text())["buildings"]
    v = np.array(next(r["outline"] for r in outlines if r["id"] == spec["id"]))
    u = v[1] - v[0]
    u /= np.linalg.norm(u)
    return (v - v[:2].mean(0)) @ np.column_stack([u, [u[1], -u[0]]])


def long_wall(m, p, a, b, datum, eave, jet, early, leg=0.118):
    base(p, a, b)
    p.block("plate", OAK, a, b, 0.36, 0.534, d("plate"), 0.20)
    p.block(
        "beam",
        OAK,
        a - jet if p.u[1] > 0 else a,
        b + jet if p.u[1] < 0 else b,
        eave - 0.18,
        eave,
        d("plate"),
        0.2,
    )
    if not early:
        p.block("floor", OAK, a, b, datum - 0.23, datum + 0.11, d("plate"), 0.2)
    levels = [(0.534, eave - 0.18)] if early else [(0.534, datum - 0.23), (datum + 0.11, eave - 0.18)]
    for i, (lo, hi) in enumerate(levels):
        u, v = (a - jet if i and p.u[1] > 0 else a, b + jet if i and p.u[1] < 0 else b)
        p.name = p.name[:4] + str(i)
        f = Frame(p if m.lod else wall(p), box(u, lo, v, hi))
        if m.seed == "house_Coil" and not m.lod:
            # На косой стене оставляем тыл затирки у стыка с ригелем.
            f.plane.inner_lime = lo
        axes = np.linspace(
            u - 0.10,
            v + 0.10,
            8
            if m.seed == "house_Prune"
            else 7
            if m.seed == "house_Pressing"
            else max(6, int(np.ceil((v - u) / 3.36)) + 1)
            if getattr(m, "deep_plot", False) or m.seed == "house_Sheaf"
            else 6,
        )
        for k, x in enumerate(axes[1:-1]):
            f.beam(f"post_{k}", x - 0.1, x + 0.1, lo, hi, True)
        for k, (left, right) in enumerate(zip(axes, axes[1:])):
            l, h = left + 0.10, right - 0.10
            if early:
                f.beam(f"rail_{k}", l, h, datum - 0.11, datum + 0.11)
                if k in (0, len(axes) - 2):
                    sg = 1 if not k else -1
                    x = l if not k else h
                    f.brace(f"lap_{k}", box(l, lo, h, hi), (x, lo + 0.18), (x + sg * 1.72, hi), 0.154)
                    f.cross(f"lap_{k}", f"rail_{k}")
            elif not m.lod and k in (0, 4):
                hand = 1 if not k else -1
                # В узком конце прохода опереть пару на внутреннюю стойку
                # пролёта. У угловой стойки стеснён запил под свесом.
                if i and p.u[1] < 0 and (m.seed, k) in {("house_Shoe", 4), ("house_Tenant", 0)}:
                    hand = -hand
                pair(f, str(k), l, h, lo, (lo + hi) / 2, hi, [hand], leg)
            else:
                f.beam(f"rail_{k}", l, h, (lo + hi) / 2 - 0.062, (lo + hi) / 2 + 0.062)
        f.close()


def braces(f, name, l, h, z, t, reverse=False):
    # Две наклонные связи на разных гранях врубки. Продольное лицо первой не перерезано.
    f.beam("rail_" + name, l, h, (z + t) / 2 - 0.065, (z + t) / 2 + 0.065)
    for k in range(2):
        a, b = (l, h) if k else (h, l)
        f.brace(f"lap_{name}{k}", box(l, z, h, t), (a, z + 0.184), (b, t - 0.166), 0.136)
        f.cross(f"lap_{name}{k}", "rail_" + name)
    f.cross(f"lap_{name}0", f"lap_{name}1")


def elevation(p, r, datum, eave, jet, early, rear, spec):
    a, b = spec["entry"]
    c, h = spec["light"]
    for l, u in [(-r, a), (b, r)]:
        base(p, l, u)
        p.block("foot" + str(l), OAK, l, u, 0.36, 0.534, d("plate"), 0.20)
    door(p, a, b, 2.305, step=0.068, dutch=not rear and not early)
    end = eave - 0.18
    start = datum + 0.11
    cap = datum - 0.11 if early else datum - 0.286
    inside = rear and p.lod
    if early:
        # Реальные угловые стойки во всю высоту. Перекрытие занимает только просветы.
        for i, (x, y) in enumerate([(-r, -r + 0.20), (a - 0.22, a), (r - 0.2, r)]):
            p.block("through" + str(i), OAK, x, y, 0.534, end, 0, 0.2, grain=(0, 1))
            peg(p, (x + y) / 2, datum)
        spans = [(-r + 0.2, a - 0.22), (a, r - 0.2)]
        for i, (l, u) in enumerate(spans):
            q = Plane(p.mesh, p.name + str(i), p.point((l + u) / 2, 0, 0), p.u)
            deck(
                q, (u - l) / 2, datum, 0, np.linspace(l + 0.23, u - 0.23, 4 if i == 0 else 2) - (l + u) / 2
            )
        p.block("cap", OAK, -r, r, end, eave, d("plate"), 0.2)
    else:
        p.block("tie", OAK, -r, r, cap, datum - 0.11, d("plate"), 0.2)
        deck(p, r, datum, jet, np.linspace(-r + 0.116, r - 0.116, 13))
        spans = [(-r, r)]
    for j, (l, u) in enumerate(spans):
        q = Plane(p.mesh, p.name + "down" + str(j), p.o, p.u)
        f = Frame(q if inside else wall(q), box(l, 0.534, u, cap))
        if not early:
            for i, (x, y) in enumerate([(-r, -r + 0.2), (-0.28, -0.06), (a - 0.19, a), (r - 0.2, r)]):
                f.beam(f"post_{i}", x, y, 0.534, cap, True)
                if not rear:
                    peg(p, (x + y) / 2, 1.425)
            pair(f, "long", -0.06, a - 0.19, 0.534, 1.41, cap, [1, -1])
        if j == 0:
            f.beam("stud_l", c - 0.134, c, 0.534, cap, True)
            f.beam("stud_r", h, h + 0.134, 0.534, cap, True)
            f.beam("rail_sill", c, h, 1.05, 1.19)
            f.beam("window", c, h, 1.19, 2.29, mat=None)
            f.beam("rail_head", c, h, 2.29, 2.424)
            left, right = (l, u) if early else (l + 0.20, -0.28)
            pair(f, "left", left, c - 0.134, 0.534, 1.41, cap, [1], 0.118)
            pair(f, "right", h + 0.134, right, 0.534, 1.41, cap, [-1], 0.118)
            window(p, "lower", c, h, 1.19, 2.29, None if rear else (None, 157), 2, not rear)
        if j or not early:
            f.beam("door", a, b, 0.534, 2.305, mat=None)
            f.beam("post_lintel", a, b, 2.305, 2.492)
            f.beam("post_right", b, b + 0.19, 0.534, cap, True)
            if not early and not rear and not p.lod:
                braces(f, "outer", b + 0.19, u - 0.20, 0.534, cap)
            elif p.lod:
                f.beam("rail_outer", b + 0.19, u if early else u - 0.20, 1.36, 1.476)
            else:
                pair(f, "outer", b + 0.19, u if early else u - 0.20, 0.534, 1.41, cap, [-1], 0.119)
        f.close()
    up = Plane(p.mesh, p.name + "top", p.point(0, 0, -jet), p.u)
    if not early:
        up.block("sole", OAK, -r, r, start, start + 0.172, d("plate"), 0.2)
        start += 0.172
        up.block("head", OAK, -r, r, end, eave, d("plate"), 0.2)
        posts = [(-r, -r + 0.2), (-1.726, -1.534), (0.44, 0.64), (r - 0.2, r)]
        spans = [(x[1], y[0]) for x, y in zip(posts, posts[1:])]
        for i, (l, u) in enumerate(posts):
            up.block("upper" + str(i), OAK, l, u, start, end, 0, 0.2, grain=(0, 1))
            if not rear:
                peg(up, (l + u) / 2, 4.14)
        if jet and not p.lod:
            for i, x in enumerate((-r + 0.116, r - 0.116)):
                bracket = Plane(p.mesh, "console" + str(i), p.point(x, 0, 0), p.depth)
                bracket.solid(
                    "prop",
                    OAK,
                    Polygon(
                        [
                            (0.018, datum - 0.52),
                            (0.018, datum - 0.295),
                            (-0.103, datum - 0.11),
                            (-0.212, datum - 0.11),
                        ]
                    ),
                    -0.078,
                    0.078,
                    (-1, 1.9),
                )
                peg(p, x, datum - 0.523)
    for j, (l, u) in enumerate(spans):
        q = Plane(p.mesh, p.name + "up" + str(j), up.o, p.u)
        f = Frame(q if inside else wall(q), box(l, start, u, end))
        if early and j:
            f.beam("rail_mid", l, u, 4.01, 4.15)
            f.brace("lap_long", box(l, start, u, end), (u, start + 0.28), (l + 0.40, end), 0.15)
            f.cross("lap_long", "rail_mid")
        else:
            mid = spec["upper"][j]
            half = spec["radii"][j]
            x, y = mid - half, mid + half
            sill = 4.01 if early else 4.21
            f.beam("rail_sill", l, u, sill - 0.14, sill)
            f.beam("light", x, y, sill, end, mat=None)
            for i, (w, sg) in enumerate([(l, 1), (u, -1)]):
                if rear and p.lod:
                    continue
                f.brace(
                    f"lap_low{i}",
                    box(l, start, u, sill - 0.14),
                    (w, sill - 0.281),
                    (w + 0.467 * sg, start),
                    0.122,
                )
                stop = y if i else x
                if abs(w - stop) > 0.338:
                    f.brace(
                        f"lap_upper{i}",
                        box(w, sill, stop, end),
                        (w, sill + 0.236),
                        (w + (stop - w) * 0.71, end),
                        0.126,
                    )
            angles = None if rear else (148, 0) if early else [(171, None), None, (None, 154)][j]
            window(q, "high", x, y, sill, end, angles, 2, not rear and (j != 1 or early))
        f.close()
    return up


def loft(p, r, lo, top, clip, early, rear):
    slope = (top - lo) / r
    apex = top - 0.154 * hypot(1, slope)

    def x(z):
        return (apex - z) / slope

    def band(z, t):
        return Polygon([(-x(z), z), (x(z), z), (x(t), t), (-x(t), t)])

    shape = Polygon([(-r, lo), (r, lo), (0, top)]).intersection(box(-r, lo, r, clip))
    f = Frame(p if p.lod else wall(p), shape)
    for s in (-1, 1):
        f.add(f"post_rafter{s}", Polygon([(s * r, lo), (0, top), (0, apex), (s * x(lo), lo)]), (-s, slope))
    t = lo + (1.80 if early else 2.034)
    f.add("plate_loft", band(t, t + 0.162))
    if rear:
        f.beam("post_middle", -0.089, 0.089, lo, t, True)
        if not early:
            for k in (-1, 1):
                f.beam(f"post_foot{k}", *sorted([k * 2.186, k * 2.342]), lo, t, True)
    else:
        z = lo + (0.605 if early else 0.153)
        w = 0.352 if early else 0.532
        f.beam("rail_base", -w, w, z - 0.141, z)
        f.beam("loading", -w, w, z, t, mat=None)
        if p.lod == 2:
            p.block("loading", OAK, -w, w, z, t, 0, None, grain=(0, 1))
        else:
            p.block(
                "shield",
                "Dark" if not early and not p.lod else OAK,
                -w,
                w,
                z,
                t,
                0.133,
                0.20,
                grain=(0, 1),
                tone=0.71,
            )
            if not p.lod:
                n = 4 if early else 6
                gap = 0.003 if early else 0.005
                for j in range(n):
                    p.block(
                        f"plank{j}",
                        OAK,
                        -w + 2 * w * j / n + gap,
                        -w + 2 * w * (j + 1) / n - gap,
                        z + 0.007,
                        t - 0.007,
                        0.106,
                        0.133,
                        bevel=0 if early else 0.005,
                        tone=None if early else [0.76, 1.19, 0.89, 1.07, 0.71, 1.22][j],
                        grain=(0, 1),
                    )
                for j, h in enumerate([z + 0.18, t - 0.18]):
                    p.block(f"strap{j}", IRON, -0.27 * w, w, h - 0.021, h + 0.021, 0.092, 0.106)
                p.block(
                    "handle",
                    IRON,
                    -w + 0.071,
                    -w + 0.139,
                    (z + t) / 2 - 0.057,
                    (z + t) / 2 + 0.049,
                    0.057,
                    0.106,
                )
        for k in (-1, 1):
            f.beam(f"post_case{k}", *sorted([k * w, k * (w + 0.153)]), lo, t, True)
            f.brace(
                f"lap_knee{k}",
                band(lo, t).intersection(box(k * (w + 0.153), lo, k * r, t)),
                (k * (w + 0.153), t - 0.41),
                (k * (r - 0.397), lo),
                0.137,
            )
            if not early and not p.lod:
                f.beam(f"post_foot{k}", *sorted([k * 2.186, k * 2.342]), lo, t, True)
                f.cross(f"lap_knee{k}", f"post_foot{k}")
    if early or rear:
        f.add(
            "post_peak",
            Polygon(
                [
                    (-0.075, t + 0.162),
                    (0.075, t + 0.162),
                    (0.075, apex - 0.075 * slope),
                    (0, apex),
                    (-0.075, apex - 0.075 * slope),
                ]
            ),
            (0, 1),
        )
    else:
        f.beam("post_upper", -0.078, 0.078, t + 0.162, clip, True)
        for k in (-1, 1):
            f.brace(
                f"lap_upper{k}",
                band(t + 0.162, clip).intersection(box(k * 0.078, t + 0.162, k * r, clip)),
                (k * 0.078, t + 0.36),
                (k * 0.864, clip),
                0.128,
            )
    f.close()


def fit(m, xy, shingle, street_plane=False):
    r, depth = xy[1, 0], xy[2:, 1].mean()

    def warp(q):
        v = q.astype(float)
        x, y = q[..., 0], q[..., 1]
        weight = (x + r) / (2 * r)
        offset = (xy[2] - [r, depth]) * weight[..., None] + (xy[3] - [-r, depth]) * (1 - weight[..., None])
        if (street_plane == "double" and m.lod == 1) or street_plane == "jamb":
            # Широкая косая трапеция. Привязка к задним углам начинается за толщиной передней стены.
            y = np.maximum(0.0, y - 0.20) * depth / (depth - 0.20)
        elif street_plane == "stone_portal":
            y = np.maximum(0.0, y - 0.74) * depth / (depth - 0.74)
        elif street_plane:
            y = np.maximum(0.0, y)
        v[..., :2] += offset * (y[..., None] / depth)
        return v

    points = np.asarray([f[2] for f in m.faces])
    grains = np.asarray([f[3] for f in m.faces])
    centres = np.asarray([f[-1] for f in m.faces])
    new_points = warp(points)
    new_centres = warp(centres)
    # В косой стене метр влево уходит за излом у косяка. Берём
    # локальную производную подгонки в пределах каждого поля.
    step = 0.0001 if m.seed == "house_Pear" else 1.0
    new_grains = warp(centres + grains * step) - new_centres
    new_grains /= np.linalg.norm(new_grains, axis=1, keepdims=True)
    for i, (part, mat, pts, grain, *data, center) in enumerate(m.faces):
        m.faces[i] = (
            part,
            "Shingle" if shingle and mat == TILE else mat,
            new_points[i],
            new_grains[i],
            *data,
            new_centres[i],
        )
