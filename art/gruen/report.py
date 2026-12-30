"""Сверить полный маршрут и вывести медианы трёх проходов, без отбрасывания пиков."""
import csv
from collections import defaultdict
from pathlib import Path
import sys
import numpy as np


def report(rows):
    groups = defaultdict(lambda:defaultdict(list))
    for row in rows:
        result = groups[row["zone"],row["mode"]][int(row["run"])]
        assert int(row["frame"])==len(result)
        result.append([float(row[k]) for k in ("ms","cpu","gpu","calls","triangles","bytes")])
    assert len(groups)==7
    print("zone mode | p50 p95 max | cpu50 gpu50 | calls50 prim50 MiBmax | p95 by run")
    for key,by_run in groups.items():
        assert sorted(by_run)==[0,1,2]
        a = np.array(list(by_run.values()),float)
        assert np.isfinite(a).all() and a.shape==(3,360,6)
        runs = np.percentile(a[:,:,0],95,axis=1)
        p50,cpu,gpu,calls,triangles,_ = np.median(np.median(a,axis=1),axis=0)
        print(*key,"|",*(round(x,3) for x in (p50,np.median(runs),a[:,:,0].max())),"|",
              round(cpu,3),round(gpu,3),"|",round(calls),round(triangles),
              round(a[:,:,5].max()/1048576,1),"|",*runs.round(3))


if __name__=="__main__":
    with Path(sys.argv[1]).open() as f:
        report(csv.DictReader(f))
