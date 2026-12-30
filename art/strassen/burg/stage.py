"""Сборщик проверяет три строки, соседние вырезы и пороги уже построенных домов."""

import json
from road import HERE, WORK, ROOT, COURT, HOUSES, TOWN, NORTH
from surface_details import PACKAGE
from stadtaufbau.assemble import prepare

proj = WORK / "proj"
folder = proj / "assets/city"
base = proj / "assets/stadt.glb"
if not base.exists():
    base.symlink_to(ROOT / "game/assets/stadt.glb")
rows = json.loads((HERE / "city.json").read_text())
market = json.loads((HERE.parent / "markt/city.json").read_text())[0]
items = [*rows, market, *NORTH]
fixtures = {}
# Соседние модели в пробе берутся из промежуточного выпуска с K6.
for r in [*HOUSES, *json.loads((ROOT / "art/rathaus/city.json").read_text())["items"], *COURT]:
    if r in COURT and r["id"] not in [
        "burggraben",
        "burgbruecke",
        "schlosstor",
        "schloss",
        "blaeserturm",
        "north",
    ]:
        continue
    key = r["id"] + ".glb"
    fixtures[key] = PACKAGE / key
    items.append(dict(r, source=key))
manifest = prepare(proj, folder, [dict(r, status="accepted") for r in items], {"items": []}, fixtures)
(folder / "manifest.json").write_text(json.dumps(manifest))
print("seam mm", [(i["id"], 1000 * i["edge_error"]) for i in manifest["items"] if "edge_error" in i])
hidden = [TOWN.lookup(k) for row in items for k in row.get("replaces", [])]
(proj / "hide.json").write_text(json.dumps(hidden))
