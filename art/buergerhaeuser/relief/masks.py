"""Маска изнутри должна целиком закрывать белое небо на каждом уровне."""

import sys, json
from pathlib import Path
from PIL import Image

folder = Path(sys.argv[1]) / "shots"
errors = 0
for name in sys.argv[2:]:
    spec = json.loads((folder.parent / (name + ".json")).read_text())
    shells = spec.get("houses", [spec])
    files = [f for house in shells for f in sorted(folder.glob(house["asset"] + "Mask*.png"))]
    assert len(files) == 24 * len(shells), name
    for path in files:
        with Image.open(path) as im:
            light = im.convert("L").getbbox()
            if light:
                print(path.name, light)
                errors += 1
    print(name, len(files))
assert not errors, errors
