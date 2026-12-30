"""Паспорта, точная посадка в копии сборки и передача исходников."""

import shutil
import sys
import json
from pathlib import Path
import numpy as np
from row import HERE, ROOT, House, PLAN, Model, read
from stadtaufbau.assemble import prepare

out = Path(sys.argv[1])
floor = Model(out / "Ochsengasse.glb").floor("COL_Ochsengasse")
rows = []
fixtures = {}
for i in range(len(PLAN)):
    h = House(i)
    row = read(out / (h.label + ".json"))
    # Для косого контура аналогичную привязку по прямоугольнику вывести нельзя.
    # complex оставляет origin на месте и использует ровно одну прежнюю коробку.
    point = [*h.origin, floor.height(h.origin) + 0.004]
    row.update(
        kind="complex",
        origin=point,
        replaces=[row["plot"]],
        street=(h.origin - 1.6 * h.axes[:, 1]).round(7).tolist(),
    )
    row["door"]["edge"] = 0
    if h.drive:
        row["colour_basis"] = "F: за окраску платит хозяин двора бондаря"
        row["base_detail"] = (
            "F: три простенка из бутовой кладки и две дубовые стойки на камнях с четырьмя подкосами"
        )
    if h.early:
        row["base_detail"] = "C: каменный цоколь со сквозной боковой стойкой"
    if h.label == "Vine":
        row["court"] = {"motif": "103", "object": "trellis", "x": 1.48}
    if h.label == "Corn":
        row["court"] = {"motif": "099", "object": "vents", "count": 2, "height": 2.076}
    rows.append(row)
    fixtures[row["source"]] = out / (h.label + ".blend")
if "--check" in sys.argv:
    trial = out / "stage"
    folder = trial / "assets/city"
    job = [dict(r, status="accepted") for r in [*rows, *read(ROOT / "art/strassen/ochsen.json")]]
    manifest = prepare(trial, folder, job, {"items": []}, fixtures)
    for h in manifest["items"]:
        if h["kind"] != "complex":
            continue
        row = next(r for r in rows if r["id"] == h["id"])
        target = read(out / (h["asset"] + ".pose"))
        assert np.allclose(h["front"], target["front"], atol=1e-6)
        assert np.allclose(h["origin"], row["origin"])
        print("PASS pose", h["asset"], np.round(h["origin"], 4))
if "--write" in sys.argv:
    if "--update" in sys.argv:
        targets = read(out / "sizes.json")
        current = read(HERE / "plots.json")
        for old, new in zip(current, rows, strict=True):
            for key in ("asset", "id", "origin", "plot", "street", "door"):
                assert old[key] == new[key], (old["asset"], key)
            if new["asset"] in targets:
                old.update(new)
        rows = current
    for row in rows:
        if "--update" in sys.argv and row["asset"] not in targets:
            continue
        for ext in (".blend", ".glb"):
            path = out / (row["asset"] + ext)
            shutil.copyfile(path, HERE / path.name)
    (HERE / "plots.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
