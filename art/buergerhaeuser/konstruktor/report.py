"""Итог из JSON приёмщика и несокращённых масок, до монтажа."""

from pathlib import Path
import json
import sys
from PIL import Image


def report(folder):
    results = []
    for stem in ("lod0", "lod1", "lod2", "house1", "house2"):
        for record in json.loads((folder / (stem + ".json")).read_text()):
            record["file"] = Path(record["file"]).name
            results.append(record)
    expected = {
        (name + ".glb", i) for name in ["Narrow", "Weber", "Wide", "Turn", "Rope"] for i in range(3)
    }
    expected.update({(name + ".glb", i) for name in ["Ochsengasse15", "Ochsengasse45"] for i in [1, 2]})
    assert len(results) == len(expected) and all(not row["code"] for row in results)
    assert {(row["file"], row["lod"]) for row in results} == expected
    (folder / "accept.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")
    labels = [name + str(i) for i in range(3) for name in ("inside", "peak", "under", "step", "eave")]
    labels.extend(name + str(i) for i in (1, 2) for name in ("rear", "garret"))
    labels.extend(
        house + "Mask" + str(i) + view
        for house in ("Turn", "Rope")
        for i in range(3)
        for view in ("front", "head", "jet", "step", "left", "right", "back", "rear", "ridge", "smoke")
    )
    for name in labels:
        with Image.open(folder / "shots" / (name + ".jpg")) as mask:
            assert mask.getbbox() is None, (name, mask.getbbox())
    print("PASS", len(results), "reports,", len(labels), "black masks")


if __name__ == "__main__":
    report(Path(sys.argv[1]))
