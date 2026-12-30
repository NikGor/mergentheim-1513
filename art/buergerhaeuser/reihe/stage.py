"""Игра с GLB земли и двух образцов, без записи в проект Godot."""

from pathlib import Path
import sys, json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from stadtaufbau.assemble import prepare

out = Path(sys.argv[1])
game = out / "stage"
target = game / "assets/city"
target.mkdir(parents=True, exist_ok=True)
link = game / "assets/stadt.glb"
if not link.exists():
    link.symlink_to(ROOT / "game/assets/stadt.glb")
read = lambda p: json.loads((ROOT / p).read_text())
street, detail = read("art/strassen/ochsen.json")
rows = [street, detail, read("art/buergerhaeuser/ochsengasse_13/variants.json")[1]]
man = prepare(game, target, [dict(row, status="accepted") for row in rows], {"items": []}, {})
for item in man["items"]:
    (target / (item["id"] + ".glb")).replace(out / (item["asset"] + ".glb"))
(out / "stage.json").write_text(json.dumps(man["items"], indent=2))
