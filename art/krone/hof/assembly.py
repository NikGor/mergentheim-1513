"""Blender. Заготовки, затем выборки и повторная сборка. Сцена без отделки."""

import bpy, bmesh, json, sys
import numpy as np
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from joints import check

dest = Path(sys.argv[-1])
rows, pairs, air = check(dest / "members.json")
assert not air
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = "Laubengang1501"
scene.unit_settings.system = "METRIC"
scene.frame_start = 1
scene.frame_end = 60
stage_names = [
    "",
    "01_Stone_Posts",
    "02_Bearers",
    "03_Deck",
    "04_Upper",
    "05_Steps_Rails",
    "06_Roof",
    "07_Temporary",
]
groups = {}
for j in range(1, 8):
    groups[j] = bpy.data.collections.new(stage_names[j])
    scene.collection.children.link(groups[j])
obs = []
origin = np.array([29.0, -45.0, 0.0])
for j, (stage, name, coords) in enumerate(rows):
    v = np.array(coords) * [1, -1, 1] - origin
    center = v.mean(0)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(
        (v - center).tolist(),
        [],
        [[0, 1, 2, 3], [7, 6, 5, 4]] + [[k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4] for k in range(4)],
    )
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    ob = bpy.data.objects.new(f"{stage}_{name}_{j:03}", mesh)
    ob.location = center
    groups[stage].objects.link(ob)
    obs.append(ob)
    ob["order"] = stage
    ob["bearing"] = name
# Сначала оставляем гнездо для ступени, плечи раскосов обрезаем по грани стойки.
cut = 0
for a, b, d in pairs:
    if d >= -0.00001:
        continue
    if rows[b][1] in ("Tread", "Housing", "Handrail") and rows[a][1] not in ("Shoe", "Joist"):
        a, b = b, a
    ob = obs[b]
    mod = ob.modifiers.new("Fit", "BOOLEAN")
    mod.object = obs[a]
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    assert len(ob.data.polygons) > 0, ob.name
    cut += 1
# В игру идут подрезанные детали. В координатах X,Z плана вертикаль третья.
cuts = []
for ob in obs:
    ob.data.calc_loop_triangles()
    tri = np.array(
        [[(ob.matrix_world @ ob.data.vertices[k].co)[:] for k in f.vertices] for f in ob.data.loop_triangles]
    )
    tri = (tri[:, ::-1] + origin) * [1, -1, 1]
    cuts.append(tri)
np.savez(dest / "cuts.npz", *cuts)
for ob in obs:
    stage = ob["order"]
    ob.keyframe_insert(data_path="location", frame=1)
    ob.location.z += [0.0, 0.0, 0.61, 1.24, 1.97, 1.97, 3.16][stage]
    if stage == 5:
        ob.location.x += 1.55
    ob.keyframe_insert(data_path="location", frame=60)
# Два козла под временным помостом. Включаются отдельно от несущей части.
for y in [-1, 1.3]:
    for x in [2.4, 3.2]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 1.446))
        ob = bpy.context.object
        ob.dimensions = (0.113, 0.113, 2.638)
        ob.name = "Scaffold"
        for col in list(ob.users_collection):
            col.objects.unlink(ob)
        groups[7].objects.link(ob)
bpy.ops.mesh.primitive_cube_add(size=1, location=(2.8, 0.15, 2.806))
ob = bpy.context.object
ob.name = "Stage"
ob.dimensions = (0.99, 2.84, 0.084)
for col in list(ob.users_collection):
    col.objects.unlink(ob)
groups[7].objects.link(ob)
groups[7].hide_viewport = True
groups[7].hide_render = True
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dest / "Gallery1501.blend"), compress=True)
print("members", len(obs), "cuts", cut)
