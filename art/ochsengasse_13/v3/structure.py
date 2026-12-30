"""Storey frames. All dimensions in metres. Opening edges also drive the flights."""

from itertools import pairwise

from wood import (
    ATTIC,
    BEAR,
    BENTS,
    COLLAR,
    FIRST,
    FLOOR,
    GARRET,
    HOLE1,
    HOLE2,
    HOLE3,
    LOFT,
    ROWA,
    STATIONS,
    TIE,
    UPPER,
    WALL,
    X0,
    Y1,
    Y2,
    D,
    X,
    Y,
    Z,
    brace,
    cut,
    ground,
    j,
    part,
    peg,
    plank,
    profile,
    tally,
    tenoned_post,
    u,
)

POSTS = (Y1, Y2)
SILL = BEAR - 0.182
LINTEL = BEAR - 0.241
BEAM = TIE - 0.24
JOISTS = [
    (-WALL, 0.198),
    (-2.945, 0.162),
    (-2.21, 0.19),
    (-1.47, 0.163),
    (-0.74, 0.19),
    (X0, 0.222),
    (0.75, 0.159),
    (1.48, 0.166),
    (2.214, 0.172),
    (2.95, 0.16),
    (WALL, 0.198),
]
TAILS = (-WALL, -2.945, -2.21, -1.47, -0.74, X0, 0.75, 1.48, 2.214, 2.95, WALL)


def tint():
    return (u(1.81, 2.03), u(1.50, 1.66), u(1.24, 1.44))


def footing():
    with part("Tamped_floor", "01_Bases"):
        plank(-3.62, 3.62, 0.16, D - 0.16, -0.053, ground, 1, "lane")
    with part("Padstones", "01_Bases"):
        for y in POSTS:
            for n in range(3):
                w = 0.336 - n * 0.034
                for d in (-1, 1):
                    with j.local((X0, y, -0.436 + 0.189 * n), n * 1.57079633):
                        plank(
                            -w,
                            w,
                            0.006 - w * (d < 0),
                            w * (d > 0) - 0.006,
                            0,
                            0.186,
                            u(0.48, 0.78),
                            "rock",
                            0.017,
                        )
            plank(X0 - 0.23, X0 + 0.23, y - 0.218, y + 0.218, 0.128, 0.319, 0.73, "rock", 0.022)
    cut("Tamped_floor", [((X0, y, 0), (0.542, 0.542, 0.15)) for y in POSTS])
    with part("Bound_footings", "01_Bases"):
        for x in (-3.713, 3.713):
            for i in range(22):
                j.block((x, (0.5 + i) * D / 22, -0.207), 0.407, D / 22, 0.305, u(0.41, 0.70))
        for y in (0.075, D - 0.075):
            for i in range(12):
                j.block(((i - 5.5) * 0.597, y, -0.207), 0.597, 0.401, 0.32, u(0.44, 0.67))


