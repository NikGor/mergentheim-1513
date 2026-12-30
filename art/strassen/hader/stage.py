"""Изолированное испытание стыков с площадью, стеной, воротами и мостом."""

import json
import os
from pathlib import Path

from north import HERE, WORK, ROOT, TOWN, BRIDGES, GATES
from north import PAIR
from stadtaufbau.assemble import prepare, digest

project = WORK / "proj"
folder = project / "assets/city"
base = project / "assets/stadt.glb"
if not base.exists():
    base.symlink_to(ROOT / "game/assets/stadt.glb")
rows = json.loads((HERE / "city.json").read_text())
package = Path(
    os.environ.get(
        "HADER_PACKAGE",
        Path.home() / ".cache/hohenlohe1380/vorschau/builds/20261229-021724/game/assets/city",
    )
)
rows.extend(json.loads((HERE.parent / "muehlwehr/city.json").read_text())[:2])
fixtures = {}
for r in [
    *GATES[:6],
    *PAIR,
    next(b for b in BRIDGES if b["id"] == "hadertor_steg"),
    json.loads((HERE.parent / "markt/city.json").read_text())[0],
    json.loads((ROOT / "art/steinhaus_k2/city.json").read_text()),
    *json.loads((ROOT / "art/kirchen/city.json").read_text())["items"],
]:
    key = r["id"] + ".glb"
    if not (package / key).is_file():
        rows.append(r)
        continue
    fixtures[key] = package / key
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
