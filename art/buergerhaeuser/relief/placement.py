"""Строки замены и пробная сборка из .blend без записи в игру."""

import json
from pathlib import Path
import sys
import tempfile
import numpy as np

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / "tools"))
from stadtaufbau import assemble

folder = Path(sys.argv[1])
previous = json.loads((folder / "game/row.json").read_text())
rows = []
files = {}
# В очереди стенда можно проверить тот же GLB, который только что
# выгружен из Blender. По умолчанию остаётся независимый экспорт.
prepared = "--glb" in sys.argv
for name in (n for n in sys.argv[2:] if n != "--glb"):
    spec = json.loads((folder / (name + ".json")).read_text())
    old = next(r for r in previous if r["id"] == spec["id"])
    row = {
        k: spec[k]
        for k in (
            "id",
            "asset",
            "kind",
            "status",
            "source",
            "scene",
            "plot",
            "street",
            "replaces",
            "anchors",
            "freeze",
            "origin",
            "oak_finish",
            "sill",
            "house_tone",
        )
        if k in spec
    }
    assert spec["years"] == old["house_age"]["years"]
    row["status"] = spec["status"]
    row["house_age"] = old["house_age"]
    rows.append(row)
    files[row["source"]] = folder / (name + (".glb" if prepared else ".blend"))
(folder / "plots.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")

# Статус меняется только в памяти, чтобы испытать установку. Сборщик запускает Blender через heavy.sh.
with tempfile.TemporaryDirectory(dir=folder) as temp:
    output = assemble.prepare(
        root / "game", Path(temp), [dict(row, status="accepted") for row in rows], {"items": []}, files
    )
    for row in output["items"]:
        old = next(r for r in previous if r["id"] == row["id"])
        assert old["replaces"] == row["replaces"]
        for key in ("origin", "front"):
            assert np.allclose(old[key], row[key], rtol=0, atol=0.00001), (key, old[key], row[key])
        assert sorted(row["anchors"]) == sorted(old["anchors"])
        assert row["house_age"] == old["house_age"]
        print("PASS", row["id"], old["asset"], "->", row["asset"], row["origin"], row["front"])
