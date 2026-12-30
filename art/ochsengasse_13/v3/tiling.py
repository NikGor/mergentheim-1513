"""Double lap plain tiles, batten gauge, backs of tiles and suspended nibs."""

from math import ceil, hypot, sin

from truss import FRONT, HIP_SLOPE, REAR
from wood import HIP, PITCH, SKIN, V, X, Y, Z, j, part, stock, u

from roof import cap, cut, slate

GAUGE = 0.165
LENGTH = 0.378
TOE = 0.016
RAIL = 0.038
FIRST_ROW = 0.013
NIB = 0.025


def course(label, o, right, down, n, stations, edges, boundary):
    for k in range(stations):
        t = FIRST_ROW + k * GAUGE
        left, r = edges(t + NIB)
        # A lathe runs across each pair and is broken only at a back hip.
        with part("Batten_" + label + "_" + str(k), "04_Laths"):
            p = o + down * (t + NIB + 0.023) + n * (RAIL / 2)
            stock(p + right * left, p + right * r, 0.046, RAIL, 1.49, n, 0.0019)
    with part("Tiles_" + label, "04_Tiles"):
        for k in range(stations):
            start = FIRST_ROW + k * GAUGE
            end = start + LENGTH - (GAUGE if k == stations - 1 else 0)
            a, b = edges(end)
            delta = 0.18
            i0 = int(a // delta)
            shift = 0.5 * (k % 2)
            for i in range(i0 - 1, ceil(b / delta) + 1):
                x = (i + shift) * delta
                l = max(a, x + 0.00078)
                r = min(b, x + delta - 0.00078)
                if r - l < 0.032:
                    continue
                clip = min((r - l) * 0.23, u(0.017, 0.029))
                foot = end + u(-0.004, 0.004)
                toe = foot - u(0.001, 0.004)

                def point(q, d, start=start):
                    return o + right * q + down * d + n * (RAIL + (d - start - NIB) * TOE / GAUGE)

                poly = [
                    point(q, z)
                    for q, z in (
                        (l, start),
                        (r, start),
                        (r, toe - clip),
                        (r - clip, toe),
                        ((l + r) * 0.5, foot),
                        (l + clip, toe),
                        (l, toe - clip),
                    )
                ]
                for limit in boundary:
                    poly = cut(poly, limit)
                    if len(poly) < 3:
                        break
                if len(poly) < 3:
                    continue
                p = poly[0]
                value = (
                    0.872 + 0.101 * sin(p.y * 1.76 + p.z * 0.921) + 0.069 * sin(3 * p.y - 2 * p.z)
                ) * u(0.693, 1.233)
                if p.y < 0.51 and p.z > 9.45:
                    value *= 1.162
                c = (value, value * u(0.935, 1.118), value * u(0.956, 1.214))
                slate(poly, n, c, TOE - 0.0002)
                # Clip the nib at the hip. The outermost fragments are set in mortar.
                span = edges(start + 0.005)
                mid = (max(l, span[0]) + min(r, span[1])) / 2
                if min(r, span[1]) - max(l, span[0]) < 0.045:
                    continue
                back = point(mid, start + 0.013)
                nib = [
                    back + right * q + down * d
                    for q, d in ((-0.019, -0.012), (0.019, -0.012), (0.019, 0.012), (-0.019, 0.012))
                ]
                slate(nib, -n, c, 0.025)
    # Tilt the eaves course by packing the tail under the first exposed tile.
    with part("Eave_fillet_" + label, "04_Laths"):
        station = FIRST_ROW + GAUGE * (stations - 1) + 0.109
        a, b = edges(station)
        p = o + down * station + n * 0.023
        stock(p + right * a, p + right * b, 0.048, 0.046, 0.83, n, 0.0017)


def assemble():
    factor = hypot(1, PITCH)
    for sign in (-1, 1):
        a = V((0, 0, SKIN))
        right = Y
        n = V((sign * PITCH, 0, 1)).normalized()
        down = V((sign, 0, -PITCH)).normalized()

        def limits(d):
            return FRONT, min(REAR, HIP + d * PITCH / (factor * HIP_SLOPE))

        course(
            str(sign),
            a,
            right,
            down,
            n,
            49,
            limits,
            [lambda p: SKIN - (p.y - HIP) * HIP_SLOPE - p.z + 0.033],
        )
    factor = hypot(1, HIP_SLOPE)

    def span(d):
        radius = HIP_SLOPE * d / (factor * PITCH)
        return -radius, radius

    course(
        "Back",
        V((0, HIP, SKIN)),
        X,
        V((0, 1, -HIP_SLOPE)).normalized(),
        V((0, HIP_SLOPE, 1)).normalized(),
        20,
        span,
        [lambda p: SKIN - abs(p.x) * PITCH - p.z + 0.076],
    )
    with part("Bedded_crown", "04_Tiles"):
        apex = V((0, HIP, SKIN + 0.04))
        front = V((0, FRONT - 0.012, SKIN + 0.04))

        def bed(a, b):
            j.rod(a - Z * 0.009, b - Z * 0.009, 0.091, 0.613, "lime", 12)
            cap(a, b)

        bed(front, apex)
        for s in (-1, 1):
            d = REAR - HIP + 0.046
            bed(apex, V((s * d * HIP_SLOPE / PITCH, HIP + d, SKIN + 0.04 - d * HIP_SLOPE)))
        j.rod(apex - Z * 0.043, apex + Z * 0.127, 0.139, 0.79, "tile", 11, 0.064)
        # Seal the open end with a fired-clay stop, set back from the lip.
        j.rod(front + Y * 0.006, front + Y * 0.039, 0.098, 0.84, "tile", 14)
