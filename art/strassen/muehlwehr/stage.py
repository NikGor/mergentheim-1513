"""Изолированное испытание стыков с площадью, стеной, воротами и мостом."""

import json

from west import HERE, WORK, ROOT, TOWN, BRIDGES, GATES
from surface_details import PACKAGE
import aprons
from stadtaufbau.assemble import prepare, digest

project = WORK / "proj"
folder = project / "assets/city"
base = project / "assets/stadt.glb"
if not base.exists():
    base.symlink_to(ROOT / "game/assets/stadt.glb")
rows = json.loads((HERE / "city.json").read_text())
rows.append(json.loads((HERE.parent / "markt/city.json").read_text())[0])
rows.extend(json.loads((ROOT / "art/schoental/city.json").read_text()))
fixtures = {}
# Сохраняем путь паспорта в source, иначе check_threshold пропустит профиль ступени.
for home in aprons.WEST:
    rows.append(home)
    ready = PACKAGE / (home["id"] + ".glb")
    if ready.is_file():
        fixtures[home["source"]] = ready
rows.append(json.loads((HERE.parent / "anschluss/city.json").read_text())[3])
for r in [
    json.loads((ROOT / "art/rathaus/city.json").read_text())["items"][1],
    *GATES,
    next(b for b in BRIDGES if b["id"] == "muehlwehrtor_steg"),
]:
    key = r["id"] + ".glb"
    fixtures[key] = PACKAGE / key
    r.pop("blend", None)
    rows.append(dict(r, source=key))
prior = folder / "manifest.json"
old = json.loads(prior.read_text()) if prior.exists() else {"items": []}
old.setdefault("files", {})
manifest = prepare(project, folder, [dict(r, status="accepted") for r in rows], old, fixtures)
manifest["files"] = {f.name: digest(f) for f in folder.glob("*.glb")}
prior.write_text(json.dumps(manifest))
print("seam mm", [(i["id"], 1000 * i["edge_error"]) for i in manifest["items"] if "edge_error" in i])
(project / "hide.json").write_text(
    json.dumps([TOWN.lookup(k) for row in rows for k in row.get("replaces", [])])
)
