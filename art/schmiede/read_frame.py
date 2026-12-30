"""Два собранных остова из исходного Schmiede.blend, без перестройки учебных сцен."""

import json
from pathlib import Path
import sys
import bpy

data = {}
for key in ("Smithy", "Wright"):
    parts = data[key] = {}
    scene = bpy.data.scenes[key + "_Frame"]
    scene.frame_set(1)
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        mesh.calc_loop_triangles()
        parts[obj.name.split("_", 1)[1]] = [
            obj["part"],
            obj["stage"],
            [[round(x, 6) for x in obj.matrix_world @ v.co] for v in mesh.vertices],
            [list(t.vertices) for t in mesh.loop_triangles],
        ]
    print(scene.name, len(parts))
Path(sys.argv[-1]).write_text(json.dumps(data))
