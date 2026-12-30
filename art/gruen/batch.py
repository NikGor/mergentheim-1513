"""Одна очередь Blender на весь список. Перед каждой строкой заново читаем исходник."""
import json
from pathlib import Path
import sys
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools/spielreife"))
import asset


def main():
    book = Path(sys.argv[-1])
    blend = bpy.data.filepath
    rows = json.loads(book.read_text())["items"]
    for i,row in enumerate(rows):
        if i:
            bpy.ops.wm.open_mainfile(filepath=blend,load_ui=False,use_scripts=False)
        out = book.parent/(row["asset"]+".glb")
        spec = dict(asset=row["asset"],kind=row["kind"],scene=row["scene"],
                    freeze=True,city=True,anchors=[],collision=row.get("collision",True))
        sys.argv[-2:] = [str(out),json.dumps(spec)]
        asset.main()
    print("PASS green batch",len(rows))


if __name__=="__main__":
    main()
