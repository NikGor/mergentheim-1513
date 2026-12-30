"""Condense independent 1080p runs, retaining the median, p95 and worst frame by route."""
import csv
from pathlib import Path
import sys
import numpy as np

ROUTES = ("lane","market","arch")
MODES = "full no_sky no_fill no_ao no_shadows short pcss linear no_fog ssil repeat".split()
ORDERS = [["cold",*MODES], list(reversed(MODES)),
          "short linear no_shadows no_fog no_ao ssil no_fill repeat no_sky pcss full".split()]
BANK = [["dry","wet","leafless","puddle"],["leafless","puddle","dry","wet"],
        ["puddle","wet","leafless","dry"]]
COST = [["afternoon","full","basic","repeat","late"],["basic","late","repeat","full","afternoon"],
        ["repeat","afternoon","late","basic","full"]]
HEADER = ["run","mode","route","frames","ms","p95_ms","max_ms","cpu_ms","gpu_ms",
          "calls","primitives","vram_mib","over_16_67"]


def read(path, routes):
    with path.open() as stream:
        reader = csv.reader(stream)
        next(reader)
        rows = list(reader)
    if [r[0] for r in rows] != [k for k in routes for _ in range(360)]:
        raise ValueError(f"{path.name}: incomplete path")
    data = np.array([row[1:] for row in rows], dtype=float)
    if not np.isfinite(data).all() or (data[:,3:] <= 0).any():
        raise ValueError(f"{path.name}: counters")
    return data


def summarize(folder, bank=False, cost=False):
    orders = BANK if bank else (COST if cost else ORDERS)
    routes = ("bank",) if bank else ROUTES
    modes = ["wet","dry","leafless","puddle"] if bank else (COST[0] if cost else MODES)
    result = []
    reference = None
    samples = {}
    for run, order in enumerate(orders,1):
        src = folder / f"m{run}"
        traces = sorted(src.glob("gpu*.csv"))
        if traces:
            used = np.concatenate([np.loadtxt(path, delimiter=",", ndmin=2)[:,0] for path in traces])
            print(f"GPU run {run} total {used.min():.0f}–{used.max():.0f} MiB")
        for mode in order:
            data = read(src/(mode+".csv"),routes)
            if reference is None:
                reference = data[:,:3]
            if not np.array_equal(data[:,:3],reference):
                raise ValueError(f"{run} {mode}: camera mismatch")
            for route, a in zip(routes,np.vsplit(data,len(routes))):
                samples.setdefault((mode,route),[]).append(a)
                t = a[:,3]
                result.append([run,mode,route,len(t), *np.round(np.percentile(t,[50,95,100]),3),
                               *np.round(np.median(a[:,4:8],axis=0),3),
                               round(a[:,8].max()/2**20,3), (t>16.67).sum()])
    with (folder/"measurements.csv").open("w") as out:
        writer = csv.writer(out,lineterminator="\n")
        writer.writerow(HEADER)
        writer.writerows(result)
    print("Combined median/p95 per route, peak MiB, max, frames > 16.67 ms")
    for mode in modes if (bank or cost) else ["cold",*modes]:
        stacks = [np.vstack(samples[mode,r]) for r in routes]
        total = np.vstack(stacks)
        print(f"{mode:12}", *["%.3f/%.3f" % tuple(np.percentile(a[:,3],[50,95])) for a in stacks],
              f"{total[:,8].max()/2**20:.2f}", total[:,3].max(), (total[:,3]>16.67).sum())

    print("Cost in ms of first mode minus variant for each route, median / p95, then MiB")
    for mode in modes[1:]:
        delta = []
        for route in routes:
            full = np.vstack(samples[modes[0],route])
            variant = np.vstack(samples[mode,route])
            diff = np.percentile(full[:,3],[50,95]) - np.percentile(variant[:,3],[50,95])
            delta.append("%+.3f/%+.3f" % tuple(diff))
        print(f"{mode:12}", *delta, f"{(full[:,8].max()-variant[:,8].max())/2**20:+.2f}")


if __name__ == "__main__":
    summarize(Path(sys.argv[1]), "--bank" in sys.argv, "--cost" in sys.argv)
