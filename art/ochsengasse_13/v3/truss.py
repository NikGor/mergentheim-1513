"""Two tiers of standing stools, bent axes shared with tie beams and collars."""

from structure import tint
from wood import (
    ATTIC,
    BASE,
    BENTS,
    CAP,
    COLLAR,
    HEAD,
    HIGH,
    HIP,
    PITCH,
    ROWA,
    SKIN,
    STATIONS,
    TOP,
    UPPER,
    X0,
    D,
    V,
    X,
    Y,
    Z,
    brace,
    cut,
    j,
    part,
    peg,
    plank,
    profile,
    tally,
    tenoned_post,
)

HIP_SLOPE = 1.53
FRONT = -0.49
REAR = 13.242
HEEL = 4.066


def stool():
    with part("Stool_rails", "04_Stool"):
        for x in ROWA:
            plank(x - 0.096, x + 0.096, 0.166, D - 0.162, CAP, COLLAR, tint(), edge=0.005)
        plank(X0 - 0.082, X0 + 0.082, 0.166, HIP + 0.092, HEAD, TOP, tint(), edge=0.004)
    sockets = []
    seats = []
    upper = []
    with part("Standing_stool", "04_Stool"):
        for i, y in enumerate(BENTS, 1):
            for x in ROWA:
                tenoned_post(
                    x, y, ATTIC, CAP, 0.09, 0.089, (0.05, 0.033, 0.055), (0.05, 0.033, 0.055), tint()
                )
                for z, sign in ((ATTIC, -1), (CAP, 1)):
                    (seats if sign < 0 else sockets).append(
                        ((x, y, z + sign * 0.023), (0.101, 0.067, 0.067))
                    )
            tenoned_post(
                X0, y, UPPER, HEAD, 0.076, 0.075, (0.042, 0.03, 0.053), (0.042, 0.03, 0.053), tint()
            )
            for z, sign in ((UPPER, -1), (HEAD, 1)):
                (upper if sign < 0 else sockets).append(((X0, y, z + sign * 0.022), (0.085, 0.061, 0.065)))
    cut("First_tie", seats[:3])
    cut("Transverse_ties", seats[3:])
    cut("Collars", upper)
    cut("Stool_rails", sockets)
    with part("Crown_collars", "04_Stool"):
        for y in STATIONS:
            if y > HIP:
                continue
            w, v = [(BASE - z) / PITCH for z in (TOP, HIGH)]
            profile(
                [(-w, TOP), (w, TOP), (v, HIGH), (-v, HIGH)],
                Y,
                y - 0.07,
                y + (0.182 if y == HIP else 0.07),
                tint(),
                grain=X,
            )
    with part("Wind_braces", "04_Stool"):
        for i, y in enumerate(BENTS, 1):
            for x in ROWA:
                for s in (-1, 1):
                    if (s == 1 and i != 4) or (s == -1 and i != 1):
                        brace(y + s * 0.089, CAP - 0.768, y + s * 0.952, CAP, x, 0.116, 0.127, X, tint())
                    if x == X0 or x * s < 0:
                        brace(x + s * 0.09, 7.308, x + s * 0.756, COLLAR, y, 0.118, 0.123, Y, tint())
            for s in (-1, 1):
                if (s == 1 and i != 4) or (s == -1 and i != 1):
                    brace(y + s * 0.075, HEAD - 0.592, y + s * 0.827, HEAD, X0, 0.109, 0.116, X, tint())
                brace(X0 + s * 0.076, TOP - 0.59, X0 + s * 0.691, TOP, y, 0.11, 0.115, Y, tint())
    with part("Ruddle", "04_Stool"):
        for i, y in enumerate(BENTS, 1):
            for x in ROWA:
                peg((x, y, ATTIC - 0.031), Y, 0.18, 0.0098)
                peg((x, y, CAP + 0.032), X, 0.192, 0.0104)
                tally(x, y - 0.089, CAP - 0.195, i)
                tally(x, y - 0.079, COLLAR + 0.067, i)
                tally(x + 0.09, y, ATTIC + 0.212, i, X)
            peg((X0, y, UPPER - 0.03), Y, 0.158, 0.0104)
            peg((X0, y, HEAD + 0.03), X, 0.164, 0.009)
            tally(X0, y - 0.075, HEAD - 0.137, i)
            tally(X0, y - 0.07, TOP + 0.072, i)


