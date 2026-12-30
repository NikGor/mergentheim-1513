"""Проверка обеих сцен в Blender. Коллекции скрыты только для удобства открытия файла."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import check
asset=Path(bpy.data.filepath).stem
for group in bpy.data.collections:
    group.hide_viewport=False
bpy.context.view_layer.update()
for ob in bpy.data.collections['Collision'].objects:
    check.mesh(ob)
for lod in range(3):
    check.mechanism(8.85,lod,asset)
print('PASS',asset)
