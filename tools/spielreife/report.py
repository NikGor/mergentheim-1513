"""Сводка серии уличных измерений. Для каждого варианта — три полных прохода."""
from collections import defaultdict
import csv
from math import dist, isfinite
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from rundgang_report import FIELDS, stats

SECTIONS = {"От рынка за ворота":range(1,19), "Путь целиком":range(1,42), "Башня":[0]}
LONG = {"grey","fixed","manual","unique","split","auto","multimesh","occlusion","hlod"}
SHORT = {"blend","vertex","lightmap","sdfgi","stone","wall","library","city","ceiling"}


def report(files, out):
    runs = defaultdict(list)
    ref = []
    count = 0
    drift = 0.
    for path in files:
        groups = defaultdict(list)
        with open(path,encoding="utf-8") as src:
            for row in csv.DictReader(src):
                # Каждая порция начинается полным проходом на прогрев.
                if row["pass"] != "0":
                    seq = groups[(int(row.pop("pass")),row.pop("mode"))]
                    values = {k:float(v) for k,v in row.items()}
                    if not all(map(isfinite,values.values())) or any(values[k] <= 0 for k in
                            ("ms","cpu_ms","gpu_ms","calls","primitives","vram_bytes")):
                        raise ValueError(f"{path}, строка {src.line_num}: неверное измерение")
                    seq.append(values)
        for (_,mode),rows in groups.items():
            short = mode in SHORT
            points = [r["point"] for r in rows]
            if (len(rows) != (2190 if short else 4907) or points.count(0)!=450 or set(points)!=set(range(19 if short else 42)) or
                    [i or 42 for i in points]!=sorted(i or 42 for i in points)):
                raise ValueError(f"{path}, {mode}: неполный проход")
            if not ref:
                ref = rows
            count += len(rows)
            same = (ref[:1740]+ref[-450:]) if short else ref
            if len(same)!=len(rows):
                raise ValueError("Сначала укажи полный маршрут")
            drift = max(drift,max(dist([a[k] for k in "xyz"],[b[k] for k in "xyz"]) for a,b in zip(rows,same)))
            runs[mode].append(rows)
    if set(runs) != LONG | SHORT:
        raise ValueError(f"Расхождение с набором вариантов: {sorted(set(runs) ^ (LONG | SHORT))}")
    if any(len(v)!=3 for v in runs.values()) or drift>.18:
        raise ValueError(f"Нужно три полных прохода одного пути на вариант. Расхождение {drift:.4f} м")
    print(f"Проходов {3*len(runs)}, кадров {count}, расхождение {drift:.4f} м")
    with open(out,"w",encoding="utf-8",newline="") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow(FIELDS)
        for key,passes in runs.items():
            for section,indices in SECTIONS.items():
                if len(passes[0])==2190 and section=="Путь целиком":
                    continue
                samples = [[r for r in rows if r["point"] in indices] for rows in passes]
                for n,lap in enumerate(samples,1):
                    writer.writerow(stats(key,n,section,lap))
                row = stats(key,"1–3",section,sum(samples,[]))
                writer.writerow(row)
                print(key,section,*row[4:14])


if __name__ == "__main__":
    report(sys.argv[2:],sys.argv[1])
