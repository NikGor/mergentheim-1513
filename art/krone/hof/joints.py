"""Разделяющие оси для прямых, косых и скошенных заготовок. Метры."""

import sys, json
from pathlib import Path
import numpy as np
from collections import Counter


def measure(stock):
    p = np.asarray(stock)
    edges = p[:, [1, 3, 4]] - p[:, 0, None]
    norms = np.cross(edges, np.roll(edges, 1, axis=1))
    low, high = p.min(1), p.max(1)
    pairs = np.triu(
        (np.maximum(low[:, None], low[None, :]) - np.minimum(high[:, None], high[None, :])).max(2) < 0.055,
        k=1,
    )
    a, b = np.where(pairs)
    cross = np.cross(edges[a, :, None, :], edges[b, None, :, :]).reshape(len(a), 9, 3)
    axes = np.concatenate((norms[a], norms[b], cross), axis=1)
    n = np.linalg.norm(axes, axis=2)
    axes /= np.where(n > 1e-8, n, 1)[:, :, None]
    x = p[a] @ axes.transpose(0, 2, 1)
    y = p[b] @ axes.transpose(0, 2, 1)
    ds = np.maximum(x.min(1) - y.max(1), y.min(1) - x.max(1))
    d = np.where(n > 1e-8, ds, -np.inf).max(1)
    return list(zip(a.tolist(), b.tolist(), d.tolist()))


def check(path):
    rows = [r for r in json.loads(path.read_text()) if r[1] not in ("Walk", "Ramp", "GuardRamp")]
    parts = [r[1] for r in rows]
    pairs = measure([r[2] for r in rows])
    air = set(range(len(rows))) - {k for a, b, d in pairs if d <= 0.00001 for k in (a, b)}
    print("detached", [(a, parts[a]) for a in sorted(air)])
    print("oversize", Counter((parts[a], parts[b]) for a, b, d in pairs if d < -0.00001))
    print("counts", len(rows), sum(d < -0.00001 for a, b, d in pairs))
    return rows, pairs, air


if __name__ == "__main__":
    check(Path(sys.argv[1]) / "members.json")
