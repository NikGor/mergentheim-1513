"""Экспорт реальным сборщиком каждого ассета во временную папку, без изменения исходника."""
import json
from pathlib import Path
import runpy
import sys
import bpy

sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
directory=Path(sys.argv[sys.argv.index("--")+1])
directory.mkdir(exist_ok=True)
source=bpy.data.filepath
settings=json.loads((directory.parent/"probe.json").read_text())
results={}
for row in settings["parts"]:
    key=row["asset"]
    # В каждом проходе изменяются лишь одноимённые меши и их якоря.
    print("Выдача",key,flush=True)
    spec=dict(asset=key,kind=row["kind"],anchors=row["anchors"],scene="03_Game",city=True)
    out=directory/(key+".glb")
    sys.argv=sys.argv[:1]+["--",str(out),json.dumps(spec)]
    runpy.run_path(str(root/"tools/spielreife/asset.py"),run_name="__main__")
    with out.open("rb") as stream:
        stream.seek(12)
        length=int.from_bytes(stream.read(4),"little")
        assert stream.read(4)==b"JSON"
        data=json.loads(stream.read(length))
    counts={}
    for node in data["nodes"]:
        if not node["name"].startswith(("SM_","COL_")):
            continue
        pr=data["meshes"][node["mesh"]]["primitives"]
        if node["name"].startswith("SM_"):
            for p in pr:
                assert {"TEXCOORD_0","TEXCOORD_1","COLOR_0","NORMAL","TANGENT"}<=p["attributes"].keys(),(node["name"],p)
        counts[node["name"]]=[sum(data["accessors"][p["indices"]]["count"]//3 for p in pr),len(pr)]
    results[key]=counts
(directory.parent/"counts.json").write_text(json.dumps(results,indent=2))
print("Проверены GLB",len(results),flush=True)