def roof_frame():
    seat = (BASE - ATTIC) / PITCH
    sockets = []
    bores = []
    pockets = []
    first_pockets = []
    for s in (-1, 1):
        with part("Rafters_" + str(s), "04_Rafters"):
            for i, y in enumerate(STATIONS):
                # Full cheek inside, horizontal bearing over the tie, vertical heel outside.
                x0 = max(0, (y - HIP) * HIP_SLOPE / PITCH)
                if x0 > 0:
                    x0 += 0.076
                outline = [
                    (x0, BASE - PITCH * x0),
                    (seat, ATTIC),
                    (3.78, ATTIC),
                    (3.78, BASE - PITCH * 3.78),
                    (HEEL, BASE - PITCH * HEEL),
                    (HEEL, SKIN - PITCH * HEEL),
                    (x0, SKIN - PITCH * x0),
                ]
                profile(
                    [(x * s, z) for x, z in outline], Y, y - 0.072, y + 0.072, tint(), grain=(s, 0, -PITCH)
                )
                x = s * 3.703
                plank(x - 0.033, x + 0.033, y - 0.026, y + 0.026, ATTIC - 0.061, ATTIC, 1.08)
                (first_pockets if i == 0 else pockets).append(
                    ((x, y, ATTIC - 0.025), (0.067, 0.053, 0.075))
                )
                bores.append(((x, y, ATTIC - 0.035), Y, 0.009, 0.114))
                for z in (COLLAR + 0.08, TOP + 0.075):
                    if z > TOP and y > HIP:
                        continue
                    mid = (BASE - z) / PITCH
                    # A plumb-ended tongue, with its shoulder cut to the slope.
                    sockets.append(((s * (mid + 0.014), y, z), (0.116, 0.059, 0.061)))

                if y in BENTS:
                    tally(s * 3.531, y - 0.072, SKIN - PITCH * 3.531 - 0.166, BENTS.index(y) + 1)

        with part("Eaves_" + str(s), "04_Rafters"):
            # Raised eaves course and verge. Raking boards take the free batten ends.
            for y in (FRONT + 0.048,):
                profile(
                    [
                        (s * x, z - PITCH * x)
                        for x, z in [(0, SKIN - 0.223), (HEEL, SKIN - 0.223), (HEEL, SKIN), (0, SKIN)]
                    ],
                    Y,
                    y - 0.034,
                    y + 0.034,
                    0.896,
                    "silver",
                    (s, 0, -PITCH),
                )
            for y in (REAR - 0.051,):
                x0 = (y - HIP) * HIP_SLOPE / PITCH + 0.05
                profile(
                    [
                        (s * x, z - PITCH * x)
                        for x, z in [(x0, SKIN - 0.22), (HEEL, SKIN - 0.22), (HEEL, SKIN), (x0, SKIN)]
                    ],
                    Y,
                    y - 0.032,
                    y + 0.032,
                    0.863,
                    "silver",
                    (s, 0, -PITCH),
                )
            x = s * (HEEL + 0.012)
            plank(
                x - 0.012, x + 0.012, FRONT, REAR, BASE - PITCH * HEEL - 0.006, SKIN - PITCH * HEEL, 0.821
            )
    # Bore the individual rafters first, then fit the tongues and pegs.
    for sign in (-1, 1):
        cut("Rafters_" + str(sign), [q for q in sockets if sign * q[0][0] > 0])
    with part("Collar_tongues", "04_Stool"):
        for (x, y, z), dims in sockets:
            sign = -1 if x < 0 else 1
            mid = (BASE - z) / PITCH
            profile(
                [
                    (sign * (mid + 0.03 / PITCH), z - 0.03),
                    (sign * (mid + 0.069), z - 0.03),
                    (sign * (mid + 0.069), z + 0.03),
                    (sign * (mid - 0.03 / PITCH), z + 0.03),
                ],
                Y,
                y - 0.029,
                y + 0.029,
                tint(),
                grain=X,
            )

    cut("Transverse_ties", pockets)
    cut("First_tie", first_pockets)
    collar_bores = [
        (((1 if x > 0 else -1) * ((BASE - z) / PITCH + 0.034), y, z), Y, 0.0095, 0.112)
        for (x, y, z), dims in sockets
    ]
    cut("Collar_tongues", collar_bores, True)
    with part("Rafter_pegs", "04_Stool"):
        for p, n, r, d in bores + collar_bores:
            peg(p, n, 0.18 if p[2] < 6 else 0.144, r)
    for sign in (-1, 1):
        cut("Rafters_" + str(sign), [q for q in bores + collar_bores if sign * q[0][0] > 0], True)
    upper_feet = [((X0, y, UPPER - 0.03), Y, 0.0104, 0.107) for y in BENTS]
    feet = [((x, y, ATTIC - 0.031), Y, 0.0098, 0.117) for y in BENTS for x in ROWA]
    heads = [((x, y, CAP + 0.032), X, 0.0104, 0.112) for y in BENTS for x in ROWA] + [
        ((X0, y, HEAD + 0.03), X, 0.009, 0.095) for y in BENTS
    ]
    cut("First_tie", [q for q in bores + feet if q[0][1] == BENTS[0]], True)
    cut("Transverse_ties", [q for q in bores + feet if q[0][1] != BENTS[0]], True)
    cut("Standing_stool", feet + heads + upper_feet, True)
    cut("Stool_rails", heads, True)
    cut("Collars", upper_feet, True)
    # Back hip. Two arrises, common jack rafters with plumb cuts, and a short cross support
    # immediately over the rear gable. The plane of every batten is shared with its jacks.
    with part("Valley_ends", "04_Rafters"):
        x1 = (REAR - HIP) * HIP_SLOPE / PITCH
        for sign in (-1, 1):
            x = x1 * sign
            delta = V((x, REAR - HIP, -HIP_SLOPE * (REAR - HIP)))
            transverse = V((1, -x / (REAR - HIP), 0)).normalized() * 0.071
            p = V((0, HIP, SKIN))
            ring = [p - transverse - Z * 0.393, p + transverse - Z * 0.393, p + transverse, p - transverse]
            if (ring[1] - ring[0]).cross(Z).dot(delta) < 0:
                ring.reverse()
            j.batch.solid(
                ring + [v + delta for v in ring],
                j.bridge(4, 2),
                "oak",
                tint(),
                [(i % 2 * 0.18, jj * 2.4) for jj in (0, 1) for i in range(4)],
            )
        for k in range(-2, 3):
            x = k * 0.474
            y0 = HIP + 0.10 + abs(x) * PITCH / HIP_SLOPE
            target = SKIN - HIP_SLOPE * (REAR - HIP)
            profile(
                [
                    (y0, SKIN - HIP_SLOPE * (y0 - HIP)),
                    (REAR, target),
                    (REAR, target - 0.264),
                    (D + 0.036, SKIN - HIP_SLOPE * (D + 0.036 - HIP) - 0.264),
                    (D + 0.036, 9.913),
                    (HIP + (SKIN - 0.264 - 9.913) / HIP_SLOPE, 9.913),
                    (y0, SKIN - HIP_SLOPE * (y0 - HIP) - 0.264),
                ],
                X,
                x - 0.059,
                x + 0.059,
                tint(),
                grain=(0, 1, -HIP_SLOPE),
            )
        plank(
            -1.379,
            1.379,
            REAR - 0.052,
            REAR,
            SKIN - HIP_SLOPE * (REAR - HIP) - 0.273,
            SKIN - HIP_SLOPE * (REAR - HIP) - 0.045,
            0.91,
        )
        # King stub transfers the hip apex onto the last complete pair.
        plank(-0.06, 0.06, HIP + 0.072, HIP + 0.158, HIGH, SKIN - 0.393 - 0.18, 1.72)


def assemble():
    stool()
    roof_frame()
