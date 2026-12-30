"""Проверка вместе с принятыми моделями, без изменения игрового каталога."""

import json

from platz import HERE, HOUSES, ROOT, WORK
from stadtaufbau.assemble import prepare

project = WORK / "proj"
folder = project / "assets/city"
folder.mkdir(exist_ok=True, parents=True)
base = project / "assets/stadt.glb"
if not base.exists():
    base.symlink_to(ROOT / "game/assets/stadt.glb")
row = json.loads((HERE / "city.json").read_text())[0]
fixtures = {r["source"]: ROOT / "art/rathaus" / (r["asset"] + ".glb") for r in HOUSES}
manifest = prepare(project, folder, [dict(row, status="accepted"), *HOUSES], {"items": []}, fixtures)
(folder / "manifest.json").write_text(json.dumps(manifest))
print("seam mm", 1000 * manifest["items"][0]["edge_error"], "cuts", list(manifest["patches"]))
