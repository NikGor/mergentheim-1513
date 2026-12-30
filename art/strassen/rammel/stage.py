"""Штатный экспорт с обоими соседями и угловыми домами."""

import json
from route import OUT, HERE, WORK, ROOT, TOWN, BURG, SOUTH, HOMES
from stadtaufbau.assemble import prepare, digest

project = WORK / "proj"
folder = project / "assets/city"
base = project / "assets/stadt.glb"
if not base.exists():
    base.symlink_to(ROOT / "game/assets/stadt.glb")
source = OUT if (OUT / "city.json").exists() else HERE
(row,) = json.loads((source / "city.json").read_text())
rows = [row, *BURG, SOUTH, *HOMES]
path = folder / "manifest.json"
old = json.loads(path.read_text()) if path.exists() else {"items": []}
old.setdefault("files", {})
manifest = prepare(
    project,
    folder,
    [dict(r, status="accepted") for r in rows],
    old,
    {row["blend"]: source / "Rammelgasse.blend"},
)
manifest["files"] = {f.name: digest(f) for f in folder.glob("*.glb")}
path.write_text(json.dumps(manifest))
(project / "hide.json").write_text(
    json.dumps([TOWN.lookup(ref) for r in rows for ref in r.get("replaces", [])])
)
print("seams mm", [(r["id"], 1000 * r["edge_error"]) for r in manifest["items"] if "edge_error" in r])
