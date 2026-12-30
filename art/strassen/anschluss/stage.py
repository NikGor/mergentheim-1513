"""Шов со старой Ochsengasse и примыкание к башне с тремя пряслами."""

import json
from ground import HERE, WORK, ROOT, TOWN
from surface_details import PACKAGE
from stadtaufbau.assemble import prepare

proj = WORK / "proj"
folder = proj / "assets/city"
base = proj / "assets/stadt.glb"
if not base.exists():
    base.symlink_to(ROOT / "game/assets/stadt.glb")
rows = json.loads((HERE / "city.json").read_text())
rows.append(json.loads((ROOT / "art/steinhaus_k2/city.json").read_text()))
walls = ROOT / "art/stadtbefestigung"
rows += json.loads((walls / "sanzen.json").read_text())
rows.extend(r for r in json.loads((walls / "west.json").read_text()) if r["id"] == "curtain_west_south")
fixtures = {}
for row in json.loads((HERE.parent / "ochsen.json").read_text()):
    key = row["id"] + ".glb"
    fixtures[key] = PACKAGE / key
    row.pop("blend")
    rows.append(dict(row, source=key))
manifest = prepare(proj, folder, [dict(r, status="accepted") for r in rows], {"items": []}, fixtures)
(folder / "manifest.json").write_text(json.dumps(manifest))
print("seam mm", [(i["id"], 1000 * i["edge_error"]) for i in manifest["items"] if "edge_error" in i])
(proj / "hide.json").write_text(
    json.dumps([TOWN.lookup(k) for row in rows for k in row.get("replaces", [])])
)
