"""Испытание принятой строки в отдельной папке, без изменения прогулки."""

from pathlib import Path
import sys, json, numpy as np
from layout import ROOT, UPPER as b

sys.path.insert(0, str(ROOT / "tools"))
from stadtaufbau import assemble

out = Path(sys.argv[1]).resolve()
if out.is_relative_to(ROOT):
    raise ValueError(out)
row = json.loads(Path(__file__).with_name("city.json").read_text())[0]
spec = assemble.prepare(
    ROOT / "game",
    out / "game",
    [row],
    {"items": []},
    {row["source"]: out / "Oberbad.blend"},
)["items"][0]
source = out / "game" / (spec["id"] + ".glb")
assert np.allclose(spec["origin"], b.origin)
assert np.allclose(spec["front"], np.subtract(b.world(0, -1), b.origin[:2]))
assert np.allclose([spec["width"], spec["depth"]], [b.width, b.depth])
assert spec["anchors"] == ["ANCHOR_place__barber_surgeon"]
source.replace(out / "game/Oberbad.glb")
model = assemble.Model(out / "game/Oberbad.glb")
for i in range(3):
    parts = list(model.batches("SM_Oberbad_LOD" + str(i)))
    count = sum(model.data["accessors"][p["indices"]]["count"] // 3 for p in parts)
    print("Oberbad", i, count, len(parts))
    assert all({"TEXCOORD_0", "TEXCOORD_1", "TANGENT", "COLOR_0"} <= set(p["attributes"]) for p in parts)
    for primitive in parts:
        tangent = model.array(primitive["attributes"]["TANGENT"])
        assert np.allclose(np.linalg.norm(tangent[:, :3], axis=1), 1.0, atol=.002)
print("PASS", spec)
(out / "placement.json").write_text(json.dumps(spec, indent=2))
