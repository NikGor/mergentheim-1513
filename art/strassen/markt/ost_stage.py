"""Действующие пороги на одной земле. В игровую сборку стенд не пишет."""

import json
import os
from pathlib import Path
from platz import HERE, WORK, ROOT, Model, ost
from stadtaufbau.assemble import prepare, digest

project = WORK / "proj"
folder = project / "assets/city"
base = project / "assets/stadt.glb"
if not base.exists():
    base.symlink_to(ROOT / "game/assets/stadt.glb")
town = Model(base)
output = Path(os.getenv("MARKT_OUTPUT", HERE))
rows = json.loads((output / "city.json").read_text())
rows.extend([ost.BURG, json.loads((HERE.parent / "hader/city.json").read_text())[0], *ost.HOMES, ost.INN])
path = folder / "manifest.json"
old = json.loads(path.read_text()) if path.exists() else {"items": []}
old.setdefault("files", {})
fixtures = {r["blend"]: output / (r["asset"] + ".blend") for r in rows[:2]}
manifest = prepare(project, folder, [dict(r, status="accepted") for r in rows], old, fixtures)
manifest["files"] = {f.name: digest(f) for f in folder.glob("*.glb")}
path.write_text(json.dumps(manifest))
print("edges mm", [(r["id"], 1000 * r["edge_error"]) for r in manifest["items"] if "edge_error" in r])
(project / "hide.json").write_text(
    json.dumps([town.lookup(ref) for r in rows for ref in r.get("replaces", [])])
)