def frame():
    # The long wall plates take the lower half of the transverse end laps.
    mid = BEAR - 0.091
    with part("End_plates", "01_Bearings"):
        for y in (0.061, D - 0.061):
            profile(
                [
                    (-3.78, mid),
                    (-3.618, mid),
                    (-3.618, SILL),
                    (3.618, SILL),
                    (3.618, mid),
                    (3.78, mid),
                    (3.78, BEAR),
                    (-3.78, BEAR),
                ],
                Y,
                y - 0.097,
                y + 0.097,
                0.94,
                "silver",
                X,
            )
    with part("Long_plates", "01_Bearings"):
        for sign in (-1, 1):
            x = sign * 3.719
            profile(
                [
                    (-0.036, SILL),
                    (D + 0.036, SILL),
                    (D + 0.036, mid),
                    (D - 0.158, mid),
                    (D - 0.158, BEAR),
                    (0.158, BEAR),
                    (0.158, mid),
                    (-0.036, mid),
                ],
                X,
                x - 0.101,
                x + 0.101,
                0.916,
                "silver",
                Y,
            )
            plank(x - 0.101, x + 0.101, 0.158, D - 0.158, FIRST, 3.1655, 0.936)
            plank(x - 0.101, x + 0.101, 0.158, D - 0.158, 5.311, TIE, 0.93)
    sockets = []
    with part("Summer_beams", "01_Bearings"):
        for y in POSTS:
            profile(
                [
                    (-3.774, mid),
                    (-3.618, mid),
                    (-3.618, LINTEL),
                    (3.618, LINTEL),
                    (3.618, mid),
                    (3.774, mid),
                    (3.774, BEAR),
                    (-3.774, BEAR),
                ],
                Y,
                y - 0.104,
                y + 0.104,
                1.29,
                "oak",
                X,
            )
            sockets.append(((X0, y, LINTEL + 0.034), (0.121, 0.073, 0.082)))
    cut("Summer_beams", sockets)
    with part("Spine", "01_Bearings"):
        plank(X0 - 0.106, X0 + 0.106, 0.158, D - 0.158, BEAM, TIE, tint())
    cut("Spine", [((X0, y, BEAM + 0.034), (0.073, 0.121, 0.082)) for y in POSTS])
    # Scarf-free bearing at the gate. The top shoulder sits inside a blind housing.
    mortises = [((sign * 3.714, y, BEAR - 0.034), (0.194, 0.208, 0.114)) for y in POSTS for sign in (-1, 1)]
    with part("Portal_knees", "01_Bearings"):
        for sign, y in [(1, Y1), (-1, Y2)]:
            x = 3.719
            t = y + sign * 0.551
            brace(y + sign * 0.1005, 2.067, t, SILL, x, 0.166, 0.178, X, 1.11)
            plank(x - 0.037, x + 0.037, t - 0.064, t + 0.064, SILL, SILL + 0.061, 1.27)
            mortises.append(((x, t, SILL + 0.029), (0.075, 0.129, 0.068)))
            peg((x, t, SILL + 0.036), X, 0.203)
            peg((x, y + sign * 0.173, 2.151), X, 0.178)
        for x in (-3.696, 3.696):
            for y in (0.061, D - 0.061):
                peg((x, y, mid), Z, 0.182)
    cut("Long_plates", mortises)
    with part("Post_heads", "01_Bearings"):
        for i, y in enumerate(POSTS, 1):
            tenoned_post(X0, y, 0.319, LINTEL, 0.11, 0.102, (0.060, 0.036, 0.073), c=tint())
            tenoned_post(X0, y, FIRST, BEAM, 0.10, 0.10, (0.036, 0.060, 0.073), c=tint())
    with part("Elbows", "01_Bearings"):
        for y in POSTS:
            for sign in (-1, 1):
                brace(
                    X0 + sign * 0.11, LINTEL - 0.757, X0 + sign * 0.862, LINTEL, y, 0.141, 0.151, Y, tint()
                )
                brace(y + sign * 0.10, BEAM - 0.68, y + sign * 0.86, BEAM, X0, 0.136, 0.153, X, tint())

    with part("Line_marks", "01_Bearings"):
        for i, y in enumerate(POSTS, 1):
            for sign in (-1, 1):
                peg((X0 + sign * 0.757, y, LINTEL - 0.10), Y, 0.152)
                peg((X0, y + sign * 0.753, BEAM - 0.096), X, 0.154)
            tally(X0, y - 0.102, LINTEL - 0.132, i)
            tally(X0, y - 0.104, LINTEL + 0.135, i)
            tally(X0 + 0.100, y, BEAM - 0.116, i, X)
            tally(X0 + 0.106, y, BEAM + 0.14, i, X)

    heads = [((X0, y, LINTEL + 0.04), Y, 0.012, 0.123) for y in POSTS]
    tops = [((X0, y, BEAM + 0.04), X, 0.012, 0.123) for y in POSTS]
    cut("Post_heads", heads + tops, True)
    cut("Summer_beams", heads, True)
    cut("Spine", tops, True)
    with part("Head_pegs", "01_Bearings"):
        for p, n, r, d in heads + tops:
            peg(p, n, 0.209, r)


def first():
    a, b, c, d = HOLE1
    with part("Long_joists", "01_Floor"):
        for x, w in JOISTS:
            for start, end in (
                [(-0.083, c - 0.162), (d + 0.162, D + 0.052)] if x == -1.47 else [(-0.083, D + 0.052)]
            ):
                plank(x - w / 2, x + w / 2, start, end, BEAR, FIRST, u(0.88, 1.39), edge=0.005)
        for y in (c - 0.081, d + 0.081):
            plank(a, b, y - 0.081, y + 0.081, BEAR, FIRST, tint())
        for y in (0.061, D - 0.061):
            for (x, w), (xx, ww) in pairwise(JOISTS):
                plank(x + w / 2, xx - ww / 2, y - 0.073, y + 0.073, BEAR, FIRST, 0.774)
    with part("Jetty", "01_Ties"):
        for x in TAILS:
            w = 0.188 if abs(x) > 3.5 else 0.157
            # Half depth over the first tie, full section on the wall head.
            profile(
                [
                    (-0.342, TIE),
                    (STATIONS[1] - 0.09, TIE),
                    (STATIONS[1] - 0.09, ATTIC),
                    (0.356, ATTIC),
                    (0.356, TIE + 0.083),
                    (0.176, TIE + 0.083),
                    (0.176, ATTIC),
                    (-0.342, ATTIC),
                ],
                X,
                x - w * 0.5,
                x + w * 0.5,
                1.025,
                "silver",
                Y,
            )
        for x in (-WALL, 0.055, WALL):
            brace(-0.036, 5.052, -0.247, TIE, x, 0.098, 0.153, X, 1.065)
            peg((x, -0.186, 5.368), X, 0.155)
        for a, b in pairwise(TAILS):
            plank(
                a + (0.094 if abs(a) > 3.5 else 0.0785),
                b - (0.094 if abs(b) > 3.5 else 0.0785),
                -0.258,
                -0.11,
                TIE,
                ATTIC,
                0.849,
            )
    with part("First_tie", "01_Ties"):
        plank(-3.78, 3.78, 0.176, 0.356, TIE, ATTIC, 1.368)
    cut(
        "First_tie",
        [((x, 0.266, TIE + 0.036), (0.188 if abs(x) > 3.5 else 0.157, 0.205, 0.094)) for x in TAILS],
    )
    with part("Yard_tie", "01_Ties"):
        plank(-3.78, 3.78, D - 0.158, D + 0.036, TIE, ATTIC, 1.04)


