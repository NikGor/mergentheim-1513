"""Сводка и лучи без абсолютных путей. Применяется к обработанным копиям."""

from pathlib import Path
import json, sys

out = Path(sys.argv[1])
for name in sys.argv[2:]:
    data = []
    for i in range(3):
        v = json.loads((out / f"{name}-{i}.json").read_text())[0]
        v["file"] = Path(v["file"]).name
        data.append(v)
    summary = dict(edges=json.loads((out / f"{name}-edges.json").read_text()), levels=data)
    (out / f"{name}-report.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
