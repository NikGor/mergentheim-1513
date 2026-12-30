"""Две строки проходят сборщик на копии. Остальные файлы выпуска доступны только на чтение."""

from pathlib import Path
import sys, json, shutil, subprocess, os

here = Path(__file__).resolve().parent
root = here.parents[2]
sys.path.insert(0, str(root / "tools"))
from stadtaufbau import assemble

w, city = map(lambda a: Path(a).resolve(), sys.argv[1:3])
old = city.parents[1]
game = w / "game"
out = w / "import"
assets = out / "assets/city"
assets.mkdir(exist_ok=True, parents=True)
rows = json.loads((here.parent / "city.json").read_text())["items"]
for row in rows:
    row["status"] = "accepted"
models = {r["source"]: (w / "main" if j == 0 else w) / (r["asset"] + ".glb") for j, r in enumerate(rows)}
data = assemble.prepare(old, assets, rows, dict(items=[]), models)
assert len(data["items"]) == 2 and set(data["patches"]) <= {"SM_Stadtmauer"}
cfg = (old / "project.godot").read_text()
(out / "project.godot").write_text(
    cfg.split("[autoload]")[0].replace('run/main_scene="res://world/market_lane.tscn"', "")
)
subprocess.run([os.environ["GODOT"], "--headless", "--path", str(out), "--import"], check=True)


# Отдельные каталоги с двумя подменёнными импортами. Редактор не запускается в собранной копии.
def connect(src, skip):
    for p in src.rglob("*"):
        rel = p.relative_to(src)
        if p.is_dir() or skip(rel):
            continue
        dst = game / rel
        if dst.is_symlink():
            dst.unlink()
        dst.parent.mkdir(exist_ok=True, parents=True)
        dst.symlink_to(p)


connect(
    old,
    lambda path: str(path) in ("assets/city/manifest.json", "world/city.gd", "assets/city/materials/surface.gdshader")
    or ".godot/editor" in str(path),
)
connect(
    out, lambda path: path.suffix == ".dat" or not str(path).startswith(("assets/city/", ".godot/imported/"))
)
shutil.copyfile(root / "game/world/city.gd", game / "world/city.gd")
# Установленный выпуск может ещё не знать разметки открытого дуба.
shader = game / "assets/city/materials/surface.gdshader"
if shader.is_symlink():
    shader.unlink()
shutil.copyfile(root / "art/materials/surface.gdshader", shader)
m = json.loads((city / "manifest.json").read_text())
m["items"] = [q for q in m["items"] if q["id"] not in {r["id"] for r in rows}] + data["items"]
(game / "assets/city/manifest.json").write_text(json.dumps(m))
print("City", len(m["items"]), [(q["asset"], q["origin"], q["front"]) for q in data["items"]])