def crossing(name, group, stations, half, bottom, top, limits, hole, width, extra=False):
    a, b, c, d = hole
    with part(name, group):
        for i, y in enumerate(stations):
            w = limits(bottom)
            v = limits(top)
            if extra and y == STATIONS[0]:
                continue
            for l, r in [(-w, a - width), (b + width, w)] if c < y < d else [(-w, w)]:
                profile(
                    [(l, bottom), (r, bottom), (min(r, v), top), (max(l, -v), top)],
                    Y,
                    y - half,
                    y + half,
                    tint() if not extra else 1.26,
                    "oak" if not extra else "silver",
                    X,
                )
        for x in (a - width / 2, b + width / 2):
            plank(x - width / 2, x + width / 2, c, d, bottom, top, tint())
    if extra:
        with part("Edge_closure", "01_Ties"):
            for l, r in pairwise(stations[1:] + [D - 0.068]):
                end = r - half if r != D - 0.068 else D - 0.158
                for x in (-WALL, WALL):
                    plank(x - 0.078, x + 0.078, l + half, end, TIE, ATTIC, 0.853)
    if extra:
        # Tie 2 receives full-depth ends of the cantilevers, ending on its near face.
        assert stations[1] - half > 0.9


def deck(label, x1, x2, y1, y2, bottom, top, hole, posts, along_y=False):
    # Break the board at each opening and cope the boards around uprights.
    a, b, c, d = hole
    if along_y:
        a, b, c, d = c, d, a, b
        x1, x2, y1, y2 = y1, y2, x1, x2
        posts = [(y, x, r, t) for x, y, t, r in posts]

    def board(x, x2, y, y2, tone):
        if x2 - x < 0.002 or y2 - y < 0.002:
            return
        if along_y:
            plank(y, y2, x, x2, bottom, top, tone, edge=0.0019)
        else:
            plank(x, x2, y, y2, bottom, top, tone, edge=0.0019)

    with part(label, "01_Decks"):
        for begin, end in ((y1, c), (c, d), (d, y2)):
            n = max(1, round((end - begin) / 0.236))
            ws = [u(0.73, 1.21) for _ in range(n)]
            f = (end - begin) / sum(ws)
            start = begin
            for w in ws:
                stop = start + w * f
                intervals = [(x1, a), (b, x2)] if begin == c else [(x1, x2)]
                tone = tint()
                # Split only the edge of a board with a post notch.
                breaks = {start + 0.0007, stop - 0.0007}
                hit = []
                for x, y, t, r in posts:
                    if y + r < start or y - r > stop:
                        continue
                    hit.append((x, y, t, r))
                    breaks.update(z for z in (y - r, y + r) if start + 0.0007 < z < stop - 0.0007)
                for k, l in pairwise(sorted(breaks)):
                    for left, right in intervals:
                        rem = left
                        for x, y, t, r in sorted(hit):
                            if y - r < (k + l) / 2 < y + r and x + t > left and x - t < right:
                                board(rem, x - t, k, l, tone)
                                rem = x + t
                        board(rem, right, k, l, tone)
                start = stop


def assemble():
    footing()
    frame()
    first()
    crossing("Transverse_ties", "01_Ties", STATIONS, 0.09, TIE, ATTIC, lambda z: 3.78, HOLE2, 0.16, True)
    deck(
        "Workshop_ceiling",
        -3.61,
        3.61,
        0.161,
        D - 0.161,
        FIRST,
        FLOOR,
        HOLE1,
        [(X0, y, 0.102, 0.102) for y in POSTS],
    )
    deck(
        "Attic_floor",
        -3.59,
        3.59,
        -0.085,
        D - 0.161,
        ATTIC,
        LOFT,
        HOLE2,
        [(x, y, 0.092, 0.092) for x in ROWA for y in BENTS],
        True,
    )
    from wood import BASE, PITCH

    crossing(
        "Collars", "04_Stool", STATIONS, 0.079, COLLAR, UPPER, lambda z: (BASE - z) / PITCH, HOLE3, 0.133
    )
    deck(
        "Garret_floor",
        -2.089,
        2.089,
        0.166,
        D - 0.168,
        UPPER,
        GARRET,
        HOLE3,
        [(X0, y, 0.079, 0.079) for y in BENTS],
        True,
    )
