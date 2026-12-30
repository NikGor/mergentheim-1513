"""Берём геометрию улицы и позы именно из текущей прогулки, не трогаем её кеш."""

import json, shutil, sys
from pathlib import Path

src, out = map(Path, sys.argv[1:3])
rows = []
for row in json.loads((src / "manifest.json").read_text())["items"]:
    if not row["id"].startswith(("house_", "ochsengasse", "o13_detail", "ochsenwirt")):
        continue
    if row["asset"] not in (
        "Ochsengasse",
        "Spuren",
        "Ochsengasse45",
        "Rush",
        "Linen",
        "Pass",
        "Flax",
        "Store",
        "Rope",
        "Ochsenwirt",
        "Last",
        "Chest",
        "Vine",
        "Turn",
        "Corn",
        "Rod",
        "Beam",
        "Stable",
        "Lodge",
    ):
        continue
    dest = out / (row["asset"] + ".glb")
    shutil.copyfile(src / (row["id"] + ".glb"), dest)
    rows.append(row)
missing = {"Ochsengasse45", "Rush", "Linen", "Ochsengasse"} - {r["asset"] for r in rows}
if missing:
    raise ValueError(f"Укажи VORSCHAU_CITY прежней сборки со всеми моделями. Нет {sorted(missing)}")
(out / "row.json").write_text(json.dumps(rows))
